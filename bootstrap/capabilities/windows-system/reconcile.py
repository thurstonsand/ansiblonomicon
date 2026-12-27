#!/usr/bin/env python3
"""Reconcile Windows appearance, time zone and registry values, elevating once for machine keys."""

import argparse
import configparser
import ctypes
from dataclasses import dataclass
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import tomllib
from typing import cast
import winreg
import xml.etree.ElementTree as ET

if sys.platform == "win32":
    from displays import reconcile_displays
    from drives import reconcile_drives
else:
    raise SystemExit("windows-system runs only on Windows")

HIVES = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER}
TYPES = {int: winreg.REG_DWORD, str: winreg.REG_SZ}
KEYBOARD_RESPONSE = r"Control Panel\Accessibility\Keyboard Response"
BITLOCKER_UEFI_PCRS = r"SOFTWARE\Policies\Microsoft\FVE\OSPlatformValidation_UEFI"
ELEVATE = """
$process = Start-Process -FilePath $env:WINDOWS_SYSTEM_PYTHON `
  -ArgumentList $env:WINDOWS_SYSTEM_ARGUMENTS -Verb RunAs -WindowStyle Hidden `
  -Wait -PassThru
exit $process.ExitCode
"""


@dataclass(frozen=True)
class Value:
    hive: str
    key: str
    name: str
    data: int | str

    def __str__(self) -> str:
        return f"{self.hive}\\{self.key}\\{self.name}"


def declarations(path: Path) -> tuple[str, list[Value]]:
    with path.open("rb") as source:
        declared = tomllib.load(source)
    timezone = cast(str, declared["timezone"])
    registry = cast(dict[str, dict[str, object]], declared["registry"])
    values: list[Value] = []
    for location, entries in registry.items():
        hive, key = location.split("\\", 1)
        if hive not in HIVES:
            raise ValueError(f"{location}: hive must be one of {', '.join(HIVES)}")
        for name, data in entries.items():
            if type(data) not in TYPES:
                raise ValueError(f"{location}\\{name}: expected an integer or string")
            values.append(Value(hive, key, name, cast(int | str, data)))
    return timezone, values


def current_timezone() -> str:
    return subprocess.run(
        ["tzutil", "/g"], capture_output=True, text=True, check=True
    ).stdout.strip()


def current(value: Value) -> tuple[object, int] | None:
    try:
        with winreg.OpenKey(HIVES[value.hive], value.key) as key:
            return cast(tuple[object, int], winreg.QueryValueEx(key, value.name))
    except FileNotFoundError:
        return None


def drifted(values: list[Value]) -> list[Value]:
    return [
        value
        for value in values
        if current(value) != (value.data, TYPES[type(value.data)])
    ]


def write(value: Value) -> None:
    if value.hive == "HKCU" and value.key.casefold() == r"control panel\keyboard":
        actions = {"KeyboardDelay": 0x0017, "KeyboardSpeed": 0x000B}
        if value.name in actions:
            # Update the live session and user profile; registry writes alone need a new login.
            if not ctypes.windll.user32.SystemParametersInfoW(
                actions[value.name], int(value.data), None, 0x3
            ):
                raise ctypes.WinError()
            return
    with winreg.CreateKeyEx(
        HIVES[value.hive], value.key, 0, winreg.KEY_SET_VALUE
    ) as key:
        winreg.SetValueEx(key, value.name, 0, TYPES[type(value.data)], value.data)


def elevate(declared: Path) -> None:
    script = str(Path(__file__).resolve())
    result = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ELEVATE],
        env={
            **os.environ,
            "WINDOWS_SYSTEM_PYTHON": sys.executable,
            "WINDOWS_SYSTEM_ARGUMENTS": subprocess.list2cmdline(
                [script, "--declarations", str(declared), "--registry-only"]
            ),
        },
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"elevated apply exited {result.returncode}")


def announce_environment() -> None:
    """Tell running programs, Explorer above all, that user variables changed."""
    hwnd_broadcast, wm_settingchange, smto_abortifhung = 0xFFFF, 0x1A, 0x2
    ctypes.windll.user32.SendMessageTimeoutW(
        hwnd_broadcast, wm_settingchange, 0, "Environment", smto_abortifhung, 5000, None
    )


class FilterKeys(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("wait_ms", ctypes.c_uint32),
        ("delay_ms", ctypes.c_uint32),
        ("repeat_ms", ctypes.c_uint32),
        ("bounce_ms", ctypes.c_uint32),
    ]


def apply_keyboard_response() -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEYBOARD_RESPONSE) as key:
        settings = FilterKeys(
            ctypes.sizeof(FilterKeys),
            int(winreg.QueryValueEx(key, "Flags")[0]),
            int(winreg.QueryValueEx(key, "DelayBeforeAcceptance")[0]),
            int(winreg.QueryValueEx(key, "AutoRepeatDelay")[0]),
            int(winreg.QueryValueEx(key, "AutoRepeatRate")[0]),
            int(winreg.QueryValueEx(key, "BounceTime")[0]),
        )
    # SPI_SETFILTERKEYS applies all timings together and broadcasts the change.
    if not ctypes.windll.user32.SystemParametersInfoW(
        0x0033, settings.size, ctypes.byref(settings), 0x3
    ):
        raise ctypes.WinError()


def reconcile_theme(declared: Path, *, check: bool) -> None:
    with declared.open("rb") as stream:
        settings = cast(dict[str, str] | None, tomllib.load(stream).get("theme"))
    if settings is None:
        return
    source = (declared.parent / settings["source"]).resolve(strict=True)
    wallpaper = (declared.parent / settings["wallpaper"]).resolve(strict=True)
    theme = configparser.ConfigParser(interpolation=None)
    theme.optionxform = lambda optionstr: optionstr
    theme.read_string(source.read_text(encoding="utf-8"))
    theme[r"Control Panel\Desktop"]["Wallpaper"] = str(wallpaper)
    rendered = io.StringIO()
    theme.write(rendered, space_around_delimiters=False)
    content = rendered.getvalue()
    destination = (
        Path(os.environ["LOCALAPPDATA"]) / "Microsoft/Windows/Themes" / settings["name"]
    )
    styles = theme["VisualStyles"]
    personalize = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
    expected = [
        Value(
            "HKCU", personalize, "AppsUseLightTheme", int(styles["AppMode"] == "Light")
        ),
        Value(
            "HKCU",
            personalize,
            "SystemUsesLightTheme",
            int(styles["SystemMode"] == "Light"),
        ),
        Value(
            "HKCU",
            r"Software\Microsoft\Windows\DWM",
            "ColorizationColor",
            int(styles["ColorizationColor"], 16),
        ),
        Value(
            "HKCU",
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\Wallpapers",
            "BackgroundType",
            0,
        ),
        *(
            Value(
                "HKCU",
                r"Control Panel\Desktop",
                key,
                theme[r"Control Panel\Desktop"][key],
            )
            for key in ("Wallpaper", "WallpaperStyle", "TileWallpaper")
        ),
    ]
    if (
        destination.exists()
        and destination.read_text(encoding="utf-16") == content
        and not drifted(expected)
    ):
        return
    print(f"windows-system: theme: {theme['Theme']['DisplayName']} ({wallpaper.name})")
    if check:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-16")
    # Let Windows derive its accent shades and notify apps; registry writes alone leave cached colours stale.
    os.startfile(destination)
    deadline = time.monotonic() + 30
    while remaining := drifted(expected):
        if time.monotonic() >= deadline:
            raise RuntimeError("theme still differs: " + ", ".join(map(str, remaining)))
        time.sleep(0.25)


def current_wifi_mode(name: str) -> str:
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(
            [
                "netsh",
                "wlan",
                "export",
                "profile",
                f"name={name}",
                f"folder={directory}",
            ],
            capture_output=True,
            check=True,
        )
        profiles = list(Path(directory).glob("*.xml"))
        if not profiles:
            raise FileNotFoundError(
                f"Wi-Fi profile {name!r} is not saved on this machine"
            )
        if len(profiles) != 1:
            raise ValueError(f"Wi-Fi profile {name!r} exists on multiple interfaces")
        mode = ET.parse(profiles[0]).findtext(
            "{http://www.microsoft.com/networking/WLAN/profile/v1}connectionMode"
        )
        if mode not in ("auto", "manual"):
            raise ValueError(f"Wi-Fi profile {name!r} has unexpected mode {mode!r}")
        return mode


def reconcile_wifi(declared: Path, *, check: bool) -> None:
    with declared.open("rb") as stream:
        profiles = cast(dict[str, str], tomllib.load(stream).get("wifi", {}))
    for name, mode in profiles.items():
        if mode not in ("auto", "manual"):
            raise ValueError(f"wifi.{name}: expected 'auto' or 'manual', got {mode!r}")
    for name, mode in profiles.items():
        before = current_wifi_mode(name)
        if before == mode:
            continue
        print(f"windows-system: Wi-Fi {name!r}: {before} -> {mode}")
        if check:
            continue
        subprocess.run(
            [
                "netsh",
                "wlan",
                "set",
                "profileparameter",
                f"name={name}",
                f"connectionmode={mode}",
            ],
            check=True,
        )
        if current_wifi_mode(name) != mode:
            raise RuntimeError(f"Wi-Fi profile {name!r} still differs")


def tpm_pcr_profile(drive: str) -> list[int] | None:
    result = subprocess.run(
        ["manage-bde", "-protectors", "-get", drive, "-type", "tpm"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        if "No key protectors found" in result.stdout:
            return None
        detail = (result.stdout + result.stderr).strip()
        raise RuntimeError(f"manage-bde -protectors -get {drive} failed: {detail}")
    match = re.search(
        r"PCR Validation Profile:[ \t]*\r?\n[ \t]*([0-9, ]+)", result.stdout
    )
    if match is None:
        raise RuntimeError(f"could not parse PCR Validation Profile for {drive}")
    return sorted(int(part) for part in match.group(1).split(",") if part.strip())


def has_recovery_password(drive: str) -> bool:
    result = subprocess.run(
        ["manage-bde", "-protectors", "-get", drive, "-type", "recoverypassword"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and "Numerical Password:" in result.stdout


def reconcile_bitlocker_tpm(values: list[Value]) -> None:
    policy = {
        value.name: value.data
        for value in values
        if value.hive == "HKLM"
        and value.key.casefold() == BITLOCKER_UEFI_PCRS.casefold()
    }
    if policy.get("Enabled") != 1:
        return
    expected = sorted(
        int(name) for name, data in policy.items() if name.isdigit() and data == 1
    )
    drive = os.environ.get("SYSTEMDRIVE", "C:")
    current_pcrs = tpm_pcr_profile(drive)
    if current_pcrs is None or current_pcrs == expected:
        return
    if not has_recovery_password(drive):
        raise RuntimeError(
            f"refusing to replace {drive} TPM protector without a recovery password"
        )
    subprocess.run(
        ["manage-bde", "-protectors", "-delete", drive, "-type", "tpm"],
        check=True,
    )
    subprocess.run(
        ["manage-bde", "-protectors", "-add", drive, "-tpm"],
        check=True,
    )
    after = tpm_pcr_profile(drive)
    if after != expected:
        raise RuntimeError(
            f"BitLocker TPM PCR profile is {after!r}, expected {expected!r}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--declarations", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--registry-only", action="store_true")
    args = parser.parse_args()
    declared = cast(Path, args.declarations).resolve()
    timezone, values = declarations(declared)
    zone = timezone
    if not args.registry_only:
        reconcile_wifi(declared, check=args.check)
        reconcile_drives(declared, check=args.check)
        reconcile_displays(declared, check=args.check)
        reconcile_theme(declared, check=args.check)
        zone = current_timezone()
        if zone != timezone:
            print(f"windows-system: time zone: {zone!r} -> {timezone!r}")
    pending = drifted(values)
    for value in pending:
        before = current(value)
        shown = "unset" if before is None else repr(before[0])
        print(f"windows-system: {value}: {shown} -> {value.data!r}")
    if args.check:
        return
    # Users hold the time zone privilege by default, so this needs no elevation.
    if not args.registry_only and zone != timezone:
        subprocess.run(["tzutil", "/s", timezone], check=True)
        if current_timezone() != timezone:
            raise RuntimeError(f"time zone is still {current_timezone()!r}")
    if not pending:
        return
    if any(value.hive == "HKLM" for value in pending) and not (
        ctypes.windll.shell32.IsUserAnAdmin()
    ):
        elevate(declared)
    else:
        for value in pending:
            write(value)
        if any(
            value.hive == "HKLM"
            and value.key.casefold() == BITLOCKER_UEFI_PCRS.casefold()
            for value in pending
        ):
            reconcile_bitlocker_tpm(values)
    if any(
        value.hive == "HKCU" and value.key.casefold() == KEYBOARD_RESPONSE.casefold()
        for value in pending
    ):
        apply_keyboard_response()
    if remaining := drifted(pending):
        raise RuntimeError("still differs: " + ", ".join(map(str, remaining)))
    if any(value.key.casefold() == "environment" for value in pending):
        announce_environment()


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        print(f"windows-system: {error}", file=sys.stderr)
        raise SystemExit(1) from error
