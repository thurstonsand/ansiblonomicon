"""Exercise the session hooks through their JSON stdin/stdout protocols."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

HOOK = (
    Path(__file__).parent
    / "configuration/assets/pi/extensions/agents-context/session-start.ts"
)


class TestAgentsContext(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "project"
        self.cwd = self.root / "subdir"
        self.cwd.mkdir(parents=True)
        (self.root / ".git").mkdir()
        (self.root / "AGENTS.md").write_text("@guide.md")
        (self.root / "guide.md").write_text("project guide\n@AGENTS.md")
        (self.root / "AGENTS.local.md").write_text("local guidance")
        (self.cwd / "AGENTS.md").write_text("@nested.md")
        (self.cwd / "nested.md").write_text("nested guidance")

    def run_hook(self, **event: str) -> str:
        return subprocess.check_output(
            ["bun", "--no-install", "--no-env-file", str(HOOK)],
            input=json.dumps({"cwd": str(self.cwd), **event}),
            text=True,
        )

    def test_codex_override_after_compaction(self) -> None:
        (self.root / "AGENTS.override.md").write_text("@replacement.md")
        (self.root / "replacement.md").write_text("replacement guide")
        result = self.run_hook(hook_event_name="SessionStart", source="compact")
        text = json.loads(result)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("replacement guide", text)
        self.assertNotIn("project guide", text)
        self.assertIn("local guidance", text)
        self.assertIn("nested guidance", text)

    def test_antigravity_cycle_and_project_boundary(self) -> None:
        outside = self.root.parent / "outside.md"
        outside.write_text("private sibling")
        (self.cwd / "link.md").symlink_to(outside)
        (self.cwd / "nested.md").write_text("nested guidance\n@link.md")
        result = self.run_hook(hookEventName="SessionStart")
        text = json.loads(result)["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertEqual(text.count("project guide"), 1)
        self.assertIn("nested guidance", text)
        self.assertNotIn("private sibling", text)
