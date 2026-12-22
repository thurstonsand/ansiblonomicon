"""Select a declared host identity and delegate secret resolution to fnox."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tomllib
from typing import cast

from automation_identity import (
    IdentityError,
    clean_environment,
    identity_path,
    read_identity,
)

ROOT = Path(__file__).resolve().parents[1]
HOST_PROFILES = {
    "no9-type-s": "omarchy",
    "pod153": "macos",
    "ML-DFC6YK6VJQ": "work",
    "pod042": "pod042",
    "eve": "windows",
}
PROFILES = ("macos", "work", "pod042", "omarchy", "windows", "orb")
TOKEN_NAME = "FNOX_HOST_OP_TOKEN"


class ConfigurationError(Exception):
    pass


def select_profile(hostname: str, *, orb: bool) -> str:
    if orb:
        return "orb"
    short_hostname = hostname.split(".", 1)[0]
    if short_hostname not in HOST_PROFILES:
        raise ConfigurationError(
            f"unregistered host {short_hostname!r}; expected "
            + ", ".join(HOST_PROFILES)
        )
    return HOST_PROFILES[short_hostname]


def table(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ConfigurationError(f"{label} must be a table")
    return cast(dict[str, object], value)


def load_declaration(path: Path, *, host: bool) -> set[str]:
    with path.open("rb") as source:
        config = tomllib.load(source)
    allowed = {
        "root",
        "env",
        "if_missing",
        "prompt_auth",
        "daemon",
        "providers",
        "secrets",
    }
    if host:
        allowed.add("import")
    if extra := config.keys() - allowed:
        raise ConfigurationError(f"{path.name}: unsupported settings: {sorted(extra)}")
    if host and config.get("import") != ["fnox.toml"]:
        raise ConfigurationError(f"{path.name}: must import only fnox.toml")
    required = {"env": "exec", "if_missing": "error", "prompt_auth": False}
    for key, value in required.items():
        if (not host or key in config) and config.get(key) != value:
            raise ConfigurationError(f"{path.name}: {key} must be {value!r}")
    if (not host or "daemon" in config) and config.get("daemon") != {"enabled": False}:
        raise ConfigurationError(f"{path.name}: daemon must be disabled")
    if not host and config.get("root") is not True:
        raise ConfigurationError(f"{path.name}: root must be true")
    secrets = table(config.get("secrets", {}), f"{path.name}: secrets")
    for name, raw_declaration in secrets.items():
        if name == TOKEN_NAME:
            raise ConfigurationError("provider token must not be a host secret")
        declaration = table(raw_declaration, f"{path.name}: {name}")
        if declaration.keys() - {"provider", "value", "env", "description"}:
            raise ConfigurationError(f"{path.name}: {name} has unsupported settings")
        if not declaration.get("provider") or not declaration.get("value"):
            raise ConfigurationError(f"{path.name}: {name} needs provider and value")
        export = declaration.get("env", "exec")
        if export != "exec" and export is not False and export is not True:
            raise ConfigurationError(f"{path.name}: {name} has invalid export policy")
    return set(secrets)


def declared_keys(root: Path) -> set[str]:
    keys = load_declaration(root / "fnox.toml", host=False)
    for profile in PROFILES:
        keys.update(load_declaration(root / f"fnox.{profile}.toml", host=True))
    return keys


def shim_directory(inherited: dict[str, str], home: Path) -> Path:
    if data_directory := inherited.get("MISE_DATA_DIR"):
        return Path(data_directory) / "shims"
    if sys.platform == "win32":
        return Path(inherited["LOCALAPPDATA"]) / "mise/shims"
    share = inherited.get("XDG_DATA_HOME") or str(home / ".local/share")
    return Path(share) / "mise/shims"


def resolver_path(inherited: dict[str, str], home: Path) -> str:
    """Locate `op` and the rest of the resolver's tools without mise shims.

    Fnox shells out to `op`, and a shim answers by resolving the environment of
    whatever directory it was called from, which can lead back into this
    launcher. Drop the shim directory, and where it was the only source of `op`,
    substitute the install it stood for.
    """
    shims = shim_directory(inherited, home)
    path = os.pathsep.join(
        entry
        for entry in inherited.get("PATH", "").split(os.pathsep)
        if entry and Path(entry) != shims
    )
    if shutil.which("op", path=path):
        return path
    installed = subprocess.check_output(
        ["mise", "--no-env", "which", "op"], text=True
    ).strip()
    return os.pathsep.join([str(Path(installed).parent), path])


def authentication_environment(
    profile: str,
    inherited: dict[str, str],
    secret_keys: set[str],
    token: str | None,
    *,
    native_identity: bool = False,
) -> dict[str, str]:
    environment = clean_environment(inherited, secret_keys)
    if profile in {"pod042", "orb"}:
        if not native_identity and (
            not token or not token.strip() or "\n" in token or "\r" in token
        ):
            raise ConfigurationError(f"{profile} requires a nonempty service token")
        environment = {
            key: value
            for key, value in environment.items()
            if not key.startswith("OP_SESSION_")
        }
        if token is not None:
            environment[TOKEN_NAME] = token
    if profile == "work" and (account := inherited.get("FNOX_WORK_ACCOUNT")):
        environment["FNOX_WORK_ACCOUNT"] = account
    return environment


def child_command(command: list[str], environment: dict[str, str]) -> list[str]:
    if "=" in command[0]:
        raise ConfigurationError(
            "exec requires an executable, not an environment assignment"
        )
    if sys.platform == "win32":
        # No env(1) here; the child's environment is built without those keys.
        return command
    scrub = sorted(key for key in environment if key.startswith(("OP_", "FNOX_")))
    args = ["/usr/bin/env"]
    for key in scrub:
        args.extend(["-u", key])
    args.append("--")
    args.extend(command)
    return args


@dataclass
class FnoxCommand:
    argv: list[str]
    environment: dict[str, str]


def prepare_invocation(
    root: Path,
    profile: str,
    operation: str,
    arguments: list[str],
    inherited: dict[str, str],
    token: str | None,
    *,
    fnox: str = "fnox",
    secrets: list[str] | None = None,
) -> FnoxCommand:
    if profile not in PROFILES:
        raise ConfigurationError(f"unsupported profile: {profile}")
    if operation not in {"get", "exec"} or not arguments:
        raise ConfigurationError("expected get NAME or exec COMMAND")
    keys = declared_keys(root)
    declarations = host_declarations(root, profile)
    if operation == "exec":
        validate_execution_names(secrets or [], declarations)
        invocation = child_command(arguments, inherited)
        values = resolve_values(
            root, profile, secrets or [], inherited, token, fnox=fnox
        )
        environment = clean_environment(inherited, keys)
        environment = {
            key: value
            for key, value in environment.items()
            if not key.startswith(("OP_", "FNOX_"))
        }
        environment.update(values)
        return FnoxCommand(invocation, environment)
    if len(arguments) != 1:
        raise ConfigurationError("get requires exactly one secret name")
    validate_names(arguments, declarations)
    return resolver_command(
        root, profile, ["get", *arguments], inherited, token, fnox=fnox
    )


def resolver_command(
    root: Path,
    profile: str,
    arguments: list[str],
    inherited: dict[str, str],
    token: str | None,
    *,
    fnox: str,
) -> FnoxCommand:
    if not inherited.get("HOME"):
        raise ConfigurationError("HOME is required for the native host identity")
    home = Path(inherited["HOME"])
    identity = identity_path(home)
    native = identity.exists() or identity.is_symlink()
    if native:
        configured_token = read_identity(
            identity, None if sys.platform == "win32" else home.stat().st_uid
        )
        if token is not None and token != configured_token:
            raise ConfigurationError("native and injected automation identities differ")
    environment = authentication_environment(
        profile, inherited, declared_keys(root), token, native_identity=native
    )
    environment["FNOX_CONFIG_DIR"] = str(identity.parent)
    environment["PATH"] = resolver_path(inherited, home)
    command = [
        fnox,
        "--config",
        str(root.resolve() / f"fnox.{profile}.toml"),
        "--profile",
        profile,
        "--no-daemon",
        "--non-interactive",
        "--if-missing",
        "error",
        *arguments,
    ]
    return FnoxCommand(command, environment)


def host_declarations(root: Path, profile: str) -> dict[str, dict[str, object]]:
    declarations: dict[str, dict[str, object]] = {}
    for path in (root / "fnox.toml", root / f"fnox.{profile}.toml"):
        load_declaration(path, host=path.name != "fnox.toml")
        with path.open("rb") as source:
            declarations.update(tomllib.load(source).get("secrets", {}))
    return declarations


def validate_names(
    names: list[str], declarations: dict[str, dict[str, object]]
) -> None:
    if not names or any(
        name == TOKEN_NAME or name not in declarations for name in names
    ):
        raise ConfigurationError(
            "request must select declared host secrets, not provider tokens"
        )


def validate_execution_names(
    names: list[str], declarations: dict[str, dict[str, object]]
) -> None:
    validate_names(names, declarations)
    for name in names:
        if declarations[name].get("env") is False:
            raise ConfigurationError(
                f"{name} is get-only and cannot be selected for exec"
            )


def resolved_output(invocation: FnoxCommand, names: list[str]) -> str:
    result = subprocess.run(
        invocation.argv,
        env=invocation.environment,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.strip()
        raise ConfigurationError(
            f"secret resolution failed for {', '.join(names)}"
            + (f": {detail}" if detail else "")
        )
    return result.stdout


def require_value(name: str, value: str) -> str:
    if not value or "\0" in value:
        raise ConfigurationError(
            f"secret resolution returned an invalid value for {name}"
        )
    return value


def resolve_values(
    root: Path,
    profile: str,
    names: list[str],
    inherited: dict[str, str],
    token: str | None,
    *,
    fnox: str = "fnox",
) -> dict[str, str]:
    validate_execution_names(names, host_declarations(root, profile))
    unique = list(dict.fromkeys(names))
    invocation = resolver_command(
        root,
        profile,
        ["env", "--json", "--keys", ",".join(unique)],
        inherited,
        token,
        fnox=fnox,
    )
    values = cast(
        dict[str, str], json.loads(resolved_output(invocation, unique))["set"]
    )
    return {name: require_value(name, values[name]) for name in unique}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--orb", action="store_true", help="Use the supplied Orb service identity"
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("profile")
    get = commands.add_parser("get")
    get.add_argument("name")
    execute = commands.add_parser("exec", allow_abbrev=False)
    execute.add_argument("--secret", action="append", required=True)
    execute.add_argument("command", nargs=argparse.REMAINDER)
    arguments = parser.parse_args()
    profile = select_profile(socket.gethostname(), orb=arguments.orb)
    if arguments.operation == "profile":
        print(profile)
        return 0
    command: list[str] = []
    if arguments.operation == "get":
        command = [arguments.name]
    elif arguments.operation == "exec":
        command = arguments.command
    if arguments.operation == "exec":
        if not command or command[0] != "--":
            parser.error("exec requires a command after --")
        command = command[1:]
        validate_execution_names(arguments.secret, host_declarations(ROOT, profile))
    elif arguments.operation == "get":
        validate_names(command, host_declarations(ROOT, profile))
    if not command:
        parser.error("exec requires a command after --")
    token = None
    binary = "fnox"
    identity = identity_path(Path.home())
    if profile == "orb" and not (identity.exists() or identity.is_symlink()):
        token = os.environ.get("OP_SERVICE_ACCOUNT_TOKEN")
    if profile == "pod042":
        binary = "/usr/local/bin/fnox"
    elif profile in {"macos", "work", "omarchy", "windows"}:
        binary = subprocess.check_output(
            ["mise", "--no-env", "-C", str(ROOT), "which", "fnox"], text=True
        ).strip()
    if arguments.operation == "get":
        invocation = prepare_invocation(
            ROOT, profile, "get", command, dict(os.environ), token, fnox=binary
        )
        value = resolved_output(invocation, command).removesuffix("\n")
        print(require_value(command[0], value))
        return 0
    invocation = prepare_invocation(
        ROOT,
        profile,
        arguments.operation,
        command,
        dict(os.environ),
        token,
        fnox=binary,
        secrets=arguments.secret if arguments.operation == "exec" else None,
    )
    if sys.platform == "win32":
        # Windows exec spawns and returns at once; callers would see the
        # command finish before it ran.
        executable = shutil.which(
            invocation.argv[0], path=invocation.environment.get("PATH")
        )
        if executable is None:
            raise ConfigurationError(f"{invocation.argv[0]} not found on PATH")
        return subprocess.run(
            [executable, *invocation.argv[1:]], env=invocation.environment
        ).returncode
    os.execvpe(invocation.argv[0], invocation.argv, invocation.environment)


def entrypoint() -> None:
    try:
        code = main()
    except (
        ConfigurationError,
        IdentityError,
        OSError,
        tomllib.TOMLDecodeError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"fnox-host: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    raise SystemExit(code)


if __name__ == "__main__":
    entrypoint()
