"""Merge MCP servers and agent models into OpenCode v2 without owning user preferences."""

import json
from pathlib import Path
import re
from typing import Any, cast


def _expand(value: str) -> str:
    return re.sub(r"\$\{(\w+)\}", r"{env:\1}", value)


def _server(item: dict[str, Any]) -> dict[str, Any]:
    transport = item.get("transport", "stdio")
    if transport == "sse":
        raise ValueError(f"OpenCode does not support SSE MCP server {item['name']}")
    if transport == "stdio":
        server: dict[str, Any] = {
            "type": "local",
            "command": [
                _expand(arg) for arg in [item["command"], *item.get("args", [])]
            ],
        }
        if "env" in item:
            server["environment"] = {k: _expand(v) for k, v in item["env"].items()}
    else:
        server = {"type": "remote", "url": _expand(item["url"])}
        headers = {k: _expand(v) for k, v in item.get("headers", {}).items()}
        if "bearer_token_env_var" in item:
            headers["Authorization"] = f"Bearer {{env:{item['bearer_token_env_var']}}}"
        if headers:
            server["headers"] = headers
        if "oauth" in item:
            server["oauth"] = item["oauth"]
    if "tool_timeout_sec" in item:
        server["timeout"] = {"execution": item["tool_timeout_sec"] * 1000}
    return server


def render(
    *,
    repo: Path,
    home: Path,
    hostname: str,
    data: dict[str, Any],
    secrets: dict[str, str],
) -> dict[str, str]:
    del repo, hostname, secrets
    desired = {
        item["name"]: _server(item)
        for item in data["mcp_servers"]
        if "harnesses" not in item or "opencode" in item["harnesses"]
    }
    owned: set[str] = data.get("opencode_owned", set())

    relative = ".config/opencode/opencode.json"
    target = home / relative
    if target.is_symlink():
        raise ValueError(f"refusing rendered destination symlink: {target}")

    def mapping(value: object) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise ValueError(
                f"{target}: expected objects at root, mcp, mcp.servers and agents"
            )
        return cast(dict[str, Any], value)

    config = mapping(json.loads(target.read_text()) if target.exists() else {})
    mcp = mapping(config.setdefault("mcp", {}))
    servers = mapping(mcp.setdefault("servers", {}))
    for name in owned - desired.keys():
        servers.pop(name, None)
    servers.update(desired)
    agents = mapping(config.setdefault("agents", {}))
    for name, agent in data["opencode"]["agents"].items():
        provider, tier = agent["model"].split(".")
        alias = data["models"][provider][tier]["agent_harness"]["aliases"]["opencode"]
        mapping(agents.setdefault(name, {}))["model"] = f"{alias}#{agent['effort']}"
    return {relative: json.dumps(config, indent=2, ensure_ascii=False) + "\n"}
