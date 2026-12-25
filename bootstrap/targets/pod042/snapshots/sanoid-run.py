#!/usr/bin/python3
import subprocess
import sys

from pod042_storage import POOLS

DATASETS = {
    "black-box": ("black-box/docker", "black-box/agents", "black-box/incus"),
    "ark": ("ark/archive",),
}


def verify_datasets(pool: str) -> None:
    guid = subprocess.run(
        ["/usr/sbin/zpool", "get", "-H", "-o", "value", "guid", pool],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    ).stdout.strip()
    if guid != POOLS[pool]:
        raise ValueError(f"Unexpected pool GUID for {pool}")
    expected = {
        "org.ansiblonomicon:layout\tfresh-v1\tlocal",
        "org.ansiblonomicon:migration\tverified\tlocal",
    }
    for dataset in DATASETS[pool]:
        result = subprocess.run(
            [
                "/usr/sbin/zfs",
                "get",
                "-r",
                "-t",
                "filesystem,volume",
                "-H",
                "-o",
                "property,value,source",
                "org.ansiblonomicon:layout,org.ansiblonomicon:migration",
                dataset,
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=30,
        )
        rows = result.stdout.splitlines()
        if set(rows) != expected or len(rows) != len(expected):
            raise ValueError(f"Unverified dataset or unexpected descendants: {dataset}")


def main(args: list[str]) -> int:
    verify_datasets("black-box")
    # Trouble on ark must not stop the black-box snapshots; Sanoid skips what it can't reach.
    ark_verified = True
    try:
        verify_datasets("ark")
    except (ValueError, subprocess.SubprocessError) as error:
        print(f"sanoid-run: ark failed verification: {error}", file=sys.stderr)
        ark_verified = False
    result = subprocess.run(["/usr/sbin/sanoid", *args], stderr=subprocess.PIPE)
    sys.stderr.buffer.write(result.stderr)
    sys.stderr.buffer.flush()
    return result.returncode or int(bool(result.stderr) or not ark_verified)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
