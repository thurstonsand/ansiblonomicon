use std::env;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::process::ExitCode;
use std::time::Duration;

use tokio::net::TcpListener;
use tracing::{error, info};
use tracing_subscriber::EnvFilter;

use nextdns_pause::nextdns::NextDnsClient;
use nextdns_pause::router;
use nextdns_pause::service::{PauseConfig, PauseManager};

const DEFAULT_BIND_ADDR: &str = "0.0.0.0:8080";
const DEFAULT_NEXTDNS_BASE_URL: &str = "https://api.nextdns.io";
const DEFAULT_STATE_PATH: &str = "/data/state.json";

#[tokio::main]
async fn main() -> ExitCode {
    if env::args().any(|arg| arg == "--healthcheck") {
        return run_healthcheck().await;
    }

    tracing_subscriber::fmt()
        .with_env_filter(EnvFilter::try_from_default_env().unwrap_or_else(|_| EnvFilter::new("info")))
        .init();

    if let Err(err) = run_server().await {
        error!(error = %err, "nextdns-pause exited with error");
        return ExitCode::FAILURE;
    }
    ExitCode::SUCCESS
}

async fn run_healthcheck() -> ExitCode {
    let bind_addr: SocketAddr = match env::var("BIND_ADDR")
        .unwrap_or_else(|_| DEFAULT_BIND_ADDR.to_string())
        .parse()
    {
        Ok(addr) => addr,
        Err(_) => return ExitCode::FAILURE,
    };
    let url = format!("http://127.0.0.1:{}/health", bind_addr.port());

    let client = match reqwest::Client::builder()
        .timeout(Duration::from_secs(3))
        .build()
    {
        Ok(client) => client,
        Err(_) => return ExitCode::FAILURE,
    };

    match client.get(url).send().await {
        Ok(resp) if resp.status().is_success() => ExitCode::SUCCESS,
        _ => ExitCode::FAILURE,
    }
}

fn required_env(name: &str) -> Result<String, String> {
    let value = env::var(name).map_err(|_| format!("missing required environment variable {name}"))?;
    if value.trim().is_empty() {
        return Err(format!("environment variable {name} must not be empty"));
    }
    Ok(value)
}

fn parse_env_u64(name: &str, default: u64) -> Result<u64, String> {
    match env::var(name) {
        Ok(raw) => raw
            .parse::<u64>()
            .map_err(|_| format!("invalid integer for {name}: {raw}")),
        Err(_) => Ok(default),
    }
}

async fn run_server() -> Result<(), Box<dyn std::error::Error>> {
    let api_key = required_env("NEXTDNS_API_KEY")?;
    let profile_id = required_env("NEXTDNS_PROFILE_ID")?;
    let base_url = env::var("NEXTDNS_BASE_URL").unwrap_or_else(|_| DEFAULT_NEXTDNS_BASE_URL.to_string());
    let bind_addr: SocketAddr = env::var("BIND_ADDR")
        .unwrap_or_else(|_| DEFAULT_BIND_ADDR.to_string())
        .parse()?;
    let state_path = PathBuf::from(env::var("STATE_PATH").unwrap_or_else(|_| DEFAULT_STATE_PATH.to_string()));
    let default_pause_minutes = parse_env_u64("DEFAULT_PAUSE_MINUTES", 5)?;
    let max_pause_minutes = parse_env_u64("MAX_PAUSE_MINUTES", 60)?;
    if default_pause_minutes == 0 || default_pause_minutes > max_pause_minutes {
        return Err(format!(
            "DEFAULT_PAUSE_MINUTES ({default_pause_minutes}) must be between 1 and MAX_PAUSE_MINUTES ({max_pause_minutes})"
        )
        .into());
    }
    let ttl_wait_seconds = parse_env_u64("TTL_WAIT_SECONDS", 5)?;

    let client = NextDnsClient::new(base_url, profile_id, api_key)?;
    let config = PauseConfig {
        state_path,
        default_pause_minutes,
        max_pause_minutes,
        ttl_wait_seconds,
        retry_initial_delay: Duration::from_secs(5),
        retry_max_delay: Duration::from_secs(30),
    };

    let manager = PauseManager::new(client, config);
    manager.recover_on_boot().await?;

    let app = router(manager);
    let listener = TcpListener::bind(bind_addr).await?;
    info!(%bind_addr, "nextdns-pause listening");

    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await?;
    Ok(())
}

async fn shutdown_signal() {
    let ctrl_c = async {
        let _ = tokio::signal::ctrl_c().await;
    };

    #[cfg(unix)]
    let terminate = async {
        if let Ok(mut sigterm) = tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            sigterm.recv().await;
        }
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        _ = ctrl_c => {},
        _ = terminate => {},
    }
    info!("Received shutdown signal");
}
