"""Check that declared Amp account settings render as manage_amp values."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from render_amp_settings import render

MODELS = """
models:
  anthropic:
    opus:
      agent_harness: {aliases: {amp: anthropic/opus-test}}
  openai:
    sol:
      agent_harness: {aliases: {amp: openai/sol-test}}
amp:
  account:
    default: {model: anthropic.opus, effort: high}
    top_models: [%s]
    puck_speed: fast
    puck_instructions: puck.md
"""


class AmpSettingsTest(unittest.TestCase):
    def render(self, top_models: str) -> dict[str, str]:
        with tempfile.TemporaryDirectory() as temporary:
            capability = Path(temporary)
            (capability / "models.yml").write_text(MODELS % top_models)
            (capability / "puck.md").write_text("Be brief.\n")
            return render(capability, "# Guidance")

    def test_default_tier_drives_start_model_and_puck_pins(self) -> None:
        settings = self.render("openai.sol, anthropic.opus")
        self.assertEqual(
            {
                **settings,
                "mode_model_overrides": json.loads(settings["mode_model_overrides"]),
            },
            {
                "global_agent_guidance": "# Guidance",
                "puck_instructions": "Be brief.\n",
                "puck_speed": "fast",
                "model_picker_auto": "anthropic/opus-test",
                "model_picker_pins": "openai/sol-test,anthropic/opus-test",
                "mode_model_overrides": {
                    "puck": {
                        "main": {"model": "anthropic/opus-test", "effort": "high"}
                    },
                    "project-puck": {
                        "main": {"model": "anthropic/opus-test", "effort": "high"}
                    },
                },
            },
        )

    def test_duplicate_top_models_fail(self) -> None:
        with self.assertRaisesRegex(ValueError, "unique top_models"):
            self.render("openai.sol, openai.sol")


if __name__ == "__main__":
    unittest.main()
