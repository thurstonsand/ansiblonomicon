#!/usr/bin/env python3
"""Upload Tsumiru's latest GitHub release to TestFlight, signed as Thurston's own app."""

from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
from typing import TypedDict
from urllib.request import urlopen

RELEASE = "https://api.github.com/repos/Suwayomi/Suwayomi-Tsumiru/releases/latest"
BUNDLE_ID = "house.thurstons.tsumiru"
TEAM_ID = "6JMB7W6NB4"
STATE = Path.home() / ".local/state/tsumiru-testflight.json"
# TestFlight builds stop opening after 90 days.
RENEW_AFTER = timedelta(days=75)
NOTIFY = (
    Path(__file__).resolve().parents[4]
    / "agents/project-management/skills/notify/scripts/notify.sh"
)


class Asset(TypedDict):
    name: str
    digest: str
    browser_download_url: str


class Release(TypedDict):
    tag_name: str
    assets: list[Asset]


def log(message: str) -> None:
    print(f"{datetime.now():%F %T} {message}", flush=True)


def current(tag: str) -> bool:
    if not STATE.exists():
        return False
    uploaded = json.loads(STATE.read_text())
    age = datetime.now() - datetime.fromisoformat(uploaded["at"])
    return uploaded["tag"] == tag and age < RENEW_AFTER


def download(release: Release) -> bytes:
    [asset] = [a for a in release["assets"] if a["name"].endswith("-ios.ipa")]
    with urlopen(asset["browser_download_url"], timeout=300) as response:
        ipa = response.read()
    digest = f"sha256:{hashlib.sha256(ipa).hexdigest()}"
    if digest != asset["digest"]:
        raise RuntimeError(f"{asset['name']} is {digest}, not {asset['digest']}")
    return ipa


def upload(ipa: bytes, build: str, work: Path) -> None:
    (work / "app.ipa").write_bytes(ipa)
    archive = work / "Tsumiru.xcarchive"
    products = archive / "Products"
    products.mkdir(parents=True)
    # An .ipa holds Payload/Runner.app; an archive holds Applications/Runner.app.
    subprocess.run(["/usr/bin/ditto", "-xk", work / "app.ipa", products], check=True)
    (products / "Payload").rename(products / "Applications")

    info_path = products / "Applications/Runner.app/Info.plist"
    info = plistlib.loads(info_path.read_bytes())
    info |= {
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleVersion": build,
        "ITSAppUsesNonExemptEncryption": False,
    }
    info_path.write_bytes(plistlib.dumps(info))
    (archive / "Info.plist").write_bytes(
        plistlib.dumps(
            {
                "ApplicationProperties": {
                    "ApplicationPath": "Applications/Runner.app",
                    "Architectures": ["arm64"],
                    "CFBundleIdentifier": BUNDLE_ID,
                    "CFBundleShortVersionString": info["CFBundleShortVersionString"],
                    "CFBundleVersion": build,
                    "Team": TEAM_ID,
                },
                "ArchiveVersion": 2,
                "CreationDate": datetime.now(),
                "Name": "Tsumiru",
                "SchemeName": "Tsumiru",
            }
        )
    )
    options = work / "options.plist"
    options.write_bytes(
        plistlib.dumps(
            {
                "method": "app-store-connect",
                "destination": "upload",
                "signingStyle": "automatic",
                "teamID": TEAM_ID,
                "testFlightInternalTestingOnly": True,
                "manageAppVersionAndBuildNumber": False,
            }
        )
    )
    subprocess.run(
        [
            "/usr/bin/xcodebuild",
            "-exportArchive",
            "-archivePath",
            archive,
            "-exportOptionsPlist",
            options,
            "-exportPath",
            work / "export",
            "-allowProvisioningUpdates",
        ],
        check=True,
        # Homebrew's rsync rejects the options Xcode passes to Apple's.
        env={"HOME": str(Path.home()), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
    )


def main() -> None:
    with urlopen(RELEASE, timeout=60) as response:
        release: Release = json.load(response)
    tag = release["tag_name"]
    if current(tag):
        return
    now = datetime.now()
    build = f"{now:%Y%m%d%H%M}"
    log(f"uploading {tag} as build {build}")
    ipa = download(release)
    with tempfile.TemporaryDirectory() as work:
        upload(ipa, build, Path(work))
    STATE.write_text(json.dumps({"tag": tag, "build": build, "at": now.isoformat()}))
    log(f"uploaded {tag} as build {build}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        subprocess.run(
            [
                NOTIFY,
                f"Tsumiru did not reach TestFlight: {error}. It retries tomorrow; "
                "see pod153 ~/Library/Logs/tsumiru-testflight.log",
            ],
            stderr=sys.stderr,
        )
        raise
