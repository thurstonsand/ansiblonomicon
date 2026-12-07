"""Shared presigned file-transfer bridge on pod153 for Beeper Desktop and PrusaLink.

Authenticated link-minting endpoints (guarded by Cloudflare Access on the tunnel):
- POST /beeper/images {"chat", "message", "index"}: shrinks a Matrix attachment via sips and
  returns it as an MCP image block.
- POST /beeper/upload-links {"name"}: issues a one-use token for uploading an attachment to
  Beeper Desktop using the caller's Bearer token.
- POST /prusa/health {}: verifies PrusaLink credentials (Basic auth) against GET /api/v1/info.
- POST /prusa/upload-links {"filename", "overwrite"?}: issues a one-use token for uploading a
  .bgcode/.gcode file to PrusaLink (/api/v1/files/usb/<filename>, Print-After-Upload disabled).

Presigned transfer endpoint (bypasses Cloudflare Access; the 43-char token is the credential):
- PUT /transfers/<token>: consumes the token once within ten minutes, enforces Content-Length
  <= 100 MiB, and forwards the bytes to the target declared when the token was minted.
"""

from __future__ import annotations

import argparse
import base64
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
from http import HTTPStatus
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import subprocess
import tempfile
import threading
import time
from typing import Required, TypedDict, cast
import urllib.error
import urllib.parse
import urllib.request

BEEPER = "http://127.0.0.1:23373"
PRUSALINK = "http://10.10.40.102"
# Anthropic's guidance: images beyond 1568 px on the long edge are scaled down before the model sees them.
LONG_EDGE = 1568
LINK_SECONDS = 600
MAX_UPLOAD_BYTES = 100 * 1024 * 1024
GCODE_FILENAME_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.(?:bgcode|gcode)$", re.IGNORECASE
)
DIGEST_PARAM_RE = re.compile(r'([A-Za-z0-9_-]+)=(?:"([^"]*)"|([^\s,]+))')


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


TransferHandler = Callable[[int, Callable[[int], bytes]], dict[str, object]]


@dataclass(frozen=True)
class Transfer:
    handle: TransferHandler
    expires: float


class TransferStore:
    def __init__(self, ttl_seconds: float = LINK_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._items: dict[str, Transfer] = {}
        self._lock = threading.Lock()

    def issue(self, handle: TransferHandler) -> str:
        token = secrets.token_urlsafe(32)
        now = time.time()
        with self._lock:
            for expired in [
                t for t, item in self._items.items() if item.expires <= now
            ]:
                del self._items[expired]
            self._items[token] = Transfer(handle=handle, expires=now + self._ttl)
        return token

    def consume(self, token: str) -> TransferHandler:
        with self._lock:
            item = self._items.pop(token, None)
        if item is None or item.expires <= time.time():
            raise Failure(
                HTTPStatus.NOT_FOUND,
                "no such upload link; links work once, for ten minutes",
            )
        return item.handle


def _parse_content_length(raw_length: str | None) -> int:
    if raw_length is None:
        raise Failure(
            HTTPStatus.LENGTH_REQUIRED,
            "send the file with its length, as curl -T does",
        )
    try:
        length = int(raw_length)
    except ValueError as error:
        raise Failure(HTTPStatus.BAD_REQUEST, "invalid Content-Length") from error
    if length < 0:
        raise Failure(HTTPStatus.BAD_REQUEST, "Content-Length must be non-negative")
    if length > MAX_UPLOAD_BYTES:
        raise Failure(
            HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            f"file exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB limit",
        )
    return length


def _read_exact(read: Callable[[int], bytes], length: int) -> bytes:
    data = read(length)
    if len(data) != length:
        raise Failure(HTTPStatus.BAD_REQUEST, "truncated upload body")
    return data


def _basic_credentials(authorization: str) -> tuple[str, str]:
    scheme, _, encoded = authorization.partition(" ")
    if scheme.lower() != "basic" or not encoded:
        raise Failure(HTTPStatus.UNAUTHORIZED, "missing Basic PrusaLink credentials")
    try:
        decoded = base64.b64decode(encoded).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise Failure(HTTPStatus.UNAUTHORIZED, "invalid Basic credentials") from error
    username, sep, password = decoded.partition(":")
    if not sep or not username or not password:
        raise Failure(
            HTTPStatus.UNAUTHORIZED, "PrusaLink username and password are required"
        )
    return username, password


def _parse_digest_challenge(header: str) -> dict[str, str]:
    scheme, _, rest = header.partition(" ")
    if scheme.lower() != "digest" or not rest:
        raise Failure(
            HTTPStatus.BAD_GATEWAY, "PrusaLink did not offer HTTP Digest auth"
        )
    return {k.lower(): v1 or v2 for k, v1, v2 in DIGEST_PARAM_RE.findall(rest)}


def _digest_header(
    challenge: dict[str, str],
    *,
    username: str,
    password: str,
    method: str,
    uri: str,
    nc: int = 1,
) -> str:
    realm = challenge.get("realm", "")
    nonce = challenge.get("nonce", "")
    if not nonce:
        raise Failure(
            HTTPStatus.BAD_GATEWAY, "PrusaLink Digest challenge missing nonce"
        )
    algorithm = challenge.get("algorithm", "MD5").upper()
    hash_fn = hashlib.sha256 if algorithm.startswith("SHA-256") else hashlib.md5

    def digest(value: str) -> str:
        return hash_fn(value.encode("utf-8")).hexdigest()

    ha1 = digest(f"{username}:{realm}:{password}")
    ha2 = digest(f"{method}:{uri}")
    qops = [
        part.strip() for part in challenge.get("qop", "").split(",") if part.strip()
    ]
    parts = [
        f'username="{username}"',
        f'realm="{realm}"',
        f'nonce="{nonce}"',
        f'uri="{uri}"',
    ]
    if "auth" in qops:
        nc_hex = f"{nc:08x}"
        cnonce = secrets.token_hex(8)
        response = digest(f"{ha1}:{nonce}:{nc_hex}:{cnonce}:auth:{ha2}")
        parts.extend(
            [
                "qop=auth",
                f"nc={nc_hex}",
                f'cnonce="{cnonce}"',
                f'response="{response}"',
            ]
        )
    else:
        response = digest(f"{ha1}:{nonce}:{ha2}")
        parts.append(f'response="{response}"')
    if "opaque" in challenge:
        parts.append(f'opaque="{challenge["opaque"]}"')
    if "algorithm" in challenge:
        parts.append(f"algorithm={algorithm}")
    return "Digest " + ", ".join(parts)


def _prime_prusalink_digest(base_url: str) -> dict[str, str]:
    request = urllib.request.Request(f"{base_url}/api/v1/info", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=15):
            return {}
    except urllib.error.HTTPError as error:
        if error.code == HTTPStatus.UNAUTHORIZED:
            header = error.headers.get("WWW-Authenticate", "")
            return _parse_digest_challenge(header)
        raise Failure(
            HTTPStatus.BAD_GATEWAY,
            f"PrusaLink answered {error.code} while priming auth",
        ) from error
    except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
        raise Failure(
            HTTPStatus.SERVICE_UNAVAILABLE, f"PrusaLink is not answering: {error}"
        ) from error


def _prusalink_request(
    base_url: str,
    *,
    method: str,
    uri: str,
    username: str,
    password: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 15,
) -> tuple[int, bytes]:
    challenge = _prime_prusalink_digest(base_url)
    for attempt in range(2):
        req_headers = dict(headers or {})
        if challenge:
            req_headers["Authorization"] = _digest_header(
                challenge,
                username=username,
                password=password,
                method=method,
                uri=uri,
                nc=attempt + 1,
            )
        request = urllib.request.Request(
            f"{base_url}{uri}", data=data, method=method, headers=req_headers
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            if error.code == HTTPStatus.UNAUTHORIZED:
                next_header = error.headers.get("WWW-Authenticate", "")
                if attempt == 0 and next_header.lower().startswith("digest "):
                    next_challenge = _parse_digest_challenge(next_header)
                    if next_challenge.get("stale", "").lower() == "true":
                        challenge = next_challenge
                        continue
                raise Failure(
                    HTTPStatus.UNAUTHORIZED, "PrusaLink refused credentials"
                ) from error
            if error.code == HTTPStatus.FORBIDDEN:
                raise Failure(
                    HTTPStatus.UNAUTHORIZED, "PrusaLink refused credentials"
                ) from error
            if error.code == HTTPStatus.CONFLICT:
                raise Failure(
                    HTTPStatus.CONFLICT, f"file already exists on printer USB: {uri}"
                ) from error
            raise Failure(
                HTTPStatus.BAD_GATEWAY,
                f"PrusaLink answered {error.code} for {uri}",
            ) from error
        except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
            raise Failure(
                HTTPStatus.SERVICE_UNAVAILABLE, f"PrusaLink is not answering: {error}"
            ) from error
    raise Failure(HTTPStatus.UNAUTHORIZED, "PrusaLink refused credentials")


def beeper_request(
    base_url: str, path: str, authorization: str, body: object = None
) -> bytes:
    request = urllib.request.Request(
        base_url + path,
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


def prusalink_info(base_url: str, username: str, password: str) -> dict[str, object]:
    _, raw = _prusalink_request(
        base_url,
        method="GET",
        uri="/api/v1/info",
        username=username,
        password=password,
        timeout=15,
    )
    info: dict[str, object] = json.loads(raw)
    return {
        "serial": info.get("serial"),
        "hostname": info.get("hostname"),
        "nozzle_diameter": info.get("nozzle_diameter"),
    }


def _decode_json_dict(raw: bytes) -> dict[str, object]:
    if not raw.strip():
        return {}
    try:
        parsed: object = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return cast(dict[str, object], parsed) if isinstance(parsed, dict) else {}


def prusalink_upload(
    base_url: str,
    username: str,
    password: str,
    filename: str,
    overwrite: bool,
    payload: bytes,
) -> dict[str, object]:
    encoded_name = urllib.parse.quote(filename, safe="")
    uri = f"/api/v1/files/usb/{encoded_name}"
    _, raw = _prusalink_request(
        base_url,
        method="PUT",
        uri=uri,
        username=username,
        password=password,
        data=payload,
        headers={
            "Content-Type": "application/octet-stream",
            "Content-Length": str(len(payload)),
            "Print-After-Upload": "?0",
            "Overwrite": "?1" if overwrite else "?0",
        },
        timeout=180,
    )
    uploaded = _decode_json_dict(raw)
    # Buddy firmware can answer 201 with an empty body; fetch file metadata to get the 8.3 path.
    if "name" not in uploaded:
        _, meta_raw = _prusalink_request(
            base_url,
            method="GET",
            uri=uri,
            username=username,
            password=password,
            timeout=15,
        )
        uploaded = _decode_json_dict(meta_raw)
    short_name = str(uploaded.get("name") or filename)
    raw_size = uploaded.get("size")
    uploaded_size = raw_size if isinstance(raw_size, int) else len(payload)
    return {
        "name": short_name,
        "display_name": str(uploaded.get("display_name") or filename),
        "path": f"/usb/{short_name}",
        "size": uploaded_size,
    }


def size(image_path: Path) -> tuple[int, int]:
    report = subprocess.run(
        ["/usr/bin/sips", "-g", "pixelWidth", "-g", "pixelHeight", str(image_path)],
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


def validate_gcode_filename(name: object) -> str:
    if not isinstance(name, str) or not GCODE_FILENAME_RE.fullmatch(name):
        raise Failure(
            HTTPStatus.UNPROCESSABLE_ENTITY,
            "filename must be a bare .bgcode or .gcode name using letters, digits, '.', '_' or '-'",
        )
    if ".." in name:
        raise Failure(HTTPStatus.UNPROCESSABLE_ENTITY, "filename may not contain '..'")
    return name


def make_handler(
    *,
    store: TransferStore,
    beeper_url: str = BEEPER,
    prusalink_url: str = PRUSALINK,
) -> type[BaseHTTPRequestHandler]:
    def beeper_image(body: dict[str, object], authorization: str) -> dict[str, object]:
        chat, message, index = (
            str(body["chat"]),
            str(body["message"]),
            int(str(body["index"])),
        )
        found: Message = json.loads(
            beeper_request(
                beeper_url,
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
        original = beeper_request(
            beeper_url,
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

    def beeper_upload_link(
        body: dict[str, object], authorization: str
    ) -> dict[str, object]:
        name = str(body["name"])
        if not name:
            raise Failure(HTTPStatus.UNPROCESSABLE_ENTITY, "name is required")

        def run(length: int, read: Callable[[int], bytes]) -> dict[str, object]:
            payload = _read_exact(read, length)
            uploaded = json.loads(
                beeper_request(
                    beeper_url,
                    "/v1/assets/upload/base64",
                    authorization,
                    {"content": base64.b64encode(payload).decode(), "fileName": name},
                )
            )
            if "uploadID" not in uploaded:
                raise Failure(
                    HTTPStatus.BAD_GATEWAY,
                    f"Beeper refused the file: {uploaded.get('error')}",
                )
            return {"upload_id": uploaded["uploadID"]}

        return {"token": store.issue(run)}

    def prusa_health(_body: dict[str, object], authorization: str) -> dict[str, object]:
        username, password = _basic_credentials(authorization)
        return prusalink_info(prusalink_url, username, password)

    def prusa_upload_link(
        body: dict[str, object], authorization: str
    ) -> dict[str, object]:
        username, password = _basic_credentials(authorization)
        filename = validate_gcode_filename(body.get("filename"))
        overwrite = bool(body.get("overwrite", True))

        def run(length: int, read: Callable[[int], bytes]) -> dict[str, object]:
            payload = _read_exact(read, length)
            return prusalink_upload(
                prusalink_url, username, password, filename, overwrite, payload
            )

        return {"token": store.issue(run)}

    routes: dict[str, Callable[[dict[str, object], str], dict[str, object]]] = {
        "/beeper/images": beeper_image,
        "/beeper/upload-links": beeper_upload_link,
        "/prusa/health": prusa_health,
        "/prusa/upload-links": prusa_upload_link,
    }

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            route = routes.get(self.path)
            if route is None:
                return self.send_error(HTTPStatus.NOT_FOUND)
            raw_length = self.headers["Content-Length"]
            body: dict[str, object] = (
                json.loads(self.rfile.read(int(raw_length)))
                if raw_length and int(raw_length) > 0
                else {}
            )
            authorization = self.headers["Authorization"]
            if not authorization:
                return self.answer(
                    HTTPStatus.UNAUTHORIZED, {"error": "missing credentials"}
                )
            self.respond(lambda: route(body, authorization))

        # Anyone holding a minted token may PUT once, so /transfers/<token> bypasses Cloudflare Access.
        def do_PUT(self) -> None:
            if not self.path.startswith("/transfers/"):
                return self.send_error(HTTPStatus.NOT_FOUND)
            token = self.path.removeprefix("/transfers/")

            def execute() -> dict[str, object]:
                length = _parse_content_length(self.headers["Content-Length"])
                handle = store.consume(token)
                return handle(length, self.rfile.read)

            self.respond(execute)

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

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    handler = make_handler(store=TransferStore())
    ThreadingHTTPServer(("127.0.0.1", args.port), handler).serve_forever()


if __name__ == "__main__":
    main()
