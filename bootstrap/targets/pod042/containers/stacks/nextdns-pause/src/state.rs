use std::fs::{self, File};
use std::io::Write;
use std::path::Path;

use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use thiserror::Error;

use crate::nextdns::PrivacySnapshot;

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PersistedPause {
    pub snapshot: PrivacySnapshot,
    pub paused_at: DateTime<Utc>,
    pub resume_at: DateTime<Utc>,
}

#[derive(Debug, Error)]
pub enum StateError {
    #[error("state I/O error at {path}: {source}")]
    Io {
        path: String,
        #[source]
        source: std::io::Error,
    },
    #[error("state JSON error at {path}: {source}")]
    Json {
        path: String,
        #[source]
        source: serde_json::Error,
    },
}

pub fn load_state(path: &Path) -> Result<Option<PersistedPause>, StateError> {
    match fs::read_to_string(path) {
        Ok(contents) => {
            let parsed = serde_json::from_str(&contents).map_err(|source| StateError::Json {
                path: path.display().to_string(),
                source,
            })?;
            Ok(Some(parsed))
        }
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(source) => Err(StateError::Io {
            path: path.display().to_string(),
            source,
        }),
    }
}

pub fn save_state(path: &Path, state: &PersistedPause) -> Result<(), StateError> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|source| StateError::Io {
            path: parent.display().to_string(),
            source,
        })?;
    }

    let tmp_path = path.with_extension("json.tmp");
    let serialized = serde_json::to_vec_pretty(state).map_err(|source| StateError::Json {
        path: path.display().to_string(),
        source,
    })?;

    let mut file = File::create(&tmp_path).map_err(|source| StateError::Io {
        path: tmp_path.display().to_string(),
        source,
    })?;
    file.write_all(&serialized).map_err(|source| StateError::Io {
        path: tmp_path.display().to_string(),
        source,
    })?;
    file.sync_all().map_err(|source| StateError::Io {
        path: tmp_path.display().to_string(),
        source,
    })?;
    drop(file);

    fs::rename(&tmp_path, path).map_err(|source| StateError::Io {
        path: path.display().to_string(),
        source,
    })?;
    if let Some(parent) = path.parent()
        && !parent.as_os_str().is_empty()
    {
        File::open(parent)
            .and_then(|dir| dir.sync_all())
            .map_err(|source| StateError::Io {
                path: parent.display().to_string(),
                source,
            })?;
    }
    Ok(())
}

pub fn remove_state(path: &Path) -> Result<(), StateError> {
    match fs::remove_file(path) {
        Ok(()) => Ok(()),
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(source) => Err(StateError::Io {
            path: path.display().to_string(),
            source,
        }),
    }
}
