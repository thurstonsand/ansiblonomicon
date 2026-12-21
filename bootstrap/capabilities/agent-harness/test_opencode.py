"""OpenCode's catalogue and configuration contracts, without live host state."""

import json
from pathlib import Path
import tempfile
from typing import Any
import unittest

import catalogue
from configuration import opencode
import yaml

REPO = Path(__file__).resolve().parents[3]
CONFIG = ".config/opencode/opencode.json"


class TestOpenCode(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_shared_plugin(self) -> None:
        for profile, hostname in [("omarchy", "no9-type-s"), ("pod153", "pod153")]:
            sources = catalogue.declarations(REPO, self.home, profile, hostname)[3]
            files = catalogue.render_files(
                REPO,
                self.home,
                self.home / "cache",
                profile,
                hostname,
                sources_override=[
                    source
                    for source in sources
                    if source.get("local") == str(REPO / "agents/project-management")
                ],
            )
            root = self.home / ".config/opencode"
            self.assertIn(self.home / ".claude/skills/code-review/SKILL.md", files)
            if profile == "pod153":
                self.assertFalse(any(path.is_relative_to(root) for path in files))
                continue
            self.assertNotIn(root / "skills/code-review/SKILL.md", files)
            for name, model in (
                ("oracle", "claude-agent/fable#xhigh"),
                ("code-review", "openai/gpt-6.3-astra#high"),
            ):
                agent = files[root / f"agents/{name}.md"][0].decode()
                _, header, body = agent.split("---\n", 2)
                source = REPO / f"agents/project-management/agents/{name}.md"
                _, original, instructions = source.read_text().split("---\n", 2)
                self.assertEqual(body, instructions)
                self.assertEqual(
                    yaml.safe_load(header),
                    {
                        "mode": "subagent",
                        "model": model,
                        "description": yaml.safe_load(original)["description"],
                    },
                )

    def render(self, data: dict[str, Any]) -> dict[str, str]:
        aliases = {"agent_harness": {"aliases": {"opencode": "openai/sol"}}}
        return opencode.render(
            repo=REPO,
            home=self.home,
            hostname="no9-type-s",
            data={
                "models": {"openai": {"sol": aliases}},
                "opencode": {
                    "agents": {"explore": {"model": "openai.sol", "effort": "low"}}
                },
                **data,
            },
            secrets={},
        )

    def test_merge_and_retire_servers(self) -> None:
        target = self.home / CONFIG
        target.parent.mkdir(parents=True)
        original = {
            "model": "user/model",
            "mcp": {"servers": {"mine": {"type": "local", "command": ["mine"]}}},
            "agents": {
                "explore": {"model": "old/model", "description": "mine"},
                "custom": {"model": "user/model"},
            },
        }
        target.write_text(json.dumps(original))
        data: dict[str, Any] = {
            "mcp_servers": [
                {
                    "name": "local",
                    "command": "demo",
                    "args": ["serve"],
                    "env": {"KEY": "${TOKEN}"},
                },
                {
                    "name": "remote",
                    "transport": "http",
                    "url": "https://example.org",
                    "bearer_token_env_var": "TOKEN",
                    "tool_timeout_sec": 12,
                    "harnesses": ["opencode"],
                },
                {"name": "other", "command": "skip", "harnesses": ["pi"]},
            ]
        }
        rendered = self.render(data)[CONFIG]
        servers = json.loads(rendered)["mcp"]["servers"]
        self.assertNotIn("other", servers)
        self.assertEqual(
            servers["local"],
            {
                "type": "local",
                "command": ["demo", "serve"],
                "environment": {"KEY": "{env:TOKEN}"},
            },
        )
        self.assertEqual(
            servers["remote"],
            {
                "type": "remote",
                "url": "https://example.org",
                "headers": {"Authorization": "Bearer {env:TOKEN}"},
                "timeout": {"execution": 12000},
            },
        )
        target.write_text(rendered)
        self.assertEqual(self.render(data)[CONFIG], rendered)
        retired = self.render(
            {"mcp_servers": [], "opencode_owned": {"local", "remote"}}
        )
        self.assertEqual(
            json.loads(retired[CONFIG]),
            {
                **original,
                "agents": {
                    "explore": {"model": "openai/sol#low", "description": "mine"},
                    "custom": {"model": "user/model"},
                },
            },
        )

    def test_rejects_malformed_servers(self) -> None:
        target = self.home / CONFIG
        target.parent.mkdir(parents=True)
        target.write_text('{"mcp": {"servers": []}}')
        with self.assertRaises(ValueError):
            self.render({"mcp_servers": [{"name": "demo", "command": "demo"}]})
