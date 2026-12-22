#!/usr/bin/python3
"""Copy agent session data from this home directory into the snapshotted agents dataset."""

import filecmp
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess

DATASET = "black-box/agents"
ROOT = Path("/mnt/black-box/agents")
CURRENT = Path("current")
INCOMING = Path("incoming")

ANTIGRAVITY = (
    "annotations",
    "brain",
    "conversation_summaries.db",
    "conversations",
    "implicit",
    "jetbox_summaries_proto.pb",
)
# Glob patterns under the home directory. Each must match at least one path.
SOURCES = (
    ".claude/file-history",
    ".claude/history.jsonl",
    ".claude/plans",
    ".claude/projects",
    ".codex/*.sqlite",
    ".codex/archived_sessions",
    ".codex/memories",
    ".codex/session_index.jsonl",
    ".codex/sessions",
    ".codex/sqlite",
    ".pi/agent/pi-sessions",
    ".pi/agent/sessions",
    ".t3/userdata/*.sqlite",
    ".t3/userdata/attachments",
    ".t3/userdata/settings.json",
    ".t3-maggie/userdata/*.sqlite",
    ".t3-maggie/userdata/attachments",
    ".t3-maggie/userdata/browser-artifacts",
    ".t3-maggie/userdata/settings.json",
    ".gemini/antigravity-cli/history.jsonl",
    *(f".gemini/antigravity-cli/{name}" for name in ANTIGRAVITY),
    *(
        f".t3/userdata/providers/antigravity/*/antigravity-acp/{name}"
        for name in ANTIGRAVITY
    ),
    ".config/pi/server/default",
    ".local/share/pi/pis/.default.secrets-key-*",
    ".local/share/pi/pis/default",
)

SQLITE_MAGIC = b"SQLite format 3\0"
SQLITE_COMPANIONS = ("-journal", "-shm", "-wal")
ELF_MAGIC = b"\x7fELF"


def enter_dataset() -> None:
    # Staying inside the directory keeps ZFS from unmounting it during the run.
    os.chdir(ROOT)
    mounted = subprocess.check_output(
        ["/usr/bin/findmnt", "--noheadings", "--output", "SOURCE", "--target", "."],
        text=True,
    ).strip()
    if mounted != DATASET:
        raise RuntimeError(f"{ROOT} is on {mounted}, not {DATASET}")


def find_sources(home: Path) -> list[Path]:
    sources: list[Path] = []
    missing: list[str] = []
    for pattern in SOURCES:
        matches = sorted(home.glob(pattern))
        sources.extend(matches)
        if not matches:
            missing.append(pattern)
    if missing:
        raise FileNotFoundError(f"Missing under {home}: {', '.join(missing)}")
    return sources


def copy_database(source: Path, target: Path, previous: Path) -> None:
    reader = sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True, timeout=60)
    writer = sqlite3.connect(target)
    try:
        reader.backup(writer)
    finally:
        writer.close()
        reader.close()
    if previous.is_file() and filecmp.cmp(target, previous, shallow=False):
        target.unlink()
        os.link(previous, target)


def copy_file(source: Path, target: Path, previous: Path) -> None:
    with source.open("rb") as file:
        magic = file.read(len(SQLITE_MAGIC))
    if magic == SQLITE_MAGIC:
        copy_database(source, target, previous)
    elif not magic.startswith(ELF_MAGIC):
        if previous.is_file():
            old, new = previous.stat(), source.stat()
            if (old.st_size, old.st_mtime_ns) == (new.st_size, new.st_mtime_ns):
                os.link(previous, target)
                return
        shutil.copy2(source, target)


def copy(source: Path, relative: Path) -> None:
    target = INCOMING / relative
    mode = source.lstat().st_mode
    if stat.S_ISLNK(mode):
        target.symlink_to(source.readlink())
    elif stat.S_ISREG(mode):
        if not source.name.endswith(SQLITE_COMPANIONS):
            copy_file(source, target, CURRENT / relative)
    elif stat.S_ISDIR(mode):
        target.mkdir()
        for child in source.iterdir():
            if child.name == "node_modules":
                continue
            try:
                copy(child, relative / child.name)
            except (FileNotFoundError, sqlite3.OperationalError):
                # A session deleted during the run is not a failure.
                if os.path.lexists(child):
                    raise


def main() -> None:
    os.umask(0o077)
    home = Path.home()
    sources = find_sources(home)
    enter_dataset()
    if INCOMING.exists():
        shutil.rmtree(INCOMING)
    INCOMING.mkdir()
    for source in sources:
        relative = source.relative_to(home)
        (INCOMING / relative.parent).mkdir(parents=True, exist_ok=True)
        copy(source, relative)
    if CURRENT.exists():
        subprocess.run(
            ["/usr/bin/mv", "--exchange", "--no-target-directory", INCOMING, CURRENT],
            check=True,
        )
        shutil.rmtree(INCOMING)
    else:
        INCOMING.rename(CURRENT)


if __name__ == "__main__":
    main()
