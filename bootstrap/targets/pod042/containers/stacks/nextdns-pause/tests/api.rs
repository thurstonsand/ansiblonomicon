use std::sync::{Arc, Mutex};
use std::time::Duration;

use axum::extract::{Path, State};
use axum::http::{HeaderMap, Request, StatusCode, header};
use axum::routing::get;
use axum::{Json, Router};
use chrono::Utc;
use http_body_util::BodyExt;
use serde_json::{Value, json};
use tempfile::TempDir;
use tokio::net::TcpListener;
use tower::ServiceExt;

use nextdns_pause::nextdns::{BlocklistId, NextDnsClient, PrivacySnapshot};
use nextdns_pause::service::{PauseConfig, PauseManager};
use nextdns_pause::state::{PersistedPause, save_state};
use nextdns_pause::{REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE, router};

struct FakeNextDnsState {
    expected_api_key: String,
    expected_profile_id: String,
    privacy: PrivacySnapshot,
    next_patch_failures: Vec<StatusCode>,
}

async fn start_fake_nextdns(initial: PrivacySnapshot) -> (String, Arc<Mutex<FakeNextDnsState>>) {
    let state = Arc::new(Mutex::new(FakeNextDnsState {
        expected_api_key: "test-api-key".to_string(),
        expected_profile_id: "abc123".to_string(),
        privacy: initial,
        next_patch_failures: Vec::new(),
    }));

    let app = Router::new()
        .route(
            "/profiles/{profile_id}/privacy",
            get(fake_get_privacy).patch(fake_patch_privacy),
        )
        .with_state(Arc::clone(&state));

    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move {
        axum::serve(listener, app).await.unwrap();
    });

    (format!("http://{addr}"), state)
}

async fn fake_get_privacy(
    Path(profile_id): Path<String>,
    headers: HeaderMap,
    State(state): State<Arc<Mutex<FakeNextDnsState>>>,
) -> Result<Json<Value>, StatusCode> {
    let guard = state.lock().unwrap();
    if headers.get("x-api-key").and_then(|v| v.to_str().ok()) != Some(guard.expected_api_key.as_str()) {
        return Err(StatusCode::UNAUTHORIZED);
    }
    if profile_id != guard.expected_profile_id {
        return Err(StatusCode::NOT_FOUND);
    }
    Ok(Json(json!({
        "data": {
            "disguisedTrackers": guard.privacy.disguised_trackers,
            "rotatingAdDomains": guard.privacy.rotating_ad_domains,
            "allowAffiliate": true,
            "blocklists": guard.privacy.blocklists.iter().map(|b| json!({
                "id": b.id,
                "name": "Extra metadata field",
                "entries": 12345
            })).collect::<Vec<_>>(),
            "natives": [{ "id": "apple" }]
        }
    })))
}

async fn fake_patch_privacy(
    Path(profile_id): Path<String>,
    headers: HeaderMap,
    State(state): State<Arc<Mutex<FakeNextDnsState>>>,
    Json(payload): Json<PrivacySnapshot>,
) -> Result<StatusCode, StatusCode> {
    let mut guard = state.lock().unwrap();
    if headers.get("x-api-key").and_then(|v| v.to_str().ok()) != Some(guard.expected_api_key.as_str()) {
        return Err(StatusCode::UNAUTHORIZED);
    }
    if profile_id != guard.expected_profile_id {
        return Err(StatusCode::NOT_FOUND);
    }
    if !guard.next_patch_failures.is_empty() {
        let err_status = guard.next_patch_failures.remove(0);
        return Err(err_status);
    }
    guard.privacy = payload;
    Ok(StatusCode::NO_CONTENT)
}

fn sample_privacy() -> PrivacySnapshot {
    PrivacySnapshot {
        blocklists: vec![
            BlocklistId {
                id: "nextdns-reddit".to_string(),
            },
            BlocklistId {
                id: "adguard-dns-filter".to_string(),
            },
        ],
        disguised_trackers: true,
        rotating_ad_domains: true,
    }
}

fn test_config(dir: &TempDir) -> PauseConfig {
    PauseConfig {
        state_path: dir.path().join("state.json"),
        default_pause_minutes: 5,
        max_pause_minutes: 60,
        ttl_wait_seconds: 5,
        retry_initial_delay: Duration::from_millis(25),
        retry_max_delay: Duration::from_millis(100),
    }
}

async fn response_json(response: axum::response::Response) -> (StatusCode, HeaderMap, Value) {
    let status = response.status();
    let headers = response.headers().clone();
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    let body: Value = serde_json::from_slice(&bytes).unwrap();
    (status, headers, body)
}

#[tokio::test]
async fn pause_extend_and_resume_preserves_original_snapshot_and_never_shortens() {
    let initial = sample_privacy();
    let (base_url, fake_state) = start_fake_nextdns(initial.clone()).await;
    let dir = TempDir::new().unwrap();
    let config = test_config(&dir);

    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let manager = PauseManager::new(client, config.clone());
    let app = router(Arc::clone(&manager));

    let (status, headers, body) = response_json(
        app.clone()
            .oneshot(Request::get("/status").body(axum::body::Body::empty()).unwrap())
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert!(headers.get("access-control-allow-origin").is_none());
    assert_eq!(body["paused"], json!(false));
    assert_eq!(body["remainingSeconds"], json!(0));
    assert_eq!(body["ttlWaitSeconds"], json!(5));

    let (status, _, body) = response_json(
        app.clone()
            .oneshot(
                Request::post("/pause")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::from(r#"{"minutes": 5}"#))
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["paused"], json!(true));
    assert!(body["remainingSeconds"].as_u64().unwrap() >= 295);
    assert!(config.state_path.exists());
    assert_eq!(fake_state.lock().unwrap().privacy, PrivacySnapshot::paused());

    // Extending to 10 minutes must preserve the original blocklist snapshot.
    let (status, _, extended_body) = response_json(
        app.clone()
            .oneshot(
                Request::post("/pause")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::from(r#"{"minutes": 10}"#))
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(extended_body["paused"], json!(true));
    assert!(extended_body["remainingSeconds"].as_u64().unwrap() >= 595);

    // Requesting a shorter duration while already paused must NOT shorten resumeAt.
    let (status, _, shorter_body) = response_json(
        app.clone()
            .oneshot(
                Request::post("/pause")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::from(r#"{"minutes": 5}"#))
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(shorter_body["resumeAt"], extended_body["resumeAt"]);

    let (status, _, body) = response_json(
        app.clone()
            .oneshot(
                Request::post("/resume")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(body["paused"], json!(false));
    assert!(!config.state_path.exists());
    assert_eq!(fake_state.lock().unwrap().privacy, initial);
}

#[tokio::test]
async fn mutation_endpoints_reject_missing_headers_bad_content_type_and_bad_json() {
    let (base_url, _) = start_fake_nextdns(sample_privacy()).await;
    let dir = TempDir::new().unwrap();
    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let app = router(PauseManager::new(client, test_config(&dir)));

    for endpoint in ["/pause", "/resume"] {
        let (status, _, _) = response_json(
            app.clone()
                .oneshot(
                    Request::post(endpoint)
                        .header(header::CONTENT_TYPE, "application/json")
                        .body(axum::body::Body::from("{}"))
                        .unwrap(),
                )
                .await
                .unwrap(),
        )
        .await;
        assert_eq!(status, StatusCode::FORBIDDEN, "expected 403 for {endpoint}");

        let (status, _, _) = response_json(
            app.clone()
                .oneshot(
                    Request::post(endpoint)
                        .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                        .header(header::CONTENT_TYPE, "text/plain")
                        .body(axum::body::Body::from("{}"))
                        .unwrap(),
                )
                .await
                .unwrap(),
        )
        .await;
        assert_eq!(
            status,
            StatusCode::UNSUPPORTED_MEDIA_TYPE,
            "expected 415 for {endpoint}"
        );
    }

    let (status, _, _) = response_json(
        app.clone()
            .oneshot(
                Request::post("/pause")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::from(r#"{"minutes": "five"}"#))
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::BAD_REQUEST);

    let (status, _, _) = response_json(
        app.clone()
            .oneshot(
                Request::post("/pause")
                    .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                    .header(header::CONTENT_TYPE, "application/json")
                    .body(axum::body::Body::from(r#"{"minutes": 999}"#))
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::BAD_REQUEST);
}

#[tokio::test]
async fn boot_recovery_restores_expired_state_and_retries_upstream_failures() {
    let initial = sample_privacy();
    let (base_url, fake_state) = start_fake_nextdns(PrivacySnapshot::paused()).await;
    fake_state.lock().unwrap().next_patch_failures = vec![
        StatusCode::INTERNAL_SERVER_ERROR,
        StatusCode::INTERNAL_SERVER_ERROR,
    ];

    let dir = TempDir::new().unwrap();
    let config = test_config(&dir);
    let now = Utc::now();
    save_state(
        &config.state_path,
        &PersistedPause {
            snapshot: initial.clone(),
            paused_at: now - chrono::Duration::minutes(10),
            resume_at: now - chrono::Duration::minutes(5),
        },
    )
    .unwrap();

    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let manager = PauseManager::new(client, config.clone());
    manager.recover_on_boot().await.unwrap();

    let deadline = tokio::time::Instant::now() + Duration::from_secs(2);
    loop {
        if !manager.status().await.paused && !config.state_path.exists() {
            break;
        }
        assert!(tokio::time::Instant::now() < deadline, "timed out waiting for retry recovery");
        tokio::time::sleep(Duration::from_millis(20)).await;
    }

    assert_eq!(fake_state.lock().unwrap().privacy, initial);
}

#[tokio::test]
async fn boot_recovery_rearms_unexpired_timer_and_auto_restores() {
    let initial = sample_privacy();
    let (base_url, fake_state) = start_fake_nextdns(PrivacySnapshot::paused()).await;

    let dir = TempDir::new().unwrap();
    let config = test_config(&dir);
    let now = Utc::now();
    save_state(
        &config.state_path,
        &PersistedPause {
            snapshot: initial.clone(),
            paused_at: now,
            resume_at: now + chrono::Duration::milliseconds(150),
        },
    )
    .unwrap();

    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let manager = PauseManager::new(client, config.clone());
    manager.recover_on_boot().await.unwrap();
    assert!(manager.status().await.paused);

    let deadline = tokio::time::Instant::now() + Duration::from_secs(2);
    loop {
        if !manager.status().await.paused && !config.state_path.exists() {
            break;
        }
        assert!(tokio::time::Instant::now() < deadline, "timed out waiting for auto-restore");
        tokio::time::sleep(Duration::from_millis(20)).await;
    }

    assert_eq!(fake_state.lock().unwrap().privacy, initial);
}

#[tokio::test]
async fn rejected_4xx_pause_cleans_up_state_file() {
    let initial = sample_privacy();
    let (base_url, fake_state) = start_fake_nextdns(initial.clone()).await;
    fake_state.lock().unwrap().next_patch_failures = vec![StatusCode::BAD_REQUEST];

    let dir = TempDir::new().unwrap();
    let config = test_config(&dir);
    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let manager = PauseManager::new(client, config.clone());
    let app = router(Arc::clone(&manager));

    let (status, _, _) = response_json(
        app.oneshot(
            Request::post("/pause")
                .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                .header(header::CONTENT_TYPE, "application/json")
                .body(axum::body::Body::from("{}"))
                .unwrap(),
        )
        .await
        .unwrap(),
    )
    .await;

    assert_eq!(status, StatusCode::BAD_GATEWAY);
    assert!(!manager.status().await.paused);
    assert!(!config.state_path.exists());
    assert_eq!(fake_state.lock().unwrap().privacy, initial);
}

#[tokio::test]
async fn ambiguous_5xx_pause_retains_snapshot_and_auto_restores() {
    let initial = sample_privacy();
    let (base_url, fake_state) = start_fake_nextdns(initial.clone()).await;
    // Simulate a 500 where upstream might still have applied empty blocklists before returning 500.
    fake_state.lock().unwrap().next_patch_failures = vec![StatusCode::INTERNAL_SERVER_ERROR];

    let dir = TempDir::new().unwrap();
    let config = test_config(&dir);
    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let manager = PauseManager::new(client, config.clone());
    let app = router(Arc::clone(&manager));

    let (status, _, _) = response_json(
        app.oneshot(
            Request::post("/pause")
                .header(REQUIRED_REQUEST_HEADER, REQUIRED_REQUEST_HEADER_VALUE)
                .header(header::CONTENT_TYPE, "application/json")
                .body(axum::body::Body::from("{}"))
                .unwrap(),
        )
        .await
        .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::BAD_GATEWAY);

    // Background restore task should restore the original snapshot and clean up state.json.
    let deadline = tokio::time::Instant::now() + Duration::from_secs(2);
    loop {
        if !manager.status().await.paused && !config.state_path.exists() {
            break;
        }
        assert!(tokio::time::Instant::now() < deadline, "timed out waiting for ambiguous-failure restore");
        tokio::time::sleep(Duration::from_millis(20)).await;
    }

    assert_eq!(fake_state.lock().unwrap().privacy, initial);
}

#[tokio::test]
async fn extension_cors_allows_safari_and_chrome_extension_origins_only() {
    let (base_url, _) = start_fake_nextdns(sample_privacy()).await;
    let dir = TempDir::new().unwrap();
    let client = NextDnsClient::new(base_url, "abc123", "test-api-key").unwrap();
    let app = router(PauseManager::new(client, test_config(&dir)));

    let safari_origin = "safari-web-extension://12345678-1234-1234-1234-1234567890AB";

    let (status, headers, _) = response_json(
        app.clone()
            .oneshot(
                Request::get("/status")
                    .header(header::ORIGIN, safari_origin)
                    .body(axum::body::Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(
        headers
            .get(header::ACCESS_CONTROL_ALLOW_ORIGIN)
            .and_then(|v| v.to_str().ok()),
        Some(safari_origin)
    );

    let preflight = app
        .clone()
        .oneshot(
            Request::builder()
                .method("OPTIONS")
                .uri("/pause")
                .header(header::ORIGIN, safari_origin)
                .body(axum::body::Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(preflight.status(), StatusCode::NO_CONTENT);
    assert_eq!(
        preflight
            .headers()
            .get(header::ACCESS_CONTROL_ALLOW_ORIGIN)
            .and_then(|v| v.to_str().ok()),
        Some(safari_origin)
    );

    // Web origins must never receive CORS headers or pass preflight.
    let (status, headers, _) = response_json(
        app.clone()
            .oneshot(
                Request::get("/status")
                    .header(header::ORIGIN, "https://evil.example")
                    .body(axum::body::Body::empty())
                    .unwrap(),
            )
            .await
            .unwrap(),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert!(headers.get(header::ACCESS_CONTROL_ALLOW_ORIGIN).is_none());

    let web_preflight = app
        .oneshot(
            Request::builder()
                .method("OPTIONS")
                .uri("/pause")
                .header(header::ORIGIN, "https://evil.example")
                .body(axum::body::Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(web_preflight.status(), StatusCode::FORBIDDEN);
    assert!(
        web_preflight
            .headers()
            .get(header::ACCESS_CONTROL_ALLOW_ORIGIN)
            .is_none()
    );
}
