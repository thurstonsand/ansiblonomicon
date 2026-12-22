"""Furniture and lighting layout studio on the real Atlas floor plans.

Every route lives under /<token>/; anything else is a bare 404, so the URL is the only key.
"""

import argparse
from datetime import datetime, timedelta
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import secrets
import threading
from typing import Any, cast
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
KINDS = {"furniture", "artwork", "light"}
FIXTURES = {
    "ceiling-fan-light",
    "pendant",
    "chandelier",
    "recessed",
    "surface-led-round",
    "surface-led-rect",
    "flush-mount",
    "floor-lamp",
    "wall-washer",
    "task-lamp",
    "sconce",
    "string-lights",
    "tape-light",
}
STATUSES = {"existing", "proposed"}
FIELDS = {
    "id",
    "floor",
    "kind",
    "fixture",
    "status",
    "label",
    "notes",
    "x",
    "y",
    "w",
    "d",
    "rot",
}
TEXT_LIMITS = {"label": 120, "notes": 600}
BACKUP_EVERY = timedelta(minutes=10)
CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
    "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def validate(body: Any, floors: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    if not isinstance(body, list):
        raise ValueError("Expected a list of marks")
    marks = cast(list[Any], body)
    if len(marks) > 2000:
        raise ValueError("Expected a list of marks")
    seen: set[str] = set()
    for item in marks:
        if not isinstance(item, dict):
            raise ValueError("Malformed mark")
        mark = cast(dict[str, Any], item)
        if set(mark) != FIELDS:
            raise ValueError("Malformed mark")
        if (
            not isinstance(mark["id"], str)
            or not 0 < len(mark["id"]) <= 40
            or mark["id"] in seen
        ):
            raise ValueError("Mark ids must be unique strings")
        seen.add(mark["id"])
        floor = floors.get(mark["floor"])
        if floor is None or mark["kind"] not in KINDS or mark["status"] not in STATUSES:
            raise ValueError("Unknown floor, kind, or status")
        if (mark["fixture"] in FIXTURES) != (mark["kind"] == "light") or (
            mark["kind"] != "light" and mark["fixture"] != ""
        ):
            raise ValueError("Lights need a fixture type; nothing else takes one")
        for field, limit in TEXT_LIMITS.items():
            if not isinstance(mark[field], str) or len(mark[field]) > limit:
                raise ValueError(f"{field} must be text up to {limit} characters")
        for axis, limit in (("x", floor["width"]), ("y", floor["height"])):
            value = mark[axis]
            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
                or not 0 <= value <= limit
            ):
                raise ValueError("Marks must lie on the floor plan")
        for field in ("w", "d"):
            value = mark[field]
            if value is not None and (
                type(value) not in (int, float) or not 0 < value <= 600
            ):
                raise ValueError("Sizes are blank or 1 to 600 inches")
        if type(mark["rot"]) not in (int, float) or not 0 <= mark["rot"] < 360:
            raise ValueError("Rotation is 0 to 359 degrees")
    return marks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--data", type=Path, required=True)
    args = parser.parse_args()
    output = args.data / "marks.json"
    token = (args.data / "token").read_text().strip()
    prefix = f"/{token}/"
    backups = args.data / "backups"
    backups.mkdir(exist_ok=True)
    write_lock = threading.Lock()
    config = json.loads((args.data / "floors.json").read_text())
    floors = {floor["id"]: floor for floor in config["floors"]}
    images = {f"plans/{key}.jpg": args.data / "plans" / f"{key}.jpg" for key in floors}

    def saved() -> bytes:
        return output.read_bytes() if output.exists() else b"[]\n"

    def revision(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def back_up() -> None:
        if not output.exists():
            return
        latest = max(
            (p.stat().st_mtime for p in backups.glob("marks-*.json")), default=0
        )
        if datetime.now() - datetime.fromtimestamp(latest) >= BACKUP_EVERY:
            stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
            (backups / f"marks-{stamp}.json").write_bytes(output.read_bytes())

    class Handler(BaseHTTPRequestHandler):
        server_version = "studio"
        sys_version = ""

        def respond(
            self,
            status: int,
            body: bytes,
            content_type: str = "application/json",
            extra: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            headers = {
                "Content-Type": content_type,
                "Content-Length": str(len(body)),
                # no-transform keeps Cloudflare's Rocket Loader from rewriting the inline script.
                "Cache-Control": "no-store, no-transform",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "X-Robots-Tag": "noindex, nofollow",
                "Content-Security-Policy": CSP,
                **(extra or {}),
            }
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def route(self) -> str | None:
            path = self.path.split("?", 1)[0]
            raw = path.encode("utf-8", "surrogateescape")
            if secrets.compare_digest(raw[: len(prefix)], prefix.encode()):
                return path[len(prefix) :]
            if secrets.compare_digest(raw, prefix[:-1].encode()):
                self.respond(308, b"", "text/plain", {"Location": prefix})
            else:
                self.respond(404, b"Not found", "text/plain")
            return None

        def do_GET(self):
            path = self.route()
            if path is None:
                return
            if path == "":
                self.respond(
                    200, (HERE / "studio.html").read_bytes(), "text/html; charset=utf-8"
                )
            elif path in images:
                self.respond(200, images[path].read_bytes(), "image/jpeg")
            elif path == "api":
                data = saved()
                body = {
                    "floors": config["floors"],
                    "marks": json.loads(data),
                    "revision": revision(data),
                }
                self.respond(200, json.dumps(body).encode())
            else:
                self.respond(404, b"Not found", "text/plain")

        def do_PUT(self):
            path = self.route()
            if path is None:
                return
            if path != "api":
                self.respond(404, b"Not found", "text/plain")
                return
            origin = self.headers.get("Origin")
            if origin and urlsplit(origin).netloc != self.headers.get("Host"):
                self.respond(403, b'"Cross-origin save refused"')
                return
            if self.headers.get("Content-Type") != "application/json":
                self.respond(415, b'"Expected application/json"')
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1_000_000:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("Expected an object")
                payload = cast(dict[str, Any], body)
                marks = validate(payload.get("marks"), floors)
            except (ValueError, UnicodeDecodeError) as error:
                self.respond(400, json.dumps(str(error)).encode())
                return
            with write_lock:
                if payload.get("revision") != revision(saved()):
                    self.respond(
                        409,
                        b'"Someone else changed the layout. Reload to see their marks."',
                    )
                    return
                back_up()
                data = (json.dumps(marks, indent=1) + "\n").encode()
                temporary = output.with_suffix(".tmp")
                temporary.write_bytes(data)
                temporary.replace(output)
            self.respond(200, json.dumps({"revision": revision(data)}).encode())

    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    print(
        f"Furniture studio on {args.bind}:{args.port} — saves to {output}", flush=True
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
