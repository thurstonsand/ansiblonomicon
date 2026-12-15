"""Reconcile persistent Windows SMB network drives and their stored credentials."""

import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import os
from pathlib import Path
import socket
import subprocess
import sys
import tomllib
from typing import cast
import winreg

if sys.platform != "win32":
    raise SystemExit("Windows drive configuration runs only on Windows")

REPO_ROOT = Path(__file__).resolve().parents[3]
FNOX_HOST = REPO_ROOT / "scripts/fnox_host.py"

DRIVE_NO_ROOT_DIR = 1
DRIVE_REMOTE = 4

NO_ERROR = 0
ERROR_MORE_DATA = 234
ERROR_NOT_FOUND = 1168
ERROR_CONNECTION_UNAVAIL = 1201
ERROR_SESSION_CREDENTIAL_CONFLICT = 1219
ERROR_NOT_CONNECTED = 2250

RESOURCETYPE_DISK = 1
CONNECT_UPDATE_PROFILE = 0x00000001

SHCNE_DRIVEREMOVED = 0x00000080
SHCNE_DRIVEADD = 0x00000100
SHCNF_PATHW = 0x0005

CRED_TYPE_DOMAIN_PASSWORD = 2
CRED_PERSIST_LOCAL_MACHINE = 2
CRED_PERSIST_ENTERPRISE = 3

SMB_PORT = 445
REACHABILITY_TIMEOUT_SECONDS = 2.0


@dataclass(frozen=True)
class Drive:
    letter: str
    remote: str
    host: str
    username: str
    password_secret: str

    @property
    def local(self) -> str:
        return f"{self.letter}:"


class NetResource(ctypes.Structure):
    _fields_ = [
        ("scope", wintypes.DWORD),
        ("type", wintypes.DWORD),
        ("display_type", wintypes.DWORD),
        ("usage", wintypes.DWORD),
        ("local_name", wintypes.LPWSTR),
        ("remote_name", wintypes.LPWSTR),
        ("comment", wintypes.LPWSTR),
        ("provider", wintypes.LPWSTR),
    ]


class Credential(ctypes.Structure):
    _fields_ = [
        ("flags", wintypes.DWORD),
        ("type", wintypes.DWORD),
        ("target_name", wintypes.LPWSTR),
        ("comment", wintypes.LPWSTR),
        ("last_written", wintypes.FILETIME),
        ("credential_blob_size", wintypes.DWORD),
        ("credential_blob", ctypes.POINTER(ctypes.c_ubyte)),
        ("persist", wintypes.DWORD),
        ("attribute_count", wintypes.DWORD),
        ("attributes", ctypes.c_void_p),
        ("target_alias", wintypes.LPWSTR),
        ("user_name", wintypes.LPWSTR),
    ]


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
kernel32.GetDriveTypeW.restype = wintypes.UINT

mpr = ctypes.WinDLL("mpr", use_last_error=True)
mpr.WNetGetConnectionW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
mpr.WNetGetConnectionW.restype = wintypes.DWORD
mpr.WNetAddConnection2W.argtypes = [
    ctypes.POINTER(NetResource),
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
    wintypes.DWORD,
]
mpr.WNetAddConnection2W.restype = wintypes.DWORD
mpr.WNetCancelConnection2W.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.BOOL,
]
mpr.WNetCancelConnection2W.restype = wintypes.DWORD

advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
advapi32.CredReadW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    ctypes.POINTER(ctypes.POINTER(Credential)),
]
advapi32.CredReadW.restype = wintypes.BOOL
advapi32.CredWriteW.argtypes = [ctypes.POINTER(Credential), wintypes.DWORD]
advapi32.CredWriteW.restype = wintypes.BOOL
advapi32.CredFree.argtypes = [ctypes.c_void_p]
advapi32.CredFree.restype = None

shell32 = ctypes.WinDLL("shell32", use_last_error=True)
shell32.SHChangeNotify.argtypes = [
    wintypes.LONG,
    wintypes.UINT,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
]
shell32.SHChangeNotify.restype = None


def parse_drives(declared: Path) -> list[Drive]:
    with declared.open("rb") as stream:
        raw = tomllib.load(stream).get("drives", {})
    if not isinstance(raw, dict):
        raise ValueError("drives: expected a table")
    drives: list[Drive] = []
    required = {"remote", "username", "password_secret"}
    for letter, raw_entry in cast(dict[object, object], raw).items():
        if (
            not isinstance(letter, str)
            or len(letter) != 1
            or not letter.isascii()
            or not letter.isupper()
        ):
            raise ValueError(
                f"drives.{letter}: key must be a single uppercase ASCII drive letter"
            )
        if not isinstance(raw_entry, dict):
            raise ValueError(f"drives.{letter}: expected a table")
        entry = cast(dict[str, object], raw_entry)
        if missing := required - entry.keys():
            raise ValueError(
                f"drives.{letter}: missing required keys: {', '.join(sorted(missing))}"
            )
        if extra := entry.keys() - required:
            raise ValueError(
                f"drives.{letter}: unsupported keys: {', '.join(sorted(extra))}"
            )
        remote = entry["remote"]
        username = entry["username"]
        password_secret = entry["password_secret"]
        if (
            not isinstance(remote, str)
            or not remote.startswith("\\\\")
            or remote.endswith("\\")
        ):
            raise ValueError(
                f"drives.{letter}: remote must be a UNC path like \\\\host\\share"
            )
        parts = remote.removeprefix("\\\\").split("\\")
        if len(parts) < 2 or any(not part for part in parts):
            raise ValueError(
                f"drives.{letter}: remote must include both host and share"
            )
        if not isinstance(username, str) or not username:
            raise ValueError(f"drives.{letter}: username must be a nonempty string")
        if not isinstance(password_secret, str) or not password_secret:
            raise ValueError(
                f"drives.{letter}: password_secret must be a nonempty string"
            )
        drives.append(Drive(letter, remote, parts[0], username, password_secret))
    return drives


def persistent_remote(letter: str) -> str | None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"Network\\{letter}") as key:
            value, kind = winreg.QueryValueEx(key, "RemotePath")
    except FileNotFoundError:
        return None
    if kind != winreg.REG_SZ or not isinstance(value, str):
        return None
    return value


def live_mapping(letter: str) -> tuple[str, str | None]:
    local = f"{letter}:"
    size = wintypes.DWORD(1024)
    buffer = ctypes.create_unicode_buffer(size.value)
    code = mpr.WNetGetConnectionW(local, buffer, ctypes.byref(size))
    if code == ERROR_MORE_DATA:
        buffer = ctypes.create_unicode_buffer(size.value)
        code = mpr.WNetGetConnectionW(local, buffer, ctypes.byref(size))
    if code == NO_ERROR:
        return "connected", buffer.value
    if code == ERROR_CONNECTION_UNAVAIL:
        return "disconnected", buffer.value
    if code == ERROR_NOT_CONNECTED:
        return "unmapped", None
    raise ctypes.WinError(code)


def stored_credential(host: str) -> tuple[str, int] | None:
    pointer = ctypes.POINTER(Credential)()
    if not advapi32.CredReadW(
        host, CRED_TYPE_DOMAIN_PASSWORD, 0, ctypes.byref(pointer)
    ):
        error = ctypes.get_last_error()
        if error == ERROR_NOT_FOUND:
            return None
        raise ctypes.WinError(error)
    try:
        credential = pointer.contents
        return credential.user_name or "", int(credential.persist)
    finally:
        advapi32.CredFree(pointer)


def write_credential(host: str, username: str, password: str) -> None:
    encoded = password.encode("utf-16-le")
    blob = (ctypes.c_ubyte * len(encoded)).from_buffer_copy(encoded)
    credential = Credential(
        type=CRED_TYPE_DOMAIN_PASSWORD,
        target_name=host,
        credential_blob_size=len(encoded),
        credential_blob=blob,
        persist=CRED_PERSIST_ENTERPRISE,
        user_name=username,
    )
    if not advapi32.CredWriteW(ctypes.byref(credential), 0):
        raise ctypes.WinError(ctypes.get_last_error())


def announce_drive(letter: str, event: int) -> None:
    shell32.SHChangeNotify(event, SHCNF_PATHW, f"{letter}:\\", None)


def cancel_connection(name: str, *, persistent: bool) -> None:
    flags = CONNECT_UPDATE_PROFILE if persistent else 0
    code = mpr.WNetCancelConnection2W(name, flags, False)
    if code not in (NO_ERROR, ERROR_NOT_CONNECTED):
        raise ctypes.WinError(code)
    if code == NO_ERROR and len(name) == 2 and name[1] == ":":
        announce_drive(name[0], SHCNE_DRIVEREMOVED)


def add_mapping(drive: Drive, password: str) -> None:
    resource = NetResource(
        type=RESOURCETYPE_DISK,
        local_name=drive.local,
        remote_name=drive.remote,
    )
    code = mpr.WNetAddConnection2W(
        ctypes.byref(resource), password, drive.username, CONNECT_UPDATE_PROFILE
    )
    if code == ERROR_SESSION_CREDENTIAL_CONFLICT:
        cancel_connection(drive.remote, persistent=False)
        cancel_connection(f"\\\\{drive.host}\\IPC$", persistent=False)
        code = mpr.WNetAddConnection2W(
            ctypes.byref(resource), password, drive.username, CONNECT_UPDATE_PROFILE
        )
    if code != NO_ERROR:
        raise ctypes.WinError(code)
    announce_drive(drive.letter, SHCNE_DRIVEADD)


def reachable(host: str) -> bool:
    try:
        with socket.create_connection(
            (host, SMB_PORT), timeout=REACHABILITY_TIMEOUT_SECONDS
        ):
            return True
    except OSError:
        return False


def read_secret(name: str) -> str:
    result = subprocess.run(
        [sys.executable, str(FNOX_HOST), "get", name],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip()
        raise RuntimeError(
            f"failed to resolve secret {name}" + (f": {detail}" if detail else "")
        )
    secret = result.stdout.removesuffix("\n").removesuffix("\r")
    if not secret:
        raise RuntimeError(f"secret {name} resolved to an empty value")
    return secret


def is_converged(
    drive: Drive,
    persisted: str | None,
    status: str,
    active_remote: str | None,
    credential: tuple[str, int] | None,
) -> tuple[bool, bool, bool]:
    persisted_ok = (
        persisted is not None and persisted.casefold() == drive.remote.casefold()
    )
    live_ok = (
        status == "connected"
        and active_remote is not None
        and active_remote.casefold() == drive.remote.casefold()
    )
    cred_ok = (
        credential is not None
        and credential[0].casefold() == drive.username.casefold()
        and credential[1] >= CRED_PERSIST_LOCAL_MACHINE
    )
    return persisted_ok, live_ok, cred_ok


def describe_drift(
    drive: Drive,
    persisted: str | None,
    status: str,
    active_remote: str | None,
    credential: tuple[str, int] | None,
    *,
    persisted_ok: bool,
    live_ok: bool,
    cred_ok: bool,
) -> str:
    reasons: list[str] = []
    if not live_ok:
        if status == "unmapped":
            reasons.append("unmapped")
        elif status == "disconnected":
            reasons.append(f"disconnected ({active_remote})")
        else:
            reasons.append(f"mapped to {active_remote}")
    if not persisted_ok:
        if persisted is None:
            reasons.append("not persistent")
        else:
            reasons.append(f"persisted to {persisted}")
    if not cred_ok:
        if credential is None:
            reasons.append("credential missing")
        elif credential[0].casefold() != drive.username.casefold():
            reasons.append(f"credential user {credential[0]!r}")
        else:
            reasons.append("credential not persistent")
    return f"windows-system: drive {drive.local}: {', '.join(reasons)} -> {drive.remote} ({drive.username})"


def reconcile_drives(declared: Path, *, check: bool) -> None:
    for drive in parse_drives(declared):
        drive_type = kernel32.GetDriveTypeW(f"{drive.local}\\")
        if drive_type not in (DRIVE_NO_ROOT_DIR, DRIVE_REMOTE):
            raise RuntimeError(
                f"drive {drive.local}: already in use by a local volume (type {drive_type})"
            )
        persisted = persistent_remote(drive.letter)
        status, active_remote = live_mapping(drive.letter)
        credential = stored_credential(drive.host)
        persisted_ok, live_ok, cred_ok = is_converged(
            drive, persisted, status, active_remote, credential
        )
        if persisted_ok and live_ok and cred_ok:
            continue
        if not reachable(drive.host):
            print(
                f"windows-system: drive {drive.local}: {drive.host} unreachable, skipped"
            )
            continue
        print(
            describe_drift(
                drive,
                persisted,
                status,
                active_remote,
                credential,
                persisted_ok=persisted_ok,
                live_ok=live_ok,
                cred_ok=cred_ok,
            )
        )
        if check:
            continue
        if persisted_ok and live_ok:
            password = read_secret(drive.password_secret)
            write_credential(drive.host, drive.username, password)
        else:
            reconnected = False
            if persisted_ok and cred_ok and status == "disconnected":
                try:
                    with os.scandir(f"{drive.local}\\") as entries:
                        next(entries, None)
                    status_after, remote_after = live_mapping(drive.letter)
                    reconnected = (
                        status_after == "connected"
                        and remote_after is not None
                        and remote_after.casefold() == drive.remote.casefold()
                    )
                except OSError:
                    reconnected = False
            if not reconnected:
                password = read_secret(drive.password_secret)
                write_credential(drive.host, drive.username, password)
                if status != "unmapped" or persisted is not None:
                    cancel_connection(drive.local, persistent=True)
                add_mapping(drive, password)
        persisted_after = persistent_remote(drive.letter)
        status_after, remote_after = live_mapping(drive.letter)
        cred_after = stored_credential(drive.host)
        if not all(
            is_converged(drive, persisted_after, status_after, remote_after, cred_after)
        ) or not os.path.isdir(f"{drive.local}\\"):
            raise RuntimeError(f"drive {drive.local}: still differs after apply")
