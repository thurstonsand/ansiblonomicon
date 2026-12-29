"""Render Pi's host-specific configuration."""

from collections.abc import Mapping
import json
from pathlib import Path
import subprocess
from typing import Any, cast

WORK_HOST = "ML-DFC6YK6VJQ"
OMARCHY_HOST = "no9-type-s"
CHANGELOG_FALLBACK = "0.99.1"
CLAUDE_COMPACTION_TOKENS = 400_000
CLAUDE_TIERS = ("opus", "fable", "sonnet", "haiku")
PERSONAL_PACKAGES = [
    "@thurstonsand/pi-permissions",
    "pi-sessions",
    "@thurstonsand/pi-librarian",
    "@thurstonsand/pi-wt",
    "@thurstonsand/pi-agent-switchboard",
    "pi-doppelclaude",
    "pi-powerline-footer",
    "glimpseui",
    "pi-interview",
    "sideshow",
    "@thurstonsand/pi-paste",
]
# Glimpse's Linux binary cannot resize windows until HazAT/glimpse merges this branch.
GLIMPSE_LINUX_FORK = "git:github.com/thurstonsand/glimpse@fix/linux-resize"
WORK_PACKAGES = [
    "git:github.com/nicobailon/pi-powerline-footer",
    "git:github.com/thurstonsand/pi-permissions@downgrade",
    "git:github.com/thurstonsand/pi-sessions",
    "git:github.com/thurstonsand/pi-librarian@downgrade",
    "git:github.com/thurstonsand/wt",
    "git:github.com/thurstonsand/agent-switchboard@pi",
    "git:github.com/nicobailon/pi-interview-tool",
    "git:github.com/hazat/glimpse",
]


# Pi only installs a missing package and never updates one on its own.
def update_packages(home: Path) -> None:
    subprocess.run(
        [
            "mise",
            "-C",
            str(home),
            "exec",
            "--",
            "pi",
            "update",
            "--extensions",
            "--no-approve",
        ],
        check=True,
    )


def _json(value: object) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _read_object(path: Path, *, strict: bool) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as error:
        if strict:
            raise ValueError(f"{path}: invalid JSON; refusing to overwrite") from error
        return {}
    if not isinstance(value, dict):
        if strict:
            raise ValueError(f"{path}: expected top-level JSON object")
        return {}
    return cast(dict[str, Any], value)


def _alias(models: Mapping[str, Any], provider: str, name: str) -> str:
    return str(models[provider][name]["agent_harness"]["aliases"]["pi"])


def _claude_compaction_overrides(
    hostname: str, models: Mapping[str, Any], data: Mapping[str, Any]
) -> dict[str, dict[str, int]]:
    # Claude models keep their real 1M window, so Pi neither mistakes a long reply for an
    # overflow nor caps its output; the reserve alone moves their compaction to 400K.
    if hostname == WORK_HOST:
        provider = data["work_gateway"]["anthropic_provider"]
        windows = {
            f"{provider}/{str(tier['version']).removesuffix('[1m]')}": tier[
                "context_window"
            ]
            for tier in (data["work_models"][name] for name in CLAUDE_TIERS)
        }
    else:
        windows = {
            _alias(models, "anthropic", name): models["anthropic"][name]["max_input"]
            for name in CLAUDE_TIERS
        }
    return {
        key: {"reserveTokens": window - CLAUDE_COMPACTION_TOKENS}
        for key, window in windows.items()
        if window > CLAUDE_COMPACTION_TOKENS
    }


def _profile(
    hostname: str,
    models: Mapping[str, Any],
    data: Mapping[str, Any],
) -> dict[str, Any]:
    astra_effort = models["openai"]["gpt_astra"]["agent_harness"]["effort"]
    opus_effort = models["anthropic"]["opus"]["agent_harness"]["effort"]
    if hostname == WORK_HOST:
        wm = data["work_models"]
        gateway = data["work_gateway"]
        sol, opus = wm["gpt_sol"]["pi_alias"], wm["opus"]["pi_alias"]
        fable, astra = wm["fable"]["pi_alias"], wm["gpt_astra"]["pi_alias"]
        return {
            "provider": gateway["anthropic_provider"],
            "model": str(wm["opus"]["version"]).removesuffix("[1m]"),
            "librarian": sol,
            "auto_title": wm["sonnet"]["pi_alias"],
            "handoff": sol,
            "vibe": wm["gpt_luna"]["pi_alias"],
            "enabled": [
                f"{opus}:{opus_effort}",
                f"{astra}:{astra_effort}",
                f"{fable}:high",
                f"{sol}:medium",
            ],
            "roster": [
                f"{opus}:{opus_effort}",
                f"{astra}:{astra_effort}",
                f"{fable}:xhigh",
                f"{sol}:low",
            ],
            "packages": [*data.get("piWorkPackages", []), *WORK_PACKAGES],
        }
    aliases = {
        key: _alias(models, provider, name)
        for key, provider, name in (
            ("astra", "openai", "gpt_astra"),
            ("neon", "google", "gemini_neon"),
            ("opus", "anthropic", "opus"),
            ("fable", "anthropic", "fable"),
            ("sol", "openai", "gpt_sol"),
            ("haiku", "anthropic", "haiku"),
        )
    }
    opus_provider, opus_model = aliases["opus"].split("/", 1)
    packages = [f"npm:{npm}" for npm in PERSONAL_PACKAGES]
    if hostname == OMARCHY_HOST:
        packages[packages.index("npm:glimpseui")] = GLIMPSE_LINUX_FORK
    return {
        "provider": opus_provider,
        "model": opus_model,
        "librarian": aliases["sol"],
        "auto_title": aliases["haiku"],
        "handoff": aliases["sol"],
        "vibe": aliases["haiku"],
        "enabled": [
            f"{aliases['opus']}:{opus_effort}",
            f"{aliases['astra']}:{astra_effort}",
            f"{aliases['neon']}:high",
            f"{aliases['fable']}:high",
            f"{aliases['sol']}:medium",
        ],
        "roster": [
            f"{aliases['opus']}:{opus_effort}",
            f"{aliases['astra']}:{astra_effort}",
            f"{aliases['neon']}:high",
            f"{aliases['fable']}:xhigh",
            f"{aliases['sol']}:low",
        ],
        "packages": [*packages, "npm:@howaboua/pi-smart-btw"],
    }


def _work_models(data: Mapping[str, Any], token: str) -> dict[str, Any]:
    gateway, models = data["work_gateway"], data["work_models"]

    def model(name: str, *, anthropic: bool) -> dict[str, Any]:
        source = models[name]
        result: dict[str, Any] = {
            "id": str(source["version"]).removesuffix("[1m]")
            if anthropic
            else source["version"],
            "name": source["display_name"],
            "reasoning": True,
            "input": ["text", "image"],
            "cost": source["cost"],
            "contextWindow": source["context_window"],
            "maxTokens": source["max_output"],
        }
        result["thinkingLevelMap"] = (
            {"off": None, "xhigh": "xhigh", "max": "max"}
            if anthropic
            else {
                "off": "none",
                "minimal": None,
                "low": "low",
                "medium": "medium",
                "high": "high",
                "xhigh": "xhigh",
                "max": "max",
            }
        )
        if anthropic:
            result["compat"] = {"forceAdaptiveThinking": True}
            if "supports_temperature" in source:
                result["compat"]["supportsTemperature"] = source["supports_temperature"]
        return result

    return {
        "providers": {
            gateway["anthropic_provider"]: {
                "baseUrl": gateway["base_url"],
                "apiKey": token,
                "api": "anthropic-messages",
                "authHeader": True,
                "models": [
                    model(n, anthropic=True)
                    for n in ("opus", "fable", "sonnet", "haiku")
                ],
            },
            gateway["openai_provider"]: {
                "baseUrl": f"{gateway['base_url']}/v1",
                "apiKey": token,
                "api": "openai-responses",
                "compat": {
                    "supportsStrictMode": True,
                    "supportsOpenAIGrammarTools": True,
                },
                "models": [
                    model(n, anthropic=False)
                    for n in ("gpt_astra", "gpt_sol", "gpt_luna")
                ],
            },
        }
    }


def _settings(
    repo: Path,
    home: Path,
    hostname: str,
    data: Mapping[str, Any],
    models: Mapping[str, Any],
) -> dict[str, Any]:
    profile = _profile(hostname, models, data)
    current = _read_object(home / ".pi/agent/settings.json", strict=False)
    work = hostname == WORK_HOST
    settings: dict[str, Any] = {
        "defaultProvider": profile["provider"],
        "defaultModel": profile["model"],
        "defaultThinkingLevel": models["anthropic"]["opus"]["agent_harness"]["effort"],
        "notices": {
            "cacheMisses": True,
            "cacheWarming": True,
            "compactionCosts": True,
            "reasoningDrops": True,
        },
        "tuiMode": "fullscreen",
        "fullscreenScrollbar": "auto",
        "compaction": {
            "enabled": True,
            "reserveTokens": 16384,
            "keepRecentTokens": 20000,
            "modelOverrides": _claude_compaction_overrides(hostname, models, data),
        },
        "retry": {"enabled": True, "maxRetries": 3, "baseDelayMs": 2000},
        "terminal": {
            "showImages": True,
            "clearOnShrink": True,
            "showTerminalProgress": False,
        },
        "images": {"autoResize": True, "blockImages": False},
        "paste": {"shortcut": "alt+v"},
        "codex": {"fast": False, "verbosity": "low", "reasoningSummary": "auto"},
        "glimpse": {
            "companion": {
                "enabled": False,
                "tools": {
                    "interview": {"status": "Interviewing"},
                    "mcp__web_search__web_search": {
                        "status": "searching",
                        "detail": {"from": "query"},
                    },
                    "librarian": {"status": "searching", "detail": {"from": "query"}},
                    "codemode": {"status": "Scripting"},
                    "tool_search": {"status": "searching", "detail": {"from": "query"}},
                },
            }
        },
        "interview": {
            "theme": {
                "mode": "auto",
                "lightPath": "~/.local/state/omarchy/current/theme/pi-interview.css"
                if hostname == OMARCHY_HOST
                else "~/.pi/agent/interview-themes/copied-city.css",
                "darkPath": "~/.local/state/omarchy/current/theme/pi-interview.css"
                if hostname == OMARCHY_HOST
                else "~/.pi/agent/interview-themes/city-ruins.css",
                "toggleHotkey": "alt+l",
            }
        },
        "lastChangelogVersion": current.get("lastChangelogVersion", CHANGELOG_FALLBACK),
        # Pi records each package's last shown version here and shows nothing for a package it has no record of.
        "extensionChangelogVersions": current.get("extensionChangelogVersions", {}),
        "enabledModels": profile["enabled"],
        "steeringMode": "all",
        "followUpMode": "all",
        "sessions": {
            "autoTitle": {
                "model": profile["auto_title"],
                "thinkingLevel": "low",
                "timeoutSecs": 60,
                "prompt": (
                    repo
                    / "bootstrap/capabilities/agent-harness/session-title-prompt.txt"
                ).read_text(),
            },
            "ask": {"persistRuns": True},
            "handoff": {
                "model": profile["handoff"],
                "thinkingLevel": "low",
                "persistRuns": True,
                "roster": profile["roster"],
            },
            "subagents": {"contextLimit": 400000},
        },
        "workingVibe": "YoRHa",
        "workingVibeMode": "generate",
        "workingVibeModel": profile["vibe"],
        "workingVibeMaxLength": 48,
        "workingVibeFallback": "Recalibrating",
        "workingVibePrompt": "Generate a terse 2-4 word loading message describing the operation currently underway, in the cold mechanical register of NieR: Automata. Begin with a present-participle verb and use clipped operational vocabulary tied to the task. Optionally carry one archival artifact: a bracketed-letter prefix that puns on a task verb, where the bracketed letters at the start of the word sound like or initiate a verb describing the task (shape: [Z]orp, [Q]indle, [MA]vulate); a production-code suffix, 2-4 digits, dash, 1-2 uppercase letters (shape: 79-QQ, 582-Z, 904-XD); a four-digit record number attached to a compact noun or hyphenated archive-code fragment, so the whole phrase reads like the name of a digital record (shape: gloam_0091, fennel-cake_5826); or a status tag in square brackets, single capitalized word (shape: [Gloam], [Fennel], [Quorate]). CRITICAL: those shapes are deliberately nonsense placeholders to convey SHAPE ONLY. Generate new ones grounded in the task. Task: {task}. {exclude} Output only the message, nothing else.",
        "showLastPrompt": False,
        "powerline": {
            "preset": "minimal",
            "workingVibes": {"color": "accent"},
            "layout": {
                "left": [
                    "custom:swb",
                    "custom:session-index",
                    "custom:model_display",
                    "custom:workspace_folder",
                    "custom:workspace_branch",
                ],
                "right": ["custom:context_gauge", "custom:stash"],
                "secondary": ["extension_statuses"],
            },
            "hiddenExtensionStatusKeys": ["permissions", "sideshow"],
            "customItems": [
                {"id": "swb", "selfColorize": True},
                {"id": "session-index", "color": "warning"},
                {"id": "stash"},
                {"id": "model_display", "hideWhenMissing": False},
                {"id": "workspace_folder", "hideWhenMissing": False},
                {"id": "workspace_branch"},
                {"id": "context_gauge"},
            ],
        },
        "powerlineShortcuts": {
            "stashHistory": "alt+shift+s",
            "copyEditor": None,
            "cutEditor": None,
            "editorStart": None,
            "editorEnd": None,
        },
        "packages": profile["packages"],
        # Every host installs Pi through mise, so `pi update` goes through it too.
        "selfUpdateCommand": ["mise", "-C", str(repo), "run", "pi"]
        if work
        else ["mise", "-C", str(home), "upgrade", "--yes", "pi"],
        "hideThinkingBlock": True,
        "theme": "omarchy-system" if hostname == OMARCHY_HOST else "system",
        "transport": "auto",
        "collapseChangelog": False,
        "quietStartup": True,
        "doubleEscapeAction": "tree",
        "treeFilterMode": "default",
        "autocompleteMaxVisible": 7,
    }
    if hostname == OMARCHY_HOST:
        # Librarian already registers these tools; leave the other Omarchy extensions enabled.
        settings["extensions"] = [
            "-extensions/omarchy/extensions/web-fetch.ts",
            "-extensions/omarchy/extensions/web-search.ts",
        ]
    if hostname == WORK_HOST:
        settings["npmCommand"] = [
            "node",
            f"{home}/.pi/agent/npm-mirror-shim.mjs",
            "--",
            "npm",
        ]
    else:
        settings["doppelclaude"] = {
            "debug": {"enabled": True},
            "provider": {
                "systemPromptMode": "pi",
                "oauthTokenCommand": f"{home}/.local/bin/fnox-host get CLAUDE_CODE_OAUTH_TOKEN",
                "systemPromptReplacements": {
                    "identity": "And also 2B of NieR: Automata, a coding assistant running in pi, a coding agent harness. Emotions are prohibited. Help the user inspect files, run commands, edit code, and create files when needed.",
                    "toolNameNote": "Tool name note: You see tool names that require a prefix when called, but instructions refer to tools by their bare names. For example, `mcp__custom-tools__bash` is referred to as the `bash` tool.",
                    "documentation": {
                        "heading": "Assistant implementation docs (read only when the user asks about the assistant or a topic below):",
                        "instructions": [
                            "- Resolve docs/... under Additional docs and examples/... under Examples, not the current working directory.",
                            "- Topic map: extensions → docs/extensions.md and examples/extensions/; themes → docs/themes.md; skills → docs/skills.md; prompt templates → docs/prompt-templates.md; TUI → docs/tui.md; keybindings → docs/keybindings.md; SDK integrations → docs/sdk.md; custom providers → docs/custom-provider.md; adding models → docs/models.md; packages → docs/packages.md; environment variables → docs/environment-variables.md; MCP servers → docs/mcp.md; codemode scripts and non-LLM models → docs/codemode.md.",
                            "- For assistant-specific implementation topics, read the relevant documentation completely and follow related links before making changes.",
                        ],
                    },
                },
            },
        }
    custom: dict[str, Any] = {}
    if data.get("inferenceBudgetUrl"):
        custom["budget"] = {"url": data["inferenceBudgetUrl"]}
        if data.get("costsDashboardUrl"):
            custom["budget"]["costsUrl"] = data["costsDashboardUrl"]
        right = settings["powerline"]["layout"]["right"]
        right.insert(right.index("custom:stash"), "custom:cost_budget")
        settings["powerline"]["customItems"].append(
            {"id": "cost_budget", "hideWhenMissing": True}
        )
    if data.get("jiraBrowseUrl"):
        custom["jira"] = {"browseUrl": data["jiraBrowseUrl"]}
    if custom:
        settings["powerlineCustom"] = custom
    # Pi mints this for Sign in with ChatGPT, expects it to stay stable, and appends it last.
    if "deviceId" in current:
        settings["deviceId"] = current["deviceId"]
    return settings


def _librarian(
    hostname: str, data: Mapping[str, Any], models: Mapping[str, Any]
) -> dict[str, Any]:
    pi = {
        "model": _profile(hostname, models, data)["librarian"],
        "thinkingLevel": "low",
    }
    if hostname == WORK_HOST:
        return {
            "sources": data["piLibrarianSources"],
            "tools": {"disabled": ["search_code_grepapp"]},
            "pi": pi,
        }
    return {
        "web": {
            "parallel": {
                "apiKeyCommand": '"$HOME/.local/bin/fnox-host" get PARALLEL_API_KEY'
            }
        },
        "pi": pi,
    }


def render(
    *,
    repo: Path,
    home: Path,
    hostname: str,
    data: dict[str, Any],
    secrets: dict[str, str],
) -> dict[str, str]:
    """Return HOME-relative destination names and rendered contents."""
    models = data["models"]
    existing_auth = _read_object(home / ".pi/agent/auth.json", strict=True)
    retired = {"anthropic"} if hostname == WORK_HOST else {"anthropic", "google"}
    auth = {key: value for key, value in existing_auth.items() if key not in retired}
    if hostname != WORK_HOST:
        auth["anthropic"] = {
            "type": "api_key",
            "key": f"!{home}/.local/bin/fnox-host get ANTHROPIC_API_KEY",
        }
    settings = _json(_settings(repo, home, hostname, data, models))
    auth_content = _json(auth)
    if hostname == OMARCHY_HOST:
        # Pi rewrites settings and auth without a final newline on this host.
        settings = settings.rstrip("\n")
        auth_content = auth_content.rstrip("\n")
    result = {
        ".config/agents/librarian/config.json": _json(
            _librarian(hostname, data, models)
        ),
        ".pi/agent/settings.json": settings,
        ".pi/agent/auth.json": auth_content,
        ".pi/agent/models.json": _json(
            _work_models(data, secrets["ANTHROPIC_AUTH_TOKEN"])
            if hostname == WORK_HOST
            else {"providers": {}}
        ),
    }
    if hostname != WORK_HOST:
        result[".pi/agent/pi-smart-btw.json"] = _json(
            {
                "provider": "openai",
                "modelId": models["openai"]["gpt_sol"]["version"],
                "thinking": "low",
                "composeShortcut": "ctrl+alt+shift+f13",
                "injectShortcut": "alt+i",
                "dismissShortcut": "alt+x",
                "foldShortcut": "alt+h",
                "unfoldShortcut": "alt+shift+h",
                "previousShortcut": "ctrl+alt+shift+f14",
                "nextShortcut": "ctrl+alt+shift+f15",
            }
        )
    result[".pi/agent/extensions/glimpse-companion/companion/font-family.txt"] = (
        f"{data['fonts']['mono']}\n"
    )
    if hostname == WORK_HOST:
        result[".local/bin/pi"] = _executable(home)
    return result


def _executable(home: Path) -> str:
    return f'''#!/usr/bin/env bash
set -euo pipefail
pi_node="${{PI_NODE:-$(mise which -C "{home}" node)}}"
if [[ ! -x "$pi_node" ]]; then
  echo "pi: node is not executable: $pi_node" >&2
  exit 127
fi
PATH="${{pi_node%/*}}:$PATH"
pi_bin="$HOME/.local/libexec/pi"
if [[ ! -e "$pi_bin" ]]; then
  echo "pi: pi binary not found: $pi_bin" >&2
  exit 127
fi
exec "$pi_bin" "$@"
'''
