#!/usr/bin/env python3
"""Render a Lima override that installs the Mac's corporate TLS roots in every VM.

Lima's cloud-init reads `caCerts.certs` on each boot, so the VM's own store gains
whatever IT and Zscaler put in the System keychain, filtered the way Homebrew's
ca-certificates formula filters it: unexpired CAs macOS trusts for TLS.
"""

import json
import re
import subprocess
import tempfile

KEYCHAIN = "/Library/Keychains/System.keychain"
PEM = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", re.S)


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True)


def trusted_for_tls(pem: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".pem") as f:
        f.write(pem)
        f.flush()
        return (
            run(
                "/usr/bin/openssl", "x509", "-checkend", "0", "-noout", "-in", f.name
            ).returncode
            == 0
            and "SSL server CA : Yes"
            in run(
                "/usr/bin/openssl", "x509", "-purpose", "-noout", "-in", f.name
            ).stdout
            and run(
                "/usr/bin/security",
                "verify-cert",
                "-l",
                "-L",
                "-c",
                f.name,
                "-p",
                "ssl",
                "-R",
                "offline",
            ).returncode
            == 0
        )


def main() -> None:
    export = subprocess.run(
        ["/usr/bin/security", "find-certificate", "-a", "-p", KEYCHAIN],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    certs = sorted({pem for pem in PEM.findall(export) if trusted_for_tls(pem)})
    if not certs:
        raise SystemExit(f"no TLS-trusted CAs found in {KEYCHAIN}")
    lines = [
        "# Rendered by ansiblonomicon shell-work from the System keychain.",
        "caCerts:",
        "  certs:",
    ]
    for pem in certs:
        lines.append("    - " + json.dumps(pem + "\n"))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
