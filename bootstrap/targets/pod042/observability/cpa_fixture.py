"""Synthetic CPA usage queue fixture server for smoke.py."""

from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from typing import cast

from cpa_collector import Json


def usage_record(execution: str = "execution-1") -> dict[str, Json]:
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "execution_id": execution,
        "request_id": "request-1",
        "session_id": "session-1",
        "provider": "claude",
        "model": "claude-sonnet-5-5",
        "response_model": "claude-sonnet-5-5",
        "api_key": "client-secret-do-not-store",
        "access_token_sha256": "credential-material-do-not-store",
        "response_headers": {"Authorization": ["upstream-secret-do-not-store"]},
        "fail": {"status_code": 200, "body": "private-email-do-not-store"},
        "failed": False,
        "latency_ms": 147,
        "token_breakdown": {
            "schema_version": 2,
            "quality": "complete",
            "total_tokens": 127,
            "input": {
                "total_tokens": 100,
                "uncached_tokens": 3,
                "cache_read_tokens": 80,
                "cache_write_tokens": 17,
            },
            "output": {
                "total_tokens": 27,
                "reasoning_tokens": 7,
                "non_reasoning_tokens": 20,
            },
            "unclassified_tokens": 0,
        },
    }


class QueueServer(ThreadingHTTPServer):
    payload: list[Json]
    status: int = 200
    requests: int = 0
    authorized: bool = False

    def __init__(self, host: str, port: int, payload: list[Json]) -> None:
        super().__init__((host, port), QueueHandler)
        self.payload = payload


class QueueHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        server = cast(QueueServer, self.server)
        server.requests += 1
        server.authorized = self.headers.get("Authorization") == "Bearer fixture-key"
        self.send_response(server.status)
        if server.status == 302:
            self.send_header("Location", "/must-not-follow")
        self.end_headers()
        payload = server.payload
        server.payload = []
        self.wfile.write(json.dumps(payload).encode())

    def do_POST(self) -> None:
        cast(QueueServer, self.server).payload.append(usage_record("execution-2"))
        self.send_response(204)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        pass


if __name__ == "__main__":
    with QueueServer("0.0.0.0", 8317, [usage_record()]) as queue:
        queue.serve_forever()
