#!/usr/bin/env python3
"""Poll Claude, Codex and Antigravity allowances and post snapshots to usage-index."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Any, cast
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

CLAUDE_USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
CLAUDE_USER_AGENT = "claude-code/2.1.273"
CLAUDE_OAUTH_BETA = "oauth-2025-04-20"
CODEX_USAGE_URL = "https://chatgpt.com/backend-api/wham/usage"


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


def _as_dict(value: object) -> dict[str, Any] | None:
    return cast(dict[str, Any], value) if isinstance(value, dict) else None


def _as_list(value: object) -> list[Any]:
    return cast(list[Any], value) if isinstance(value, list) else []


def _parse_iso(value: object) -> float | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _float_or_none(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def _fetch_json(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any] | None = None,
    timeout: int = 20,
) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode()
    request = Request(
        url,
        data=data,
        headers=headers,
        method="POST" if body is not None else "GET",
    )
    with _OPENER.open(request, timeout=timeout) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError(f"expected JSON object from {url}")
    return cast(dict[str, Any], payload)


def poll_claude(credentials_path: Path) -> dict[str, Any]:
    checked_at = time.time()
    if not credentials_path.exists():
        return {
            "provider": "claude",
            "t": checked_at,
            "status": "missing_credentials",
            "error": f"{credentials_path} not found",
        }
    try:
        raw = _as_dict(json.loads(credentials_path.read_text(encoding="utf-8")))
        oauth = _as_dict(raw.get("claudeAiOauth")) if raw is not None else None
        if oauth is None:
            return {
                "provider": "claude",
                "t": checked_at,
                "status": "missing_credentials",
                "error": "claudeAiOauth block missing",
            }
        token = oauth.get("accessToken")
        if not isinstance(token, str) or not token.strip():
            return {
                "provider": "claude",
                "t": checked_at,
                "status": "missing_credentials",
                "error": "accessToken missing",
            }
        plan = str(
            oauth.get("rateLimitTier") or oauth.get("subscriptionType") or "Claude"
        )
        payload = _fetch_json(
            CLAUDE_USAGE_URL,
            {
                "Authorization": f"Bearer {token.strip()}",
                "anthropic-beta": CLAUDE_OAUTH_BETA,
                "User-Agent": CLAUDE_USER_AGENT,
            },
        )
    except HTTPError as error:
        status = "auth_expired" if error.code in (401, 403) else "error"
        return {
            "provider": "claude",
            "t": checked_at,
            "status": status,
            "error": f"HTTP {error.code}",
        }
    except (OSError, URLError, ValueError, json.JSONDecodeError) as error:
        return {
            "provider": "claude",
            "t": checked_at,
            "status": "error",
            "error": type(error).__name__,
        }

    seven = _as_dict(payload.get("seven_day"))
    weekly: dict[str, Any] | None = None
    if seven is not None:
        pct = _float_or_none(seven.get("utilization_precise"))
        if pct is None:
            pct = _float_or_none(seven.get("utilization"))
        resets_at = _parse_iso(seven.get("resets_at"))
        breakdown = _as_dict(payload.get("seven_day_breakdown"))
        started_at = (
            _parse_iso(breakdown.get("window_started_at"))
            if breakdown is not None
            else None
        )
        if started_at is None and resets_at is not None:
            started_at = resets_at - 7 * 86400
        if pct is not None:
            weekly = {
                "used_percent": pct,
                "resets_at": resets_at,
                "window_started_at": started_at,
                "window_seconds": 7 * 86400,
            }

    five = _as_dict(payload.get("five_hour"))
    session: dict[str, Any] | None = None
    if five is not None:
        pct = _float_or_none(five.get("utilization_precise"))
        if pct is None:
            pct = _float_or_none(five.get("utilization"))
        resets_at = _parse_iso(five.get("resets_at"))
        if pct is not None:
            session = {
                "used_percent": pct,
                "resets_at": resets_at,
                "window_seconds": 5 * 3600,
            }

    shares: dict[int, dict[str, Any]] = {}
    for item in _as_list(payload.get("weekly_scoped_shares")):
        item_dict = _as_dict(item)
        if item_dict is not None and isinstance(item_dict.get("limit_index"), int):
            shares[item_dict["limit_index"]] = item_dict

    scoped: list[dict[str, Any]] = []
    for index, raw_entry in enumerate(_as_list(payload.get("limits"))):
        entry = _as_dict(raw_entry)
        if entry is None or entry.get("kind") != "weekly_scoped":
            continue
        scope = _as_dict(entry.get("scope"))
        model_info = _as_dict(scope.get("model")) if scope is not None else None
        name = (
            model_info.get("display_name")
            if model_info is not None
            else entry.get("scope_key")
        )
        pct = _float_or_none(entry.get("percent_precise"))
        if pct is None:
            pct = _float_or_none(entry.get("percent"))
        if isinstance(name, str) and pct is not None:
            share = shares.get(index, {})
            scoped.append(
                {
                    "name": name,
                    "used_percent": pct,
                    "resets_at": _parse_iso(entry.get("resets_at")),
                    "share_of_weekly": _float_or_none(
                        share.get("used_percent_of_weekly")
                    ),
                    "allowance_of_weekly": _float_or_none(
                        share.get("allowance_percent_of_weekly")
                    ),
                }
            )

    extra_raw = _as_dict(payload.get("extra_usage"))
    extra: dict[str, Any] | None = None
    if extra_raw is not None:
        extra = {
            "enabled": bool(extra_raw.get("is_enabled")),
            "used_credits": _float_or_none(extra_raw.get("used_credits")),
            "monthly_limit": _float_or_none(extra_raw.get("monthly_limit")),
            "currency": extra_raw.get("currency"),
        }

    return {
        "provider": "claude",
        "t": checked_at,
        "status": "ok",
        "plan": plan,
        "weekly": weekly,
        "session": session,
        "scoped": scoped,
        "extra": extra,
    }


def _read_cpa_management_key(fnox_host: Path) -> str:
    env_key = os.environ.get("CLI_PROXY_API_MANAGEMENT_KEY")
    if env_key:
        return env_key.strip()
    return subprocess.check_output(
        [str(fnox_host), "get", "CLI_PROXY_API_MANAGEMENT_KEY"],
        text=True,
        timeout=30,
    ).strip()


def poll_codex(cpa_base_url: str, fnox_host: Path) -> dict[str, Any]:
    checked_at = time.time()
    base = cpa_base_url.rstrip("/")
    try:
        key = _read_cpa_management_key(fnox_host)
        auth_headers = {"Authorization": f"Bearer {key}"}
        auth_files = _fetch_json(f"{base}/v8/management/credentials", auth_headers)
        codex_auth: dict[str, Any] | None = None
        for raw_entry in _as_list(auth_files.get("files")):
            entry = _as_dict(raw_entry)
            if (
                entry is not None
                and entry.get("provider") == "codex"
                and not entry.get("disabled")
                and not entry.get("unavailable")
            ):
                codex_auth = entry
                break
        if codex_auth is None or not isinstance(codex_auth.get("auth_index"), str):
            return {
                "provider": "codex",
                "t": checked_at,
                "status": "missing_credentials",
                "error": "no active codex auth in CLIProxyAPI",
            }
        call_headers = {
            "Authorization": "Bearer $TOKEN$",
            "Content-Type": "application/json",
            "OpenAI-Beta": "codex-1",
            "Originator": "Codex Desktop",
        }
        id_token = _as_dict(codex_auth.get("id_token"))
        if id_token is not None:
            account_id = id_token.get("chatgpt_account_id")
            if isinstance(account_id, str) and account_id.strip():
                call_headers["Chatgpt-Account-Id"] = account_id.strip()
        proxy_res = _fetch_json(
            f"{base}/v8/management/requests/api-call",
            {**auth_headers, "Content-Type": "application/json"},
            body={
                "auth_index": codex_auth["auth_index"],
                "method": "GET",
                "url": CODEX_USAGE_URL,
                "header": call_headers,
            },
        )
        status_code = proxy_res.get("status_code")
        if not isinstance(status_code, int) or not 200 <= status_code < 300:
            return {
                "provider": "codex",
                "t": checked_at,
                "status": "auth_expired" if status_code in (401, 403) else "error",
                "error": f"upstream HTTP {status_code}",
            }
        raw_body = proxy_res.get("body")
        parsed_body: object = (
            json.loads(raw_body) if isinstance(raw_body, str) else raw_body
        )
        payload = _as_dict(parsed_body)
        if payload is None:
            raise ValueError("unexpected Codex usage body")
    except (
        OSError,
        URLError,
        HTTPError,
        ValueError,
        json.JSONDecodeError,
        subprocess.CalledProcessError,
    ) as error:
        return {
            "provider": "codex",
            "t": checked_at,
            "status": "error",
            "error": type(error).__name__,
        }

    def _window(raw: object) -> dict[str, Any] | None:
        win_dict = _as_dict(raw)
        if win_dict is None:
            return None
        pct = _float_or_none(win_dict.get("used_percent"))
        if pct is None:
            return None
        window_seconds = win_dict.get("limit_window_seconds")
        duration = (
            int(window_seconds)
            if isinstance(window_seconds, int) and window_seconds > 0
            else None
        )
        reset_at = _float_or_none(win_dict.get("reset_at"))
        if reset_at is None:
            reset_after = _float_or_none(win_dict.get("reset_after_seconds"))
            if reset_after is not None:
                reset_at = checked_at + reset_after
        started_at = (
            reset_at - duration
            if reset_at is not None and duration is not None
            else None
        )
        return {
            "used_percent": pct,
            "resets_at": reset_at,
            "window_started_at": started_at,
            "window_seconds": duration,
        }

    rate_limit = _as_dict(payload.get("rate_limit"))
    weekly: dict[str, Any] | None = None
    session: dict[str, Any] | None = None
    if rate_limit is not None:
        for key_name in ("primary_window", "secondary_window"):
            win = _window(rate_limit.get(key_name))
            if win is None:
                continue
            secs = win.get("window_seconds") or 0
            if secs >= 86400 and weekly is None:
                weekly = win
            elif session is None:
                session = win

    credits_raw = _as_dict(payload.get("credits"))
    credits_info: dict[str, Any] | None = None
    if credits_raw is not None:
        balance_val = credits_raw.get("balance")
        balance: float | None = None
        if isinstance(balance_val, str):
            try:
                balance = float(balance_val)
            except ValueError:
                balance = None
        else:
            balance = _float_or_none(balance_val)
        credits_info = {
            "has_credits": bool(credits_raw.get("has_credits")),
            "unlimited": bool(credits_raw.get("unlimited")),
            "balance": balance,
        }

    return {
        "provider": "codex",
        "t": checked_at,
        "status": "ok",
        "plan": str(payload.get("plan_type") or "Codex"),
        "weekly": weekly,
        "session": session,
        "credits": credits_info,
    }


def poll_antigravity() -> dict[str, Any]:
    """Ask the official CLI for its quota.

    Google suspends accounts whose Antigravity credentials are used outside its own runtime, so
    never read the token or call the quota endpoint from here.
    """
    checked_at = time.time()

    def failed(status: str, error: str) -> dict[str, Any]:
        return {
            "provider": "antigravity",
            "t": checked_at,
            "status": status,
            "error": error,
        }

    try:
        with tempfile.TemporaryDirectory(prefix="agy-usage-") as directory:
            result = subprocess.run(
                ["agy", "--log-file", f"{directory}/usage.log", "usage", "--json"],
                cwd=directory,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=30,
            )
        if result.returncode != 0:
            if "please sign in" in result.stderr.lower():
                return failed("auth_expired", "agy is signed out")
            return failed("error", f"agy exited {result.returncode}")
        output = json.loads(result.stdout)
        if output["status"] != "SUCCESS":
            return failed("error", f"agy reported {output['status']}")
        buckets = {
            bucket["id"]: bucket
            for group in output["command"]["data"]["groups"]
            for bucket in group.get("buckets", [])
        }
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.TimeoutExpired,
    ) as error:
        return failed("error", f"agy usage: {type(error).__name__}")

    def window(bucket_id: str, seconds: int) -> dict[str, Any] | None:
        bucket = buckets.get(bucket_id, {})
        remaining = _float_or_none(bucket.get("remaining_fraction"))
        if remaining is None:
            return None
        resets_at = _parse_iso(bucket.get("reset_time"))
        return {
            "used_percent": (1 - remaining) * 100,
            "resets_at": resets_at,
            "window_started_at": resets_at - seconds if resets_at else None,
            "window_seconds": seconds,
        }

    weekly = window("gemini-weekly", 7 * 86400)
    if weekly is None:
        return failed("error", "agy reported no Gemini weekly quota")
    partner = {
        "Claude and GPT": window("3p-weekly", 7 * 86400),
        "Claude and GPT 5h session": window("3p-5h", 5 * 3600),
    }
    return {
        "provider": "antigravity",
        "t": checked_at,
        "status": "ok",
        "plan": None,
        "weekly": weekly,
        "session": window("gemini-5h", 5 * 3600),
        "scoped": [{"name": name, **win} for name, win in partner.items() if win],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "url",
        nargs="?",
        default="http://127.0.0.1:3031/api/quotas",
        help="usage-index /api/quotas endpoint",
    )
    parser.add_argument(
        "--claude-credentials",
        type=Path,
        default=Path.home() / ".claude/.credentials.json",
    )
    parser.add_argument(
        "--cpa-url",
        default="https://cli-proxy-api.thurstons.house",
    )
    parser.add_argument(
        "--fnox-host",
        type=Path,
        default=Path(__file__).resolve().parents[4] / "scripts/fnox-host",
    )
    parser.add_argument(
        "--antigravity",
        action="store_true",
        help="poll only Antigravity, which has its own slower timer",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    snapshots = (
        [poll_antigravity()]
        if args.antigravity
        else [
            poll_claude(args.claude_credentials),
            poll_codex(args.cpa_url, args.fnox_host),
        ]
    )
    if args.dry_run:
        print(json.dumps({"snapshots": snapshots}, indent=2))
        return 0

    request = Request(
        args.url,
        data=json.dumps({"snapshots": snapshots}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _OPENER.open(request, timeout=30):
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
