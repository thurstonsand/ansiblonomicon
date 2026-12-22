#!/usr/bin/env python3
"""Install the newest published Pi Roam: its server, or Radius's agent on a machine a Roam server works on."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

HOME = Path.home()
CHANNELS = ("stable", "nightly")
MANIFEST = "https://dl.earendil.com/pi-roam/{channel}/manifest.json"
CURRENT = HOME / ".local/share/pi/install/current"
PI_ENV = HOME / ".local/share/pi/env/bin/pi-env"
CURL = (
    "curl",
    "-fsSL",
    "--connect-timeout",
    "20",
    "--max-time",
    "300",
    "--retry",
    "3",
    "--retry-delay",
    "10",
)


def output(*command: str) -> str:
    return subprocess.check_output(command, text=True)


def newest() -> tuple[int, str]:
    """The highest published build and its channel; a build is a UTC timestamp, so the two channels compare."""
    return max(
        (
            int(json.loads(output(*CURL, MANIFEST.format(channel=channel)))["build"]),
            channel,
        )
        for channel in CHANNELS
    )


def installed() -> int:
    return int(CURRENT.resolve().name) if CURRENT.exists() else 0


def run_installer(channel: str, *arguments: str) -> None:
    script = output(*CURL, "https://pi.dev/roam/install.sh")
    # The installer has no channel option.
    pinned = "/pi-roam/stable"
    if script.count(pinned) != 1:
        raise SystemExit(
            f"Roam's installer no longer names {pinned} once; recheck how it picks a channel."
        )
    with tempfile.NamedTemporaryFile("w", suffix=".sh") as installer:
        installer.write(script.replace(pinned, f"/pi-roam/{channel}"))
        installer.flush()
        subprocess.run(("sh", installer.name, "--yes", *arguments), check=True)


def server(check: bool) -> None:
    current, (latest, channel) = installed(), newest()
    if current >= latest:
        return
    if check:
        print(f"Pi Roam would be installed from {channel}: {current} -> {latest}")
        return
    run_installer(channel)


def machine(check: bool) -> None:
    if not PI_ENV.exists() or not json.loads(output(str(PI_ENV), "status"))["enrolled"]:
        print(
            "This machine is not enrolled with Radius, so Pi Roam cannot work on it yet; "
            "bootstrap/capabilities/roam/README.md has the one-time steps."
        )
        return
    if check:
        print("Radius's agent would be upgraded if a newer one is published")
        return
    run_installer(newest()[1], "--machine", "--upgrade")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("server", "machine"))
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    (server if arguments.role == "server" else machine)(arguments.check)


if __name__ == "__main__":
    main()
