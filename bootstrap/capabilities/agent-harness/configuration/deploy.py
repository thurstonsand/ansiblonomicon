#!/usr/bin/env python3
"""Render agent configuration and deliver it with native mise primitives."""
# pyright: reportUnknownArgumentType=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
from typing import Any, cast

import tomlkit
import yaml

HOST_CONFIGS = {
    "no9-type-s": "bootstrap/targets/no9-type-s/mise.agent-harness.toml",
    "pod153": "bootstrap/targets/pod153/mise.agent-harness.toml",
    "pod042": "bootstrap/targets/pod042/agent-harness/host.toml",
    "ML-DFC6YK6VJQ": "bootstrap/targets/ML-DFC6YK6VJQ/mise.agent-harness.toml",
}
WORK_HOST = "ML-DFC6YK6VJQ"
RENDERERS = {
    "agy": "agy",
    "amp": "amp",
    "claude": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "pi": "pi",
}
# Configures tools that span harnesses, so no harness name selects or validates them.
CROSS_HARNESS_RENDERERS = ["librarian", "swb"]
SECRET_KEYS = {
    "no9-type-s": {"ANTHROPIC_API_KEY"},
    WORK_HOST: {"ANTHROPIC_AUTH_TOKEN"},
    "pod153": {"ANTHROPIC_API_KEY"},
    "pod042": {"ANTHROPIC_API_KEY"},
}
PRIVATE = {
    ".claude/hooks/_config.py",
    ".config/amp/settings.json",
    ".config/opencode/opencode.json",
    ".gemini/antigravity-cli/keybindings.json",
    ".gemini/antigravity-cli/settings.json",
    ".pi/agent/auth.json",
    ".pi/agent/models.json",
    ".codex/config.toml",
}
APP_OWNED_MCP = {
    ".claude.json",
    ".config/opencode/opencode.json",
    ".gemini/config/mcp_config.json",
}
EXECUTABLE = {".local/bin/pi", ".local/bin/librarian"}
MCP_FIELDS = {
    "name",
    "transport",
    "command",
    "args",
    "env",
    "url",
    "headers",
    "bearer_token_env_var",
    "oauth",
    "tool_timeout_sec",
    "description",
    "harnesses",
    "hosts",
    "env_vars",
    "omit_tools_from",
    "supports_parallel_tool_calls",
}
CODEX_MCP_FIELDS = {
    "env_vars",
    "omit_tools_from",
    "supports_parallel_tool_calls",
}
# Claude Code reads these from a plugin's .mcp.json; metadata is informational.
PLUGIN_MCP_FIELDS = {
    "type",
    "command",
    "args",
    "env",
    "url",
    "headers",
    "bearer_token_env_var",
    "oauth",
    "description",
    "metadata",
}


def _mode(relative: str, hostname: str) -> int:
    private = (
        relative in PRIVATE
        or relative == ".claude.json"
        or (hostname == WORK_HOST and relative == ".claude/settings.json")
    )
    return 0o600 if private else 0o755 if relative in EXECUTABLE else 0o644


def _load_module(directory: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, directory / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load renderer {name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(cast(dict[str, Any], result[key]), value)
        else:
            result[key] = value
    return result


def load_data(repo: Path, hostname: str) -> dict[str, Any]:
    defaults = tomllib.loads((Path(__file__).parent / "data.toml").read_text())
    if not isinstance(defaults.get("mcp_servers", []), list):
        raise ValueError("mcp_servers must be a list")
    models = yaml.safe_load(
        (repo / "bootstrap/capabilities/agent-harness/models.yml").read_text()
    )
    if not isinstance(models, dict):
        raise ValueError("agent configuration data sources must be mappings")
    data = _merge(defaults, models)
    data.setdefault("mcp_servers", [])
    local = repo / "bootstrap/capabilities/agent-harness/local" / hostname / "data.toml"
    if local.exists():
        raw = tomllib.loads(local.read_text())
        local_mcp = raw.pop("mcp_servers", None)
        data = _merge(data, raw)
        if local_mcp is not None:
            if not isinstance(local_mcp, list):
                raise ValueError("mcp_servers must be a list")
            data["mcp_servers"] = [*data["mcp_servers"], *local_mcp]
    if not isinstance(data.get("models"), dict) or not isinstance(
        data.get("fonts"), dict
    ):
        raise ValueError("models and fonts must be mappings")
    _load_module(Path(__file__).parent, "marketplace_plugins").conform(data)
    if hostname == WORK_HOST:
        for key in ("work_gateway", "work_models"):
            if not isinstance(data.get(key), dict):
                raise ValueError(f"native private data requires {key} on the work host")
    return data


def _safe_target(home: Path, relative: str) -> Path:
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"unsafe HOME-relative destination: {relative}")
    target = home / path
    parent = target.parent
    while parent != home:
        if parent.is_symlink():
            raise ValueError(f"destination has symlink ancestor: {target}")
        parent = parent.parent
    return target


def target_harnesses(repo: Path, hostname: str) -> list[str]:
    capability = Path(__file__).parent.parent
    host = _load_module(capability, "agent_harness_deploy").load_host(
        repo / HOST_CONFIGS[hostname]
    )
    profile = _load_module(capability, "catalogue").load_profile(repo, host.profile)
    return profile["target_agents"]


def render_all(
    repo: Path,
    home: Path,
    hostname: str,
    data: dict[str, Any],
    secrets: dict[str, str],
    harnesses: list[str],
) -> dict[str, str]:
    directory = Path(__file__).parent
    result: dict[str, str] = {}
    for renderer in [
        *(RENDERERS[harness] for harness in harnesses),
        *CROSS_HARNESS_RENDERERS,
    ]:
        outputs = _load_module(directory, renderer).render(
            repo=repo, home=home, hostname=hostname, data=data, secrets=secrets
        )
        overlap = result.keys() & outputs.keys()
        if overlap:
            raise ValueError(f"renderers declare duplicate outputs: {sorted(overlap)}")
        result.update(outputs)
    return result


def _declared_mcp(data: dict[str, Any], harness: str) -> list[dict[str, Any]]:
    return [
        item
        for item in data["mcp_servers"]
        if harness in item.get("harnesses", RENDERERS)
    ]


def _plugin_mcp(home: Path) -> list[dict[str, Any]]:
    """Conform catalogued plugins' Claude Code server entries to mcp_servers."""
    servers: list[dict[str, Any]] = []
    for path in sorted((home / ".cache/ansiblonomicon-harness/mcp").glob("*.json")):
        fragment = json.loads(path.read_text())
        for name, raw in fragment["mcpServers"].items():
            unknown = set(raw) - PLUGIN_MCP_FIELDS
            if unknown:
                raise ValueError(f"{path}: {name} has unsupported {sorted(unknown)}")
            # Claude Code's own name for a plugin server, which the plugin's
            # skills, agents, and hook matchers spell as mcp__plugin_<p>_<s>__.
            item: dict[str, Any] = {
                "name": f"plugin_{fragment['plugin']}_{name}",
                "transport": raw.get("type", "http" if "url" in raw else "stdio"),
            }
            item.update(
                {
                    key: raw[key]
                    for key in ("command", "args", "env", "url", "description")
                    if key in raw
                }
            )
            headers = dict(raw.get("headers", {}))
            bearer = re.fullmatch(
                r"Bearer \$\{(\w+)\}", headers.get("Authorization", "")
            )
            if bearer:
                del headers["Authorization"]
                item["bearer_token_env_var"] = bearer.group(1)
            if "bearer_token_env_var" in raw:
                item["bearer_token_env_var"] = raw["bearer_token_env_var"]
            if headers:
                item["headers"] = headers
            if "oauth" in raw:
                oauth = raw["oauth"]
                if (
                    set(oauth) - {"clientId", "callbackPort", "callbackHost"}
                    or oauth.get("callbackHost", "localhost") != "localhost"
                ):
                    raise ValueError(f"{path}: {name} has unsupported oauth {oauth}")
                item["oauth"] = {
                    "client_id": oauth["clientId"],
                    "callback_port": oauth["callbackPort"],
                }
            if fragment["target_agents"]:
                item["harnesses"] = fragment["target_agents"]
            servers.append(item)
    return servers


def _mcp_servers(
    home: Path, data: dict[str, Any], hostname: str
) -> list[dict[str, Any]]:
    """Merge plugin servers with declared ones; a declared name overrides fields."""
    servers = {item["name"]: item for item in _plugin_mcp(home)}
    for item in data["mcp_servers"]:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("each mcp_servers entry requires a string name")
        unknown = set(item) - MCP_FIELDS
        if unknown:
            raise ValueError(f"MCP server {item['name']} has unsupported {unknown}")
        if "hosts" in item:
            hosts = item["hosts"]
            if (
                not isinstance(hosts, list)
                or not all(isinstance(host, str) for host in hosts)
                or not set(hosts) <= HOST_CONFIGS.keys()
            ):
                raise ValueError(f"unknown MCP server hosts: {item}")
            if hostname not in hosts:
                continue
        name = item["name"]
        servers[name] = _merge(servers[name], item) if name in servers else item
    for item in servers.values():
        transport = item.get("transport", "stdio")
        if transport not in {"stdio", "sse", "http"}:
            raise ValueError(f"unsupported MCP transport: {transport}")
        harnesses = item.get("harnesses")
        if harnesses is not None and (
            not isinstance(harnesses, list)
            or not all(isinstance(harness, str) for harness in harnesses)
            or not set(harnesses) <= RENDERERS.keys()
        ):
            raise ValueError(f"unknown MCP server harness: {item}")
        codex_only = CODEX_MCP_FIELDS & set(item)
        if codex_only and item.get("harnesses") != ["codex"]:
            raise ValueError(
                f"MCP server {item['name']} sets Codex-only {sorted(codex_only)}"
                ' without harnesses = ["codex"]'
            )
        if "oauth" in item and transport == "stdio":
            raise ValueError(f"stdio MCP server {item['name']} cannot use OAuth")
        required = "command" if transport == "stdio" else "url"
        if required not in item:
            raise ValueError(f"MCP server {item['name']} requires {required}")
    return list(servers.values())


def _headers(item: dict[str, Any]) -> dict[str, str]:
    headers = dict(item.get("headers", {}))
    if "bearer_token_env_var" in item:
        headers["Authorization"] = f"Bearer ${{{item['bearer_token_env_var']}}}"
    return headers


def _oauth_callback(item: dict[str, Any]) -> str:
    return f"http://localhost:{item['oauth']['callback_port']}/callback"


def _pi_mcp_output(data: dict[str, Any]) -> str | None:
    servers: dict[str, Any] = {}
    for item in _declared_mcp(data, "pi"):
        transport = item.get("transport", "stdio")
        if transport == "sse":
            raise ValueError(f"Pi does not support SSE MCP server {item['name']}")
        if transport == "stdio":
            server = {
                key: item[key] for key in ("command", "args", "env") if key in item
            }
        else:
            server = {"url": item["url"]}
            headers = _headers(item)
            if headers:
                server["headers"] = headers
            if "oauth" in item:
                server["oauth"] = {
                    "clientId": item["oauth"]["client_id"],
                    "callbackUrl": _oauth_callback(item),
                }
        if "tool_timeout_sec" in item:
            server["timeout"] = item["tool_timeout_sec"]
        if "description" in item:
            server["description"] = item["description"]
        servers[item["name"]] = server
    if not servers:
        return None
    # Use the released copy while Pi's documented pi.dev schema URL returns 404.
    return (
        json.dumps(
            {
                "$schema": "https://raw.githubusercontent.com/earendil-works/pi/v1.9.0/packages/coding-agent/schemas/mcp.schema.json",
                "mcpServers": servers,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )


def _agy_mcp_output(
    home: Path, data: dict[str, Any], previously_owned: set[str] | None = None
) -> tuple[str, str] | None:
    declared = _declared_mcp(data, "agy")
    previously_owned = previously_owned or set()
    if not declared and not previously_owned:
        return None
    desired: dict[str, Any] = {}
    for item in declared:
        transport = item.get("transport", "stdio")
        if transport == "sse":
            raise ValueError(
                f"Antigravity does not support SSE MCP server {item['name']}"
            )
        if transport == "stdio":
            server: dict[str, Any] = {
                key: item[key] for key in ("command", "args", "env") if key in item
            }
        else:
            server = {"serverUrl": item["url"]}
            headers = _headers(item)
            if headers:
                server["headers"] = headers
            if "oauth" in item:
                server["oauth"] = {"clientId": item["oauth"]["client_id"]}
        if "tool_timeout_sec" in item:
            server["timeoutSeconds"] = item["tool_timeout_sec"]
        desired[item["name"]] = server
    relative = ".gemini/config/mcp_config.json"
    target = _safe_target(home, relative)
    if target.is_symlink():
        raise ValueError(f"refusing rendered destination symlink: {target}")
    existing: dict[str, Any] = {}
    if target.exists():
        raw = target.read_text(encoding="utf-8")
        if raw.strip():
            try:
                value = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"{target}: invalid JSON; refusing MCP update"
                ) from error
            if not isinstance(value, dict):
                raise ValueError(f"{target}: expected JSON object")
            existing = value
    servers = existing.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"{target}: mcpServers must be an object")
    for name in previously_owned - desired.keys():
        servers.pop(name, None)
    servers.update(desired)
    return relative, json.dumps(existing, indent=2, ensure_ascii=False) + "\n"


def _claude_mcp_output(
    home: Path, data: dict[str, Any], previously_owned: set[str] | None = None
) -> tuple[str, str] | None:
    declared = _declared_mcp(data, "claude")
    previously_owned = previously_owned or set()
    if not declared and not previously_owned:
        return None
    desired: dict[str, Any] = {}
    for item in declared:
        transport = item.get("transport", "stdio")
        if transport == "stdio":
            server = {
                "type": "stdio",
                **{key: item[key] for key in ("command", "args", "env") if key in item},
            }
        else:
            server = {"type": transport, "url": item["url"]}
            headers = _headers(item)
            if headers:
                server["headers"] = headers
            if "oauth" in item:
                server["oauth"] = {
                    "clientId": item["oauth"]["client_id"],
                    "callbackPort": item["oauth"]["callback_port"],
                    "callbackHost": "localhost",
                }
        if "tool_timeout_sec" in item:
            server["timeout"] = item["tool_timeout_sec"] * 1000
        desired[item["name"]] = server
    target = _safe_target(home, ".claude.json")
    if target.is_symlink():
        raise ValueError(f"refusing rendered destination symlink: {target}")
    existing: dict[str, Any] = {}
    if target.exists():
        try:
            value = json.loads(target.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"{target}: invalid JSON; refusing MCP update") from error
        if not isinstance(value, dict):
            raise ValueError(f"{target}: expected JSON object")
        existing = value
    servers = existing.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise ValueError(f"{target}: mcpServers must be an object")
    for name in previously_owned - desired.keys():
        servers.pop(name, None)
    servers.update(desired)
    # Match Claude Code's own JSON.stringify(value, null, 2) so an untouched file
    # renders byte-identical instead of drifting on every check.
    return ".claude.json", json.dumps(existing, indent=2, ensure_ascii=False)


def _hook_key(event: str, group: Any) -> str:
    return json.dumps([event, group], sort_keys=True)


def _claude_hooks(
    home: Path, rendered: str, previously_owned: set[str]
) -> tuple[str, list[str]]:
    settings = json.loads(rendered)
    hooks = settings.setdefault("hooks", {})
    owned = [
        _hook_key(event, group) for event, groups in hooks.items() for group in groups
    ]
    target = _safe_target(home, ".claude/settings.json")
    existing = json.loads(target.read_text()) if target.exists() else {}
    for event, groups in existing.get("hooks", {}).items():
        for group in groups:
            key = _hook_key(event, group)
            if key not in owned and key not in previously_owned:
                hooks.setdefault(event, []).append(group)
    return json.dumps(settings, indent=2) + "\n", sorted(owned)


def _codex_mcp_config(
    config: str, data: dict[str, Any], previously_owned: set[str]
) -> str:
    desired: dict[str, Any] = {}
    for item in _declared_mcp(data, "codex"):
        transport = item.get("transport", "stdio")
        if transport == "sse":
            raise ValueError(f"Codex does not support SSE MCP server {item['name']}")
        if transport == "stdio":
            server = {
                key: item[key]
                for key in ("command", "args", "env", "env_vars")
                if key in item
            }
        else:
            server = {"url": item["url"]}
            if "headers" in item:
                server["http_headers"] = item["headers"]
            if "bearer_token_env_var" in item:
                server["bearer_token_env_var"] = item["bearer_token_env_var"]
            # Codex parses a per-server callback_url but ignores it; the callback
            # is the global mcp_oauth_callback_port, supplied at login instead.
            if "oauth" in item:
                server["oauth"] = {"client_id": item["oauth"]["client_id"]}
        if "tool_timeout_sec" in item:
            server["tool_timeout_sec"] = item["tool_timeout_sec"]
        if "omit_tools_from" in item:
            server["omit_tools_from"] = item["omit_tools_from"]
        if "supports_parallel_tool_calls" in item:
            server["supports_parallel_tool_calls"] = item[
                "supports_parallel_tool_calls"
            ]
        desired[item["name"]] = server
    document = tomlkit.parse(config)
    if not desired and "mcp_servers" not in document:
        return config
    servers = document.setdefault("mcp_servers", tomlkit.table())
    for name in previously_owned - desired.keys():
        servers.pop(name, None)
    servers.update(desired)
    return tomlkit.dumps(document)


def _selected(item: dict[str, Any], hostname: str, harnesses: list[str]) -> bool:
    harness = item.get("harness")
    if harness is not None and harness not in RENDERERS:
        raise ValueError(f"unknown asset harness: {item}")
    hosts = item.get("hosts")
    return (harness is None or harness in harnesses) and (
        hosts is None or hostname in hosts
    )


def _assets(
    repo: Path, hostname: str, harnesses: list[str]
) -> tuple[list[tuple[Path, str]], list[dict[str, Any]], list[str]]:
    manifest = Path(__file__).parent / "assets.toml"
    raw = tomllib.loads(manifest.read_text()) if manifest.exists() else {}
    links: list[tuple[Path, str]] = []
    for item in raw.get("files", []):
        if _selected(item, hostname, harnesses):
            source = Path(os.path.normpath(Path(__file__).parent / item["source"]))
            if (
                not (source.is_file() or source.is_dir())
                or item.get("mode") != "symlink"
            ):
                raise ValueError(f"invalid static asset declaration: {item}")
            links.append((source, item["destination"]))
    local_root = repo / "bootstrap/capabilities/agent-harness/local" / hostname
    local_manifest = local_root / "assets.toml"
    local_raw = (
        tomllib.loads(local_manifest.read_text()) if local_manifest.exists() else {}
    )
    if set(local_raw) - {"files"} or not isinstance(local_raw.get("files", []), list):
        raise ValueError(f"{local_manifest}: only a files array is supported")
    for item in local_raw.get("files", []):
        if not isinstance(item, dict):
            raise ValueError(f"invalid local asset declaration: {item}")
        if not _selected(item, hostname, harnesses):
            continue
        source_value = item.get("source")
        destination = item.get("destination")
        if not isinstance(source_value, str) or not isinstance(destination, str):
            raise ValueError(f"invalid local asset declaration: {item}")
        source_relative = Path(source_value)
        if source_relative.is_absolute() or ".." in source_relative.parts:
            raise ValueError(f"unsafe local asset source: {source_value}")
        source = local_root / source_relative
        if (
            item.get("mode") != "symlink"
            or not source.is_file()
            or not source.resolve().is_relative_to(local_root.resolve())
        ):
            raise ValueError(f"invalid local asset declaration: {item}")
        # Validate here so a malformed local manifest is rejected before staging.
        _safe_target(Path("/home"), destination)
        links.append((source, destination))
    packages = [p for p in raw.get("packages", []) if _selected(p, hostname, harnesses)]
    absent = [p["destination"] for p in raw.get("absent", [])]
    return links, packages, absent


def _fingerprint(path: Path) -> str | None:
    if path.is_symlink():
        return "link:" + os.readlink(path)
    if path.is_file():
        return "file:" + hashlib.sha256(path.read_bytes()).hexdigest()
    return None


def _private_dir(path: Path, stop: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    current = path
    while current != stop and current.is_relative_to(stop):
        current.chmod(0o700)
        current = current.parent


def _native_env(target: Path, state: Path, home: Path) -> dict[str, str]:
    return {
        "HOME": str(home),
        "PATH": os.environ.get("PATH", ""),
        "MISE_STATE_DIR": str(state),
        "MISE_CEILING_PATHS": str(target.parent),
        "MISE_TRUSTED_CONFIG_PATHS": str(target),
        "MISE_GLOBAL_CONFIG_FILE": str(target / ".global.toml"),
        "MISE_SYSTEM_CONFIG_FILE": str(target / ".system.toml"),
    }


def _apply_native(target: Path, state: Path, home: Path, check: bool) -> None:
    env = _native_env(target, state, home)
    subprocess.run(
        [
            "mise",
            "-C",
            str(target),
            "bootstrap",
            "dotfiles",
            "apply",
            "--force",
            *(["--dry-run"] if check else ["--yes"]),
        ],
        check=True,
        env=env,
    )
    subprocess.run(
        [
            "mise",
            "-C",
            str(target),
            "bootstrap",
            "files",
            "apply",
            *(["--dry-run"] if check else ["--yes"]),
        ],
        check=True,
        env=env,
    )


def _stage_native(
    target: Path,
    rendered: Path,
    outputs: dict[str, str],
    links: list[tuple[Path, str]],
    home: Path,
    hostname: str,
    stale: set[Path],
) -> None:
    rendered.mkdir(parents=True, exist_ok=True)
    document: dict[str, object] = {
        "min_version": "2026.9.11",
        "dotfiles": {},
        "bootstrap": {"files": {}, "directories": {}},
    }
    dotfiles = cast(dict[str, object], document["dotfiles"])
    files = cast(
        dict[str, object], cast(dict[str, object], document["bootstrap"])["files"]
    )
    directories = cast(
        dict[str, object], cast(dict[str, object], document["bootstrap"])["directories"]
    )
    directories[str(home / ".pi/agent")] = {"mode": "0700"}
    if any(relative.startswith(".config/amp/") for relative in outputs):
        directories[str(home / ".config/amp")] = {"mode": "0700"}
    directories[str(home / ".cache/ansiblonomicon-harness/configuration")] = {
        "mode": "0700"
    }
    for index, (relative, content) in enumerate(sorted(outputs.items())):
        source = rendered / str(index)
        source.write_text(content, encoding="utf-8")
        source.chmod(_mode(relative, hostname))
        file_mode = _mode(relative, hostname)
        if file_mode == 0o644:
            dotfiles[str(home / relative)] = {"source": str(source), "mode": "copy"}
        else:
            parent = (home / relative).parent
            if parent != home and parent not in {
                home / ".pi/agent",
                home / ".config/amp",
            }:
                parent_mode = (
                    stat.S_IMODE(parent.stat().st_mode) if parent.exists() else 0o755
                )
                directories.setdefault(str(parent), {"mode": f"{parent_mode:04o}"})
            files[str(home / relative)] = {
                "source": str(source),
                "mode": f"{file_mode:04o}",
            }
    for source, relative in links:
        dotfiles[str(home / relative)] = {"source": str(source), "mode": "symlink"}
    for path in sorted(stale):
        if path.is_dir() and not path.is_symlink():
            retired_directories = [path]
            for root, names, leaves in os.walk(path, followlinks=False):
                current = Path(root)
                for name in leaves:
                    files[str(current / name)] = {"state": "absent"}
                for name in list(names):
                    child = current / name
                    if child.is_symlink():
                        files[str(child)] = {"state": "absent"}
                        names.remove(name)
                    else:
                        retired_directories.append(child)
            for directory in retired_directories:
                directories[str(directory)] = {
                    "state": "absent",
                    "recursive": False,
                }
        else:
            files[str(path)] = {"state": "absent"}
    (target / "mise.toml").write_text(tomlkit.dumps(document))


def _read_inventory(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    value = json.loads(path.read_text())
    if not isinstance(value, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in value.items()
    ):
        raise ValueError(f"{path}: invalid ownership manifest")
    return cast(dict[str, str], value)


def _read_owned_names(path: Path) -> set[str]:
    if not path.exists():
        return set()
    value = json.loads(path.read_text())
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{path}: invalid ownership manifest")
    return set(value)


def reconcile(
    *, repo: Path, home: Path, hostname: str, secrets: dict[str, str], check: bool
) -> int:
    if hostname not in HOST_CONFIGS:
        raise ValueError(f"unsupported agent configuration host: {hostname}")
    data = load_data(repo, hostname)
    data["mcp_servers"] = _mcp_servers(home, data, hostname)
    harnesses = target_harnesses(repo, hostname)
    if not check:
        _load_module(Path(__file__).parent, "librarian").update(home, hostname)
    plugins_changed = _load_module(
        Path(__file__).parent, "marketplace_plugins"
    ).reconcile(home=home, data=data, harnesses=harnesses, check=check)
    state_dir = home / ".cache/ansiblonomicon-harness/configuration"
    # The older shared inventory includes names never deployed to OpenCode.
    opencode_ownership = state_dir / "opencode-mcp-owned.json"
    if "opencode" in harnesses:
        _safe_target(home, ".config/opencode/opencode.json")
        data["opencode_owned"] = _read_owned_names(opencode_ownership)
    outputs = render_all(repo, home, hostname, data, secrets, harnesses)
    mcp_ownership = state_dir / "mcp-owned.json"
    previously_owned_mcp = _read_owned_names(mcp_ownership)
    if "pi" in harnesses:
        pi_mcp = _pi_mcp_output(data)
        if pi_mcp:
            outputs[".pi/agent/mcp.json"] = pi_mcp
    if "agy" in harnesses:
        agy_mcp = _agy_mcp_output(home, data, previously_owned_mcp)
        if agy_mcp:
            outputs[agy_mcp[0]] = agy_mcp[1]
    if "claude" in harnesses:
        mcp = _claude_mcp_output(home, data, previously_owned_mcp)
        if mcp:
            outputs[mcp[0]] = mcp[1]
    if ".codex/config.toml" in outputs:
        outputs[".codex/config.toml"] = _codex_mcp_config(
            outputs[".codex/config.toml"], data, previously_owned_mcp
        )
    hook_ownership = state_dir / "claude-hooks-owned.json"
    owned_hooks: list[str] = []
    if ".claude/settings.json" in outputs:
        outputs[".claude/settings.json"], owned_hooks = _claude_hooks(
            home, outputs[".claude/settings.json"], _read_owned_names(hook_ownership)
        )
    links, packages, absent = _assets(repo, hostname, harnesses)
    if "pi" in harnesses:
        for name in ("skills", "prompts"):
            source = home / ".pi/agent" / name
            if source.exists():
                links.append((source, f".config/pi/{name}"))
    package_states: list[tuple[Path, list[str], str, Path, Path | None]] = []
    for package in packages:
        source = Path(__file__).parent / package["source"]
        destination = _safe_target(home, package["destination"])
        lock = source / "package-lock.json"
        command = ["npm", "ci" if lock.exists() else "install"]
        if not lock.exists():
            command.append("--package-lock=false")
        if hostname == WORK_HOST and package.get("work_omit_dev"):
            command.append("--omit=dev")
        metadata = json.loads((source / "package.json").read_text())
        production_dependencies = metadata.get("dependencies", {})
        needs_modules = not (
            hostname == WORK_HOST
            and package.get("work_omit_dev")
            and not production_dependencies
        )
        identity = source.relative_to(Path(__file__).parent).as_posix()
        digest = hashlib.sha256(
            (identity + "\0" + "\0".join(command)).encode()
            + (source / "package.json").read_bytes()
            + (lock.read_bytes() if lock.exists() else b"")
        ).hexdigest()
        stamp = state_dir / (
            "npm-" + hashlib.sha256(identity.encode()).hexdigest()[:16] + ".sha256"
        )
        module_source = source / "node_modules"
        package_states.append(
            (source, command, digest, stamp, destination if needs_modules else None)
        )
        if needs_modules:
            links.append((module_source, package["destination"]))
    declarations = list(outputs) + [relative for _, relative in links]
    if len(declarations) != len(set(declarations)):
        raise ValueError("conflicting native destination declarations")
    targets = {relative: _safe_target(home, relative) for relative in declarations}
    package_destinations = {package["destination"] for package in packages}
    for relative, target in targets.items():
        if target.is_dir() and not target.is_symlink():
            if relative not in package_destinations:
                raise ValueError(f"refusing to replace directory target: {target}")
        elif (
            relative in package_destinations
            and target.exists()
            and not target.is_symlink()
        ):
            raise ValueError(
                f"refusing to replace non-directory package target: {target}"
            )
        if relative in outputs and target.is_symlink():
            raise ValueError(f"refusing rendered destination symlink: {target}")

    ownership = state_dir / "owned.json"
    previous = _read_inventory(ownership)
    # App-owned MCP configs keep unmanaged servers; only declared names are managed.
    for relative in APP_OWNED_MCP:
        previous.pop(relative, None)
    previous_targets = {relative: _safe_target(home, relative) for relative in previous}
    absent_targets = {_safe_target(home, relative) for relative in absent}
    desired_fingerprints = {
        relative: "file:" + hashlib.sha256(content.encode()).hexdigest()
        for relative, content in outputs.items()
    }
    desired_fingerprints.update(
        {relative: "link:" + str(source) for source, relative in links}
    )
    stale = {
        previous_targets[relative]
        for relative, proof in previous.items()
        if relative not in targets and _fingerprint(previous_targets[relative]) == proof
    } | absent_targets
    changed = any(
        _fingerprint(targets[relative]) != proof
        or (
            relative in outputs
            and targets[relative].is_file()
            and stat.S_IMODE(targets[relative].stat().st_mode)
            != _mode(relative, hostname)
        )
        for relative, proof in desired_fingerprints.items()
    ) or any(_fingerprint(path) is not None or path.is_dir() for path in stale)

    for source, _, digest, stamp, destination in package_states:
        missing_modules = (
            destination is not None and not (source / "node_modules").is_dir()
        )
        if check and missing_modules:
            print(
                f"missing source dependencies: {source / 'node_modules'}",
                file=sys.stderr,
            )
        changed |= (
            missing_modules
            or not stamp.exists()
            or stamp.read_text().strip() != digest
            or (
                destination is not None
                and (
                    not destination.is_symlink()
                    or destination.resolve() != (source / "node_modules").resolve()
                )
            )
        )

    # Everything which can reject the plan has now run. Check stages outside HOME.
    if check:
        available_links = [
            (source, relative)
            for source, relative in links
            if source.exists() or relative not in package_destinations
        ]
        with tempfile.TemporaryDirectory(
            prefix="agent-configuration-check-"
        ) as temporary:
            root = Path(temporary)
            _stage_native(
                root,
                root / "rendered",
                outputs,
                available_links,
                home,
                hostname,
                stale,
            )
            _apply_native(root, root / "state", root / "home", True)
        return int(changed or plugins_changed)

    _private_dir(state_dir, home / ".cache")
    backup = state_dir / "backups"
    for relative, target in targets.items():
        if relative in package_destinations:
            continue
        if relative not in previous and (target.exists() or target.is_symlink()):
            destination = backup / relative
            _private_dir(destination.parent, home / ".cache")
            if not destination.exists() and not destination.is_symlink():
                if target.is_symlink():
                    destination.symlink_to(os.readlink(target))
                else:
                    shutil.copy2(target, destination)
                    destination.chmod(0o600)
    native = state_dir / "native"
    rendered = state_dir / "rendered"
    _private_dir(native, home / ".cache")
    _private_dir(rendered, home / ".cache")
    # Install at the canonical source before publishing links to its dependency tree.
    for source, command, digest, stamp, destination in package_states:
        if (
            (destination is not None and not (source / "node_modules").is_dir())
            or not stamp.exists()
            or stamp.read_text().strip() != digest
        ):
            subprocess.run(command, cwd=source, check=True)
            stamp.write_text(digest + "\n")
            stamp.chmod(0o600)
    _stage_native(native, rendered, outputs, links, home, hostname, stale)
    _apply_native(native, state_dir / "mise-state", home, False)
    current = {
        relative: _fingerprint(target)
        for relative, target in targets.items()
        if relative not in APP_OWNED_MCP
    }
    inventory = {
        relative: proof for relative, proof in current.items() if proof is not None
    }
    ownership.write_text(json.dumps(inventory, indent=2, sort_keys=True) + "\n")
    ownership.chmod(0o600)
    if "opencode" in harnesses:
        names = sorted(item["name"] for item in _declared_mcp(data, "opencode"))
        opencode_ownership.write_text(json.dumps(names, indent=2) + "\n")
        opencode_ownership.chmod(0o600)
    declared_mcp = sorted(
        item["name"]
        for item in data["mcp_servers"]
        if item.get("harnesses") != ["opencode"]
    )
    mcp_ownership.write_text(json.dumps(declared_mcp, indent=2) + "\n")
    mcp_ownership.chmod(0o600)
    hook_ownership.write_text(json.dumps(owned_hooks, indent=2) + "\n")
    hook_ownership.chmod(0o600)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--home", type=Path, required=True)
    parser.add_argument("--hostname", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    keys = SECRET_KEYS[args.hostname]
    missing = sorted(key for key in keys if key not in os.environ)
    if missing:
        parser.error("missing resolved secrets: " + ", ".join(missing))
    return reconcile(
        repo=args.repo.resolve(),
        home=args.home.resolve(),
        hostname=args.hostname,
        secrets={key: os.environ[key] for key in keys},
        check=args.check,
    )


if __name__ == "__main__":
    sys.exit(main())
