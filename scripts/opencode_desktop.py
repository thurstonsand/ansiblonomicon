"""Capture or apply the shared subset of Rune's live desktop preferences."""

import json
from pathlib import Path
import subprocess
import sys
from typing import Any, cast
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PREFS = ROOT / "bootstrap/capabilities/agent-harness/harnesses/opencode/desktop.json"
DIRECTORY = quote(str(ROOT), safe="")


def api(*args: str) -> Any:
    output = subprocess.check_output(["opencode", "api", *args], timeout=60)
    return json.loads(output)["data"]


def settings(name: str, **arguments: Any) -> dict[str, Any]:
    sessions = api(
        "GET", f"/api/session?directory={DIRECTORY}&archived=false&order=desc"
    )
    for session in sessions:
        request = {"sessionID": session["id"], "name": name, "arguments": arguments}
        result = api(
            "POST",
            f"/api/experimental/mcp/rune/app/call?location%5Bdirectory%5D={DIRECTORY}",
            "-d",
            json.dumps(request),
        )
        text = result["content"][0]["text"]
        if result["isError"]:
            if text == "This session isn't open in OpenCode (Rune)":
                continue
            raise SystemExit(text)
        return dict(json.loads(text)["settings"])
    raise SystemExit(
        "Open a local session in OpenCode Desktop for this checkout first."
    )


def capture(saved: dict[str, Any], live: dict[str, Any]) -> dict[str, Any]:
    # Navigation modes have different fields. Other sections can include local project IDs.
    return {
        key: capture(cast(dict[str, Any], value), live[key])
        if isinstance(value, dict) and key != "newNavigation"
        else live[key]
        for key, value in saved.items()
    }


if __name__ == "__main__":
    saved = json.loads(PREFS.read_text())
    match sys.argv[1]:
        case "capture":
            current = capture(saved, settings("settings_get"))
            if current != saved:
                PREFS.write_text(
                    json.dumps(current, ensure_ascii=False, indent=2) + "\n"
                )
            print(f"Captured {len(current)} preferences in {PREFS.relative_to(ROOT)}")
        case "apply":
            settings("settings_set", patch=saved)
            print(f"Applied {len(saved)} preferences to OpenCode Desktop")
        case _:
            raise SystemExit("Expected capture or apply")
