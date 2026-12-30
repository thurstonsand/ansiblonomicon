"""Collect T3-owned requests on one pod. Only hourly token counts leave it."""

from collections import Counter, defaultdict
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from typing import Any

import t3_antigravity

HOME = Path.home()
CHANNELS = ("input", "cache_read", "cache_creation", "output", "reasoning")
type Roles = dict[str, tuple[str, str]]
type Row = list[Any]


def ownership(userdata: Path) -> dict[str, dict[str, str]]:
    roles: dict[str, dict[str, str]] = defaultdict(dict)
    with closing(
        sqlite3.connect(f"file:{userdata}/statev2.sqlite?mode=ro", uri=True)
    ) as db:
        for provider, session, child in db.execute("""
            WITH children AS (
              SELECT json_extract(payload_json, '$.childThreadId') AS id
              FROM orchestration_v2_projection_turn_items WHERE type = 'subagent'
            ), native AS (
              SELECT driver, thread_id, json_extract(payload_json, '$.nativeThreadRef.nativeId') AS session,
                json_extract(payload_json, '$.nativeConversationHeadRef.nativeId') AS head
              FROM orchestration_v2_projection_provider_threads
              WHERE thread_id NOT LIKE 'import:%' AND thread_id NOT LIKE 'thread:import:%'
            ), sessions AS (
              SELECT driver, thread_id, session FROM native
              UNION ALL SELECT driver, thread_id, head FROM native
              UNION ALL SELECT coalesce(p.driver, a.provider), a.thread_id,
                json_extract(a.payload_json, '$.nativeThreadId')
              FROM orchestration_v2_projection_run_attempts a
              LEFT JOIN orchestration_v2_projection_provider_threads p USING(provider_thread_id)
            )
            SELECT driver, session, max(thread_id IN (SELECT id FROM children WHERE id IS NOT NULL))
            FROM sessions WHERE session IS NOT NULL GROUP BY driver, session
            """):
            if session:
                roles[provider][session] = "subagent" if child else "main"
    return roles


def scan_files() -> Iterator[tuple[str, str, list[Row]]]:
    # T3's usageScanCache.ts interns models and sessions separately in each snapshot
    # and delta. A fork can refer to a range of records in an earlier file.
    path = max(
        (HOME / ".t3/userdata").glob("usage-scan-cache-v*.json"),
        key=lambda file: int(file.stem.rsplit("v", 1)[1]),
    )
    files: dict[str, tuple[str, list[Row]]] = {}
    base = json.loads(path.read_bytes())
    delta = path.with_suffix(".json.changes")
    docs = [base]
    if delta.exists():
        changes = json.loads(delta.read_bytes())
        if changes["baseId"] == base["baseId"]:
            docs.append(changes)
    for doc in docs:
        if doc["version"] != 23:
            raise ValueError("unsupported T3 usage cache version")
        for name, entry in doc["files"].items():
            rows: list[Row] = []
            files[name] = entry["p"], rows
            if entry["p"] not in ("claude", "codex"):
                continue
            for raw in entry["r"] + entry["t"]:
                if len(raw) == 3:
                    source, start, count = raw
                    for original in files[source][1][start : start + count]:
                        rows.append(
                            [
                                *original[:2],
                                doc["sessions"][entry["session"]],
                                *original[3:],
                            ]
                        )
                else:
                    rows.append(
                        [
                            raw[0],
                            doc["models"][raw[1]],
                            doc["sessions"][raw[2]],
                            *raw[3:9],
                        ]
                    )
    paths = list(files)
    for start, count in docs[-1].get("order", [[0, len(paths)]]):
        for name in paths[start : start + count]:
            yield name, *files[name]


def transcripts(
    owners: dict[str, Roles],
) -> Iterator[tuple[str, str, str, int, str, list[int]]]:
    codex = owners["codex"]
    with closing(
        sqlite3.connect(f"file:{HOME}/.codex/state_5.sqlite?mode=ro", uri=True)
    ) as db:
        edges = db.execute(
            "SELECT parent_thread_id, child_thread_id FROM thread_spawn_edges"
        ).fetchall()
        while True:
            before = len(codex)
            for parent, child in edges:
                if parent in codex:
                    codex[child] = codex[parent][0], "subagent"
            if len(codex) == before:
                break

    seen: dict[tuple[str, object], list[int]] = {}
    records: list[tuple[str, str, str, int, str, list[int]]] = []
    for name, provider, rows in scan_files():
        occurrences: Counter[tuple[object, ...]] = Counter()
        for timestamp, model, session, inp, read, write, output, reasoning, key in rows:
            if session not in owners[provider]:
                continue
            owner, role = owners[provider][session]
            if provider == "claude" and "/subagents/" in name:
                role = "subagent"
            values = [inp, read, write, output, reasoning]
            if provider == "codex":
                # An archive can copy a rollout, including identical events within one file.
                event = (session, timestamp, model, *values)
                occurrences[event] += 1
                key = (event, occurrences[event])
            if key is not None:
                prior = seen.setdefault((provider, key), values)
                if prior is not values:
                    prior[:] = map(max, prior, values)
                    continue
            records.append(
                (owner, provider, role, int(timestamp // 1000), model, values)
            )
    # Later transcript copies can complete an earlier streaming record.
    yield from records


def snapshot(host: str, people: list[str]) -> dict[str, Any]:
    since = (datetime.now(UTC) - timedelta(days=92)).date().isoformat()
    subprocess.run(
        [HOME / ".local/bin/t3", "usage", "tokens", "--since", since],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=45,
    )
    owners: dict[str, Roles] = {"claude": {}, "codex": {}}
    buckets: dict[tuple[str, str, str, int, str], list[int]] = defaultdict(
        lambda: [0] * 5
    )

    def add(
        owner: str,
        provider: str,
        role: str,
        timestamp: int,
        model: str,
        values: list[int],
    ) -> None:
        totals = buckets[owner, provider, role, timestamp // 3600 * 3600, model]
        for i, value in enumerate(values):
            totals[i] += value

    for person in people:
        userdata = (
            HOME / (".t3" if person == "thurston" else f".t3-{person}") / "userdata"
        )
        roles = ownership(userdata)
        for provider, driver in (("claude", "claudeAgent"), ("codex", "codex")):
            for session, role in roles[driver].items():
                if session in owners[provider]:
                    raise ValueError(f"ambiguous {provider} session owner")
                owners[provider][session] = person, role
        for ts, model, role, *counts in t3_antigravity.records(
            userdata, roles["antigravity"]
        ):
            add(person, "antigravity", role, ts, model, counts)

    for record in transcripts(owners):
        add(*record)
    return {
        "host": host,
        "service": "t3",
        "rows": [
            {
                "owner": person,
                "provider": provider,
                "role": role,
                "hour": hour,
                "model": model,
                **dict(zip(CHANNELS, counts, strict=True)),
            }
            for (person, provider, role, hour, model), counts in sorted(buckets.items())
        ],
    }


if __name__ == "__main__":
    print(json.dumps(snapshot(sys.argv[1], sys.argv[2:]), separators=(",", ":")))
