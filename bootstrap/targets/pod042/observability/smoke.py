#!/usr/bin/env python3
"""Run the actual Compose stack against synthetic inputs, never production sources."""

import argparse
from datetime import UTC, datetime, timedelta
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from typing import Any, cast
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


def get_json(url: str) -> dict[str, Any]:
    with urlopen(url, timeout=10) as response:
        return cast(dict[str, Any], json.load(response))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keep", action="store_true", help="Keep the synthetic preview for inspection"
    )
    args = parser.parse_args()
    source = Path(__file__).resolve().parent
    root = Path(tempfile.mkdtemp(prefix="observability-smoke-"))
    project = f"observability-smoke-{uuid4().hex[:8]}"
    for name in (
        "compose.yaml",
        "loki.yaml",
        "config.alloy",
        "datasources.yaml",
        "cpa_collector.py",
        "cpa_fixture.py",
        "usage_index.py",
        "overview.html",
        "usage.html",
        "ledger.html",
    ):
        shutil.copyfile(source / name, root / name)
    for name in ("loki", "alloy", "cpa", "grafana", "usage", "bridge"):
        (root / name).mkdir(mode=0o700)
    (root / "key").write_text("fixture-key")
    (root / "key").chmod(0o600)
    amp_key_hash = hashlib.sha256(b"smoke-amp-key").hexdigest()
    cpa_key_hash = hashlib.sha256(b"client-secret-do-not-store").hexdigest()
    (root / "clients.json").write_text(
        json.dumps(
            {
                amp_key_hash: {"id": "amp", "label": "Amp"},
                cpa_key_hash: {"id": "anypod", "label": "Anypod"},
            }
        )
    )
    record = root / "bridge/records.jsonl"

    def write_bridge(
        request: str,
        read: int,
        write: int,
        timestamp: datetime,
        key_hash: str | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "event": "request_complete",
            "timestamp": timestamp.isoformat(),
            "requestId": request,
            "runtimeId": "runtime-1",
            "threadId": "T-smoke",
            "requestKind": "keyed",
            "servedModel": "claude-opus-5-5",
            "outcome": "success",
            "reason": "compatible",
            "usage": {
                "input": 2,
                "cache_read": read,
                "cache_creation": write,
                "output": 11,
            },
            "executions": [{"event": "query_reused", "queryId": "query-1"}],
            "version": "0.14.16",
        }
        if key_hash is not None:
            payload["clientKeyHash"] = key_hash
        with record.open("a") as stream:
            stream.write(json.dumps(payload) + "\n")

    write_bridge(
        "bridge-1", 800, 200, datetime.now(UTC) - timedelta(hours=6), amp_key_hash
    )
    (root / "bridge/prompts.jsonl").write_text(
        '{"prompt":"private-prompt-do-not-store"}\n'
    )
    user = f"{os.getuid()}:{os.getgid()}"
    override = {
        "services": {
            **{
                name: {"user": user, "restart": "no"}
                for name in ("loki", "alloy", "grafana", "cpa-collector", "usage-index")
            },
            "loki": {"user": user, "restart": "no", "ports": ["127.0.0.1:0:3100"]},
            "cpa-fixture": {
                "image": "python:3.13-alpine",
                "user": user,
                "command": ["python", "-B", "/app/cpa_fixture.py"],
                "volumes": [f"{root}:/app:ro"],
                "networks": ["ingress"],
            },
            "cpa-collector": {
                "user": user,
                "restart": "no",
                "depends_on": ["cpa-fixture"],
            },
        },
        "networks": {"ingress": {"external": False, "internal": True}},
    }
    (root / "smoke.json").write_text(json.dumps(override))
    env = {
        **os.environ,
        "OBSERVABILITY_STATE_DIR": str(root),
        "DOPPELCLAUDE_DIAGNOSTICS_DIR": str(root / "bridge"),
        "CPA_MANAGEMENT_KEY_FILE": str(root / "key"),
        "USAGE_CLIENTS_FILE": str(root / "clients.json"),
        "CPA_USAGE_URL": "http://cpa-fixture:8317/usage?count=1000",
        "OBSERVABILITY_INGRESS_NETWORK": f"{project}-fixture",
        "GRAFANA_PORT": "0",
        "USAGE_PORT": "0",
        **dict.fromkeys(
            (
                "LOKI_FILES",
                "ALLOY_FILES",
                "CPA_COLLECTOR_FILES",
                "USAGE_INDEX_FILES",
                "GRAFANA_FILES",
            ),
            "smoke",
        ),
    }

    def compose(*arguments: str) -> str:
        result = subprocess.run(
            [
                "docker",
                "compose",
                "-p",
                project,
                "-f",
                str(root / "compose.yaml"),
                "-f",
                str(root / "smoke.json"),
                *arguments,
            ],
            env=env,
            text=True,
            capture_output=True,
        )
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)
        return result.stdout.strip()

    try:
        (root / "resolved.json").write_text(compose("config", "--format", "json"))
        compose("up", "-d", "--wait", "--wait-timeout", "180")
        loki = f"http://{compose('port', 'loki', '3100')}"
        grafana = f"http://{compose('port', 'grafana', '3000')}"

        def query(expression: str) -> list[dict[str, Any]]:
            return cast(
                list[dict[str, Any]],
                get_json(
                    loki
                    + "/loki/api/v1/query_range?"
                    + urlencode(
                        {
                            "query": expression,
                            "since": "24h",
                            "limit": "1000",
                            "direction": "forward",
                        }
                    )
                )["data"]["result"],
            )

        def wait_for_request(request: str) -> None:
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                try:
                    if query(
                        '{service_name=~"doppelclaude|cli-proxy-api"} |= "'
                        + request
                        + '"'
                    ):
                        return
                except (OSError, http.client.HTTPException):
                    pass
                time.sleep(1)
            raise AssertionError(f"Loki did not receive {request}")

        wait_for_request("bridge-1")
        wait_for_request("cpa:execution-1")
        # Query through Grafana too: its provisioned datasource must actually work.
        proxied = get_json(
            grafana + "/api/datasources/proxy/uid/loki/loki/api/v1/labels"
        )
        assert "service_name" in proxied["data"], proxied
        print("PASS: bridge file and destructive CPA queue reached Loki through Alloy")
        compose("restart", "loki", "alloy", "cpa-collector")
        loki = f"http://{compose('port', 'loki', '3100')}"
        compose(
            "exec",
            "-T",
            "cpa-fixture",
            "python",
            "-c",
            "from urllib.request import Request, urlopen; "
            "urlopen(Request('http://127.0.0.1:8317/usage', method='POST'))",
        )
        wait_for_request("cpa:execution-2")
        write_bridge("bridge-2", 950, 50, datetime.now(UTC))
        wait_for_request("bridge-2")
        record.rename(root / "bridge/records.jsonl.1")
        write_bridge("bridge-3", 990, 10, datetime.now(UTC))
        wait_for_request("bridge-3")
        streams = query('{service_name=~"doppelclaude|cli-proxy-api"}')
        entries = [json.loads(row[1]) for stream in streams for row in stream["values"]]
        bridge = [row for row in entries if row.get("event") == "request_complete"]
        cpa = [row for row in entries if row.get("event") == "usage"]
        assert sorted(row["requestId"] for row in bridge) == [
            "bridge-1",
            "bridge-2",
            "bridge-3",
        ], bridge
        assert sorted(row["event_id"] for row in cpa) == [
            "cpa:execution-1",
            "cpa:execution-2",
        ], cpa
        assert cpa[0]["usage"] == {
            "input": 3,
            "cache_read": 80,
            "cache_creation": 17,
            "output": 27,
        }, cpa
        assert "do-not-store" not in json.dumps(streams), streams
        assert sum(row["usage"]["cache_read"] for row in bridge) == 2740
        assert sum(row["usage"]["cache_creation"] for row in bridge) == 260
        totals = get_json(
            loki
            + "/loki/api/v1/query?"
            + urlencode(
                {
                    "query": 'sum by (thread_id) (sum_over_time({service_name="doppelclaude"}'
                    ' | json | event="request_complete" | outcome="success"'
                    ' | unwrap usage_cache_read | __error__="" [24h]))'
                }
            )
        )["data"]["result"]
        assert len(totals) == 1 and totals[0]["metric"] == {"thread_id": "T-smoke"}, (
            totals
        )
        assert totals[0]["value"][1] == "2740", totals
        labels = get_json(loki + "/loki/api/v1/labels")["data"]
        assert not {"thread_id", "runtime_id", "request_id", "filename"}.intersection(
            labels
        ), labels
        usage = f"http://{compose('port', 'usage-index', '8080')}"
        deadline = time.monotonic() + 90
        smoke_lane = [3, 0, 0, 6, 2740, 260, 33, 0, 0]
        while True:
            view = get_json(usage + "/api/view")
            lanes = view.get("lanes", {})
            # n, unknown, errors, uncached, read, written, output, rewritten, cold
            if lanes.get("amp", {}).get("a") == smoke_lane:
                break
            if time.monotonic() > deadline:
                raise AssertionError(f"usage index never matched Loki: {lanes}")
            time.sleep(2)
        assert lanes["cpa_shared"]["a"] == [2, 0, 0, 6, 160, 34, 54, 0, 0], lanes
        assert [release[0] for release in view["releases"]] == ["0.14.16"], view
        release = get_json(usage + "/api/view?a=v:0.14.16")
        assert release["lanes"]["amp"]["a"] == smoke_lane, release

        now_ts = time.time()
        quota_payload = {
            "snapshots": [
                {
                    "provider": "claude",
                    "t": now_ts,
                    "status": "ok",
                    "plan": "default_claude_max_20x",
                    "weekly": {
                        "used_percent": 62.5,
                        "window_started_at": now_ts - 4 * 86400,
                        "resets_at": now_ts + 3 * 86400,
                        "window_seconds": 7 * 86400,
                    },
                    "session": {
                        "used_percent": 18.0,
                        "resets_at": now_ts + 3 * 3600,
                        "window_seconds": 5 * 3600,
                    },
                    "scoped": [
                        {
                            "name": "Fable",
                            "used_percent": 10.6,
                            "share_of_weekly": 4.2,
                            "allowance_of_weekly": 39.6,
                        }
                    ],
                },
                {
                    "provider": "codex",
                    "t": now_ts,
                    "status": "ok",
                    "plan": "prolite",
                    "weekly": {
                        "used_percent": 23.0,
                        "window_started_at": now_ts - 3 * 86400,
                        "resets_at": now_ts + 4 * 86400,
                        "window_seconds": 7 * 86400,
                    },
                    "credits": {
                        "has_credits": True,
                        "unlimited": False,
                        "balance": 61693.05,
                    },
                },
                {
                    "provider": "antigravity",
                    "t": now_ts,
                    "status": "ok",
                    "plan": None,
                    "weekly": {
                        "used_percent": 74.5,
                        "window_started_at": now_ts - 2 * 86400,
                        "resets_at": now_ts + 5 * 86400,
                        "window_seconds": 7 * 86400,
                    },
                },
            ]
        }
        with urlopen(
            Request(
                usage + "/api/quotas",
                data=json.dumps(quota_payload).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            ),
            timeout=10,
        ):
            pass
        overview = get_json(usage + "/api/usage")
        by_client = {
            entry["client"]: entry for entry in overview["combined"]["by_client"]
        }
        assert by_client["amp"]["n"] == 3, by_client
        assert by_client["anypod"]["n"] == 2, by_client
        assert by_client["anypod"]["reasoning"] == 14, by_client
        assert (
            overview["providers"]["claude"]["quota"]["weekly"]["used_percent"] == 62.5
        )
        assert overview["providers"]["codex"]["quota"]["weekly"]["used_percent"] == 23.0
        antigravity = overview["providers"]["antigravity"]
        assert antigravity["quota"]["weekly"]["used_percent"] == 74.5
        assert antigravity["window"]["start"] == now_ts - 2 * 86400, antigravity
        session_ids = {s["id"] for s in overview["sessions"]}
        assert {"T-smoke", "session-1"}.issubset(session_ids), session_ids
        cpa_conv = get_json(usage + "/api/conversation?id=session-1&by=thread")
        assert len(cpa_conv["rows"]) == 2, cpa_conv

        direct_state = get_json(
            usage + "/api/direct-usage?service=amp-direct&provider=codex&client=amp"
        )
        assert direct_state["finalized_hours"] == [], direct_state
        assert direct_state["unfinalized_hours"] == [], direct_state
        assert isinstance(direct_state["window_start"], int | float), direct_state
        direct_hour = int((now_ts - 3600) // 3600) * 3600
        direct_payload = {
            "service": "amp-direct",
            "provider": "codex",
            "client": "amp",
            "hours": [
                {
                    "hour": direct_hour,
                    "finalized": True,
                    "models": [
                        {
                            "model": "GPT-6.3 Astra",
                            "input": 500,
                            "cache_read": 9000,
                            "cache_creation": 400,
                            "output": 100,
                            "reasoning": 0,
                        }
                    ],
                }
            ],
        }
        with urlopen(
            Request(
                usage + "/api/direct-usage",
                data=json.dumps(direct_payload).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            ),
            timeout=10,
        ):
            pass
        direct_state_after = get_json(
            usage + "/api/direct-usage?service=amp-direct&provider=codex&client=amp"
        )
        assert direct_state_after["finalized_hours"] == [direct_hour], (
            direct_state_after
        )
        overview_direct = get_json(usage + "/api/usage")
        codex_clients = {
            entry["client"]: entry
            for entry in overview_direct["providers"]["codex"]["by_client"]
        }
        assert codex_clients["amp"]["non_cached_tokens"] == 1000, codex_clients
        assert codex_clients["amp"]["total_tokens"] == 10000, codex_clients
        assert codex_clients["amp"]["n"] == 0, codex_clients
        combined_clients = {
            entry["client"]: entry for entry in overview_direct["combined"]["by_client"]
        }
        assert combined_clients["amp"]["n"] == 3, combined_clients
        assert (
            combined_clients["amp"]["non_cached_tokens"]
            == by_client["amp"]["non_cached_tokens"] + 1000
        ), combined_clients
        assert combined_clients["anypod"]["n"] == 2, combined_clients
        codex_services = {
            entry["service"]: entry
            for entry in overview_direct["providers"]["codex"]["by_service"]
        }
        assert codex_services["amp-direct"]["non_cached_tokens"] == 1000, codex_services
        bucket = {
            "input": 500,
            "cache_read": 9000,
            "cache_creation": 400,
            "output": 100,
            "reasoning": 11,
            "hour": direct_hour,
            "provider": "antigravity",
            "model": "gemini",
            "role": "subagent",
        }
        for host, owner, output in [
            ("pod042", "thurston", 23),
            ("pod153", "william", 4),
            ("pod153", "william", 17),
        ]:
            payload = {
                "service": "t3",
                "host": host,
                "rows": [
                    {**bucket, "owner": owner, "output": output},
                    {
                        **bucket,
                        "owner": owner,
                        "role": "main",
                        "hour": direct_hour - 60 * 86400,
                    },
                ],
            }
            with urlopen(
                Request(
                    usage + "/api/direct-usage",
                    data=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"},
                ),
                timeout=10,
            ):
                pass
        t3 = get_json(usage + "/api/usage?window=90d&service=t3")
        assert {r["role"]: r["total_tokens"] for r in t3["combined"]["by_role"]} == {
            "main": 20000,
            "subagent": 19840,
        }
        assert t3["providers"]["antigravity"]["totals"]["total_tokens"] == 39840
        child = get_json(usage + "/api/usage?role=subagent&client=legacy")
        assert child["combined"]["totals"]["total_tokens"] == 9917
        assert child["combined"]["timeline"]["points"][0]["non_cached"] == 917
        assert not child["sessions"]
        assert (
            get_json(usage + "/api/usage?role=unclassified")["combined"]["totals"]
            == overview_direct["combined"]["totals"]
        )
        assert get_json(usage + "/api/view")["lanes"]["amp"]["a"] == smoke_lane

        with urlopen(usage + "/", timeout=10) as response:
            assert b"Usage &amp; Allowance" in response.read()
        with urlopen(usage + "/cache", timeout=10) as response:
            page = response.read()
            assert b"<title>Cache usage</title>" in page
        with urlopen(usage + "/alt", timeout=10) as response:
            assert b"Cache usage \xc2\xb7 Ledger" in response.read()
        print(
            "PASS: restart + rotation retained three bridge records and collected a second CPA execution"
        )
        print(
            "PASS: usage index rolled up tokens & quotas by client/provider/session and served /, /cache, /alt"
        )
        print(
            "PASS: 2,740 bridge cache reads / 260 writes; CPA 3 uncached / 80 read / 17 write / 27 output"
        )
        print("PASS: secrets and prompt dictionary excluded; IDs are not index labels")
        print(f"Grafana: {grafana}; Loki: {loki}; usage page: {usage}")
        if args.keep:
            print(f"Synthetic preview retained: {root}")
            print(f"Cleanup: docker compose -p {project} -f {root}/resolved.json down")
    except BaseException:
        print(compose("logs", "--tail", "35"))
        raise
    finally:
        if not args.keep:
            compose("down", "--volumes")
            shutil.rmtree(root)


if __name__ == "__main__":
    main()
