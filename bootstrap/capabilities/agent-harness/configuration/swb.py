"""Render agent-switchboard's shortlist while preserving its other live settings."""

from pathlib import Path
from typing import Any

import tomlkit

WORK_HOST = "ML-DFC6YK6VJQ"
OPUS = "Default; implementation, workhorse, coordinator; best leader of other agents"
ASTRA = (
    "Well-scoped work or second opinion; works best with a settled plan, or for"
    " hunting bugs; native audio and video processing"
)
NEON = (
    "Human-facing, prose, performance; best coherence and readability; great for"
    " performance and optimizations"
)
EXPLORER = "Exploration subagent; digging for answers/explanations"


def _scores(intelligence: int, taste: int, cost: int) -> str:
    return f"intelligence {intelligence}/10, taste {taste}/10, cost {cost}/10"


def _profile(hostname: str, data: dict[str, Any]) -> dict[str, str]:
    if hostname == WORK_HOST:
        wm = data["work_models"]
        return {
            # The local Claude overlay points the bare alias at the gateway's Opus.
            "claude_opus": "opus",
            "codex_explorer": wm["gpt_sol"]["version"],
            "pi_astra": wm["gpt_astra"]["pi_alias"],
            "pi_opus": wm["opus"]["pi_alias"],
            "pi_sol": wm["gpt_sol"]["pi_alias"],
            "astra": _scores(9, 7, 2),
            "workhorse": _scores(8, 8, 4),
            "explorer": _scores(4, 3, 9),
        }
    models = data["models"]
    anthropic, google, openai = models["anthropic"], models["google"], models["openai"]
    return {
        "claude_opus": anthropic["opus"]["agent_harness"]["aliases"]["claude"],
        "codex_explorer": openai["gpt_sol"]["version"],
        "pi_astra": openai["gpt_astra"]["agent_harness"]["aliases"]["pi"],
        "pi_neon": google["gemini_neon"]["agent_harness"]["aliases"]["pi"],
        "pi_opus": anthropic["opus"]["agent_harness"]["aliases"]["pi"],
        "pi_sol": openai["gpt_sol"]["agent_harness"]["aliases"]["pi"],
        "astra": _scores(9, 7, 6),
        "neon": _scores(7, 5, 7),
        "workhorse": _scores(9, 8, 7),
        "explorer": _scores(4, 3, 9),
    }


def _pi(alias: str, effort: str, use: str) -> dict[str, Any]:
    provider, model = alias.split("/", 1)
    return {
        "harness": "pi",
        "provider": provider,
        "model": model,
        "effort": effort,
        "use": use,
    }


def _presets(
    profile: dict[str, str], opus_effort: str, astra_effort: str
) -> list[dict[str, Any]]:
    # swb's picker lists presets in this order, starting from the default.
    neon = (
        [_pi(profile["pi_neon"], "high", f"{NEON} ({profile['neon']})")]
        if "pi_neon" in profile
        else []
    )
    return [
        {
            **_pi(profile["pi_opus"], opus_effort, f"{OPUS} ({profile['workhorse']})"),
            "default": True,
        },
        {
            **_pi(profile["pi_opus"], "medium", "Use for Operator sessions."),
            "operator_default": True,
        },
        _pi(profile["pi_astra"], astra_effort, f"{ASTRA} ({profile['astra']})"),
        *neon,
        _pi(profile["pi_sol"], "high", "Use when pi on GPT Sol is requested."),
        {
            "harness": "claude",
            "model": profile["claude_opus"],
            "effort": "high",
            "use": "Use when Claude Code is requested.",
        },
        {
            "harness": "codex",
            "model": profile["codex_explorer"],
            "effort": "low",
            "use": f"{EXPLORER} ({profile['explorer']})",
        },
    ]


def render(
    *,
    repo: Path,
    home: Path,
    hostname: str,
    data: dict[str, Any],
    secrets: dict[str, str],
) -> dict[str, str]:
    """Return swb's config with the shortlist replaced; malformed live TOML is refused."""
    del repo, secrets
    relative = ".config/agent-switchboard/config.toml"
    target = home / relative
    document = (
        tomlkit.parse(target.read_text()) if target.exists() else tomlkit.document()
    )
    # Appended rather than replaced in place, which would glue the next table to the last preset.
    if "presets" in document:
        del document["presets"]
    document["presets"] = _presets(
        _profile(hostname, data),
        data["models"]["anthropic"]["opus"]["agent_harness"]["effort"],
        data["models"]["openai"]["gpt_astra"]["agent_harness"]["effort"],
    )
    return {relative: tomlkit.dumps(document)}
