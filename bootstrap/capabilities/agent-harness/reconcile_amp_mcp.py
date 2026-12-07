#!/usr/bin/env python3
"""Reconcile Amp remote MCP servers declared in models.yml."""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys
from typing import cast

from catalogue import mapping
from render_amp_plugins import text
import yaml

CAPABILITY = Path(__file__).resolve().parent
AUTH_TYPES = ("oauth", "bearer", "none", "workload-identity")
ALLOWED_SERVER_KEYS = frozenset({"url", "auth", "remove"})
ALLOWED_SECTION_KEYS = frozenset({"personal", "projects"})

Runner = Callable[[list[str]], str]


@dataclass(frozen=True)
class Scope:
    label: str
    cli_args: tuple[str, ...]


@dataclass(frozen=True)
class DesiredServer:
    name: str
    remove: bool
    url: str | None = None
    auth: str | None = None


@dataclass(frozen=True)
class RemoteServer:
    id: str
    name: str
    url: str
    auth_type: str
    enabled: bool
    connected: bool
    oauth_connection_url: str | None


def _run_amp(args: list[str]) -> str:
    result = subprocess.run(
        ["amp", *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (
            result.stderr.strip()
            or result.stdout.strip()
            or f"exit {result.returncode}"
        )
        raise RuntimeError(f"amp {' '.join(args)} failed: {detail}")
    return result.stdout


def _parse_server_group(raw: object, context: str) -> list[DesiredServer]:
    group = mapping(raw)
    servers: list[DesiredServer] = []
    for name, raw_spec in group.items():
        if not name:
            raise ValueError(f"{context}: server name must be non-empty")
        spec = mapping(raw_spec)
        unknown = set(spec) - ALLOWED_SERVER_KEYS
        if unknown:
            raise ValueError(f"{context}.{name}: unknown keys {sorted(unknown)}")
        remove = spec.get("remove", False)
        if not isinstance(remove, bool):
            raise ValueError(f"{context}.{name}.remove must be a boolean")
        if remove:
            if "url" in spec or "auth" in spec:
                raise ValueError(
                    f"{context}.{name}: remove: true cannot be combined with url/auth"
                )
            servers.append(DesiredServer(name=name, remove=True))
            continue
        url = text(spec, "url")
        auth = text(spec, "auth")
        if auth not in AUTH_TYPES:
            raise ValueError(
                f"{context}.{name}.auth must be one of {AUTH_TYPES}, got {auth!r}"
            )
        servers.append(DesiredServer(name=name, remove=False, url=url, auth=auth))
    return servers


def load_desired(capability: Path) -> list[tuple[Scope, list[DesiredServer]]]:
    document = mapping(yaml.safe_load((capability / "models.yml").read_text()))
    amp = mapping(document["amp"])
    section = mapping(amp["mcp_servers"])
    unknown = set(section) - ALLOWED_SECTION_KEYS
    if unknown:
        raise ValueError(f"amp.mcp_servers: unknown keys {sorted(unknown)}")

    plan: list[tuple[Scope, list[DesiredServer]]] = []
    if "personal" in section:
        plan.append(
            (
                Scope(label="personal", cli_args=("--personal",)),
                _parse_server_group(section["personal"], "amp.mcp_servers.personal"),
            )
        )
    if "projects" in section:
        projects = mapping(section["projects"])
        for project, raw_servers in projects.items():
            if not project:
                raise ValueError(
                    "amp.mcp_servers.projects: project name must be non-empty"
                )
            plan.append(
                (
                    Scope(label=f"project:{project}", cli_args=("--project", project)),
                    _parse_server_group(
                        raw_servers, f"amp.mcp_servers.projects.{project}"
                    ),
                )
            )
    return plan


def _parse_remote_server(raw: object) -> RemoteServer:
    entry = mapping(raw)
    oauth_url = entry.get("oauthConnectionURL")
    if oauth_url is not None and not isinstance(oauth_url, str):
        raise ValueError("Expected oauthConnectionURL to be a string or null")
    enabled = entry["enabled"]
    connected = entry["connected"]
    if not isinstance(enabled, bool) or not isinstance(connected, bool):
        raise ValueError("Expected enabled and connected to be booleans")
    return RemoteServer(
        id=text(entry, "id"),
        name=text(entry, "name"),
        url=text(entry, "url"),
        auth_type=text(entry, "authType"),
        enabled=enabled,
        connected=connected,
        oauth_connection_url=oauth_url,
    )


def _list_scope(scope: Scope, runner: Runner) -> dict[str, RemoteServer]:
    raw = json.loads(runner(["mcp", "remote", "list", *scope.cli_args, "--json"]))
    payload = mapping(raw)
    servers_raw = payload["servers"]
    if not isinstance(servers_raw, list):
        raise ValueError(f"{scope.label}: expected servers list")
    by_name: dict[str, RemoteServer] = {}
    for item in cast(list[object], servers_raw):
        server = _parse_remote_server(item)
        if server.name in by_name:
            raise ValueError(
                f"{scope.label}: duplicate remote MCP server named {server.name!r}"
            )
        by_name[server.name] = server
    return by_name


def _parse_mutated_server(output: str) -> RemoteServer:
    payload = mapping(json.loads(output))
    return _parse_remote_server(payload["server"])


def reconcile(
    capability: Path,
    *,
    dry_run: bool = False,
    runner: Runner = _run_amp,
) -> list[str]:
    plan = load_desired(capability)
    messages: list[str] = []

    for scope, desired_servers in plan:
        live = _list_scope(scope, runner)
        for desired in desired_servers:
            current = live.get(desired.name)
            if desired.remove:
                if current is None:
                    continue
                if dry_run:
                    messages.append(
                        f"[{scope.label}] would remove {desired.name} ({current.id})"
                    )
                    continue
                runner(
                    [
                        "mcp",
                        "remote",
                        "remove",
                        current.id,
                        *scope.cli_args,
                        "-y",
                        "--json",
                    ]
                )
                messages.append(
                    f"[{scope.label}] removed {desired.name} ({current.id})"
                )
                continue

            assert desired.url is not None and desired.auth is not None
            if current is None:
                if dry_run:
                    messages.append(
                        f"[{scope.label}] would add {desired.name} ({desired.auth}) -> {desired.url}"
                    )
                    continue
                out = runner(
                    [
                        "mcp",
                        "remote",
                        "add",
                        desired.name,
                        desired.url,
                        "--auth",
                        desired.auth,
                        *scope.cli_args,
                        "--json",
                    ]
                )
                created = _parse_mutated_server(out)
                note = ""
                if (
                    created.auth_type == "oauth"
                    and not created.connected
                    and created.oauth_connection_url
                ):
                    note = f" — sign in: {created.oauth_connection_url}"
                messages.append(
                    f"[{scope.label}] added {created.name} ({created.id}){note}"
                )
                continue

            if (
                current.url == desired.url
                and current.auth_type == desired.auth
                and current.enabled
            ):
                if (
                    current.auth_type == "oauth"
                    and not current.connected
                    and current.oauth_connection_url
                ):
                    messages.append(
                        f"[{scope.label}] {current.name} unchanged (awaiting OAuth sign-in: {current.oauth_connection_url})"
                    )
                continue

            if dry_run:
                messages.append(
                    f"[{scope.label}] would update {desired.name} ({current.id}): "
                    f"{current.url} ({current.auth_type}, enabled={current.enabled}) -> "
                    f"{desired.url} ({desired.auth}, enabled=True)"
                )
                continue

            out = runner(
                [
                    "mcp",
                    "remote",
                    "update",
                    current.id,
                    "--url",
                    desired.url,
                    "--auth",
                    desired.auth,
                    "--enabled",
                    *scope.cli_args,
                    "--json",
                ]
            )
            updated = _parse_mutated_server(out)
            note = ""
            if (
                updated.auth_type == "oauth"
                and not updated.connected
                and updated.oauth_connection_url
            ):
                note = f" — sign in: {updated.oauth_connection_url}"
            messages.append(
                f"[{scope.label}] updated {updated.name} ({updated.id}){note}"
            )

    return messages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report planned Amp remote MCP changes without applying them",
    )
    args = parser.parse_args()
    messages = reconcile(CAPABILITY, dry_run=bool(args.dry_run))
    if not messages:
        print("Amp remote MCP servers are already current.")
        return
    for line in messages:
        print(line)


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, RuntimeError, json.JSONDecodeError) as error:
        print(f"amp-mcp: {error}", file=sys.stderr)
        raise SystemExit(1) from error
