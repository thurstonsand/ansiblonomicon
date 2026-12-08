"""Render Codex configuration while preserving Codex-owned TOML state."""

from __future__ import annotations

from collections.abc import MutableMapping
from pathlib import Path
from typing import Any, cast

import librarian
import marketplace_plugins
import tomlkit
from tomlkit.items import AoT, Table

WORK_HOST = "ML-DFC6YK6VJQ"
OMARCHY_HOST = "no9-type-s"
type Container = MutableMapping[str, object]


def _merge(base: Container, overlay: Container) -> None:
    for key, value in overlay.items():
        current = base.get(key)
        if isinstance(current, Table) and isinstance(value, Table):
            _merge(cast(Container, current), cast(Container, value))
        else:
            base[key] = value


def _declared(*, model: str, is_work: bool, tui_theme: str) -> dict[str, Any]:
    declared: dict[str, Any] = {
        "model_reasoning_effort": "medium",
        "model_reasoning_summary": "auto",
        "suppress_unstable_features_warning": True,
    }
    if not is_work:
        declared |= {
            "model": model,
            # The app labels exactly this triple as its "Full access" permission mode.
            "approval_policy": "never",
            "approvals_reviewer": "user",
            "sandbox_mode": "danger-full-access",
        }
    features = {
        "hooks": True,
        "prevent_idle_sleep": True,
        "memories": True,
        "default_mode_request_user_input": True,
    }
    if not is_work:
        features["artifact"] = True
    declared["features"] = features
    declared["tui"] = {
        "theme": tui_theme,
        "status_line": [
            "context-remaining",
            "model-with-reasoning",
            "project-root",
            "git-branch",
        ],
    }
    if not is_work:
        declared["projects"] = {"/": {"trust_level": "trusted"}}
    declared["desktop"] = {
        "followUpQueueMode": "steer",
        "mac-menu-bar-enabled": False,
        "preventSleepWhileRunning": True,
        "hotkey-window-projectless-default-enabled": True,
        "appearanceLightCodeThemeId": "vercel",
        "appearanceDarkCodeThemeId": "vercel",
        "usePointerCursors": True,
        # The account's synced copy of the custom 2B pet; the app rewrites custom:2b to it at launch.
        "selected-avatar-id": "pet_6abe6b9a609c819186d28bc75fcdeaea",
        "open-local-url-in-target-preference": "in-app-browser",
        "git-always-force-push": True,
        "dock-icon-preference": "app-default",
        "open-in-target-preferences": {"global": "zed"},
    }
    return declared


def render(
    *,
    repo: Path,
    home: Path,
    hostname: str,
    data: dict[str, Any],
    secrets: dict[str, str],
) -> dict[str, str]:
    """Return HOME-relative Codex files; malformed live TOML is refused."""
    del secrets
    models = data.get("models")
    if not isinstance(models, dict):
        raise ValueError("data.models must contain the canonical model mapping")
    models = cast(dict[str, Any], models)
    # On Omarchy, the theme-set hook owns the TUI theme file and the desktop chrome tables.
    chrome_path = None
    if hostname == OMARCHY_HOST:
        tui_theme = "omarchy"
    else:
        background_path = home / ".terminal-bg"
        background = (
            background_path.read_text().strip() if background_path.exists() else "dark"
        )
        tui_theme = {"dark": "city-ruins", "light": "copied-city"}[background]
        chrome_path = (
            repo / "bootstrap/capabilities/terminal-theme/city-ruins/codex-chrome.toml"
        )
    overlay = cast(Container, tomlkit.document())
    overlay.update(
        _declared(
            model=models["openai"]["gpt_astra"]["version"],
            is_work=hostname == WORK_HOST,
            tui_theme=tui_theme,
        )
    )
    if chrome_path is not None:
        _merge(overlay, cast(Container, tomlkit.parse(chrome_path.read_text())))
    plugins = marketplace_plugins.declared(data, "codex")
    if plugins:
        overlay["plugins"] = {plugin_id: {"enabled": True} for plugin_id in plugins}
    target = home / ".codex/config.toml"
    if target.exists():
        merged = cast(Container, tomlkit.parse(target.read_text()))
        live_model = merged.get("model")
        _merge(merged, overlay)
        # Replaced rather than merged, so flags Codex retires and /experimental toggles do not pile up.
        merged["features"] = overlay["features"]
        if isinstance(live_model, str):
            merged["model"] = live_model
    else:
        merged = overlay
    hooks = cast(dict[str, Any], merged.setdefault("hooks", tomlkit.table()))
    retired_hook_commands = {"python3 ~/.codex/hooks/no-chat-comments.py"}
    for event_groups in hooks.values():
        if isinstance(event_groups, AoT):
            for index in range(len(event_groups) - 1, -1, -1):
                group = cast(dict[str, Any], event_groups[index])
                entries = cast(list[dict[str, Any]], group.get("hooks", []))
                if (
                    len(entries) == 1
                    and entries[0].get("command") in retired_hook_commands
                ):
                    del event_groups[index]
    for event, matcher, command in (
        ("PreToolUse", "^Bash$", "python3 ~/.codex/hooks/command-timing.py codex"),
        ("PostToolUse", "^Bash$", "python3 ~/.codex/hooks/command-timing.py codex"),
    ):
        groups = hooks.setdefault(event, tomlkit.aot())
        handler = {"type": "command", "command": command, "timeout": 5}
        for group in groups:
            if len(group["hooks"]) == 1 and group["hooks"][0].get("command") == command:
                group["matcher"] = matcher
                group["hooks"][0].update(handler)
                break
        else:
            groups.append({"matcher": matcher, "hooks": [handler]})
    # A Codex role cannot switch provider, so its oracle runs on an OpenAI model.
    oracle = tomlkit.parse(
        (repo / "agents/project-management/agents/oracle.toml").read_text()
    )
    oracle["model"] = (
        data["work_models"]["gpt_astra"]["version"]
        if hostname == WORK_HOST
        else models["openai"]["gpt_astra"]["version"]
    )
    reviewer = tomlkit.parse(
        (repo / "agents/project-management/agents/code-review.toml").read_text()
    )
    reviewer["model"] = (
        data["work_models"]["gpt_astra"]["version"]
        if hostname == WORK_HOST
        else models["openai"]["gpt_astra"]["version"]
    )
    return {
        ".codex/config.toml": tomlkit.dumps(merged),
        ".codex/agents/oracle.toml": tomlkit.dumps(oracle),
        ".codex/agents/code-review.toml": tomlkit.dumps(reviewer),
        **librarian.codex_setup(
            home,
            librarian.cli(home, hostname),
            None
            if hostname == WORK_HOST
            else {
                "model": models["openai"]["gpt_sol"]["version"],
                "reasoningEffort": "low",
            },
        ),
    }
