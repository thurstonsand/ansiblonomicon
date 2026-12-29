"""Canonical secret bindings shared by Worker deployment and local development."""

import json
import os
from pathlib import Path

CLIENT_KEY_SECRETS = (
    "CLI_PROXY_API_KEY",
    "CLI_PROXY_API_KEY_AMP",
    "CLI_PROXY_API_KEY_AGENTS",
    "CLI_PROXY_API_KEY_ANYPOD",
    "CLI_PROXY_API_KEY_PRODUCTS",
)

WORKER_BINDINGS = {
    "aig": {
        "API_KEY": "CLI_PROXY_API_KEY",
        "AIG_TOKEN": "CLOUDFLARE_AI_GATEWAY_API_TOKEN",
        "CF_ACCESS_CLIENT_ID": "CF_ACCESS_CLIENT_ID",
        "CF_ACCESS_CLIENT_SECRET": "CF_ACCESS_CLIENT_SECRET",
    },
    "doppelclaude": {
        "API_KEY": "CLI_PROXY_API_KEY",
        "CF_ACCESS_CLIENT_ID": "CF_ACCESS_CLIENT_ID",
        "CF_ACCESS_CLIENT_SECRET": "CF_ACCESS_CLIENT_SECRET",
    },
}


def required_secrets(worker: str) -> dict[str, str]:
    bindings = WORKER_BINDINGS[worker]
    needed = list(dict.fromkeys([*bindings.values(), *CLIENT_KEY_SECRETS]))
    missing = [source for source in needed if not os.environ.get(source)]
    if missing:
        raise ValueError(
            f"Missing required Worker environment values: {', '.join(missing)}"
        )
    secrets = {name: os.environ[source] for name, source in bindings.items()}
    secrets["API_KEYS"] = json.dumps(
        [os.environ[source] for source in CLIENT_KEY_SECRETS]
    )
    return secrets


def reject_dev_vars(worker_dir: Path) -> None:
    if list(worker_dir.glob(".dev.vars*")):
        raise ValueError(
            f"Remove stale .dev.vars files from {worker_dir} before proceeding"
        )
