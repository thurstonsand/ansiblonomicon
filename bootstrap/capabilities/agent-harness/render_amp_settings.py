#!/usr/bin/env python3
"""Render the Amp account settings declared in models.yml as manage_amp values."""

import argparse
import json
from pathlib import Path
import sys
from typing import cast

from catalogue import mapping
from delegation_roles import roles
from render_amp_plugins import EFFORTS, text
import yaml

CAPABILITY = Path(__file__).resolve().parent
GUIDANCE_LIMIT = 8000
PUCK_SPEEDS = ("standard", "fast", "plaid")


def alias(models: dict[str, object], tier: str) -> str:
    provider, key = tier.split(".")
    model = mapping(mapping(models[provider])[key])
    return text(mapping(mapping(model["agent_harness"])["aliases"]), "amp")


def render(capability: Path, guidance: str) -> dict[str, str]:
    document = mapping(yaml.safe_load((capability / "models.yml").read_text()))
    models = mapping(document["models"])
    account = mapping(mapping(document["amp"])["account"])
    modes = mapping(account["modes"])
    overrides = {}
    for name in ("puck", "project-puck"):
        mode = mapping(modes[name])
        effort = text(mode, "effort")
        if effort not in EFFORTS:
            raise ValueError(f"Unknown {name} effort {effort!r}")
        overrides[name] = {
            "main": {"model": alias(models, text(mode, "model")), "effort": effort}
        }
    top_models = account["top_models"]
    if not isinstance(top_models, list):
        raise ValueError("Expected top_models to be a list of model tiers")
    pins = [alias(models, str(tier)) for tier in cast(list[object], top_models)]
    if not 1 <= len(pins) <= 8 or len(set(pins)) != len(pins):
        raise ValueError(f"Expected 1 to 8 unique top_models, got {pins}")
    speed = text(account, "puck_speed")
    if speed not in PUCK_SPEEDS:
        raise ValueError(f"Unknown puck_speed {speed!r}")
    if len(guidance) > GUIDANCE_LIMIT:
        raise ValueError(
            f"Amp guidance is {len(guidance)} characters; the limit is {GUIDANCE_LIMIT}"
        )
    puck = (
        "When you start a thread with `create_thread`, I want you to set both `model` "
        "and `effort` by the thread's primary task. My explicit choices override these defaults.\n\n"
    ) + "\n".join(
        f"- {name}: `{alias(models, text(role, 'model'))}`, `{level}` effort."
        for name, role, level in roles(document)
    )
    if len(puck) > GUIDANCE_LIMIT:
        raise ValueError(
            f"Puck instructions are {len(puck)} characters; the limit is {GUIDANCE_LIMIT}"
        )
    return {
        "global_agent_guidance": guidance,
        "puck_instructions": puck,
        "puck_speed": speed,
        "model_picker_auto": alias(models, text(account, "default")),
        "model_picker_pins": ",".join(pins),
        "mode_model_overrides": json.dumps(overrides),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--guidance", type=Path, required=True, help="Rendered global AGENTS.md"
    )
    args = parser.parse_args()
    settings = render(CAPABILITY, args.guidance.read_text().rstrip("\n"))
    print(json.dumps(settings, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        print(f"amp-settings: {error}", file=sys.stderr)
        raise SystemExit(1) from error
