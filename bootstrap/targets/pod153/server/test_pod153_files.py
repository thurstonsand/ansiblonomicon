"""Behavioral tests for pod153_files presigned transfer bridge."""

from __future__ import annotations

import base64
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import re
import threading
import unittest
import urllib.error
import urllib.request

import pod153_files


def _start_server(
    handler_cls: type[BaseHTTPRequestHandler],
) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    return server, f"http://{host}:{port}"


def _http_json(
    url: str,
    *,
    method: str,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
) -> tuple[int, dict[str, object]]:
    req = urllib.request.Request(url, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as err:
        body = err.read()
        err.close()
        return err.code, json.loads(body)


class TestPod153Files(unittest.TestCase):
    def setUp(self) -> None:
        self.beeper_uploads: list[dict[str, object]] = []
        self.prusa_uploads: list[dict[str, object]] = []
        self.prusa_put_attempts = 0
        self.prusa_empty_201 = False
        self.prusa_realm = "Printer API"
        self.prusa_nonce = "testnonce123"
        self.prusa_user = "maker"
        self.prusa_pass = "testpass"

        test_case = self

        class MockBeeper(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                del format, args

            def do_POST(self) -> None:
                if self.headers["Authorization"] != "Bearer beeper-secret":
                    self.send_response(HTTPStatus.UNAUTHORIZED)
                    self.end_headers()
                    return
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                test_case.beeper_uploads.append(body)
                resp = json.dumps({"uploadID": "upl_123"}).encode()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

        def digest_ok(method: str, path: str, auth_header: str | None) -> bool:
            if not auth_header or not auth_header.startswith("Digest "):
                return False
            parsed = {
                k: v1 or v2
                for k, v1, v2 in re.findall(
                    r'(\w+)=(?:"([^"]*)"|([^\s,]+))', auth_header
                )
            }
            if (
                parsed.get("username") != test_case.prusa_user
                or parsed.get("nonce") != test_case.prusa_nonce
            ):
                return False
            ha1 = hashlib.md5(
                f"{test_case.prusa_user}:{test_case.prusa_realm}:{test_case.prusa_pass}".encode()
            ).hexdigest()
            ha2 = hashlib.md5(f"{method}:{path}".encode()).hexdigest()
            if parsed.get("qop"):
                expected = hashlib.md5(
                    f"{ha1}:{test_case.prusa_nonce}:{parsed['nc']}:{parsed['cnonce']}:{parsed['qop']}:{ha2}".encode()
                ).hexdigest()
            else:
                expected = hashlib.md5(
                    f"{ha1}:{test_case.prusa_nonce}:{ha2}".encode()
                ).hexdigest()
            return parsed.get("response") == expected

        class MockPrusaLink(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                del format, args

            def _challenge(self) -> None:
                self.send_response(HTTPStatus.UNAUTHORIZED)
                self.send_header(
                    "WWW-Authenticate",
                    f'Digest realm="{test_case.prusa_realm}", qop="auth", nonce="{test_case.prusa_nonce}"',
                )
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_GET(self) -> None:
                if not digest_ok("GET", self.path, self.headers.get("Authorization")):
                    return self._challenge()
                if self.path == "/api/v1/info":
                    payload_obj: dict[str, object] = {
                        "serial": "15715-TEST",
                        "hostname": "prusa-core-one",
                        "nozzle_diameter": 0.4,
                    }
                else:
                    last = test_case.prusa_uploads[-1]
                    last_bytes = last["payload"]
                    assert isinstance(last_bytes, bytes)
                    payload_obj = {
                        "name": "EMPTY_~1.BGC",
                        "display_name": self.path.rsplit("/", 1)[-1],
                        "size": len(last_bytes),
                    }
                resp = json.dumps(payload_obj).encode()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

            def do_PUT(self) -> None:
                test_case.prusa_put_attempts += 1
                # Mirror Buddy nhttp: reject unauthenticated PUT without draining the body.
                if not digest_ok("PUT", self.path, self.headers.get("Authorization")):
                    return self._challenge()
                length = int(self.headers.get("Content-Length", "0"))
                payload = self.rfile.read(length) if length else b""
                test_case.prusa_uploads.append(
                    {
                        "path": self.path,
                        "payload": payload,
                        "print_after_upload": self.headers.get("Print-After-Upload"),
                        "overwrite": self.headers.get("Overwrite"),
                    }
                )
                if test_case.prusa_empty_201:
                    self.send_response(HTTPStatus.CREATED)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                resp = json.dumps(
                    {
                        "name": "TEST_1~1.BGC",
                        "display_name": self.path.rsplit("/", 1)[-1],
                        "size": len(payload),
                    }
                ).encode()
                self.send_response(HTTPStatus.CREATED)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

        self.beeper_server, self.beeper_url = _start_server(MockBeeper)
        self.prusa_server, self.prusa_url = _start_server(MockPrusaLink)
        self.store = pod153_files.TransferStore(ttl_seconds=60)
        handler = pod153_files.make_handler(
            store=self.store,
            beeper_url=self.beeper_url,
            prusalink_url=self.prusa_url,
        )
        self.bridge_server, self.bridge_url = _start_server(handler)

    def tearDown(self) -> None:
        self.bridge_server.shutdown()
        self.bridge_server.server_close()
        self.beeper_server.shutdown()
        self.beeper_server.server_close()
        self.prusa_server.shutdown()
        self.prusa_server.server_close()

    def _basic(self, user: str, password: str) -> str:
        raw = base64.b64encode(f"{user}:{password}".encode()).decode()
        return f"Basic {raw}"

    def test_beeper_presigned_upload_one_use(self) -> None:
        status, body = _http_json(
            f"{self.bridge_url}/beeper/upload-links",
            method="POST",
            headers={
                "Authorization": "Bearer beeper-secret",
                "Content-Type": "application/json",
            },
            data=json.dumps({"name": "note.txt"}).encode(),
        )
        self.assertEqual(status, 200)
        token = str(body["token"])
        self.assertEqual(len(token), 43)

        status, uploaded = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            data=b"hello beeper",
        )
        self.assertEqual(status, 200)
        self.assertEqual(uploaded, {"upload_id": "upl_123"})
        self.assertEqual(
            self.beeper_uploads,
            [
                {
                    "content": base64.b64encode(b"hello beeper").decode(),
                    "fileName": "note.txt",
                }
            ],
        )

        status, again = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            data=b"hello again",
        )
        self.assertEqual(status, 404)
        self.assertIn("no such upload link", str(again["error"]))

    def test_prusa_health_accepts_valid_and_rejects_bad_credentials(self) -> None:
        status, ok = _http_json(
            f"{self.bridge_url}/prusa/health",
            method="POST",
            headers={"Authorization": self._basic(self.prusa_user, self.prusa_pass)},
            data=b"{}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(
            ok,
            {
                "serial": "15715-TEST",
                "hostname": "prusa-core-one",
                "nozzle_diameter": 0.4,
            },
        )

        status, bad = _http_json(
            f"{self.bridge_url}/prusa/health",
            method="POST",
            headers={"Authorization": self._basic(self.prusa_user, "wrong")},
            data=b"{}",
        )
        self.assertEqual(status, 401)
        self.assertIn("refused", str(bad["error"]))

    def test_prusa_presigned_gcode_upload_sends_body_once_and_never_autoprints(
        self,
    ) -> None:
        status, body = _http_json(
            f"{self.bridge_url}/prusa/upload-links",
            method="POST",
            headers={
                "Authorization": self._basic(self.prusa_user, self.prusa_pass),
                "Content-Type": "application/json",
            },
            data=json.dumps(
                {"filename": "test_part.bgcode", "overwrite": False}
            ).encode(),
        )
        self.assertEqual(status, 200)
        token = str(body["token"])
        self.assertEqual(len(token), 43)

        status, uploaded = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            data=b"GCDEbinarygcode",
        )
        self.assertEqual(status, 200)
        self.assertEqual(self.prusa_put_attempts, 1)
        self.assertEqual(
            uploaded,
            {
                "name": "TEST_1~1.BGC",
                "display_name": "test_part.bgcode",
                "path": "/usb/TEST_1~1.BGC",
                "size": 15,
            },
        )
        self.assertEqual(
            self.prusa_uploads,
            [
                {
                    "path": "/api/v1/files/usb/test_part.bgcode",
                    "payload": b"GCDEbinarygcode",
                    "print_after_upload": "?0",
                    "overwrite": "?0",
                }
            ],
        )

    def test_prusa_empty_201_body_falls_back_to_metadata_lookup(self) -> None:
        self.prusa_empty_201 = True
        status, body = _http_json(
            f"{self.bridge_url}/prusa/upload-links",
            method="POST",
            headers={
                "Authorization": self._basic(self.prusa_user, self.prusa_pass),
                "Content-Type": "application/json",
            },
            data=json.dumps({"filename": "empty_reply.bgcode"}).encode(),
        )
        self.assertEqual(status, 200)
        token = str(body["token"])

        status, uploaded = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            data=b"GCDEpayload",
        )
        self.assertEqual(status, 200)
        self.assertEqual(self.prusa_put_attempts, 1)
        self.assertEqual(
            uploaded,
            {
                "name": "EMPTY_~1.BGC",
                "display_name": "empty_reply.bgcode",
                "path": "/usb/EMPTY_~1.BGC",
                "size": 11,
            },
        )

    def test_bad_content_length_does_not_burn_token(self) -> None:
        status, body = _http_json(
            f"{self.bridge_url}/beeper/upload-links",
            method="POST",
            headers={
                "Authorization": "Bearer beeper-secret",
                "Content-Type": "application/json",
            },
            data=json.dumps({"name": "keep.txt"}).encode(),
        )
        self.assertEqual(status, 200)
        token = str(body["token"])

        # Oversized Content-Length should return 413 without consuming the token.
        status, oversized = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            headers={"Content-Length": str(pod153_files.MAX_UPLOAD_BYTES + 1)},
            data=b"",
        )
        self.assertEqual(status, 413)
        self.assertIn("MiB", str(oversized["error"]))

        # Token must still work on the subsequent valid upload.
        status, uploaded = _http_json(
            f"{self.bridge_url}/transfers/{token}",
            method="PUT",
            data=b"still valid",
        )
        self.assertEqual(status, 200)
        self.assertEqual(uploaded, {"upload_id": "upl_123"})

    def test_prusa_rejects_invalid_filenames(self) -> None:
        for bad_name in (
            "../escape.bgcode",
            "sub/part.bgcode",
            "notes.txt",
            ".hidden.gcode",
        ):
            status, body = _http_json(
                f"{self.bridge_url}/prusa/upload-links",
                method="POST",
                headers={
                    "Authorization": self._basic(self.prusa_user, self.prusa_pass),
                    "Content-Type": "application/json",
                },
                data=json.dumps({"filename": bad_name}).encode(),
            )
            self.assertEqual(status, 422, f"expected 422 for {bad_name!r}, got {body}")

    def test_expired_token_is_rejected(self) -> None:
        expired_store = pod153_files.TransferStore(ttl_seconds=-1)
        token = expired_store.issue(lambda _n, _r: {"ok": True})
        with self.assertRaises(pod153_files.Failure) as ctx:
            expired_store.consume(token)
        self.assertEqual(ctx.exception.status, 404)


if __name__ == "__main__":
    unittest.main()
