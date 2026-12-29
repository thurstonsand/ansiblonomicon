#!/usr/bin/env python3
"""Reconcile CLIProxyAPI's access api-keys list via its management API."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from typing import Any, cast
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(
        self,
        req: Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> Request | None:
        raise HTTPError(req.full_url, code, f"refusing redirect ({msg})", headers, fp)


_OPENER = build_opener(_NoRedirect())

CLIENT_KEY_SECRETS = (
    ("legacy", "CLI_PROXY_API_KEY"),
    ("amp", "CLI_PROXY_API_KEY_AMP"),
    ("agents", "CLI_PROXY_API_KEY_AGENTS"),
    ("anypod", "CLI_PROXY_API_KEY_ANYPOD"),
    ("products", "CLI_PROXY_API_KEY_PRODUCTS"),
)


def _resolve_secret(name: str, fnox_host: Path) -> str:
    value = os.environ.get(name)
    if value and value.strip():
        return value.strip()
    return subprocess.check_output(
        [str(fnox_host), "get", name],
        text=True,
        timeout=30,
    ).strip()


def _fingerprint(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url",
        default="https://cli-proxy-api.thurstons.house/v8/management/config/access/api-keys",
    )
    parser.add_argument(
        "--fnox-host",
        type=Path,
        default=Path(__file__).resolve().parents[4] / "scripts/fnox-host",
    )
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    management_key = _resolve_secret("CLI_PROXY_API_MANAGEMENT_KEY", args.fnox_host)
    desired: list[str] = []
    labels: list[str] = []
    for label, secret_name in CLIENT_KEY_SECRETS:
        key = _resolve_secret(secret_name, args.fnox_host)
        if not key:
            raise ValueError(f"empty secret {secret_name}")
        if key not in desired:
            desired.append(key)
            labels.append(f"{label}({_fingerprint(key)})")

    headers = {
        "Authorization": f"Bearer {management_key}",
        "Content-Type": "application/json",
    }
    with _OPENER.open(Request(args.url, headers=headers), timeout=15) as response:
        raw_current: object = json.load(response)
    if not isinstance(raw_current, list):
        raise ValueError("CLIProxyAPI api-keys endpoint did not return a string list")
    raw_items = cast(list[object], raw_current)
    current: list[str] = []
    for item in raw_items:
        if not isinstance(item, str):
            raise ValueError(
                "CLIProxyAPI api-keys endpoint did not return a string list"
            )
        current.append(item)

    if current == desired:
        print(f"CLIProxyAPI api-keys already converged ({len(desired)} keys)")
        return 0

    current_fps = [_fingerprint(item) for item in current]
    print(
        f"CLIProxyAPI api-keys drift: current={len(current)} ({', '.join(current_fps)})"
        f" -> desired={len(desired)} ({', '.join(labels)})"
    )
    if args.check:
        return 0

    request = Request(
        args.url,
        data=json.dumps(desired).encode(),
        headers=headers,
        method="PUT",
    )
    with _OPENER.open(request, timeout=15) as response:
        if response.status not in (200, 204):
            raise RuntimeError(f"unexpected HTTP {response.status}")
    print(f"Updated CLIProxyAPI api-keys ({len(desired)} keys)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
