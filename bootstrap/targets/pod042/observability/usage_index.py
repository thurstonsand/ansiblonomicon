#!/usr/bin/env python3
"""Index Loki's usage records into SQLite rollups and serve the cache usage page."""

import argparse
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import gzip
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import batched
import json
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time
import traceback
from typing import cast
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen
from zoneinfo import ZoneInfo

type Json = bool | int | float | str | list[Json] | dict[str, Json] | None
type Usage = tuple[int, int, int, int]

BUCKETS = ("input", "cache_read", "cache_creation", "output")
REQUEST_KINDS = {
    "keyed": "amp",
    "opencode": "opencode",
    "opencode_one_shot": "opencode",
    "derived": "derived",
    "anonymous": "anonymous",
}
REASONS = (
    "compatible",
    "first_request",
    "new_context",
    "history_diverged",
    "previous_request_failed",
)
# Writes that replace context the cache already held; new turns and first requests are expected.
REWRITE_CAUSES = (
    "new_context",
    "config",
    "history_diverged",
    "previous_request_failed",
)
REWRITTEN = (
    "CASE WHEN cause IN ("
    + ",".join(f"'{cause}'" for cause in REWRITE_CAUSES)
    + ") THEN cache_creation ELSE 0 END"
)
TOTALS = (
    "sum(n), sum(unknown), sum(errors), sum(input), sum(cache_read),"
    f" sum(cache_creation), sum(output), sum({REWRITTEN}), sum(cold)"
)
LOKI_QUERY = '{service_name=~"doppelclaude|cli-proxy-api"}'
LOKI_LIMIT = 1000
LOKI_SPAN_NS = 24 * 3600 * 10**9
OVERLAP_NS = 3600 * 10**9
RESCAN_NS = 2 * 86400 * 10**9
RESCAN_SECONDS = 3600
CONVERSATION_LIMIT = 2000
TITLE_LIMIT = 2 * 1024 * 1024
QUOTA_LIMIT = 512 * 1024
DIRECT_USAGE_LIMIT = 1024 * 1024
DEFAULT_CLIENT_LABELS = {
    "amp": "Amp",
    "legacy": "Legacy",
    "agents": "Other agents",
    "anypod": "Anypod",
    "products": "Products",
    "inbox_zero": "Inbox Zero",
    "unattributed": "Unattributed",
}
CLIENT_ORDER = (
    "amp",
    "legacy",
    "agents",
    "anypod",
    "products",
    "inbox_zero",
    "unattributed",
)
# Bump when a change alters what the index derives; everything but notes, titles,
# and quota_snapshot is rebuilt from Loki.
SCHEMA_VERSION = 4
DERIVED_TABLES = (
    "request",
    "runtime_close",
    "startup",
    "coverage",
    "day_rollup",
    "hour_rollup",
    "release",
    "meta",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS request (
  key TEXT PRIMARY KEY, t REAL NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
  service TEXT NOT NULL, provider TEXT NOT NULL, client TEXT NOT NULL,
  source TEXT NOT NULL, consumer TEXT NOT NULL, thread TEXT, model TEXT NOT NULL,
  cause TEXT, outcome TEXT NOT NULL, version TEXT,
  input INTEGER, cache_read INTEGER, cache_creation INTEGER, output INTEGER,
  reasoning INTEGER,
  detail TEXT NOT NULL, gap REAL, cold INTEGER, closed_by TEXT
);
CREATE INDEX IF NOT EXISTS request_day ON request (day);
CREATE INDEX IF NOT EXISTS request_t ON request (t);
CREATE INDEX IF NOT EXISTS request_provider_t ON request (provider, t);
CREATE INDEX IF NOT EXISTS request_thread ON request (thread, t);
CREATE INDEX IF NOT EXISTS request_consumer ON request (consumer, t);
CREATE INDEX IF NOT EXISTS request_version ON request (version, t);
CREATE INDEX IF NOT EXISTS request_cold_reopen ON request (day)
  WHERE cause = 'new_context' AND cold = 1;
CREATE TABLE IF NOT EXISTS runtime_close (
  thread TEXT NOT NULL, t REAL NOT NULL, reason TEXT NOT NULL,
  PRIMARY KEY (thread, t, reason)
);
CREATE TABLE IF NOT EXISTS startup (t REAL PRIMARY KEY);
CREATE TABLE IF NOT EXISTS coverage (key TEXT PRIMARY KEY, t REAL NOT NULL, kind TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS day_rollup (
  day TEXT NOT NULL, service TEXT NOT NULL, provider TEXT NOT NULL, client TEXT NOT NULL,
  source TEXT NOT NULL, consumer TEXT NOT NULL, model TEXT NOT NULL,
  cause TEXT, version TEXT, n INTEGER NOT NULL, unknown INTEGER NOT NULL,
  errors INTEGER NOT NULL, input INTEGER NOT NULL, cache_read INTEGER NOT NULL,
  cache_creation INTEGER NOT NULL, output INTEGER NOT NULL, reasoning INTEGER NOT NULL,
  cold INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS day_rollup_day ON day_rollup (day);
CREATE INDEX IF NOT EXISTS day_rollup_version ON day_rollup (version);
CREATE TABLE IF NOT EXISTS hour_rollup (
  hour INTEGER NOT NULL, day TEXT NOT NULL, service TEXT NOT NULL, provider TEXT NOT NULL,
  client TEXT NOT NULL, source TEXT NOT NULL, model TEXT NOT NULL,
  n INTEGER NOT NULL, unknown INTEGER NOT NULL, errors INTEGER NOT NULL,
  input INTEGER NOT NULL, cache_read INTEGER NOT NULL, cache_creation INTEGER NOT NULL,
  output INTEGER NOT NULL, reasoning INTEGER NOT NULL,
  PRIMARY KEY (hour, service, provider, client, source, model)
);
CREATE INDEX IF NOT EXISTS hour_rollup_day ON hour_rollup (day);
CREATE TABLE IF NOT EXISTS note (
  id INTEGER PRIMARY KEY, start REAL NOT NULL, end REAL NOT NULL, text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS release (
  version TEXT PRIMARY KEY, first REAL NOT NULL, last REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS title (id TEXT PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quota_snapshot (
  provider TEXT NOT NULL, t REAL NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL,
  PRIMARY KEY (provider, t)
);
CREATE INDEX IF NOT EXISTS quota_snapshot_provider_t ON quota_snapshot (provider, t);
CREATE TABLE IF NOT EXISTS direct_usage (
  hour INTEGER NOT NULL, day TEXT NOT NULL, service TEXT NOT NULL, provider TEXT NOT NULL,
  client TEXT NOT NULL, model TEXT NOT NULL,
  input INTEGER NOT NULL, cache_read INTEGER NOT NULL, cache_creation INTEGER NOT NULL,
  output INTEGER NOT NULL, reasoning INTEGER NOT NULL, updated_t REAL NOT NULL,
  PRIMARY KEY (hour, service, provider, client, model)
);
CREATE INDEX IF NOT EXISTS direct_usage_provider_hour ON direct_usage (provider, hour);
CREATE TABLE IF NOT EXISTS direct_usage_hour (
  hour INTEGER NOT NULL, service TEXT NOT NULL, provider TEXT NOT NULL, client TEXT NOT NULL,
  finalized INTEGER NOT NULL, updated_t REAL NOT NULL,
  PRIMARY KEY (hour, service, provider, client)
);
"""
META = "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value INTEGER NOT NULL)"


@dataclass(frozen=True)
class Days:
    first: str
    last: str


@dataclass(frozen=True)
class Release:
    version: str


type Window = Days | Release


def local_day(t: float, zone: ZoneInfo) -> str:
    return datetime.fromtimestamp(t, zone).date().isoformat()


def object_value(value: Json) -> dict[str, Json]:
    if not isinstance(value, dict):
        raise ValueError("expected object")
    return value


def text_value(value: Json) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError("expected nonempty string")
    return value


def optional_text(value: Json) -> str | None:
    return None if value is None else text_value(value)


def count_value(value: Json) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer")
    return value


def usage_value(value: Json) -> Usage | None:
    """Usage the source could not account for stays unknown, never zero."""
    if value is None:
        return None
    buckets = object_value(value)
    counts = [buckets.get(bucket) for bucket in BUCKETS]
    if all(count is None for count in counts):
        return None
    return cast(Usage, tuple(count_value(count) for count in counts))


@dataclass(frozen=True)
class ClientMeta:
    id: str
    label: str


@dataclass(frozen=True)
class Request:
    key: str
    t: float
    service: str
    provider: str
    client: str
    source: str
    consumer: str
    thread: str | None
    model: str
    # CLIProxyAPI cannot know why a cache write happened, so its requests have no cause.
    cause: str | None
    outcome: str
    version: str | None
    usage: Usage | None
    reasoning: int | None
    detail: dict[str, Json]


def _bridge_fallback_client(source: str) -> str:
    if source in ("amp", "derived"):
        return "amp"
    if source == "opencode":
        return "legacy"
    return "unattributed"


def bridge_request(
    record: dict[str, Json], t: float, clients: dict[str, ClientMeta]
) -> Request:
    kind = record.get("requestKind")
    source = "unlabelled" if kind is None else REQUEST_KINDS[text_value(kind)]
    thread = optional_text(record.get("threadId"))
    changed = record.get("changedConfigurationFields") or []
    if not isinstance(changed, list):
        raise ValueError("changedConfigurationFields must be a list")
    reason = optional_text(record.get("reason"))
    if reason is not None and reason not in REASONS:
        raise ValueError(f"unclassified bridge reason {reason}")
    key_hash = optional_text(record.get("clientKeyHash")) or optional_text(
        record.get("client_key_hash")
    )
    meta = clients.get(key_hash.lower()) if key_hash is not None else None
    client = meta.id if meta is not None else _bridge_fallback_client(source)
    created: dict[str, Json] = {}
    for execution in cast(list[Json], record.get("executions") or []):
        if object_value(execution).get("event") == "query_created":
            created = object_value(execution)
            break
    rebuild = created.get("rebuild")
    detail: dict[str, Json] = {
        "sync": record.get("sync"),
        "lane": record.get("lane"),
        "context": None
        if rebuild is None
        else object_value(rebuild).get("contextSource"),
        "forced": created.get("forcedCause"),
        "changed": changed,
        "messages": record.get("messageCount"),
        "duration_ms": record.get("durationMs"),
        "error": record.get("errorCategory"),
        "status": record.get("httpStatus"),
    }
    return Request(
        key=text_value(record.get("requestId")),
        t=t,
        service="doppelclaude",
        provider="claude",
        client=client,
        source=source,
        # Requests without a thread, such as anonymous and one-shot calls, pool by kind.
        consumer=thread or optional_text(kind) or source,
        thread=thread,
        model=optional_text(record.get("servedModel")) or "unknown",
        cause="config" if changed else reason or "unrecorded",
        outcome=text_value(record.get("outcome")),
        version=optional_text(record.get("version")),
        usage=usage_value(record.get("usage")),
        reasoning=0 if record.get("usage") is not None else None,
        detail={key: value for key, value in detail.items() if value not in (None, [])},
    )


def proxy_request(
    record: dict[str, Json],
    t: float,
    inbox_zero: frozenset[str],
    clients: dict[str, ClientMeta],
) -> Request:
    key_hash = optional_text(record.get("client_key_hash"))
    key_hash_lc = key_hash.lower() if key_hash is not None else None
    source = "inbox_zero" if key_hash_lc in inbox_zero else "cpa_shared"
    meta = clients.get(key_hash_lc) if key_hash_lc is not None else None
    client = (
        meta.id
        if meta is not None
        else ("inbox_zero" if source == "inbox_zero" else "unattributed")
    )
    provider = optional_text(record.get("provider")) or "unknown"
    session_id = optional_text(record.get("session_id"))
    raw_reasoning = record.get("reasoning_tokens")
    reasoning = None if raw_reasoning is None else count_value(raw_reasoning)
    detail: dict[str, Json] = {
        "latency_ms": record.get("latency_ms"),
        "ttft_ms": record.get("ttft_ms"),
        "status": record.get("http_status"),
        "accounting": record.get("accounting_quality"),
        "provider": provider,
        "service_tier": record.get("service_tier"),
        "reasoning_effort": record.get("reasoning_effort"),
    }
    return Request(
        key=text_value(record.get("event_id")),
        t=t,
        service="cli-proxy-api",
        provider=provider,
        client=client,
        source=source,
        consumer=source,
        thread=session_id,
        model=optional_text(record.get("model")) or "unknown",
        cause=None,
        outcome=text_value(record.get("outcome")),
        version=None,
        usage=usage_value(record.get("usage")),
        reasoning=reasoning,
        detail={key: value for key, value in detail.items() if value is not None},
    )


type Entry = tuple[int, str, dict[str, Json]]


def load_clients(
    path: Path | None, inbox_zero: frozenset[str]
) -> dict[str, ClientMeta]:
    clients: dict[str, ClientMeta] = {
        key_hash: ClientMeta("inbox_zero", DEFAULT_CLIENT_LABELS["inbox_zero"])
        for key_hash in inbox_zero
    }
    if path is None or not path.exists():
        return clients
    raw = object_value(cast(Json, json.loads(path.read_text(encoding="utf-8"))))
    for key_hash, entry in raw.items():
        if not key_hash:
            continue
        if isinstance(entry, str):
            client_id = entry
            label = DEFAULT_CLIENT_LABELS.get(client_id, client_id)
        elif isinstance(entry, dict):
            entry_obj = object_value(entry)
            client_id = text_value(entry_obj.get("id"))
            raw_label = entry_obj.get("label")
            label = (
                text_value(raw_label)
                if raw_label is not None
                else DEFAULT_CLIENT_LABELS.get(client_id, client_id)
            )
        else:
            raise ValueError(f"invalid client entry for {key_hash}")
        clients[key_hash.lower()] = ClientMeta(client_id, label)
    return clients


def client_label_map(clients: dict[str, ClientMeta]) -> dict[str, str]:
    labels = dict(DEFAULT_CLIENT_LABELS)
    for meta in clients.values():
        labels[meta.id] = meta.label
    return labels


class Index:
    """Single writer: inserts records, annotates thread chains, and rebuilds touched days."""

    def __init__(
        self,
        path: Path,
        zone: ZoneInfo,
        inbox_zero: frozenset[str],
        clients: dict[str, ClientMeta] | None = None,
    ) -> None:
        self.db = connect(path)
        self.db.execute(META)
        if self.meta("schema") != SCHEMA_VERSION:
            with self.db:
                for table in DERIVED_TABLES:
                    self.db.execute(f"DROP TABLE IF EXISTS {table}")
                self.db.execute(META)
                self.db.execute(
                    "INSERT INTO meta VALUES ('schema', ?)", (SCHEMA_VERSION,)
                )
        self.db.executescript(SCHEMA)
        self.zone = zone
        self.inbox_zero = inbox_zero
        self.clients = dict(clients or {})

    def meta(self, key: str) -> int | None:
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return None if row is None else cast(int, row[0])

    def cursor(self) -> int | None:
        return self.meta("cursor")

    def ingest(self, entries: Sequence[Entry]) -> None:
        if not entries:
            return
        touched: dict[str, float] = {}
        restarted: float | None = None
        days: set[str] = set()
        with self.db:
            for ts, service, record in entries:
                t = ts / 1e9
                event = record.get("event")
                if service == "doppelclaude" and event == "request_complete":
                    request = bridge_request(record, t, self.clients)
                elif service == "cli-proxy-api" and event == "usage":
                    request = proxy_request(record, t, self.inbox_zero, self.clients)
                elif service == "doppelclaude" and event == "runtime_close":
                    # Anonymous runtimes close without a thread; they have no chain to annotate.
                    thread = optional_text(record.get("threadId"))
                    if (
                        thread is not None
                        and self.db.execute(
                            "INSERT OR IGNORE INTO runtime_close VALUES (?, ?, ?)",
                            (thread, t, text_value(record.get("reason"))),
                        ).rowcount
                    ):
                        touched[thread] = min(touched.get(thread, t), t)
                    continue
                elif service == "doppelclaude" and event == "startup":
                    if self.db.execute(
                        "INSERT OR IGNORE INTO startup VALUES (?)", (t,)
                    ).rowcount:
                        restarted = t if restarted is None else min(restarted, t)
                    continue
                elif service == "cli-proxy-api" and event in (
                    "collector_error",
                    "collector_rejected",
                ):
                    self.db.execute(
                        "INSERT OR IGNORE INTO coverage VALUES (?, ?, ?)",
                        (
                            text_value(record.get("event_id")),
                            t,
                            text_value(record.get("coverage")),
                        ),
                    )
                    continue
                else:
                    continue
                if self.insert(request):
                    days.add(local_day(t, self.zone))
                    if request.service == "doppelclaude" and request.thread is not None:
                        touched[request.thread] = min(touched.get(request.thread, t), t)
            if restarted is not None:
                since = restarted
                for (thread,) in self.db.execute(
                    "SELECT DISTINCT thread FROM request"
                    " WHERE service = 'doppelclaude' AND thread IS NOT NULL AND t >= ?",
                    (since,),
                ).fetchall():
                    touched[thread] = min(touched.get(thread, since), since)
            for thread, since in touched.items():
                days |= self.annotate(thread, since)
            self.roll_up(days)
            self.db.execute(
                "INSERT INTO meta VALUES ('cursor', ?) ON CONFLICT (key)"
                " DO UPDATE SET value = max(value, excluded.value)",
                (max(ts for ts, _, _ in entries),),
            )

    def insert(self, request: Request) -> bool:
        usage = request.usage or (None, None, None, None)
        if request.version is not None:
            self.db.execute(
                "INSERT INTO release VALUES (?, ?, ?) ON CONFLICT (version) DO UPDATE"
                " SET first = min(first, excluded.first), last = max(last, excluded.last)",
                (request.version, request.t, request.t),
            )
        return bool(
            self.db.execute(
                "INSERT OR IGNORE INTO request VALUES"
                " (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL)",
                (
                    request.key,
                    request.t,
                    local_day(request.t, self.zone),
                    int(request.t // 3600) * 3600,
                    request.service,
                    request.provider,
                    request.client,
                    request.source,
                    request.consumer,
                    request.thread,
                    request.model,
                    request.cause,
                    request.outcome,
                    request.version,
                    *usage,
                    request.reasoning,
                    json.dumps(request.detail, separators=(",", ":")),
                ),
            ).rowcount
        )

    def annotate(self, thread: str, since: float) -> set[str]:
        """Recompute idle gap, coldness, and runtime closure from `since` onward."""
        seed = self.db.execute(
            "SELECT t, cache_read + cache_creation FROM request"
            " WHERE service = 'doppelclaude' AND thread = ? AND t < ? AND input IS NOT NULL"
            " ORDER BY t DESC, key DESC LIMIT 1",
            (thread, since),
        ).fetchone()
        previous, prefix = cast(tuple[float | None, int | None], seed or (None, None))
        floor = since if previous is None else previous
        closes = self.db.execute(
            "SELECT t, reason FROM runtime_close WHERE thread = ? AND t >= ? ORDER BY t",
            (thread, floor),
        ).fetchall()
        starts = [
            row[0]
            for row in self.db.execute("SELECT t FROM startup WHERE t >= ?", (floor,))
        ]
        days: set[str] = set()
        rows = self.db.execute(
            "SELECT key, t, day, cache_read, cache_creation FROM request"
            " WHERE service = 'doppelclaude' AND thread = ? AND t >= ? ORDER BY t, key",
            (thread, since),
        ).fetchall()
        for key, t, day, read, write in rows:
            gap = cold = closed = None
            if previous is not None and prefix is not None:
                gap = t - previous
                cold = None if read is None else int(read < prefix / 2)
                closed = next(
                    (reason for at, reason in reversed(closes) if previous <= at <= t),
                    None,
                )
                if closed is None and any(previous <= at <= t for at in starts):
                    closed = "HTTP server restart"
            self.db.execute(
                "UPDATE request SET gap = ?, cold = ?, closed_by = ? WHERE key = ?",
                (gap, cold, closed, key),
            )
            days.add(day)
            if read is not None:
                previous, prefix = t, read + write
        return days

    def roll_up(self, days: set[str]) -> None:
        for chunk in batched(sorted(days), 500, strict=False):
            marks = ",".join("?" * len(chunk))
            self.db.execute(f"DELETE FROM day_rollup WHERE day IN ({marks})", chunk)
            self.db.execute(
                "INSERT INTO day_rollup SELECT day, service, provider, client, source, consumer,"
                " model, cause, version, count(*), count(*) - count(input),"
                " sum(outcome != 'success'), COALESCE(sum(input), 0),"
                " COALESCE(sum(cache_read), 0), COALESCE(sum(cache_creation), 0),"
                " COALESCE(sum(output), 0), COALESCE(sum(reasoning), 0),"
                f" COALESCE(sum(cold), 0) FROM request WHERE day IN ({marks})"
                " GROUP BY day, service, provider, client, source, consumer, model, cause, version",
                chunk,
            )
            self.db.execute(f"DELETE FROM hour_rollup WHERE day IN ({marks})", chunk)
            self.db.execute(
                "INSERT INTO hour_rollup SELECT hour, day, service, provider, client, source,"
                " model, count(*), count(*) - count(input), sum(outcome != 'success'),"
                " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
                " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
                f" COALESCE(sum(reasoning), 0) FROM request WHERE day IN ({marks})"
                " GROUP BY hour, day, service, provider, client, source, model",
                chunk,
            )


def connect(path: Path) -> sqlite3.Connection:
    # The writer is built before the server starts, then handed to the indexing thread.
    db = sqlite3.connect(path, timeout=10, check_same_thread=False)
    db.execute("PRAGMA journal_mode = WAL")
    db.execute("PRAGMA synchronous = NORMAL")
    return db


class Views:
    """Read side: every query reads rollups, except per-request drill-down and gaps."""

    def __init__(
        self,
        path: Path,
        zone: ZoneInfo,
        client_labels: dict[str, str] | None = None,
    ) -> None:
        self.db = connect(path)
        self.zone = zone
        self.client_labels = dict(DEFAULT_CLIENT_LABELS)
        if client_labels:
            self.client_labels.update(client_labels)

    def close(self) -> None:
        self.db.close()

    def view(
        self, a: Window | None, b: Window | None, models: list[str] | None
    ) -> Json:
        # One read snapshot, so an ingest commit cannot land between these queries.
        self.db.execute("BEGIN")
        first, last = self.db.execute(
            "SELECT min(day), max(day) FROM day_rollup"
        ).fetchone()
        if first is None:
            return {"empty": True}
        releases = {
            version: (start, end)
            for version, start, end in self.db.execute(
                "SELECT version, first, last FROM release ORDER BY first"
            )
        }
        if a is None:
            end = date.fromisoformat(last)
            a = Days((end - timedelta(days=2)).isoformat(), last)
        a_info = self.window(a, releases)
        if b is None:
            b = self.previous(a, a_info, releases)
        b_info = self.window(b, releases)
        where, args = model_filter(models)
        lanes: dict[str, dict[str, Json]] = {}
        for name, window in (("a", a), ("b", b)):
            within, bounds = window_filter(window)
            for source, *totals in self.db.execute(
                f"SELECT source, {TOTALS} FROM day_rollup WHERE 1{within}{where}"
                " GROUP BY source",
                (*bounds, *args),
            ):
                lanes.setdefault(source, {"a": None, "b": None, "causes": {}})[name] = (
                    totals
                )
        consumers: dict[tuple[str, str], list[Json]] = {}
        within, bounds = window_filter(a)
        for source, consumer, cause, *totals in self.db.execute(
            f"SELECT source, consumer, cause, {TOTALS} FROM day_rollup"
            f" WHERE 1{within}{where} GROUP BY source, consumer, cause",
            (*bounds, *args),
        ):
            row = consumers.setdefault(
                (source, consumer), [consumer, source, *[0] * 9, {}]
            )
            for offset, value in enumerate(totals):
                row[2 + offset] = cast(int, row[2 + offset]) + value
            if cause is not None:
                causes = cast(dict[str, Json], lanes[source]["causes"])
                causes[cause] = cast(int, causes.get(cause, 0)) + totals[5]
                cast(dict[str, Json], row[11])[cause] = totals[5]
        ids = [consumer for _, consumer in consumers]
        titles = dict(
            self.db.execute(
                f"SELECT id, title FROM title WHERE id IN ({','.join('?' * len(ids))})",
                ids,
            ).fetchall()
        )
        span_days = (date.fromisoformat(last) - date.fromisoformat(first)).days + 1
        calendar = [
            [day.isoformat(), self.midnight(day)]
            for day in (
                date.fromisoformat(first) + timedelta(days=offset)
                for offset in range(span_days + 1)
            )
        ]
        if span_days <= 31:
            unit, timeline = (
                "hour",
                self.db.execute(
                    "SELECT hour, sum(n), sum(unknown), sum(input + cache_read + cache_creation),"
                    f" sum(cache_read) FROM hour_rollup WHERE 1{where} GROUP BY hour ORDER BY hour",
                    args,
                ).fetchall(),
            )
        else:
            unit, timeline = (
                "day",
                [
                    (self.midnight(date.fromisoformat(day)), *rest)
                    for day, *rest in self.db.execute(
                        "SELECT day, sum(n), sum(unknown),"
                        " sum(input + cache_read + cache_creation), sum(cache_read)"
                        f" FROM day_rollup WHERE 1{where} GROUP BY day ORDER BY day",
                        args,
                    )
                ],
            )
        return {
            "tz": self.zone.key,
            "a": a_info,
            "b": b_info,
            "calendar": cast(Json, calendar),
            "releases": [
                [version, start, end] for version, (start, end) in releases.items()
            ],
            "models": rows(
                self.db.execute(
                    "SELECT model, sum(n) FROM day_rollup GROUP BY model ORDER BY 2 DESC"
                )
            ),
            "timeline": {
                "unit": unit,
                "rows": cast(Json, [list(row) for row in timeline]),
            },
            "notes": rows(
                self.db.execute("SELECT id, start, end, text FROM note ORDER BY start")
            ),
            "coverage": rows(
                self.db.execute("SELECT t, kind FROM coverage ORDER BY t")
            ),
            "lanes": cast(Json, lanes),
            "daily": rows(
                self.db.execute(
                    "SELECT day, source, sum(input + cache_read + cache_creation),"
                    f" sum({REWRITTEN}), sum(n), sum(unknown) FROM day_rollup"
                    f" WHERE 1{where} GROUP BY day, source ORDER BY day",
                    args,
                )
            ),
            "daily_causes": rows(
                self.db.execute(
                    "SELECT day, cause, sum(cache_creation) FROM day_rollup"
                    f" WHERE cause IN ({','.join('?' * len(REWRITE_CAUSES))}){where}"
                    " GROUP BY day, cause ORDER BY day",
                    (*REWRITE_CAUSES, *args),
                )
            ),
            "consumers": cast(Json, list(consumers.values())),
            "titles": titles,
            "gaps": {
                name: rows(
                    self.db.execute(
                        "SELECT gap, source FROM request"
                        f" WHERE cause = 'new_context' AND cold = 1{within}{where}",
                        (*bounds, *args),
                    )
                )
                for name, (within, bounds) in (
                    ("a", window_filter(a)),
                    ("b", window_filter(b)),
                )
            },
        }

    def window(
        self, window: Window, releases: dict[str, tuple[float, float]]
    ) -> dict[str, Json]:
        """Whole days or one bridge release, with its days and time span for the page."""
        if isinstance(window, Days):
            end_day = date.fromisoformat(window.last) + timedelta(days=1)
            return {
                "id": f"{window.first}..{window.last}",
                "version": None,
                "days": [window.first, window.last],
                "span": [
                    self.midnight(date.fromisoformat(window.first)),
                    self.midnight(end_day),
                ],
            }
        start, end = releases[window.version]
        return {
            "id": f"v:{window.version}",
            "version": window.version,
            "days": [local_day(start, self.zone), local_day(end, self.zone)],
            "span": [start, end],
        }

    def previous(
        self,
        window: Window,
        info: dict[str, Json],
        releases: dict[str, tuple[float, float]],
    ) -> Window:
        """A release compares with the one before it; days, with as many days before."""
        if isinstance(window, Release):
            versions = list(releases)
            at = versions.index(window.version)
            if at > 0:
                return Release(versions[at - 1])
        first, last = (
            date.fromisoformat(cast(str, day)) for day in cast(list[Json], info["days"])
        )
        span = last - first + timedelta(days=1)
        return Days((first - span).isoformat(), (first - timedelta(days=1)).isoformat())

    def midnight(self, day: date) -> int:
        return int(datetime(day.year, day.month, day.day, tzinfo=self.zone).timestamp())

    def conversation(
        self,
        consumer: str,
        through: str | None,
        models: list[str] | None,
        by: str | None = None,
        service: str | None = None,
        provider: str | None = None,
        client: str | None = None,
        start: float | None = None,
        end: float | None = None,
    ) -> Json:
        where, args = model_filter(models)
        clauses: list[str] = []
        params: list[object] = []
        if by == "thread":
            clauses.append("thread = ?")
            params.append(consumer)
        elif by == "pool":
            clauses.append("thread IS NULL AND consumer = ?")
            params.append(consumer)
        elif by == "consumer":
            clauses.append("consumer = ?")
            params.append(consumer)
        else:
            clauses.append("(thread = ? OR consumer = ?)")
            params.extend((consumer, consumer))
        if through:
            clauses.append("day <= ?")
            params.append(through)
        if service:
            clauses.append("service = ?")
            params.append(service)
        if provider:
            clauses.append("provider = ?")
            params.append(provider)
        if client:
            clauses.append("client = ?")
            params.append(client)
        if start is not None:
            clauses.append("t >= ?")
            params.append(start)
        if end is not None:
            clauses.append("t < ?")
            params.append(end)
        found = self.db.execute(
            "SELECT t, cause, outcome, input, cache_read, cache_creation, output, cold, gap,"
            f" closed_by, model, detail FROM request WHERE {' AND '.join(clauses)}{where}"
            " ORDER BY t DESC, key DESC LIMIT ?",
            (*params, *args, CONVERSATION_LIMIT),
        ).fetchall()
        title = self.db.execute(
            "SELECT title FROM title WHERE id = ?", (consumer,)
        ).fetchone()
        return {
            "id": consumer,
            "title": None if title is None else title[0],
            "limited": len(found) == CONVERSATION_LIMIT,
            "rows": [[*row[:-1], json.loads(row[-1])] for row in reversed(found)],
        }

    def add_note(self, value: Json) -> None:
        note = object_value(value)
        start, end, text = note.get("start"), note.get("end"), note.get("text")
        if (
            not isinstance(start, int | float)
            or not isinstance(end, int | float)
            or end < start
        ):
            raise ValueError("note needs start <= end in epoch seconds")
        if not isinstance(text, str) or not 0 < len(text.strip()) <= 200:
            raise ValueError("note text must be 1 to 200 characters")
        with self.db:
            self.db.execute(
                "INSERT INTO note (start, end, text) VALUES (?, ?, ?)",
                (start, end, text.strip()),
            )

    def add_titles(self, value: Json) -> None:
        titles = object_value(value)
        for thread, title in titles.items():
            if not thread.startswith("T-"):
                raise ValueError(f"{thread} is not an Amp thread ID")
            text_value(title)
        with self.db:
            self.db.executemany(
                "INSERT INTO title VALUES (?, ?)"
                " ON CONFLICT (id) DO UPDATE SET title = excluded.title",
                titles.items(),
            )

    def add_quotas(self, value: Json) -> None:
        body = object_value(value)
        raw_snapshots = body.get("snapshots")
        if not isinstance(raw_snapshots, list) or not raw_snapshots:
            raise ValueError("expected nonempty snapshots list")
        rows_to_write: list[tuple[str, float, str, str]] = []
        for entry in raw_snapshots:
            snap = object_value(entry)
            provider = text_value(snap.get("provider"))
            if provider not in ("claude", "codex"):
                raise ValueError(f"unknown quota provider {provider!r}")
            ts = snap.get("t")
            if isinstance(ts, bool) or not isinstance(ts, int | float) or ts <= 0:
                raise ValueError("quota snapshot requires positive epoch timestamp t")
            status = text_value(snap.get("status"))
            rows_to_write.append(
                (provider, float(ts), status, json.dumps(snap, separators=(",", ":")))
            )
        cutoff = time.time() - 90 * 86400
        with self.db:
            self.db.executemany(
                "INSERT OR REPLACE INTO quota_snapshot (provider, t, status, payload)"
                " VALUES (?, ?, ?, ?)",
                rows_to_write,
            )
            self.db.execute("DELETE FROM quota_snapshot WHERE t < ?", (cutoff,))

    def direct_usage_state(
        self, service: str, provider: str, client: str
    ) -> dict[str, Json]:
        svc = text_value(service)
        prov = text_value(provider)
        if prov not in ("claude", "codex"):
            raise ValueError(f"unknown provider {prov!r}")
        cli = text_value(client)
        self.db.execute("BEGIN")
        hour_rows = self.db.execute(
            "SELECT hour, finalized FROM direct_usage_hour"
            " WHERE service = ? AND provider = ? AND client = ?"
            " ORDER BY hour",
            (svc, prov, cli),
        ).fetchall()
        hours = [int(row[0]) for row in hour_rows if int(row[1]) == 1]
        unfinalized_hours = [int(row[0]) for row in hour_rows if int(row[1]) == 0]
        now = time.time()
        _, last_ok = self._latest_quota(prov)
        quota_weekly = (
            cast(dict[str, Json], last_ok["weekly"])
            if last_ok and isinstance(last_ok.get("weekly"), dict)
            else None
        )
        window_start: float | None = None
        if (
            quota_weekly is not None
            and isinstance(quota_weekly.get("window_started_at"), int | float)
            and isinstance(quota_weekly.get("resets_at"), int | float)
            and float(cast(int | float, quota_weekly["resets_at"])) > now
        ):
            window_start = float(cast(int | float, quota_weekly["window_started_at"]))
        return {
            "service": svc,
            "provider": prov,
            "client": cli,
            "finalized_hours": cast(Json, hours),
            "unfinalized_hours": cast(Json, unfinalized_hours),
            "window_start": window_start,
        }

    def add_direct_usage(self, value: Json) -> dict[str, Json]:
        body = object_value(value)
        service = text_value(body.get("service"))
        provider = text_value(body.get("provider"))
        if provider not in ("claude", "codex"):
            raise ValueError(f"unknown provider {provider!r}")
        client = text_value(body.get("client"))
        raw_hours = body.get("hours")
        if not isinstance(raw_hours, list) or not raw_hours:
            raise ValueError("expected nonempty hours list")

        def _nonneg_int(field: str, raw: Json) -> int:
            if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
                raise ValueError(f"expected non-negative integer for {field}")
            return raw

        parsed_hours: list[
            tuple[int, bool, list[tuple[str, int, int, int, int, int]]]
        ] = []
        for entry in raw_hours:
            obj = object_value(entry)
            hour_val = obj.get("hour")
            if (
                isinstance(hour_val, bool)
                or not isinstance(hour_val, int)
                or hour_val <= 0
                or hour_val % 3600 != 0
            ):
                raise ValueError(
                    "hour must be a positive UTC hour epoch multiple of 3600"
                )
            finalized = obj.get("finalized")
            if not isinstance(finalized, bool):
                raise ValueError("finalized must be a boolean")
            raw_models = obj.get("models")
            if not isinstance(raw_models, list):
                raise ValueError("models must be a list")
            models: list[tuple[str, int, int, int, int, int]] = []
            for model_entry in raw_models:
                m_obj = object_value(model_entry)
                model_name = text_value(m_obj.get("model"))
                inp = _nonneg_int("input", m_obj.get("input"))
                read = _nonneg_int("cache_read", m_obj.get("cache_read"))
                write = _nonneg_int("cache_creation", m_obj.get("cache_creation"))
                out = _nonneg_int("output", m_obj.get("output"))
                raw_rsn = m_obj.get("reasoning", 0)
                rsn = _nonneg_int("reasoning", raw_rsn)
                if inp + read + write + out + rsn > 0:
                    models.append((model_name, inp, read, write, out, rsn))
            parsed_hours.append((hour_val, finalized, models))

        now = time.time()
        with self.db:
            for hour_val, finalized, models in parsed_hours:
                day = local_day(float(hour_val), self.zone)
                self.db.execute(
                    "DELETE FROM direct_usage"
                    " WHERE hour = ? AND service = ? AND provider = ? AND client = ?",
                    (hour_val, service, provider, client),
                )
                if models:
                    self.db.executemany(
                        "INSERT INTO direct_usage"
                        " (hour, day, service, provider, client, model,"
                        "  input, cache_read, cache_creation, output, reasoning, updated_t)"
                        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        [
                            (
                                hour_val,
                                day,
                                service,
                                provider,
                                client,
                                model_name,
                                inp,
                                read,
                                write,
                                out,
                                rsn,
                                now,
                            )
                            for model_name, inp, read, write, out, rsn in models
                        ],
                    )
                self.db.execute(
                    "INSERT OR REPLACE INTO direct_usage_hour"
                    " (hour, service, provider, client, finalized, updated_t)"
                    " VALUES (?, ?, ?, ?, ?, ?)",
                    (hour_val, service, provider, client, int(finalized), now),
                )
        return {"ok": True, "hours": len(parsed_hours)}

    def delete_note(self, note: int) -> None:
        with self.db:
            self.db.execute("DELETE FROM note WHERE id = ?", (note,))

    def _client_label(self, client_id: str) -> str:
        return self.client_labels.get(client_id, client_id)

    def _parse_usage_window(
        self, window_param: str | None, now: float
    ) -> tuple[str, tuple[float, float] | None]:
        if not window_param or window_param == "weekly":
            return "weekly", None
        if window_param == "24h":
            return "24h", (now - 86400, now)
        if window_param == "7d":
            return "7d", (now - 7 * 86400, now)
        if window_param == "30d":
            return "30d", (now - 30 * 86400, now)
        if ".." in window_param:
            low, high = window_param.split("..", 1)
            start_day = date.fromisoformat(low)
            end_day = date.fromisoformat(high)
            if start_day > end_day:
                raise ValueError("window must run forward")
            return window_param, (
                float(self.midnight(start_day)),
                float(self.midnight(end_day + timedelta(days=1))),
            )
        raise ValueError(f"unsupported window {window_param!r}")

    def _latest_quota(
        self, provider: str
    ) -> tuple[dict[str, Json] | None, dict[str, Json] | None]:
        latest_row = self.db.execute(
            "SELECT status, payload FROM quota_snapshot WHERE provider = ?"
            " ORDER BY t DESC LIMIT 1",
            (provider,),
        ).fetchone()
        if latest_row is None:
            return None, None
        latest = object_value(cast(Json, json.loads(latest_row[1])))
        if latest_row[0] == "ok":
            return latest, latest
        ok_row = self.db.execute(
            "SELECT payload FROM quota_snapshot WHERE provider = ? AND status = 'ok'"
            " ORDER BY t DESC LIMIT 1",
            (provider,),
        ).fetchone()
        last_ok = (
            None if ok_row is None else object_value(cast(Json, json.loads(ok_row[0])))
        )
        return latest, last_ok

    def _quota_history(
        self, provider: str, start: float, end: float
    ) -> list[list[float | None]]:
        raw_rows = self.db.execute(
            "SELECT t, payload FROM quota_snapshot"
            " WHERE provider = ? AND status = 'ok' AND t >= ? AND t <= ?"
            " ORDER BY t",
            (provider, start, end),
        ).fetchall()
        points: list[list[float | None]] = []
        for ts, raw_payload in raw_rows:
            snap = object_value(cast(Json, json.loads(raw_payload)))
            weekly = snap.get("weekly")
            session = snap.get("session")
            w_pct = (
                cast(float | None, weekly.get("used_percent"))
                if isinstance(weekly, dict)
                else None
            )
            s_pct = (
                cast(float | None, session.get("used_percent"))
                if isinstance(session, dict)
                else None
            )
            if w_pct is not None or s_pct is not None:
                points.append([float(ts), w_pct, s_pct])
        if len(points) > 400:
            step = max(1, len(points) // 400)
            sampled = points[::step]
            if sampled[-1] != points[-1]:
                sampled.append(points[-1])
            points = sampled
        return points

    @staticmethod
    def _token_stats(row: tuple[object, ...]) -> dict[str, Json]:
        n, unknown, errors, inp, read, write, out, reasoning = (
            int(cast(int | float, val or 0)) for val in row
        )
        total = inp + read + write + out
        non_cached = inp + write + out
        return {
            "n": n,
            "unknown": unknown,
            "errors": errors,
            "input": inp,
            "cache_read": read,
            "cache_creation": write,
            "output": out,
            "reasoning": reasoning,
            "total_tokens": total,
            "non_cached_tokens": non_cached,
        }

    @staticmethod
    def _filter_where(
        start: float,
        end: float,
        provider: str | None = None,
        client: str | None = None,
        model: str | None = None,
        service: str | None = None,
        provider_windows: dict[str, tuple[float, float]] | None = None,
        time_bounds: str = "t >= ? AND t < ?",
    ) -> tuple[str, list[object]]:
        clauses: list[str] = []
        params: list[object] = []
        if provider_windows and not provider:
            branches: list[str] = []
            for prov, (p_start, p_end) in provider_windows.items():
                branches.append(f"(provider = ? AND {time_bounds})")
                params.extend((prov, p_start, p_end))
            known = ",".join("?" * len(provider_windows))
            branches.append(f"(provider NOT IN ({known}) AND {time_bounds})")
            params.extend(provider_windows.keys())
            params.extend((start, end))
            clauses.append(f"({' OR '.join(branches)})")
        else:
            clauses.append(f"({time_bounds})")
            params.extend((start, end))
        if provider:
            clauses.append("provider = ?")
            params.append(provider)
        if client:
            clauses.append("client = ?")
            params.append(client)
        if model:
            clauses.append("model = ?")
            params.append(model)
        if service:
            clauses.append("service = ?")
            params.append(service)
        return " AND ".join(clauses), params

    def _query_breakdown(
        self,
        column: str,
        start: float,
        end: float,
        provider: str | None = None,
        client: str | None = None,
        model: str | None = None,
        service: str | None = None,
        provider_windows: dict[str, tuple[float, float]] | None = None,
    ) -> list[dict[str, Json]]:
        where, params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
        )
        agg = self.db.execute(
            f"SELECT {column}, count(*), count(*) - count(input), sum(outcome != 'success'),"
            " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM request WHERE {where}"
            f" GROUP BY {column}",
            params,
        ).fetchall()
        d_where, d_params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
            time_bounds="hour + 3600 > ? AND hour < ?",
        )
        direct_agg = self.db.execute(
            f"SELECT {column}, COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM direct_usage WHERE {d_where}"
            f" GROUP BY {column}",
            d_params,
        ).fetchall()
        merged: dict[str, list[int]] = {}
        for key, *counts in agg:
            merged[str(key)] = [int(cast(int | float, val or 0)) for val in counts]
        for key, inp, read, write, out, rsn in direct_agg:
            bucket = merged.setdefault(str(key), [0, 0, 0, 0, 0, 0, 0, 0])
            bucket[3] += int(inp or 0)
            bucket[4] += int(read or 0)
            bucket[5] += int(write or 0)
            bucket[6] += int(out or 0)
            bucket[7] += int(rsn or 0)
        items: list[dict[str, Json]] = []
        grand_total = 0
        grand_non_cached = 0
        for key, counts in merged.items():
            stats = self._token_stats(tuple(counts))
            stats[column] = cast(Json, key)
            if column == "client":
                stats["label"] = self._client_label(key)
            grand_total += cast(int, stats["total_tokens"])
            grand_non_cached += cast(int, stats["non_cached_tokens"])
            items.append(stats)
        for item in items:
            item["share_total"] = (
                round(cast(int, item["total_tokens"]) / grand_total, 4)
                if grand_total > 0
                else 0.0
            )
            item["share_non_cached"] = (
                round(cast(int, item["non_cached_tokens"]) / grand_non_cached, 4)
                if grand_non_cached > 0
                else 0.0
            )
        items.sort(
            key=lambda entry: (
                -cast(int, entry["non_cached_tokens"]),
                -cast(int, entry["total_tokens"]),
                str(entry[column]),
            )
        )
        return items

    def _query_totals(
        self,
        start: float,
        end: float,
        provider: str | None = None,
        client: str | None = None,
        model: str | None = None,
        service: str | None = None,
        provider_windows: dict[str, tuple[float, float]] | None = None,
    ) -> dict[str, Json]:
        where, params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
        )
        row = self.db.execute(
            "SELECT count(*), count(*) - count(input), sum(outcome != 'success'),"
            " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM request WHERE {where}",
            params,
        ).fetchone()
        d_where, d_params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
            time_bounds="hour + 3600 > ? AND hour < ?",
        )
        d_row = self.db.execute(
            "SELECT COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM direct_usage WHERE {d_where}",
            d_params,
        ).fetchone()
        counts = [int(cast(int | float, val or 0)) for val in row]
        for idx, val in enumerate(d_row):
            counts[3 + idx] += int(cast(int | float, val or 0))
        return self._token_stats(tuple(counts))

    def _query_timeline(
        self,
        start: float,
        end: float,
        provider: str | None = None,
        client: str | None = None,
        model: str | None = None,
        service: str | None = None,
        provider_windows: dict[str, tuple[float, float]] | None = None,
    ) -> dict[str, Json]:
        span = max(0.0, end - start)
        use_day = span > 10 * 86400
        where, params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
        )
        bucket_col = "day" if use_day else "hour"
        raw_rows = self.db.execute(
            f"SELECT {bucket_col}, client, count(*),"
            " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM request WHERE {where}"
            f" GROUP BY {bucket_col}, client ORDER BY {bucket_col}",
            params,
        ).fetchall()
        d_where, d_params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
            time_bounds="hour + 3600 > ? AND hour < ?",
        )
        direct_rows = self.db.execute(
            f"SELECT {bucket_col}, client, 0,"
            " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            f" COALESCE(sum(reasoning), 0) FROM direct_usage WHERE {d_where}"
            f" GROUP BY {bucket_col}, client ORDER BY {bucket_col}",
            d_params,
        ).fetchall()
        buckets: dict[int, dict[str, dict[str, int]]] = {}
        for raw_bucket, cli, n, inp, read, write, out, reasoning in (
            *raw_rows,
            *direct_rows,
        ):
            ts = (
                self.midnight(date.fromisoformat(str(raw_bucket)))
                if use_day
                else int(raw_bucket)
            )
            entry = buckets.setdefault(ts, {})
            cli_key = str(cli)
            prev = entry.get(cli_key)
            if prev is None:
                entry[cli_key] = {
                    "n": int(n),
                    "input": int(inp),
                    "cache_read": int(read),
                    "cache_creation": int(write),
                    "output": int(out),
                    "reasoning": int(reasoning),
                    "total": int(inp + read + write + out),
                    "non_cached": int(inp + write + out),
                }
            else:
                prev["n"] += int(n)
                prev["input"] += int(inp)
                prev["cache_read"] += int(read)
                prev["cache_creation"] += int(write)
                prev["output"] += int(out)
                prev["reasoning"] += int(reasoning)
                prev["total"] += int(inp + read + write + out)
                prev["non_cached"] += int(inp + write + out)
        step = 86400 if use_day else 3600
        points: list[dict[str, Json]] = []
        for ts in sorted(buckets):
            by_client = buckets[ts]
            points.append(
                {
                    "t": ts,
                    "clients": {
                        cli: vals["non_cached"] for cli, vals in by_client.items()
                    },
                    "clients_total": {
                        cli: vals["total"] for cli, vals in by_client.items()
                    },
                    "n": sum(vals["n"] for vals in by_client.values()),
                    "non_cached": sum(
                        vals["non_cached"] for vals in by_client.values()
                    ),
                    "total": sum(vals["total"] for vals in by_client.values()),
                }
            )
        return {
            "unit": "day" if use_day else "hour",
            "step": step,
            "points": cast(Json, points),
        }

    def _query_sessions(
        self,
        start: float,
        end: float,
        provider: str | None = None,
        client: str | None = None,
        model: str | None = None,
        service: str | None = None,
        provider_windows: dict[str, tuple[float, float]] | None = None,
        limit: int = 50,
    ) -> list[dict[str, Json]]:
        where, params = self._filter_where(
            start,
            end,
            provider=provider,
            client=client,
            model=model,
            service=service,
            provider_windows=provider_windows,
        )
        found = self.db.execute(
            "SELECT COALESCE(thread, consumer) AS sid, thread IS NOT NULL AS has_thread,"
            " service, provider, client, max(model), count(*), sum(outcome != 'success'),"
            " COALESCE(sum(input), 0), COALESCE(sum(cache_read), 0),"
            " COALESCE(sum(cache_creation), 0), COALESCE(sum(output), 0),"
            " COALESCE(sum(reasoning), 0), min(t), max(t)"
            f" FROM request WHERE {where}"
            " GROUP BY sid, has_thread, service, provider, client"
            " ORDER BY (COALESCE(sum(input), 0) + COALESCE(sum(cache_creation), 0)"
            " + COALESCE(sum(output), 0)) DESC, max(t) DESC LIMIT ?",
            (*params, limit),
        ).fetchall()
        ids = [str(row[0]) for row in found]
        titles: dict[str, str] = {}
        if ids:
            titles = dict(
                self.db.execute(
                    f"SELECT id, title FROM title WHERE id IN ({','.join('?' * len(ids))})",
                    ids,
                ).fetchall()
            )
        sessions: list[dict[str, Json]] = []
        for (
            sid,
            has_thread,
            srv,
            prov,
            cli,
            top_model,
            n,
            errors,
            inp,
            read,
            write,
            out,
            reasoning,
            first_t,
            last_t,
        ) in found:
            kind = (
                "thread"
                if srv == "doppelclaude" and has_thread
                else ("session" if srv == "cli-proxy-api" and has_thread else "pool")
            )
            sessions.append(
                {
                    "id": str(sid),
                    "lookup": "thread" if has_thread else "pool",
                    "kind": kind,
                    "title": titles.get(str(sid)),
                    "service": str(srv),
                    "provider": str(prov),
                    "client": str(cli),
                    "client_label": self._client_label(str(cli)),
                    "model": str(top_model),
                    "n": int(n),
                    "errors": int(errors or 0),
                    "input": int(inp),
                    "cache_read": int(read),
                    "cache_creation": int(write),
                    "output": int(out),
                    "reasoning": int(reasoning),
                    "total_tokens": int(inp + read + write + out),
                    "non_cached_tokens": int(inp + write + out),
                    "first_t": float(first_t),
                    "last_t": float(last_t),
                }
            )
        return sessions

    def usage(
        self,
        window_param: str | None = None,
        provider_filter: str | None = None,
        client_filter: str | None = None,
        model_filter_val: str | None = None,
        service_filter: str | None = None,
    ) -> Json:
        self.db.execute("BEGIN")
        now = time.time()
        window_id, explicit_bounds = self._parse_usage_window(window_param, now)
        providers_out: dict[str, Json] = {}
        provider_windows: dict[str, tuple[float, float]] = {}
        for prov in ("claude", "codex"):
            latest, last_ok = self._latest_quota(prov)
            quota_weekly = (
                cast(dict[str, Json], last_ok["weekly"])
                if last_ok and isinstance(last_ok.get("weekly"), dict)
                else None
            )
            if explicit_bounds is not None:
                p_start, p_end = explicit_bounds
                win_source = "preset"
            elif (
                quota_weekly is not None
                and isinstance(quota_weekly.get("window_started_at"), int | float)
                and isinstance(quota_weekly.get("resets_at"), int | float)
                and float(cast(int | float, quota_weekly["resets_at"])) > now
            ):
                p_start = float(cast(int | float, quota_weekly["window_started_at"]))
                p_end = float(cast(int | float, quota_weekly["resets_at"]))
                win_source = "quota"
            else:
                p_start, p_end = now - 7 * 86400, now
                win_source = "fallback"
            provider_windows[prov] = (p_start, p_end)
            providers_out[prov] = {
                "quota": latest,
                "last_ok": last_ok,
                "window": {"start": p_start, "end": p_end, "source": win_source},
                "totals": self._query_totals(p_start, p_end, provider=prov),
                "by_client": cast(
                    Json, self._query_breakdown("client", p_start, p_end, provider=prov)
                ),
                "by_model": cast(
                    Json, self._query_breakdown("model", p_start, p_end, provider=prov)
                ),
                "by_service": cast(
                    Json,
                    self._query_breakdown("service", p_start, p_end, provider=prov),
                ),
                "quota_history": cast(Json, self._quota_history(prov, p_start, p_end)),
                "timeline": self._query_timeline(p_start, p_end, provider=prov),
            }

        active_provider_windows: dict[str, tuple[float, float]] | None = None
        if explicit_bounds is not None:
            c_start, c_end = explicit_bounds
        elif provider_filter in provider_windows:
            c_start, c_end = provider_windows[provider_filter]
        else:
            active_provider_windows = provider_windows
            c_start = min(bounds[0] for bounds in provider_windows.values())
            c_end = max(bounds[1] for bounds in provider_windows.values())

        seen_clients = {
            str(row[0])
            for row in self.db.execute(
                "SELECT DISTINCT client FROM request"
                " UNION SELECT DISTINCT client FROM direct_usage"
            ).fetchall()
        }
        ordered_ids: list[str] = [
            cid
            for cid in CLIENT_ORDER
            if cid in self.client_labels or cid in seen_clients
        ]
        for cid in sorted(seen_clients | set(self.client_labels)):
            if cid not in ordered_ids:
                ordered_ids.append(cid)

        cursor_ns = self.db.execute(
            "SELECT value FROM meta WHERE key = 'cursor'"
        ).fetchone()
        last_req = self.db.execute("SELECT max(t), count(*) FROM request").fetchone()
        direct_updated = self.db.execute(
            "SELECT max(updated_t) FROM direct_usage_hour"
        ).fetchone()
        cov_count = self.db.execute("SELECT count(*) FROM coverage").fetchone()[0]

        return {
            "now": now,
            "tz": self.zone.key,
            "window": window_id,
            "filters": {
                "provider": provider_filter,
                "client": client_filter,
                "model": model_filter_val,
                "service": service_filter,
            },
            "clients": [
                {"id": cid, "label": self._client_label(cid)} for cid in ordered_ids
            ],
            "providers": providers_out,
            "combined": {
                "window": {"start": c_start, "end": c_end},
                "totals": self._query_totals(
                    c_start,
                    c_end,
                    provider=provider_filter,
                    client=client_filter,
                    model=model_filter_val,
                    service=service_filter,
                    provider_windows=active_provider_windows,
                ),
                "by_client": cast(
                    Json,
                    self._query_breakdown(
                        "client",
                        c_start,
                        c_end,
                        provider=provider_filter,
                        client=client_filter,
                        model=model_filter_val,
                        service=service_filter,
                        provider_windows=active_provider_windows,
                    ),
                ),
                "by_provider": cast(
                    Json,
                    self._query_breakdown(
                        "provider",
                        c_start,
                        c_end,
                        provider=provider_filter,
                        client=client_filter,
                        model=model_filter_val,
                        service=service_filter,
                        provider_windows=active_provider_windows,
                    ),
                ),
                "by_service": cast(
                    Json,
                    self._query_breakdown(
                        "service",
                        c_start,
                        c_end,
                        provider=provider_filter,
                        client=client_filter,
                        model=model_filter_val,
                        service=service_filter,
                        provider_windows=active_provider_windows,
                    ),
                ),
                "by_model": cast(
                    Json,
                    self._query_breakdown(
                        "model",
                        c_start,
                        c_end,
                        provider=provider_filter,
                        client=client_filter,
                        model=model_filter_val,
                        service=service_filter,
                        provider_windows=active_provider_windows,
                    ),
                ),
                "timeline": self._query_timeline(
                    c_start,
                    c_end,
                    provider=provider_filter,
                    client=client_filter,
                    model=model_filter_val,
                    service=service_filter,
                    provider_windows=active_provider_windows,
                ),
            },
            "sessions": cast(
                Json,
                self._query_sessions(
                    c_start,
                    c_end,
                    provider=provider_filter,
                    client=client_filter,
                    model=model_filter_val,
                    service=service_filter,
                    provider_windows=active_provider_windows,
                ),
            ),
            "health": {
                "schema_version": SCHEMA_VERSION,
                "cursor_t": None if cursor_ns is None else cursor_ns[0] / 1e9,
                "last_request_t": last_req[0],
                "total_requests": int(last_req[1] or 0),
                "coverage_gaps": int(cov_count or 0),
                "direct_usage_updated_t": direct_updated[0] if direct_updated else None,
            },
        }


def rows(cursor: sqlite3.Cursor) -> Json:
    return [list(row) for row in cursor.fetchall()]


def model_filter(models: list[str] | None) -> tuple[str, tuple[str, ...]]:
    if models is None:
        return "", ()
    if not models:
        raise ValueError("select at least one model")
    return f" AND model IN ({','.join('?' * len(models))})", tuple(models)


def window_filter(window: Window) -> tuple[str, tuple[str, ...]]:
    if isinstance(window, Release):
        return " AND version = ?", (window.version,)
    return " AND day BETWEEN ? AND ?", (window.first, window.last)


def parse_window(value: str | None) -> Window | None:
    """`YYYY-MM-DD..YYYY-MM-DD` for whole days, or `v:<version>` for one bridge release."""
    if value is None:
        return None
    if value.startswith("v:"):
        return Release(text_value(value.removeprefix("v:")))
    low, high = value.split("..")
    if date.fromisoformat(low) > date.fromisoformat(high):
        raise ValueError("window must run forward")
    return Days(low, high)


MIN_LOKI_SPAN_NS = 5 * 60 * 10**9


class Loki:
    def __init__(self, url: str) -> None:
        self.url = url.rstrip("/")

    def read(self, start: int, end: int) -> Iterator[list[Entry]]:
        """Yield time-ordered pages; shrinks the span if Loki rejects a dense window."""
        span_ns = LOKI_SPAN_NS
        while start < end:
            stop = min(end, start + span_ns)
            query = urlencode(
                {
                    "query": LOKI_QUERY,
                    "start": start,
                    "end": stop,
                    "limit": LOKI_LIMIT,
                    "direction": "forward",
                }
            )
            try:
                with urlopen(
                    f"{self.url}/loki/api/v1/query_range?{query}", timeout=60
                ) as response:
                    payload = object_value(cast(Json, json.load(response)))
            except (HTTPError, OSError, http.client.HTTPException) as error:
                if (
                    isinstance(error, HTTPError)
                    and error.code < 500
                    and error.code != 413
                ):
                    raise
                if span_ns > MIN_LOKI_SPAN_NS:
                    span_ns = max(MIN_LOKI_SPAN_NS, span_ns // 2)
                    print(
                        f"usage-index: Loki error ({error!r}); shrinking span to"
                        f" {span_ns // 10**9}s",
                        file=sys.stderr,
                        flush=True,
                    )
                    continue
                raise
            streams = cast(
                list[dict[str, Json]], object_value(payload["data"])["result"]
            )
            entries = sorted(
                (
                    (
                        int(cast(str, value[0])),
                        text_value(object_value(stream["stream"])["service_name"]),
                        object_value(cast(Json, json.loads(cast(str, value[1])))),
                    )
                    for stream in streams
                    for value in cast(list[list[Json]], stream["values"])
                ),
                key=lambda entry: entry[0],
            )
            yield entries
            if len(entries) < LOKI_LIMIT:
                start = stop
                if span_ns < LOKI_SPAN_NS:
                    span_ns = min(LOKI_SPAN_NS, span_ns * 2)
            elif entries[-1][0] == start:
                print(
                    f"usage-index: full Loki page shares timestamp {start}; advancing by 1ns",
                    file=sys.stderr,
                    flush=True,
                )
                start = entries[-1][0] + 1
            else:
                start = entries[-1][0]


def index_forever(index: Index, loki: Loki, since: int, interval: float) -> None:
    try:
        rescanned = time.monotonic()
        while True:
            cursor = index.cursor()
            # Alloy can deliver records after newer ones: re-read the last hour on every
            # poll, and two days hourly or after an outage, when backlogs arrive.
            overlap = (
                RESCAN_NS
                if time.monotonic() - rescanned >= RESCAN_SECONDS
                else OVERLAP_NS
            )
            start = since if cursor is None else max(since, cursor - overlap)
            try:
                for entries in loki.read(start, time.time_ns()):
                    index.ingest(entries)
                if overlap == RESCAN_NS:
                    rescanned = time.monotonic()
            except HTTPError as error:
                if error.code < 500:
                    raise
                rescanned = 0
                print(
                    f"usage-index: Loki HTTP {error.code}; retrying",
                    file=sys.stderr,
                    flush=True,
                )
            except (OSError, http.client.HTTPException) as error:
                rescanned = 0
                print(
                    f"usage-index: Loki unavailable ({error!r}); retrying",
                    file=sys.stderr,
                    flush=True,
                )
            time.sleep(interval)
    except BaseException:
        traceback.print_exc()
        os._exit(1)


class Server(ThreadingHTTPServer):
    def __init__(
        self,
        address: tuple[str, int],
        database: Path,
        pages: dict[str, Path],
        zone: ZoneInfo,
        client_labels: dict[str, str],
    ) -> None:
        super().__init__(address, Handler)
        self.database = database
        self.pages = pages
        self.zone = zone
        self.client_labels = client_labels


type Action = Callable[[Views], Json | None]


class Handler(BaseHTTPRequestHandler):
    def app(self) -> Server:
        return cast(Server, self.server)

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        query = {key: values[-1] for key, values in parse_qs(url.query).items()}
        page = self.app().pages.get(url.path)
        if page:
            self.send(200, "text/html; charset=utf-8", page.read_bytes())
            return
        self.api(url.path, query)

    def do_POST(self) -> None:
        actions = {
            "/api/notes": (4096, Views.add_note),
            "/api/titles": (TITLE_LIMIT, Views.add_titles),
            "/api/quotas": (QUOTA_LIMIT, Views.add_quotas),
            "/api/direct-usage": (DIRECT_USAGE_LIMIT, Views.add_direct_usage),
        }
        path = urlsplit(self.path).path
        if path not in actions:
            self.send(404, "text/plain", b"not found")
            return
        limit, action = actions[path]
        length = int(self.headers.get("Content-Length", "0"))
        # Requiring JSON forces a CORS preflight, so other sites cannot post.
        if (
            self.headers.get_content_type() != "application/json"
            or length <= 0
            or length > limit
        ):
            self.send(400, "text/plain", f"send JSON under {limit} bytes".encode())
            return
        body = self.rfile.read(length)
        self.with_views(lambda views: action(views, cast(Json, json.loads(body))))

    def do_DELETE(self) -> None:
        path = urlsplit(self.path).path
        if not path.startswith("/api/notes/"):
            self.send(404, "text/plain", b"not found")
            return
        note = path.removeprefix("/api/notes/")
        self.with_views(lambda views: views.delete_note(int(note)))

    def api(self, path: str, query: dict[str, str]) -> None:
        models = (
            None
            if "models" not in query
            else [m for m in query["models"].split(",") if m]
        )
        if path == "/api/view":
            self.with_views(
                lambda views: views.view(
                    parse_window(query.get("a")), parse_window(query.get("b")), models
                )
            )
        elif path == "/api/usage":
            self.with_views(
                lambda views: views.usage(
                    window_param=query.get("window"),
                    provider_filter=query.get("provider"),
                    client_filter=query.get("client"),
                    model_filter_val=query.get("model"),
                    service_filter=query.get("service"),
                )
            )
        elif path == "/api/direct-usage":
            self.with_views(
                lambda views: views.direct_usage_state(
                    query["service"],
                    query["provider"],
                    query["client"],
                )
            )
        elif path == "/api/conversation":
            start = float(query["start"]) if "start" in query else None
            end = float(query["end"]) if "end" in query else None
            self.with_views(
                lambda views: views.conversation(
                    query["id"],
                    query.get("through"),
                    models,
                    by=query.get("by"),
                    service=query.get("service"),
                    provider=query.get("provider"),
                    client=query.get("client"),
                    start=start,
                    end=end,
                )
            )
        else:
            self.send(404, "text/plain", b"not found")

    def with_views(self, action: Action) -> None:
        views = Views(self.app().database, self.app().zone, self.app().client_labels)
        try:
            result = action(views)
        except (ValueError, KeyError) as error:
            self.send(400, "text/plain; charset=utf-8", str(error).encode())
            return
        finally:
            views.close()
        self.send(
            200, "application/json", json.dumps(result, separators=(",", ":")).encode()
        )

    def send(self, status: int, kind: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        if len(body) > 1024 and "gzip" in self.headers.get("Accept-Encoding", ""):
            body = gzip.compress(body, compresslevel=5)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


def parse_page(value: str) -> tuple[str, Path]:
    route, separator, file = value.partition("=")
    if not separator or not route.startswith("/"):
        raise argparse.ArgumentTypeError(f"expected /ROUTE=FILE, got {value!r}")
    return route, Path(file)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loki", required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument(
        "--page",
        type=parse_page,
        action="append",
        required=True,
        metavar="ROUTE=FILE",
        help="serve FILE at ROUTE; repeat for each page",
    )
    parser.add_argument("--listen", required=True, help="HOST:PORT")
    parser.add_argument("--since", type=date.fromisoformat, required=True)
    parser.add_argument("--timezone", type=ZoneInfo, required=True)
    parser.add_argument("--inbox-zero-key-hash", action="append", default=[])
    parser.add_argument("--clients-file", type=Path, default=None)
    parser.add_argument("--interval", type=float, default=15)
    args = parser.parse_args()
    zone = cast(ZoneInfo, args.timezone)
    inbox_zero = frozenset(h.lower() for h in args.inbox_zero_key_hash)
    clients = load_clients(args.clients_file, inbox_zero)
    index = Index(args.database, zone, inbox_zero, clients)
    since = cast(date, args.since)
    start = (
        int(datetime(since.year, since.month, since.day, tzinfo=zone).timestamp())
        * 10**9
    )
    threading.Thread(
        target=index_forever,
        args=(index, Loki(args.loki), start, args.interval),
        daemon=True,
    ).start()
    host, port = cast(str, args.listen).rsplit(":", 1)
    pages = dict(cast(list[tuple[str, Path]], args.page))
    Server(
        (host, int(port)), args.database, pages, zone, client_label_map(clients)
    ).serve_forever()


if __name__ == "__main__":
    main()
