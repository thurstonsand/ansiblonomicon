"""Render one annotated plan PNG per floor from the studio's saved marks, via headless Chromium."""

import argparse
import json
from pathlib import Path
import subprocess
import urllib.request

STAGE_WIDTH = 1280


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://10.10.10.42:8772")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    base = f"{args.url}/{(args.data / 'token').read_text().strip()}"
    data = json.load(urllib.request.urlopen(f"{base}/api"))
    args.out.mkdir(exist_ok=True)
    for floor in data["floors"]:
        marks = [m for m in data["marks"] if m["floor"] == floor["id"]]
        if not marks:
            print(f"{floor['title']}: no marks, skipped")
            continue
        # Same box as sheetBox() in studio.html: the drawing's crop, every mark ±40 px, padded 30 px.
        crop = floor["crop"]
        boxes = [(crop["x"], crop["y"], crop["x"] + crop["w"], crop["y"] + crop["h"])]
        boxes += [(m["x"] - 40, m["y"] - 40, m["x"] + 40, m["y"] + 40) for m in marks]
        width = max(b[2] for b in boxes) - min(b[0] for b in boxes) + 60
        height = max(b[3] for b in boxes) - min(b[1] for b in boxes) + 60
        plan_height = round(STAGE_WIDTH * height / width) + 50
        height = max(plan_height, 200 + 44 * len(marks))
        target = args.out / f"{floor['id']}.png"
        subprocess.run(
            [
                "chromium",
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--window-size={STAGE_WIDTH + 640},{height}",
                "--virtual-time-budget=8000",
                f"--screenshot={target}",
                f"{base}/?sheet={floor['id']}",
            ],
            check=True,
            capture_output=True,
        )
        print(f"{floor['title']}: {len(marks)} marks -> {target}")


if __name__ == "__main__":
    main()
