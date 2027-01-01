#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""Install Pi Roam, prepare its plugins and settings, and wait for the server to load all of them."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from typing import Any

import install
import yaml

HOME = Path.home()
CAPABILITY = Path(__file__).resolve().parent
MODELS = CAPABILITY.parent / "agent-harness/models.yml"
CONFIG = HOME / ".config/pi/server/default"
PI_ROAM = HOME / ".local/bin/pi-roam"
UNIT = "dev.mise.roam.service"
SOCKET = HOME / ".local/share/pi/pis/default/server.sock"
READY_TIMEOUT = 180
RENEW_TIMEOUT = 300

CACHE = HOME / ".cache/ansiblonomicon/roam"
# Installed Roam builds bundle no npm, so they refuse npm sources; Roam loads these from node_modules as folders.
PACKAGES = (
    "@thurstonsand/pi-permissions",
    "pi-sessions",
    "@thurstonsand/pi-wt",
    "roam-doppelclaude",
)
# agent-harness installs this package, and ~/.local/bin/librarian runs it, so the plugin always matches its command.
LIBRARIAN = HOME / ".pi/agent/npm/node_modules/@thurstonsand/pi-librarian/dist/roam"
# agent-harness puts Pilot where Roam finds it without a source.
PILOT = HOME / ".config/pi/plugins/pilot"
SOURCES = [
    CAPABILITY / "plugin",
    LIBRARIAN,
    *(CACHE / "node_modules" / package for package in PACKAGES),
]
APPLIED = CACHE / "applied"


def run(*command: str) -> None:
    subprocess.run(command, check=True)


def output(*command: str) -> str:
    return subprocess.check_output(command, text=True)


def unit(prop: str) -> str:
    return output(
        "systemctl", "--user", "show", UNIT, f"--property={prop}", "--value"
    ).strip()


def pi_json(opus: dict[str, Any]) -> dict[str, Any]:
    return {
        "plugins": {"sources": [str(source) for source in SOURCES]},
        "kinds": {
            "pi.sessions.defaults": {
                "value": {
                    "model": {
                        "provider": {"thing": "thurstonsand.doppelclaude.models"},
                        "model": str(opus["version"]).removesuffix("[1m]"),
                        "thinking": opus["agent_harness"]["effort"],
                    },
                    "location": {
                        "kind": "folder",
                        "location": {
                            "machine": {"thing": "pi.environments.this-device"},
                            "folder": str(HOME / "code/ansiblonomicon"),
                        },
                    },
                }
            },
            # Pilot loads these files instead.
            "pi.prompt.agents-files": {
                "value": {
                    "serverGlobal": False,
                    "machineGlobal": False,
                    "workingFolder": False,
                }
            },
            "pi.radius.account": {"value": {"remote": True}},
            "pi.mcp.files": {"value": {"projectFile": True}},
        },
    }


def models_json() -> dict[str, Any]:
    return {
        "providers": {
            "opencode": {"apiKey": f"!jq -er .opencode.key {HOME}/.pi/agent/auth.json"}
        }
    }


def doppelclaude_json() -> dict[str, Any]:
    return {
        "provider": {
            "oauthTokenCommand": f"{HOME}/.local/bin/fnox-host get CLAUDE_CODE_OAUTH_TOKEN"
        }
    }


def render(check: bool) -> None:
    opus = yaml.safe_load(MODELS.read_text())["models"]["anthropic"]["opus"]
    for name, document in (
        ("pi.json", pi_json(opus)),
        ("models.json", models_json()),
        ("thurstonsand.doppelclaude.json", doppelclaude_json()),
    ):
        path = CONFIG / name
        text = json.dumps(document, indent=2) + "\n"
        if path.exists() and path.read_text() == text:
            continue
        if check:
            print(f"{path} would be written")
        else:
            path.write_text(text)


def install_packages(check: bool) -> None:
    """Installs each plugin's latest release, with the Pi packages its peer dependencies name."""
    # npm comes from home's tools whatever directory this runs in.
    npm = ("mise", "-C", str(HOME), "exec", "--", "npm", "--prefix", str(CACHE))
    if check:
        for package in PACKAGES:
            manifest = CACHE / "node_modules" / package / "package.json"
            installed = (
                json.loads(manifest.read_text())["version"]
                if manifest.exists()
                else None
            )
            latest = output(*npm, "view", package, "version").strip()
            if installed != latest:
                print(f"{package} would be installed: {installed} -> {latest}")
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    run(
        *npm,
        "install",
        *(f"{package}@latest" for package in PACKAGES),
        "--ignore-scripts",
        "--no-audit",
        "--no-fund",
    )


def plugins_digest() -> str:
    digest = hashlib.sha256((CACHE / "package-lock.json").read_bytes())
    for root in (CAPABILITY / "plugin", LIBRARIAN, PILOT):
        for path in sorted(root.resolve(strict=True).rglob("*")):
            if path.is_file():
                digest.update(f"{path}\0".encode() + path.read_bytes())
    return digest.hexdigest()


def prepare(check: bool) -> None:
    """Runs before mise starts the server, which needs its binary, its settings, and its plugins."""
    install.server(check)
    install_packages(check)
    render(check)
    if not LIBRARIAN.is_dir():
        missing = f"{LIBRARIAN} is missing; `mise agent-harness` installs the pi-librarian release that carries it."
        if not check:
            raise SystemExit(missing)
        print(missing)


def running_build() -> int:
    """The build the server runs: its command line names the build's folder, which outlives an upgrade."""
    pid = unit("MainPID")
    command = Path(f"/proc/{pid}/cmdline")
    found = re.search(r"/pi-roam/(\d+)/", command.read_text()) if pid != "0" else None
    return int(found.group(1)) if found else 0


def apply(check: bool) -> None:
    """Restarts the server when its unit, its build, or any plugin changed, then waits for it.

    `pi-roam apply` swaps plugin code in place, but a session already open keeps the dependencies it loaded.
    """
    reload = unit("NeedDaemonReload") == "yes"
    stale = (
        reload
        or running_build() != install.installed()
        or not APPLIED.exists()
        or APPLIED.read_text() != plugins_digest()
    )
    if check:
        if stale:
            print("Pi Roam would restart")
        return
    if stale:
        if reload:
            run("systemctl", "--user", "daemon-reload")
        run("systemctl", "--user", "restart", UNIT)
    ready()
    APPLIED.write_text(plugins_digest())


def serving() -> bool:
    status = subprocess.run((str(PI_ROAM), "status"), capture_output=True, text=True)
    pid = re.search(r"^\s+pid\s+(\d+)$", status.stdout, re.MULTILINE)
    return (
        status.stdout.startswith("running")
        and pid is not None
        and pid.group(1) == unit("MainPID")
    )


def problems() -> list[str]:
    sources = json.loads(output(str(PI_ROAM), "plugin", "sources", "--json"))["sources"]
    plugins = json.loads(output(str(PI_ROAM), "plugin", "list", "--json"))["plugins"]
    found = [
        f"source {source['label']}: {source['state']}"
        for source in sources
        if source["state"]["kind"] != "ready"
    ]
    found += [
        f"plugin {plugin['name']}: {plugin['state']}"
        for plugin in plugins
        if plugin["origin"] == "yours" and plugin["state"] != "loaded"
    ]
    return found


def ready() -> None:
    deadline = time.monotonic() + READY_TIMEOUT
    while not serving() or problems():
        if time.monotonic() > deadline:
            print(
                output(
                    "journalctl",
                    "--user",
                    "--unit",
                    UNIT,
                    "--lines=40",
                    "--no-pager",
                    "--output=cat",
                ),
                file=sys.stderr,
            )
            detail = "; ".join(problems()) if serving() else "it is not serving"
            raise SystemExit(f"Pi Roam was not ready within {READY_TIMEOUT}s: {detail}")
        time.sleep(1)
    config = subprocess.run(
        (str(PI_ROAM), "config", "check"), capture_output=True, text=True
    )
    if config.returncode != 0:
        print(config.stdout, config.stderr, sep="", file=sys.stderr)
        raise SystemExit("Pi Roam did not take every setting in its config files.")


def renew_sign_in() -> None:
    """Has Roam send one ChatGPT request, which renews its sign-in or says why it cannot."""
    luna = yaml.safe_load(MODELS.read_text())["models"]["openai"]["gpt_luna"]
    request = {
        "kind": "command",
        "name": "renew-sign-in",
        "args": {"model": luna["version"]},
    }
    with socket.socket(socket.AF_UNIX) as server:
        server.settimeout(RENEW_TIMEOUT)
        server.connect(str(SOCKET))
        server.sendall(json.dumps(request).encode() + b"\n")
        with server.makefile() as reply:
            answer = json.loads(reply.readline())
    if answer["kind"] != "answer":
        raise SystemExit(f"Roam's ChatGPT sign-in was not renewed: {answer}")
    print(f"Roam's ChatGPT sign-in works: {', '.join(answer['value'])}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "apply", "renew-sign-in"))
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    if arguments.action == "renew-sign-in":
        renew_sign_in()
    else:
        (prepare if arguments.action == "prepare" else apply)(arguments.check)


if __name__ == "__main__":
    main()
