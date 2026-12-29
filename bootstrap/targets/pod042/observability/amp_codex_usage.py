#!/usr/bin/env python3
"""Sync Amp's direct ChatGPT/Codex hourly token usage into usage-index."""

import argparse
from datetime import UTC, datetime
import json
import re
import subprocess
import sys
import time
from typing import Any, cast
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

SERVICE = "amp-direct"
PROVIDER = "codex"
CLIENT = "amp"
DEFAULT_SETTLE_SECONDS = 300
DEFAULT_MAX_CALLS = 36
OPENAI_MODEL_RE = re.compile(
    r"^(?:openai/|gpt[- ]|chatgpt[- ]|codex[- ]|o[134](?:$|[- .]))",
    re.IGNORECASE,
)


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


def _parse_int(text: str) -> int:
    return int(text.replace(",", "").strip())


def _parse_usd(text: str) -> float:
    cleaned = text.replace("$", "").replace(",", "").strip()
    return float(cleaned)


def _split_sections(markdown: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in markdown.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    return sections


def _parse_table(lines: list[str]) -> list[dict[str, str]]:
    header: list[str] | None = None
    rows: list[dict[str, str]] = []
    idx = 0
    while idx < len(lines):
        raw = lines[idx].strip()
        if raw.startswith("|") and raw.endswith("|"):
            cells = [cell.strip() for cell in raw.strip("|").split("|")]
            if header is None:
                if idx + 1 < len(lines):
                    sep = lines[idx + 1].strip()
                    if sep.startswith("|") and "---" in sep:
                        header = [c.lower() for c in cells]
                        idx += 2
                        continue
            else:
                if len(cells) == len(header):
                    rows.append(dict(zip(header, cells, strict=True)))
        elif header is not None and raw and not raw.startswith("<!--"):
            break
        idx += 1
    return rows


def _normalize_model(name: str) -> str:
    cleaned = re.sub(r"\s+", "-", name.strip().lower())
    return cleaned.removeprefix("openai/")


def parse_chatgpt_models(markdown: str, hour: int) -> list[dict[str, Any]]:
    if "\nRange:" not in markdown and not markdown.startswith("Range:"):
        raise ValueError(f"unexpected amp usage output for hour {hour}: missing Range")

    sections = _split_sections(markdown)
    from_rows = _parse_table(sections.get("From", []))
    chatgpt_tokens = 0
    for row in from_rows:
        source = row.get("source", "")
        if source == "ChatGPT" or source.startswith("ChatGPT "):
            chatgpt_tokens += _parse_int(row["tokens"])
    if chatgpt_tokens <= 0:
        return []

    model_rows = _parse_table(sections.get("Models", []))
    matched: list[dict[str, Any]] = []
    for row in model_rows:
        model = row.get("model", "")
        if not model or not OPENAI_MODEL_RE.match(model):
            continue
        cost = _parse_usd(row["recorded cost"])
        if cost > 0:
            continue
        inp = _parse_int(row["uncached input"])
        read = _parse_int(row["cache read"])
        write = _parse_int(row["cache write"])
        out = _parse_int(row["output"])
        total = _parse_int(row["tokens"])
        if total <= 0:
            continue
        matched.append(
            {
                "model": _normalize_model(model),
                "input": inp,
                "cache_read": read,
                "cache_creation": write,
                "output": out,
                "reasoning": 0,
                "_tokens": total,
            }
        )

    matched_sum = sum(int(entry["_tokens"]) for entry in matched)
    if matched_sum > chatgpt_tokens and matched_sum > 0:
        print(
            f"amp-codex-usage: hour {hour}: matched OpenAI models ({matched_sum})"
            f" exceed ChatGPT source ({chatgpt_tokens}); scaling proportionally",
            file=sys.stderr,
        )
        scale = chatgpt_tokens / matched_sum
        for entry in matched:
            for field in ("input", "cache_read", "cache_creation", "output"):
                entry[field] = round(int(entry[field]) * scale)
    elif matched_sum < chatgpt_tokens:
        remainder = chatgpt_tokens - matched_sum
        print(
            f"amp-codex-usage: hour {hour}: matched OpenAI models ({matched_sum})"
            f" below ChatGPT source ({chatgpt_tokens}); attributing {remainder} to chatgpt-other",
            file=sys.stderr,
        )
        matched.append(
            {
                "model": "chatgpt-other",
                "input": remainder,
                "cache_read": 0,
                "cache_creation": 0,
                "output": 0,
                "reasoning": 0,
            }
        )

    return [
        {
            "model": str(entry["model"]),
            "input": int(entry["input"]),
            "cache_read": int(entry["cache_read"]),
            "cache_creation": int(entry["cache_creation"]),
            "output": int(entry["output"]),
            "reasoning": int(entry["reasoning"]),
        }
        for entry in matched
        if int(entry["input"])
        + int(entry["cache_read"])
        + int(entry["cache_creation"])
        + int(entry["output"])
        > 0
    ]


def fetch_hour(hour: int) -> list[dict[str, Any]]:
    start_iso = datetime.fromtimestamp(hour, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_iso = datetime.fromtimestamp(hour + 3600, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    result = subprocess.run(
        ["amp", "usage", "--details", "--start", start_iso, "--end", end_iso],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return parse_chatgpt_models(result.stdout, hour)


def fetch_state(url: str) -> tuple[set[int], set[int], float | None]:
    query = urlencode({"service": SERVICE, "provider": PROVIDER, "client": CLIENT})
    request = Request(f"{url}?{query}", method="GET")
    with _OPENER.open(request, timeout=20) as response:
        payload = cast(dict[str, Any], json.load(response))
    finalized = {int(h) for h in payload.get("finalized_hours", [])}
    unfinalized = {int(h) for h in payload.get("unfinalized_hours", [])}
    raw_start = payload.get("window_start")
    window_start = float(raw_start) if isinstance(raw_start, int | float) else None
    return finalized, unfinalized, window_start


def post_hours(url: str, hours: list[dict[str, Any]]) -> None:
    if not hours:
        return
    body = {
        "service": SERVICE,
        "provider": PROVIDER,
        "client": CLIENT,
        "hours": hours,
    }
    request = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _OPENER.open(request, timeout=30):
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "url",
        nargs="?",
        default="http://127.0.0.1:3031/api/direct-usage",
        help="usage-index /api/direct-usage endpoint",
    )
    parser.add_argument(
        "--since",
        help="Override start timestamp (ISO 8601); defaults to Codex active week start",
    )
    parser.add_argument(
        "--max-calls",
        type=int,
        default=DEFAULT_MAX_CALLS,
        help="Maximum amp usage calls per run",
    )
    parser.add_argument(
        "--settle-seconds",
        type=int,
        default=DEFAULT_SETTLE_SECONDS,
        help="Wait this many seconds after an hour ends before finalizing it",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    now = time.time()
    finalized_hours, unfinalized_hours, window_start = fetch_state(args.url)
    if args.since:
        start_ts = datetime.fromisoformat(args.since.replace("Z", "+00:00")).timestamp()
    elif window_start is not None:
        start_ts = window_start
    else:
        start_ts = now - 24 * 3600

    first_hour = int(start_ts // 3600) * 3600
    current_hour = int(now // 3600) * 3600
    # Once an ended hour has already been polled, wait until settle_seconds elapses before its single finalization pass.
    pending = [
        h
        for h in range(current_hour, first_hour - 1, -3600)
        if h not in finalized_hours
        and not (
            h < current_hour
            and h in unfinalized_hours
            and now < h + 3600 + args.settle_seconds
        )
    ][: max(1, args.max_calls)]

    collected: list[dict[str, Any]] = []
    failed_error: Exception | None = None
    for hour in pending:
        try:
            models = fetch_hour(hour)
        except (subprocess.SubprocessError, ValueError) as error:
            failed_error = error
            print(
                f"amp-codex-usage: failed at hour {hour}: {error}",
                file=sys.stderr,
            )
            break
        finalized = now >= hour + 3600 + args.settle_seconds
        collected.append({"hour": hour, "finalized": finalized, "models": models})

    if args.dry_run:
        print(
            json.dumps(
                {
                    "service": SERVICE,
                    "provider": PROVIDER,
                    "client": CLIENT,
                    "hours": collected,
                },
                indent=2,
            )
        )
    elif collected:
        post_hours(args.url, collected)

    if failed_error is not None:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
