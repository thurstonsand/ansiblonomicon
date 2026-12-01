use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

use chrono::{DateTime, Utc};
use serde::Serialize;
use thiserror::Error;
use tokio::sync::Mutex;
use tokio::task::JoinHandle;
use tracing::{error, info, warn};

use crate::nextdns::{NextDnsClient, NextDnsError, PrivacySnapshot};
use crate::state::{PersistedPause, StateError, load_state, remove_state, save_state};

#[derive(Debug, Clone)]
pub struct PauseConfig {
    pub state_path: PathBuf,
    pub default_pause_minutes: u64,
    pub max_pause_minutes: u64,
    pub ttl_wait_seconds: u64,
    pub retry_initial_delay: Duration,
    pub retry_max_delay: Duration,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct StatusResponse {
    pub paused: bool,
    pub paused_at: Option<DateTime<Utc>>,
    pub resume_at: Option<DateTime<Utc>>,
    pub remaining_seconds: u64,
    pub default_minutes: u64,
    pub ttl_wait_seconds: u64,
}

#[derive(Debug, Error)]
pub enum ServiceError {
    #[error("minutes must be between 1 and {max}")]
    InvalidDuration { max: u64 },
    #[error(transparent)]
    NextDns(#[from] NextDnsError),
    #[error(transparent)]
    State(#[from] StateError),
}

struct Inner {
    active: Option<PersistedPause>,
    generation: u64,
    timer_handle: Option<JoinHandle<()>>,
}

pub struct PauseManager {
    client: NextDnsClient,
    config: PauseConfig,
    inner: Mutex<Inner>,
}

impl PauseManager {
    pub fn new(client: NextDnsClient, config: PauseConfig) -> Arc<Self> {
        Arc::new(Self {
            client,
            config,
            inner: Mutex::new(Inner {
                active: None,
                generation: 0,
                timer_handle: None,
            }),
        })
    }

    pub async fn recover_on_boot(self: &Arc<Self>) -> Result<(), ServiceError> {
        let Some(persisted) = load_state(&self.config.state_path)? else {
            return Ok(());
        };

        let mut inner = self.inner.lock().await;
        let now = Utc::now();

        if now >= persisted.resume_at {
            match self.client.patch_privacy(&persisted.snapshot).await {
                Ok(()) => {
                    remove_state(&self.config.state_path)?;
                    info!("Recovered expired NextDNS pause from disk and restored filtering");
                    return Ok(());
                }
                Err(err) => {
                    warn!(error = %err, "Failed immediate boot restore; scheduling retry loop");
                    inner.active = Some(persisted);
                    self.arm_timer(&mut inner, now);
                    return Ok(());
                }
            }
        }

        let remaining = (persisted.resume_at - now).num_seconds().max(0);
        info!(remaining_seconds = remaining, "Recovered active NextDNS pause from disk");
        let resume_at = persisted.resume_at;
        inner.active = Some(persisted);
        self.arm_timer(&mut inner, resume_at);
        Ok(())
    }

    pub async fn status(&self) -> StatusResponse {
        let inner = self.inner.lock().await;
        self.build_status(inner.active.as_ref())
    }

    pub async fn pause_minutes(self: &Arc<Self>, minutes: Option<u64>) -> Result<StatusResponse, ServiceError> {
        let requested = minutes.unwrap_or(self.config.default_pause_minutes);
        if requested == 0 || requested > self.config.max_pause_minutes {
            return Err(ServiceError::InvalidDuration {
                max: self.config.max_pause_minutes,
            });
        }

        let mut inner = self.inner.lock().await;
        let now = Utc::now();
        let candidate_resume_at = now + chrono::Duration::minutes(requested as i64);

        if let Some(existing) = inner.active.as_mut() {
            let resume_at = existing.resume_at.max(candidate_resume_at);
            let mut updated = existing.clone();
            updated.resume_at = resume_at;
            save_state(&self.config.state_path, &updated)?;
            *existing = updated;

            self.arm_timer(&mut inner, resume_at);
            info!(%resume_at, "Extended active NextDNS pause");
            return Ok(self.build_status(inner.active.as_ref()));
        }

        let snapshot = self.client.get_privacy().await?;
        let persisted = PersistedPause {
            snapshot,
            paused_at: now,
            resume_at: candidate_resume_at,
        };

        // Write snapshot to disk before mutating NextDNS so a crash mid-pause never loses the original rules.
        save_state(&self.config.state_path, &persisted)?;
        if let Err(err) = self.client.patch_privacy(&PrivacySnapshot::paused()).await {
            if matches!(err, NextDnsError::UpstreamStatus { status, .. } if (400..500).contains(&status)) {
                if let Err(cleanup_err) = remove_state(&self.config.state_path) {
                    error!(error = %cleanup_err, "Failed to clean up state file after rejected NextDNS pause");
                }
            } else {
                // Ambiguous failure (transport/5xx): NextDNS may have applied the pause, so retain the
                // snapshot and arm an immediate restore loop rather than risking lost blocklists.
                warn!(error = %err, "Ambiguous NextDNS pause failure; retaining snapshot and scheduling restore");
                inner.active = Some(persisted);
                self.arm_timer(&mut inner, now);
            }
            return Err(ServiceError::NextDns(err));
        }

        inner.active = Some(persisted);
        self.arm_timer(&mut inner, candidate_resume_at);
        info!(resume_at = %candidate_resume_at, "Paused NextDNS privacy filtering");
        Ok(self.build_status(inner.active.as_ref()))
    }

    pub async fn resume(self: &Arc<Self>) -> Result<StatusResponse, ServiceError> {
        let mut inner = self.inner.lock().await;
        let Some(existing) = inner.active.clone() else {
            return Ok(self.build_status(None));
        };

        self.client.patch_privacy(&existing.snapshot).await?;
        inner.generation += 1;
        if let Some(handle) = inner.timer_handle.take() {
            handle.abort();
        }
        inner.active = None;
        remove_state(&self.config.state_path)?;
        info!("Resumed NextDNS privacy filtering early");
        Ok(self.build_status(None))
    }

    fn arm_timer(self: &Arc<Self>, inner: &mut Inner, resume_at: DateTime<Utc>) {
        inner.generation += 1;
        if let Some(handle) = inner.timer_handle.take() {
            handle.abort();
        }
        let generation = inner.generation;
        inner.timer_handle = Some(self.spawn_restore_task(generation, resume_at));
    }

    fn spawn_restore_task(self: &Arc<Self>, generation: u64, resume_at: DateTime<Utc>) -> JoinHandle<()> {
        let manager = Arc::clone(self);
        tokio::spawn(async move {
            if let Ok(wait) = (resume_at - Utc::now()).to_std()
                && !wait.is_zero()
            {
                tokio::time::sleep(wait).await;
            }

            let mut retry_delay = manager.config.retry_initial_delay;
            loop {
                let outcome = {
                    let mut inner = manager.inner.lock().await;
                    if inner.generation != generation {
                        return;
                    }
                    let Some(existing) = inner.active.clone() else {
                        return;
                    };
                    match manager.client.patch_privacy(&existing.snapshot).await {
                        Ok(()) => {
                            inner.active = None;
                            inner.timer_handle = None;
                            if let Err(err) = remove_state(&manager.config.state_path) {
                                error!(error = %err, "Restored NextDNS but failed to remove state file");
                            }
                            Ok(())
                        }
                        Err(err) => Err(err),
                    }
                };

                match outcome {
                    Ok(()) => {
                        info!("Automatically restored NextDNS privacy filtering");
                        return;
                    }
                    Err(err) => {
                        error!(
                            error = %err,
                            retry_in_ms = retry_delay.as_millis() as u64,
                            "Failed to restore NextDNS privacy filtering; retrying"
                        );
                        tokio::time::sleep(retry_delay).await;
                        retry_delay = (retry_delay * 2).min(manager.config.retry_max_delay);
                    }
                }
            }
        })
    }

    fn build_status(&self, active: Option<&PersistedPause>) -> StatusResponse {
        match active {
            Some(persisted) => {
                let remaining = (persisted.resume_at - Utc::now()).num_seconds().max(0) as u64;
                StatusResponse {
                    paused: true,
                    paused_at: Some(persisted.paused_at),
                    resume_at: Some(persisted.resume_at),
                    remaining_seconds: remaining,
                    default_minutes: self.config.default_pause_minutes,
                    ttl_wait_seconds: self.config.ttl_wait_seconds,
                }
            }
            None => StatusResponse {
                paused: false,
                paused_at: None,
                resume_at: None,
                remaining_seconds: 0,
                default_minutes: self.config.default_pause_minutes,
                ttl_wait_seconds: self.config.ttl_wait_seconds,
            },
        }
    }
}
