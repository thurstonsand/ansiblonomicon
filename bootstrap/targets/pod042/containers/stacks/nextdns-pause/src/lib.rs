pub mod nextdns;
pub mod service;
pub mod state;

use std::sync::Arc;

use axum::body::Bytes;
use axum::extract::State;
use axum::http::{HeaderMap, StatusCode, header};
use axum::response::{IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use serde::{Deserialize, Serialize};
use tracing::error;

use crate::service::{PauseManager, ServiceError};

pub const REQUIRED_REQUEST_HEADER: &str = "x-requested-with";
pub const REQUIRED_REQUEST_HEADER_VALUE: &str = "nextdns-pause";

#[derive(Debug, Deserialize, Default)]
pub struct PauseRequest {
    pub minutes: Option<u64>,
}

#[derive(Debug, Serialize)]
struct HealthResponse {
    ok: bool,
}

#[derive(Debug, Serialize)]
struct ErrorBody {
    error: String,
}

enum ApiError {
    Forbidden(&'static str),
    UnsupportedMediaType(&'static str),
    BadRequest(String),
    BadGateway(String),
    Internal(String),
}

impl From<ServiceError> for ApiError {
    fn from(err: ServiceError) -> Self {
        match err {
            ServiceError::InvalidDuration { .. } => Self::BadRequest(err.to_string()),
            ServiceError::NextDns(nextdns_err) => {
                error!(error = %nextdns_err, "NextDNS API call failed");
                Self::BadGateway(nextdns_err.to_string())
            }
            ServiceError::State(state_err) => {
                error!(error = %state_err, "State persistence failed");
                Self::Internal(state_err.to_string())
            }
        }
    }
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, message) = match self {
            Self::Forbidden(msg) => (StatusCode::FORBIDDEN, msg.to_string()),
            Self::UnsupportedMediaType(msg) => (StatusCode::UNSUPPORTED_MEDIA_TYPE, msg.to_string()),
            Self::BadRequest(msg) => (StatusCode::BAD_REQUEST, msg),
            Self::BadGateway(msg) => (StatusCode::BAD_GATEWAY, msg),
            Self::Internal(msg) => (StatusCode::INTERNAL_SERVER_ERROR, msg),
        };
        (status, Json(ErrorBody { error: message })).into_response()
    }
}

pub fn router(manager: Arc<PauseManager>) -> Router {
    Router::new()
        .route("/health", get(health))
        .route("/status", get(status))
        .route("/pause", post(pause))
        .route("/resume", post(resume))
        .with_state(manager)
}

async fn health() -> Json<HealthResponse> {
    Json(HealthResponse { ok: true })
}

async fn status(State(manager): State<Arc<PauseManager>>) -> impl IntoResponse {
    Json(manager.status().await)
}

fn verify_mutation_headers(headers: &HeaderMap) -> Result<(), ApiError> {
    let requested_with = headers
        .get(REQUIRED_REQUEST_HEADER)
        .and_then(|value| value.to_str().ok());
    if requested_with != Some(REQUIRED_REQUEST_HEADER_VALUE) {
        return Err(ApiError::Forbidden(
            "missing or invalid X-Requested-With header",
        ));
    }

    let content_type = headers
        .get(header::CONTENT_TYPE)
        .and_then(|value| value.to_str().ok())
        .unwrap_or("");
    let media_type = content_type.split(';').next().unwrap_or("").trim();
    if !media_type.eq_ignore_ascii_case("application/json") {
        return Err(ApiError::UnsupportedMediaType(
            "Content-Type must be application/json",
        ));
    }

    Ok(())
}

async fn pause(
    State(manager): State<Arc<PauseManager>>,
    headers: HeaderMap,
    body: Bytes,
) -> Result<impl IntoResponse, ApiError> {
    verify_mutation_headers(&headers)?;
    let request = if body.iter().all(u8::is_ascii_whitespace) {
        PauseRequest::default()
    } else {
        serde_json::from_slice::<PauseRequest>(&body)
            .map_err(|err| ApiError::BadRequest(format!("invalid JSON body: {err}")))?
    };
    let status = manager.pause_minutes(request.minutes).await?;
    Ok(Json(status))
}

async fn resume(
    State(manager): State<Arc<PauseManager>>,
    headers: HeaderMap,
) -> Result<impl IntoResponse, ApiError> {
    verify_mutation_headers(&headers)?;
    let status = manager.resume().await?;
    Ok(Json(status))
}
