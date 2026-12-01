"""Moves files between agents and Beeper Desktop, with the caller's own Beeper token.

POST /beeper/images {"chat", "message", "index"} reads that attachment through Beeper Desktop's API,
shrinks it, and answers with the JPEG as an MCP image block, which Executor delivers to the agent as
an image.

POST /beeper/upload-links {"name"} issues a token for one upload; PUT /beeper/uploads/<token> with a
file's bytes then hands the file to Beeper Desktop and answers with its upload id, which a sent
message attaches. This is a presigned URL: the agent uploads from its own machine, so the bytes
never pass through its context. The tunnel keeps everything but the PUT behind Cloudflare Access.
"""

import argparse
import base64
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import subprocess
import tempfile
import threading
import time
from typing import Required, TypedDict
import urllib.error
import urllib.parse
import urllib.request

BEEPER = "http://127.0.0.1:23373"
# Anthropic's guidance: images beyond 1568 px on the long edge are scaled down before the model sees them.
LONG_EDGE = 1568
LINK_SECONDS = 600


@dataclass(frozen=True)
class Link:
    authorization: str
    name: str
    expires: float


LINKS: dict[str, Link] = {}
LINKS_LOCK = threading.Lock()


class Attachment(TypedDict, total=False):
    type: Required[str]
    id: str
    posterImg: str


class Message(TypedDict, total=False):
    attachments: list[Attachment]


class Failure(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def beeper(path: str, authorization: str, body: object = None) -> bytes:
    request = urllib.request.Request(
        BEEPER + path,
        headers={"Authorization": authorization, "Content-Type": "application/json"},
        data=None if body is None else json.dumps(body).encode(),
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise Failure(
            error.code, f"Beeper answered {error.code} for {path.split('?')[0]}"
        ) from error
    except urllib.error.URLError as error:
        raise Failure(
            HTTPStatus.SERVICE_UNAVAILABLE, f"Beeper Desktop is not answering: {error}"
        ) from error


def size(image: Path) -> tuple[int, int]:
    report = subprocess.run(
        ["/usr/bin/sips", "-g", "pixelWidth", "-g", "pixelHeight", str(image)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    values = dict(
        line.strip().split(": ") for line in report.split("\n")[1:] if ": " in line
    )
    # sips reports an unreadable image as <nil> and still exits 0.
    if not values.get("pixelWidth", "").isdigit():
        raise Failure(
            HTTPStatus.UNPROCESSABLE_ENTITY,
            "the attachment is not an image sips can read",
        )
    return int(values["pixelWidth"]), int(values["pixelHeight"])


def shrink(original: bytes, out: Path) -> tuple[int, int]:
    with tempfile.TemporaryDirectory() as scratch:
        source, flat = Path(scratch, "original"), Path(scratch, "flat.bmp")
        source.write_bytes(original)
        try:
            # -Z scales up as readily as down, so only a large image gets it.
            fit = ["-Z", str(LONG_EDGE)] if max(size(source)) > LONG_EDGE else []
            # By way of a bitmap, which holds no EXIF, so the copy an agent sees keeps no location
            # or camera details, and its orientation is applied to the pixels.
            for args in (
                ["-s", "format", "bmp", *fit, str(source), "--out", str(flat)],
                ["-s", "format", "jpeg", str(flat), "--out", str(out)],
            ):
                subprocess.run(
                    ["/usr/bin/sips", *args], check=True, capture_output=True
                )
        except subprocess.CalledProcessError as error:
            raise Failure(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                f"sips could not read the attachment: {error.stderr.decode().strip()}",
            ) from error
    return size(out)


def image(body: dict[str, object], authorization: str) -> dict[str, object]:
    chat, message, index = (
        str(body["chat"]),
        str(body["message"]),
        int(str(body["index"])),
    )
    found: Message = json.loads(
        beeper(
            f"/v1/chats/{urllib.parse.quote(chat, safe='')}/messages/{urllib.parse.quote(message, safe='')}",
            authorization,
        )
    )
    attachments = found.get("attachments") or []
    if not 0 <= index < len(attachments):
        raise Failure(
            HTTPStatus.NOT_FOUND,
            f"message has {len(attachments)} attachments, no index {index}",
        )
    attachment = attachments[index]
    source = (
        attachment.get("posterImg")
        if attachment["type"] == "video"
        else attachment.get("id")
    )
    if attachment["type"] not in ("img", "video") or not source:
        raise Failure(
            HTTPStatus.UNPROCESSABLE_ENTITY,
            f"attachment {index} is {attachment['type']} with no image",
        )
    # Beeper also serves file:// URLs, which would hand an agent whatever local file a sender named.
    if not source.startswith(("mxc://", "localmxc://")):
        raise Failure(
            HTTPStatus.UNPROCESSABLE_ENTITY,
            f"attachment {index} is not a Matrix asset",
        )
    original = beeper(
        f"/v1/assets/serve?{urllib.parse.urlencode({'url': source})}",
        authorization,
    )
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch, "image.jpg")
        width, height = shrink(original, out)
        data = out.read_bytes()
    return {
        "image": {
            "type": "image",
            "mimeType": "image/jpeg",
            "data": base64.b64encode(data).decode(),
        },
        "width": width,
        "height": height,
    }


def upload_link(body: dict[str, object], authorization: str) -> dict[str, object]:
    token = secrets.token_urlsafe(32)
    now = time.time()
    with LINKS_LOCK:
        for expired in [t for t, link in LINKS.items() if link.expires <= now]:
            del LINKS[expired]
        LINKS[token] = Link(authorization, str(body["name"]), now + LINK_SECONDS)
    expires = datetime.fromtimestamp(now + LINK_SECONDS, UTC)
    return {"token": token, "expires": expires.isoformat(timespec="seconds")}


def upload(token: str, length: int, read: Callable[[int], bytes]) -> dict[str, object]:
    with LINKS_LOCK:
        link = LINKS.pop(token, None)
    if link is None or link.expires <= time.time():
        raise Failure(
            HTTPStatus.NOT_FOUND,
            "no such upload link; links work once, for ten minutes",
        )
    uploaded = json.loads(
        beeper(
            "/v1/assets/upload/base64",
            link.authorization,
            {"content": base64.b64encode(read(length)).decode(), "fileName": link.name},
        )
    )
    if "uploadID" not in uploaded:
        raise Failure(
            HTTPStatus.BAD_GATEWAY, f"Beeper refused the file: {uploaded.get('error')}"
        )
    return {
        "upload": uploaded["uploadID"],
        "name": uploaded.get("fileName"),
        "mime": uploaded.get("mimeType"),
        "bytes": uploaded.get("fileSize"),
    }


ROUTES = {"/beeper/images": image, "/beeper/upload-links": upload_link}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        route = ROUTES.get(self.path)
        if route is None:
            return self.send_error(HTTPStatus.NOT_FOUND)
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        authorization = self.headers["Authorization"]
        if not authorization:
            return self.answer(
                HTTPStatus.UNAUTHORIZED, {"error": "missing Beeper token"}
            )
        self.respond(lambda: route(body, authorization))

    # Anyone holding the link may PUT, so it alone stands outside Cloudflare Access.
    def do_PUT(self) -> None:
        if not self.path.startswith("/beeper/uploads/"):
            return self.send_error(HTTPStatus.NOT_FOUND)
        length = self.headers["Content-Length"]
        if length is None:
            return self.answer(
                HTTPStatus.LENGTH_REQUIRED,
                {"error": "send the file with its length, as curl -T does"},
            )
        token = self.path.removeprefix("/beeper/uploads/")
        self.respond(lambda: upload(token, int(length), self.rfile.read))

    def respond(self, run: Callable[[], dict[str, object]]) -> None:
        try:
            payload = run()
        except Failure as failure:
            return self.answer(failure.status, {"error": str(failure)})
        self.answer(HTTPStatus.OK, payload)

    def answer(self, status: int, payload: dict[str, object]) -> None:
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
