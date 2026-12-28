#!/usr/bin/python3
import os
from pathlib import Path


def main() -> None:
    device = Path(os.environ["SMARTD_DEVICE"]).name
    record = Path("/var/lib/drive-alerts") / f"{device}-{os.environ['SMARTD_FAILTYPE']}"
    record.write_text(os.environ["SMARTD_FULLMESSAGE"] + "\n")
    os.execv(
        "/usr/local/bin/storage-alert",
        [
            "/usr/local/bin/storage-alert",
            f"SMART {os.environ['SMARTD_FAILTYPE']}: {os.environ['SMARTD_DEVICE']}",
            os.environ["SMARTD_FULLMESSAGE"],
        ],
    )


if __name__ == "__main__":
    main()
