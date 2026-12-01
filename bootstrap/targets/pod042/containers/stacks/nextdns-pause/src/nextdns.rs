use std::time::Duration;

use reqwest::Client;
use serde::{Deserialize, Serialize};
use thiserror::Error;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct BlocklistId {
    pub id: String,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PrivacySnapshot {
    pub blocklists: Vec<BlocklistId>,
    pub disguised_trackers: bool,
    pub rotating_ad_domains: bool,
}

impl PrivacySnapshot {
    pub fn paused() -> Self {
        Self {
            blocklists: Vec::new(),
            disguised_trackers: false,
            rotating_ad_domains: false,
        }
    }
}

#[derive(Debug, Deserialize)]
struct PrivacyEnvelope {
    data: PrivacySnapshot,
}

#[derive(Debug, Error)]
pub enum NextDnsError {
    #[error("NextDNS request failed: {0}")]
    Transport(#[from] reqwest::Error),
    #[error("NextDNS API returned HTTP {status}: {body}")]
    UpstreamStatus { status: u16, body: String },
}

#[derive(Debug, Clone)]
pub struct NextDnsClient {
    http: Client,
    base_url: String,
    profile_id: String,
    api_key: String,
}

impl NextDnsClient {
    pub fn new(base_url: impl Into<String>, profile_id: impl Into<String>, api_key: impl Into<String>) -> Result<Self, reqwest::Error> {
        let http = Client::builder()
            .timeout(Duration::from_secs(15))
            .build()?;
        Ok(Self {
            http,
            base_url: base_url.into().trim_end_matches('/').to_string(),
            profile_id: profile_id.into(),
            api_key: api_key.into(),
        })
    }

    fn privacy_url(&self) -> String {
        format!("{}/profiles/{}/privacy", self.base_url, self.profile_id)
    }

    pub async fn get_privacy(&self) -> Result<PrivacySnapshot, NextDnsError> {
        let response = self
            .http
            .get(self.privacy_url())
            .header("X-Api-Key", &self.api_key)
            .send()
            .await?;

        if !response.status().is_success() {
            let status = response.status().as_u16();
            let body = response.text().await.unwrap_or_default();
            return Err(NextDnsError::UpstreamStatus { status, body });
        }

        let envelope: PrivacyEnvelope = response.json().await?;
        Ok(envelope.data)
    }

    pub async fn patch_privacy(&self, snapshot: &PrivacySnapshot) -> Result<(), NextDnsError> {
        let response = self
            .http
            .patch(self.privacy_url())
            .header("X-Api-Key", &self.api_key)
            .json(snapshot)
            .send()
            .await?;

        if !response.status().is_success() {
            let status = response.status().as_u16();
            let body = response.text().await.unwrap_or_default();
            return Err(NextDnsError::UpstreamStatus { status, body });
        }

        Ok(())
    }
}
