#!/usr/bin/env python3
"""Install and verify pod042's retained 1Password service token."""

import argparse
from collections.abc import Sequence
import os
from pathlib import Path
import shlex
import socket
import subprocess
import sys

from automation_identity import (
    IdentityError,
    clean_environment,
    current_identity_revision,
    identity_path,
    install_identity,
    verify_identity,
)
import fnox_host
import pod042_reconcile as reconcile

REMOTE_CHECKOUT = "/home/thurstonsand/code/ansiblonomicon"
REMOTE_SCRIPT = f"{REMOTE_CHECKOUT}/scripts/pod042_service_token.py"
DEFAULT_REMOTE = "pod042"
OPERATOR_PUBLIC_KEY = reconcile.TARGET_ROOT / "base" / "files" / "operator.pub"
IDENTITY_AGENT_ENV = "POD042_SSH_IDENTITY_AGENT"
CONTROL_PATH_ENV = "POD042_SSH_CONTROL_PATH"
MAX_TOKEN_BYTES = 65536


class ServiceTokenError(Exception):
    pass


# Delivering this token is the one operation left that reaches pod042 from the
# workstation, so the SSH and checkout-matching helpers live here rather than in
# the reconcile module, which now only ever runs on the machine itself.
def ssh_options() -> list[str]:
    options = ["-i", str(OPERATOR_PUBLIC_KEY), "-o", "IdentitiesOnly=yes"]
    if identity_agent := os.environ.get(IDENTITY_AGENT_ENV):
        options.extend(["-o", f"IdentityAgent={identity_agent}"])
    if control_path := os.environ.get(CONTROL_PATH_ENV):
        options.extend(["-o", f"ControlPath={control_path}"])
    return options


def assert_remote_hostname(host: str) -> None:
    actual = reconcile.command_output(ssh_command(host, ["hostname", "-s"]))
    if actual != reconcile.EXPECTED_HOSTNAME:
        raise ServiceTokenError(
            f"pod042 target requires hostname {reconcile.EXPECTED_HOSTNAME!r}, "
            f"got {actual!r}"
        )


def git_output(repo: Path, *args: str) -> str:
    return reconcile.command_output(["git", "-C", str(repo), *args])


def local_deploy_revision(repo: Path) -> tuple[str, str]:
    if git_output(repo, "status", "--porcelain"):
        raise ServiceTokenError("workstation checkout has local changes")
    branch = git_output(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
    if not branch:
        raise ServiceTokenError("workstation checkout has a detached HEAD")
    try:
        upstream = git_output(
            repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"
        )
    except subprocess.CalledProcessError as error:
        raise ServiceTokenError(
            f"workstation branch {branch!r} has no upstream"
        ) from error
    revision = git_output(repo, "rev-parse", "HEAD")
    if revision != git_output(repo, "rev-parse", upstream):
        raise ServiceTokenError(
            f"workstation branch {branch!r} is not exactly at {upstream}"
        )
    return branch, revision


def remote_git(host: str, *args: str) -> str:
    return reconcile.command_output(
        ssh_command(host, ["git", "-C", REMOTE_CHECKOUT, *args])
    )


def remote_checkout_exists(host: str) -> bool:
    result = subprocess.run(
        ssh_command(host, ["test", "-d", f"{REMOTE_CHECKOUT}/.git"]),
        check=False,
        capture_output=True,
    )
    return result.returncode == 0


def validate_remote_checkout(host: str, branch: str) -> str:
    if remote_git(host, "status", "--porcelain"):
        raise ServiceTokenError("pod042 checkout has local changes")
    remote_branch = remote_git(host, "symbolic-ref", "--quiet", "--short", "HEAD")
    if remote_branch != branch:
        raise ServiceTokenError(
            f"pod042 checkout branch {remote_branch!r} does not match "
            f"workstation branch {branch!r}"
        )
    return remote_git(host, "rev-parse", "HEAD")


def token_record(value: str) -> str:
    token = value.strip()
    if (
        not token
        or "\n" in token
        or "\r" in token
        or len(value.encode()) > MAX_TOKEN_BYTES
    ):
        raise ServiceTokenError("expected one nonempty service-token record")
    return token


def read_token_input() -> str:
    return token_record(sys.stdin.read(MAX_TOKEN_BYTES + 1))


def ssh_command(host: str, arguments: Sequence[str]) -> list[str]:
    return [
        "ssh",
        "-T",
        "-o",
        "BatchMode=yes",
        *ssh_options(),
        host,
        shlex.join(arguments),
    ]


def secret_command(arguments: Sequence[str], *, token: str, label: str) -> None:
    result = subprocess.run(arguments, input=token + "\n", text=True, check=False)
    if result.returncode:
        raise ServiceTokenError(f"{label} failed")


def receive_token(token: str) -> None:
    reconcile.assert_hostname()
    destination = identity_path(Path.home())
    environment = clean_environment(
        {**os.environ, "PATH": "/usr/local/bin:/usr/bin:/bin"}, {"NEXTDNS_PROFILE_ID"}
    )
    install_identity(
        destination,
        token,
        current_identity_revision(destination),
        lambda candidate: verify_identity(
            candidate, reconcile.ROOT, "/usr/local/bin/fnox", environment
        ),
    )
    print("pod042: service token installed")


def install_remote_token(host: str) -> None:
    profile = fnox_host.select_profile(socket.gethostname(), orb=False)
    if profile != "macos":
        raise ServiceTokenError(
            "service-token installation requires the macos workstation"
        )
    branch, revision = local_deploy_revision(reconcile.ROOT)
    assert_remote_hostname(host)
    if not remote_checkout_exists(host):
        raise ServiceTokenError(
            "pod042 checkout is missing; clone it on the machine first"
        )
    if validate_remote_checkout(host, branch) != revision:
        raise ServiceTokenError(
            "pod042 must match the workstation revision; reconcile it first"
        )
    binary = reconcile.command_output(["mise", "--no-env", "which", "fnox"])
    invocation = fnox_host.prepare_invocation(
        reconcile.ROOT,
        profile,
        "get",
        ["POD042_SERVICE_ACCOUNT_TOKEN"],
        dict(os.environ),
        None,
        fnox=binary,
    )
    result = subprocess.run(
        invocation.argv,
        env=invocation.environment,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise ServiceTokenError(
            "could not resolve POD042_SERVICE_ACCOUNT_TOKEN; check 1Password desktop authorization"
        )
    token = token_record(result.stdout)
    secret_command(
        ssh_command(
            host,
            ["/usr/bin/python3", "-B", REMOTE_SCRIPT, "--receive"],
        ),
        token=token,
        label="remote service-token installation",
    )


def main(argv: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=DEFAULT_REMOTE)
    parser.add_argument("--receive", action="store_true", help=argparse.SUPPRESS)
    arguments = parser.parse_args(argv)
    if arguments.receive:
        receive_token(read_token_input())
    else:
        install_remote_token(arguments.host)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1:]))
    except (
        ServiceTokenError,
        IdentityError,
        fnox_host.ConfigurationError,
        reconcile.ReconcileError,
        OSError,
        subprocess.CalledProcessError,
    ) as error:
        print(f"pod042: {error}", file=sys.stderr)
        raise SystemExit(1) from None
