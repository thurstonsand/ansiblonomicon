#!/usr/bin/env python3
"""Keep pod153 awake, reachable, and automatable with nobody at the keyboard."""

import argparse
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import time

# pod153 lives on AC power; disablesleep keeps it awake with the lid closed on either source.
AC_POWER = {
    "sleep": "0",
    "disksleep": "0",
    "displaysleep": "0",
    "standby": "0",
    "powernap": "0",
    "womp": "1",
}
CHARGE_LIMIT = 80
# Bunker gets no mDNS reflection, so the queue names the printer instead of
# browsing for it. Plain IPP, because its self-signed certificate fails IPPS.
PRINTER = ("Canon_MF650C_Series", "ipp://printer.thurstons.house/ipp/print")
TIME_MACHINE = "smb://thurstonsand@pod042.thurstons.house/timemachine"
# Time Machine copies a changed file whole, so a running Tart VM's disk image
# would go over every hour. Beeper's and Photos' databases change as often and
# both download again from their services; the rest are regenerable caches.
# Simulator and emulator disks are rewritten by every UI test pass, and backupd
# copying them took more CPU than a simulator while a pass ran. T3 checkpoints
# each worktree, untracked files included, into refs/t3/ in the project's own
# backed-up .git, so its worktrees hold nothing else worth copying hourly.
# T3 rewrites its 2 GB state database every hour, and it holds only agent
# session history. Toolchains, package stores, editor plugins, and the model
# weights pinefall-audio's setup downloads reinstall from their sources.
# hybridsearchd rewrites its 1 GB search index twice a day and, unlike Mail's
# index, does not mark it excluded; the UUID is its daemon container's.
T3_HOMES = (".t3", ".t3-mike", ".t3-william")
TIME_MACHINE_SKIPPED = [
    str(Path.home() / name)
    for name in (
        ".tart",
        ".t3/runtime/versions",
        *(
            f"{home}/{subpath}"
            for home in T3_HOMES
            for subpath in (
                "worktrees",
                "userdata/statev2.sqlite",
                "userdata/statev2.sqlite-wal",
                "userdata/statev2.sqlite-shm",
                "tools",
                "caches",
            )
        ),
        ".cache",
        ".npm",
        ".bun/install",
        "Library/pnpm/store",
        ".local/share/aube/store",
        ".pi/agent/npm/node_modules",
        "go/pkg/mod",
        ".rustup/toolchains",
        ".terraform.d/plugins",
        ".local/share/mise/installs",
        ".local/share/uv/python",
        ".local/share/nurb",
        ".local/share/pinefall-audio",
        ".local/share/claude",
        ".local/share/cursor-agent",
        ".codex/packages",
        ".local/share/nvim/lazy",
        ".local/share/nvim/mason",
        ".gradle/caches",
        ".gradle/wrapper",
        ".android/avd",
        "Library/Android/sdk",
        "Library/Developer/CoreSimulator",
        "Library/Developer/Xcode/DerivedData",
        "Library/Application Support/BeeperTexts",
        "Pictures/Photos Library.photoslibrary",
        "Library/Photos/Libraries/Syndication.photoslibrary",
        "Library/Daemon Containers/FC566277-91D2-492C-9D59-1D22D932EFB6/Data/Library/HybridSearch",
    )
]
# Backups run hourly; the daily reconcile failing is what tells someone they stopped.
TIME_MACHINE_STALE = timedelta(days=1)
# Xcode finds a paired iPhone by Bonjour and reaches it at its IPv6 link-local
# address, and neither crosses a router, so pod153 sits on YoRHa itself: the
# switch tags that VLAN onto its Ethernet port. The leg holds a link-local
# address and nothing else. An IPv4 address there would answer YoRHa clients
# straight out the leg instead of back through the gateway that carried their
# request, and the gateway drops a connection it has seen only half of.
YORHA_LEG = ("YoRHa", "en10", "20")
CUA_DRIVER = "/Applications/CuaDriver.app/Contents/MacOS/cua-driver"
CUA_DRIVER_JOB = f"gui/{os.getuid()}/dev.mise.house.thurstons.cua-driver"
# Apps agents need open: Browse and Codex drive Chrome, and the Beeper and Codex remote
# connections are served by the apps themselves.
KEPT_OPEN = ("Google Chrome", "Beeper Desktop", "ChatGPT")
SYSTEM_DAEMONS = {
    "Remote Login": ("com.openssh.sshd", "/System/Library/LaunchDaemons/ssh.plist"),
    "Tailscale": (
        "com.tailscale.tailscaled",
        "/Library/LaunchDaemons/com.tailscale.tailscaled.plist",
    ),
}


def output(*command: str) -> str:
    return subprocess.run(command, check=True, text=True, capture_output=True).stdout


def ac_power() -> dict[str, str]:
    section = output("pmset", "-g", "custom").split("AC Power:", 1)[1]
    return dict(re.findall(r"^\s+(\w+)\s+(\S+)$", section, re.MULTILINE))


def daemon_loaded(label: str) -> bool:
    result = subprocess.run(
        ["launchctl", "print", f"system/{label}"],
        text=True,
        capture_output=True,
    )
    return result.returncode == 0


def screen_saver_idle() -> str | None:
    result = subprocess.run(
        ["defaults", "-currentHost", "read", "com.apple.screensaver", "idleTime"],
        text=True,
        capture_output=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def screen_lock_on() -> bool:
    status = subprocess.run(
        ["sysadminctl", "-screenLock", "status"], text=True, capture_output=True
    )
    return "screenLock delay is" in status.stderr


def spawn_failed(job: str) -> bool:
    """Whether launchd is failing to start a job it keeps alive.

    When Homebrew replaces the executable of a job that then exits, launchd's stored code
    requirement no longer matches ("Unable to get updated LWCR") and every respawn fails until
    the job is loaded again. Such a job has no pid, so replaced_since_start can't see it.
    """
    listing = subprocess.run(
        ["launchctl", "print", job], text=True, capture_output=True
    ).stdout
    return "\tjob state = spawn failed\n" in listing


def replaced_since_start(job: str, plist: Path) -> bool:
    """Whether a running launchd job's executable, or a file its arguments name, changed after it started.

    Homebrew and self-updaters swap binaries under running services, and a pull rewrites the
    scripts some jobs run; either way the job keeps the old code until restarted. Extraction
    sets a fresh ctime even when a bottle preserves mtime.
    """
    listing = subprocess.run(
        ["launchctl", "print", job], text=True, capture_output=True
    ).stdout
    pid = re.search(r"^\tpid = (\d+)$", listing, re.MULTILINE)
    if not pid:
        return False
    executable = Path(output("ps", "-o", "comm=", "-p", pid[1]).strip()).resolve()
    started = datetime.strptime(
        subprocess.run(
            ["ps", "-o", "lstart=", "-p", pid[1]],
            check=True,
            text=True,
            capture_output=True,
            env={**os.environ, "LC_ALL": "C"},
        ).stdout.strip(),
        "%a %b %d %H:%M:%S %Y",
    )
    if not executable.exists():
        return True
    arguments = plistlib.loads(plist.read_bytes()).get("ProgramArguments", [])
    files = [executable, *(Path(a) for a in arguments[1:] if Path(a).is_absolute())]
    return any(
        file.is_file() and datetime.fromtimestamp(file.stat().st_ctime) > started
        for file in files
    )


def app_pid(app: str) -> str | None:
    found = subprocess.run(
        ["pgrep", "-f", f"^/Applications/{app}.app/Contents/MacOS/{app}( |$)"],
        text=True,
        capture_output=True,
    ).stdout.split()
    return found[0] if found else None


def mapped_replaced(pid: str, *roots: Path) -> bool:
    """Whether a file the process mapped from under `roots` is no longer the file at that path.

    Updaters write the new files beside the old ones and move them into place. macOS changes an
    app executable's metadata each time it launches one, so ctime would always say yes.
    """
    mapped = output("lsof", "-w", "-p", pid, "-a", "-d", "txt", "-F", "in")
    inode = None
    for field in mapped.splitlines():
        if field.startswith("i"):
            inode = int(field[1:])
        elif field.startswith(tuple(f"n{root}/" for root in roots)):
            path = Path(field[1:])
            if not path.exists() or path.stat().st_ino != inode:
                return True
    return False


def staged_extensions() -> list[str]:
    """Chrome extensions with a newer version downloaded than the one running.

    Chrome installs an extension's update only once the extension goes idle, which an open
    native messaging port (1Password's, Browse's) never allows; it installs it at startup.
    """
    profile = Path.home() / "Library/Application Support/Google/Chrome/Default"
    settings = json.loads((profile / "Secure Preferences").read_text())["extensions"][
        "settings"
    ]
    staged: list[str] = []
    for id, extension in settings.items():
        directory = profile / "Extensions" / id
        if not directory.is_dir() or "manifest" not in extension:
            continue
        running = extension["manifest"]["version"]
        downloaded = max(
            (child.name.rsplit("_", 1)[0] for child in directory.iterdir()),
            key=lambda version: [int(part) for part in version.split(".")],
        )
        if downloaded != running:
            staged.append(f"{extension['manifest']['name']} {running} → {downloaded}")
    return staged


def stale_app(app: str, pid: str) -> str | None:
    """Why a running app kept open for agents is not on the code installed for it.

    Homebrew and Google's updater replace a bundle under the running app; Squirrel's ShipIt
    stages Beeper's update and waits for the app to quit. None of them relaunches it.
    """
    if mapped_replaced(pid, Path(f"/Applications/{app}.app")):
        return "its bundle was replaced"
    if shipit_running(bundle_id(app)):
        return "ShipIt holds an update until it quits"
    if app != "Google Chrome":
        return None
    if staged := staged_extensions():
        return f"extension updates wait for a restart: {', '.join(staged)}"
    # Chrome starts a native messaging host for each extension port and keeps it while the
    # port stays open, as 1Password's and Codex's do, so their apps' updates never reach it.
    hosts = subprocess.run(
        ["pgrep", "-P", pid, "-f", "chrome-extension://"],
        text=True,
        capture_output=True,
    ).stdout.split()
    if any(mapped_replaced(host, Path("/Applications"), Path.home()) for host in hosts):
        return "a native messaging host runs a replaced binary"
    return None


def bundle_id(app: str) -> str:
    info = Path(f"/Applications/{app}.app/Contents/Info.plist")
    return plistlib.loads(info.read_bytes())["CFBundleIdentifier"]


def shipit_running(bundle: str) -> bool:
    return (
        subprocess.run(
            ["pgrep", "-f", f"/ShipIt {re.escape(bundle)}\\.ShipIt "],
            capture_output=True,
        ).returncode
        == 0
    )


def wait_for(problem: Callable[[], str | None], seconds: int) -> None:
    deadline = time.monotonic() + seconds
    while (reason := problem()) is not None:
        if time.monotonic() > deadline:
            raise SystemExit(f"server: {reason}")
        time.sleep(1)


def restart_app(app: str, pid: str) -> None:
    def quitting() -> str | None:
        if subprocess.run(["kill", "-0", pid], capture_output=True).returncode == 0:
            return f"{app} did not quit"
        return None

    def installing() -> str | None:
        if shipit_running(bundle_id(app)):
            return f"ShipIt did not finish installing {app}'s update"
        return None

    # Chrome records which extension versions run only after it has loaded them.
    def reopening() -> str | None:
        if (pid := app_pid(app)) is None:
            return f"{app} did not reopen"
        if reason := stale_app(app, pid):
            return f"{app} restarted, but {reason}"
        return None

    subprocess.run(["osascript", "-e", f'quit app "{app}"'], check=True)
    wait_for(quitting, 60)
    wait_for(installing, 300)
    subprocess.run(["open", "-g", "-a", app], check=True)
    wait_for(reopening, 60)


def cua_driver_missing_grants() -> list[str]:
    """The TCC grants the running Cua Driver daemon lacks.

    `call` asks the daemon itself, so the answer is its own identity's grants, not this
    process's. A daemon launchd just started needs a moment to open its socket.
    """
    command = [CUA_DRIVER, "call", "check_permissions", '{"prompt": false}']
    result = subprocess.run(command, text=True, capture_output=True)
    for _ in range(50):
        if result.returncode == 0:
            break
        time.sleep(0.2)
        result = subprocess.run(command, text=True, capture_output=True)
    else:
        raise SystemExit(f"server: Cua Driver did not answer: {result.stderr.strip()}")
    status = json.loads(result.stdout)
    return [
        name
        for name, key in (
            ("Accessibility", "accessibility"),
            ("Screen Recording", "screen_recording"),
        )
        if not status[key]
    ]


def yorha_leg() -> str | None:
    """The device carrying YoRHa's tag on Ethernet, once the VLAN exists."""
    name, parent, tag = YORHA_LEG
    vlan = re.search(
        rf'^VLAN User Defined Name: {name}\nParent Device: {parent}\nDevice \("Hardware" Port\): (\w+)\nTag: {tag}$',
        output("networksetup", "-listVLANs"),
        re.MULTILINE,
    )
    return vlan[1] if vlan else None


def ios_simulator_runtime() -> bool:
    runtimes = json.loads(output("xcrun", "simctl", "list", "runtimes", "--json"))
    return any(
        runtime["platform"] == "iOS" and runtime["isAvailable"]
        for runtime in runtimes["runtimes"]
    )


def login_password() -> str:
    return output(os.environ["SUDO_ASKPASS"]).strip()


def samba_password() -> str:
    fnox_host = Path(__file__).resolve().parents[4] / "scripts/fnox-host"
    return output(str(fnox_host), "get", "SAMBA_MEDIA_PASSWORD").strip()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changes: list[tuple[str, list[list[str]]]] = []

    # Only the System Settings toggle grants com.apple.screensharing.agent Screen
    # Recording and event posting; started through launchctl, Screen Sharing shows
    # the login window black and drops every key, so pod153-wake cannot log in.
    if not daemon_loaded("com.apple.screensharing"):
        raise SystemExit(
            "server: Screen Sharing is off; turn it on in System Settings > General > Sharing"
        )

    sshd = output("sudo", "-n", "/usr/sbin/sshd", "-T").lower().splitlines()
    for setting in (
        "clientaliveinterval 60",
        "clientalivecountmax 3",
        "permitrootlogin no",
        "passwordauthentication no",
        "kbdinteractiveauthentication no",
    ):
        if setting not in sshd:
            raise SystemExit(f"server: effective SSH setting missing: {setting}")

    if not output("networksetup", "-getairportpower", "en0").strip().endswith("Off"):
        ethernet = output("ifconfig", "en10")
        if "status: active" not in ethernet or "inet 10.10.10.53 " not in ethernet:
            raise SystemExit(
                "server: restore Ethernet at 10.10.10.53 before disabling Wi-Fi"
            )
        changes.append(
            (
                "Wi-Fi off",
                [["sudo", "-n", "networksetup", "-setairportpower", "en0", "off"]],
            )
        )

    # networksetup names a VLAN's service after the VLAN.
    service = f"{YORHA_LEG[0]} Configuration"
    link_local_only = [
        ["sudo", "-n", "networksetup", "-setv4off", service],
        ["sudo", "-n", "networksetup", "-setv6LinkLocal", service],
    ]
    leg = yorha_leg()
    if leg is None:
        changes.append(
            (
                "YoRHa leg",
                [
                    ["sudo", "-n", "networksetup", "-createVLAN", *YORHA_LEG],
                    *link_local_only,
                ],
            )
        )
    else:
        addressing = output("ipconfig", "getsummary", leg)
        if "IPv4 :" in addressing or "ConfigMethod : LinkLocal" not in addressing:
            changes.append(("YoRHa leg link-local only", link_local_only))

    current = ac_power()
    drift = {key: value for key, value in AC_POWER.items() if current.get(key) != value}
    if drift:
        flags = [item for pair in drift.items() for item in pair]
        changes.append((f"AC power {drift}", [["sudo", "-n", "pmset", "-c", *flags]]))
    charge_limit = [
        "/usr/bin/osascript",
        "-l",
        "JavaScript",
        str(Path(__file__).with_name("charge_limit.js")),
    ]
    if int(output(*charge_limit)) != CHARGE_LIMIT:
        changes.append(
            (
                f"battery charge limit {CHARGE_LIMIT}%",
                [[*charge_limit, str(CHARGE_LIMIT)]],
            )
        )
    if not re.search(r"^\s*SleepDisabled\s+1$", output("pmset", "-g"), re.MULTILINE):
        changes.append(
            ("sleep disabled", [["sudo", "-n", "pmset", "-a", "disablesleep", "1"]])
        )
    # A sleeping display, a screen saver, or a locked screen hides every window from
    # accessibility and drops Screen Sharing's keys, so no agent can reach the desktop
    # until someone types the password at the Mac.
    if screen_saver_idle() != "0":
        changes.append(
            (
                "screen saver off",
                [
                    [
                        "defaults",
                        "-currentHost",
                        "write",
                        "com.apple.screensaver",
                        "idleTime",
                        "-int",
                        "0",
                    ]
                ],
            )
        )
    if screen_lock_on():
        changes.append(
            (
                "screen lock off",
                [["sysadminctl", "-screenLock", "off", "-password", "-"]],
            )
        )
    if "Restart After Freeze: On" not in output(
        "sudo", "-n", "systemsetup", "-getrestartfreeze"
    ):
        changes.append(
            (
                "restart after freeze",
                [["sudo", "-n", "systemsetup", "-setrestartfreeze", "on"]],
            )
        )
    for name, (label, plist) in SYSTEM_DAEMONS.items():
        if not daemon_loaded(label):
            changes.append(
                (
                    name,
                    [
                        ["sudo", "-n", "launchctl", "enable", f"system/{label}"],
                        ["sudo", "-n", "launchctl", "bootstrap", "system", plist],
                    ],
                )
            )
        elif replaced_since_start(f"system/{label}", Path(plist)):
            changes.append(
                (
                    f"{name} on its updated code",
                    [["sudo", "-n", "launchctl", "kickstart", "-k", f"system/{label}"]],
                )
            )
    for plist in sorted(
        (Path.home() / "Library/LaunchAgents").glob("dev.mise.*.plist")
    ):
        job = f"gui/{os.getuid()}/{plist.stem}"
        if spawn_failed(job):
            changes.append(
                (
                    f"{plist.stem} after its failed spawn",
                    [
                        ["launchctl", "bootout", job],
                        ["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)],
                    ],
                )
            )
        elif replaced_since_start(job, plist):
            changes.append(
                (
                    f"{plist.stem} on its updated code",
                    [["launchctl", "kickstart", "-k", job]],
                )
            )
    # An agent's first browse call starts the relay, which serves that binary until it stops.
    relay = json.loads(output("browse", "status", "--json"))["relay"]
    if "version" in relay and relay["version"] != output("browse", "version").strip():
        changes.append(
            (
                f"Browse relay {relay['version']} on its updated CLI",
                [["browse", "restart"]],
            )
        )
    printer, uri = PRINTER
    device = subprocess.run(
        ["lpstat", "-v", printer], text=True, capture_output=True
    ).stdout
    if f"device for {printer}: {uri}" not in device:
        driver = [] if device else ["-m", "everywhere"]
        changes.append(
            (
                f"printer {printer}",
                [["lpadmin", "-p", printer, "-E", "-v", uri, *driver]],
            )
        )
    # Through cfprefsd, because tmutil's writes reach the plist file only later.
    time_machine = plistlib.loads(
        output(
            "defaults", "export", "/Library/Preferences/com.apple.TimeMachine", "-"
        ).encode(),
        aware_datetime=True,
    )
    destinations = {
        destination["DestinationID"]: destination.get("NetworkURL")
        for destination in time_machine.get("Destinations", [])
    }
    stale_backup = None
    if list(destinations.values()) == [TIME_MACHINE]:
        latest = max(
            time_machine["Destinations"][0].get("SnapshotDates", []), default=None
        )
        if latest is None or datetime.now(UTC) - latest > TIME_MACHINE_STALE:
            stale_backup = f"server: Time Machine's last completed backup is {latest or 'none'}; see `tmutil status` and backupd's log"
    else:
        changes.append(
            (
                f"Time Machine destination {TIME_MACHINE}",
                [
                    *(
                        ["sudo", "-n", "tmutil", "removedestination", destination]
                        for destination in destinations
                    ),
                    ["sudo", "-n", "tmutil", "setdestination", "-p", TIME_MACHINE],
                ],
            )
        )
    if not time_machine.get("AutoBackup"):
        changes.append(
            ("Time Machine automatic backups", [["sudo", "-n", "tmutil", "enable"]])
        )
    skipped = set(time_machine.get("SkipPaths", []))
    if skipped != set(TIME_MACHINE_SKIPPED):
        changes.append(
            (
                f"Time Machine exclusions {TIME_MACHINE_SKIPPED}",
                [
                    *(
                        ["sudo", "-n", "tmutil", "removeexclusion", "-p", path]
                        for path in sorted(skipped - set(TIME_MACHINE_SKIPPED))
                    ),
                    *(
                        ["sudo", "-n", "tmutil", "addexclusion", "-p", path]
                        for path in sorted(set(TIME_MACHINE_SKIPPED) - skipped)
                    ),
                ],
            )
        )
    if "DOES NOT REQUIRE" not in output("automationmodetool"):
        changes.append(
            (
                "Automation Mode without authentication",
                [
                    [
                        "sudo",
                        "-n",
                        "automationmodetool",
                        "enable-automationmode-without-authentication",
                    ]
                ],
            )
        )

    for name, commands in changes:
        if args.check:
            print(f"server: would set {name}")
            continue
        for command in commands:
            # sysadminctl reads the password from stdin and refuses while the screen is locked.
            if command[:2] == ["sysadminctl", "-screenLock"]:
                subprocess.run(
                    command, input=login_password() + "\n", text=True, check=True
                )
            # tmutil keeps the share's password in the System keychain for backupd.
            elif command[:4] == ["sudo", "-n", "tmutil", "setdestination"]:
                subprocess.run(
                    command, input=samba_password() + "\n", text=True, check=True
                )
            else:
                subprocess.run(command, check=True)
        print(f"server: set {name}")
    for app in KEPT_OPEN:
        if (pid := app_pid(app)) is None or (reason := stale_app(app, pid)) is None:
            continue
        if args.check:
            print(f"server: would restart {app}: {reason}")
            continue
        print(f"server: restarting {app}: {reason}")
        restart_app(app, pid)
        print(f"server: set {app} on its updated code")
    # A daemon restarted under a reconcile can come up without grants TCC still
    # holds for it; starting it again picks them up.
    if missing := cua_driver_missing_grants():
        if args.check:
            print(f"server: would restart Cua Driver, which lacks {missing}")
        else:
            subprocess.run(["launchctl", "kickstart", "-k", CUA_DRIVER_JOB], check=True)
            if missing := cua_driver_missing_grants():
                raise SystemExit(
                    f"server: Cua Driver lacks {', '.join(missing)}; grant it in System Settings > Privacy & Security"
                )
            print("server: set Cua Driver on its grants")
    # An App Store update leaves Xcode's system packages behind. Until they are
    # installed every simctl call blocks on an installer that needs root, so the
    # simulator runtime can only be asked about afterwards.
    first_launch_pending = (
        subprocess.run(["xcodebuild", "-checkFirstLaunchStatus"]).returncode != 0
    )
    if first_launch_pending and args.check:
        print("server: would set Xcode first-launch packages")
    else:
        if first_launch_pending:
            subprocess.run(["sudo", "-n", "xcodebuild", "-runFirstLaunch"], check=True)
            print("server: set Xcode first-launch packages")
        if not ios_simulator_runtime():
            if args.check:
                print("server: would set iOS Simulator runtime")
            else:
                subprocess.run(["xcodebuild", "-downloadPlatform", "iOS"], check=True)
                print("server: set iOS Simulator runtime")
    if stale_backup:
        raise SystemExit(stale_backup)


if __name__ == "__main__":
    main()
