"""Tests for declarative Amp remote MCP reconciliation."""

import json
from pathlib import Path
import tempfile
import unittest

import reconcile_amp_mcp


def _write_models(directory: Path, body: str) -> None:
    (directory / "models.yml").write_text(body)


def _server_payload(
    *,
    server_id: str,
    name: str,
    url: str,
    auth_type: str = "oauth",
    enabled: bool = True,
    connected: bool = False,
) -> dict[str, object]:
    return {
        "id": server_id,
        "name": name,
        "url": url,
        "authType": auth_type,
        "enabled": enabled,
        "connected": connected,
        "oauthConnectionURL": f"https://ampcode.com/auth/mcp/{server_id}/oauth",
    }


class TestReconcileAmpMcp(unittest.TestCase):
    def test_add_update_remove_and_preserve_undeclared(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_models(
                root,
                """
amp:
  mcp_servers:
    personal:
      Executor:
        remove: true
    projects:
      thurstonsand/ansiblonomicon:
        Executor:
          url: "https://mcp.executor.sh/mcp"
          auth: oauth
      thurstonsand/prusa:
        Executor:
          url: "https://mcp.executor.sh/mcp?connection=scoped"
          auth: oauth
""",
            )

            calls: list[list[str]] = []

            def fake_runner(args: list[str]) -> str:
                calls.append(args)
                if args[:3] == ["mcp", "remote", "list"]:
                    if "--personal" in args:
                        return json.dumps(
                            {
                                "servers": [
                                    _server_payload(
                                        server_id="pers-1",
                                        name="Executor",
                                        url="https://mcp.executor.sh/mcp",
                                        connected=True,
                                    )
                                ]
                            }
                        )
                    if "thurstonsand/ansiblonomicon" in args:
                        return json.dumps(
                            {
                                "servers": [
                                    _server_payload(
                                        server_id="ansi-1",
                                        name="Executor",
                                        url="https://mcp.executor.sh/old",
                                        connected=True,
                                    )
                                ]
                            }
                        )
                    if "thurstonsand/prusa" in args:
                        return json.dumps(
                            {
                                "servers": [
                                    _server_payload(
                                        server_id="nurb-1",
                                        name="nurb",
                                        url="https://nurb.thurstons.house/mcp",
                                        auth_type="bearer",
                                        connected=True,
                                    )
                                ]
                            }
                        )
                if args[:3] == ["mcp", "remote", "remove"]:
                    return json.dumps({"action": "delete-server"})
                if args[:3] == ["mcp", "remote", "update"]:
                    return json.dumps(
                        {
                            "server": _server_payload(
                                server_id="ansi-1",
                                name="Executor",
                                url="https://mcp.executor.sh/mcp",
                                connected=True,
                            )
                        }
                    )
                if args[:3] == ["mcp", "remote", "add"]:
                    return json.dumps(
                        {
                            "server": _server_payload(
                                server_id="prusa-1",
                                name="Executor",
                                url="https://mcp.executor.sh/mcp?connection=scoped",
                                connected=False,
                            )
                        }
                    )
                raise AssertionError(f"Unexpected call: {args}")

            messages = reconcile_amp_mcp.reconcile(root, runner=fake_runner)

            self.assertEqual(
                messages,
                [
                    "[personal] removed Executor (pers-1)",
                    "[project:thurstonsand/ansiblonomicon] updated Executor (ansi-1)",
                    "[project:thurstonsand/prusa] added Executor (prusa-1) — sign in: https://ampcode.com/auth/mcp/prusa-1/oauth",
                ],
            )
            # Undeclared `nurb` must never be removed.
            self.assertFalse(any("nurb-1" in call for call in calls))

    def test_idempotent_noop_and_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_models(
                root,
                """
amp:
  mcp_servers:
    personal:
      Executor:
        remove: true
    projects:
      thurstonsand/ansiblonomicon:
        Executor:
          url: "https://mcp.executor.sh/mcp"
          auth: oauth
      thurstonsand/prusa:
        Executor:
          url: "https://mcp.executor.sh/mcp?connection=scoped"
          auth: oauth
""",
            )
            calls: list[list[str]] = []

            def fake_runner(args: list[str]) -> str:
                calls.append(args)
                assert args[:3] == ["mcp", "remote", "list"], (
                    f"Unexpected mutation: {args}"
                )
                if "--personal" in args:
                    return json.dumps({"servers": []})
                if "thurstonsand/ansiblonomicon" in args:
                    return json.dumps(
                        {
                            "servers": [
                                _server_payload(
                                    server_id="ansi-1",
                                    name="Executor",
                                    url="https://mcp.executor.sh/mcp",
                                    connected=True,
                                )
                            ]
                        }
                    )
                return json.dumps({"servers": []})

            messages = reconcile_amp_mcp.reconcile(
                root, dry_run=True, runner=fake_runner
            )
            self.assertEqual(
                messages,
                [
                    "[project:thurstonsand/prusa] would add Executor (oauth) -> https://mcp.executor.sh/mcp?connection=scoped"
                ],
            )
            self.assertEqual(len(calls), 3)

    def test_rejects_invalid_declaration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_models(
                root,
                """
amp:
  mcp_servers:
    personal:
      Executor:
        remove: true
        url: "https://mcp.executor.sh/mcp"
""",
            )
            with self.assertRaises(ValueError):
                reconcile_amp_mcp.load_desired(root)


if __name__ == "__main__":
    unittest.main()
