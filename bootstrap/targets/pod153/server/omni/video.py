"""Animate one image on Venice, picking up the same paid job after a restart."""

import base64
from http.client import HTTPException
from importlib import import_module
import json
import os
import sqlite3
import sys
import time
from typing import Any, cast
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from studio import DATABASE, ROOT, VIDEO_EXTRAS, record, venice_key

job = json.load(sys.stdin)
job_id = job["id"]
clip = json.loads(job["clip"])
remote: dict[str, Any] | None = json.loads(job["remote"]) if job["remote"] else None
key = venice_key()


def call(path: str, payload: dict[str, Any]) -> tuple[int, str, bytes]:
    request = Request(
        f"https://api.venice.ai/api/v1/video/{path}",
        json.dumps(payload).encode(),
        {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "omni",
        },
    )
    try:
        with urlopen(request, timeout=300) as response:
            return response.status, response.headers["Content-Type"], response.read()
    except HTTPError as error:
        return error.code, error.headers.get("Content-Type", ""), error.read()


def finish(status: str) -> None:
    print(status)
    sys.exit()


def refusal(code: int, body: bytes, *, charged: bool) -> tuple[str, bool | None]:
    """Name a failure, and say whether Venice calls it final by settling the charge."""
    answer: dict[str, Any]
    try:
        answer = json.loads(body)
    except ValueError:
        answer = {}
    error: Any = answer.get("error")
    details = cast(dict[str, Any], error) if isinstance(error, dict) else answer
    refunded = details.get("credits_refunded")
    message = details.get("message", answer.get("error"))
    record(job_id, "Venice refused", http=code, refunded=refunded, message=str(message))
    if refunded or not charged:
        bill = "no charge"
    else:
        bill = "check billing" if refunded is None else "charged"
    if code == 409:
        return "needs consent · no charge", refunded
    if code == 422:
        return f"blocked · {bill}", refunded
    return f"Venice HTTP {code} · {bill}", refunded


with sqlite3.connect(DATABASE, autocommit=True) as db:
    if not db.execute(
        "UPDATE jobs SET status='running' WHERE id=? AND status='preparing'", (job_id,)
    ).rowcount:
        finish("cancelled")
    if remote is None:
        picture = (ROOT / "output" / f"{job['parent']}.png").read_bytes()
        order = {
            name: clip[name] for name in ("duration", "resolution") if name in clip
        }
        record(
            job_id,
            "Venice settings",
            model=job["model"],
            prompt_chars=len(job["prompt"]),
            estimated_cents=clip["cents"],
            **order,
        )
        code, _, body = call(
            "queue",
            {
                "model": job["model"],
                "prompt": job["prompt"],
                "image_url": "data:image/png;base64,"
                + base64.b64encode(picture).decode("ascii"),
                **order,
                **VIDEO_EXTRAS.get(job["model"], {}),
            },
        )
        if code != 200:
            finish(refusal(code, body, charged=False)[0])
        remote = json.loads(body)
        # Saved before anything else, because Venice has charged for it by now.
        db.execute("UPDATE jobs SET remote=? WHERE id=?", (body.decode(), job_id))
        record(job_id, "Venice accepted", queue_id=json.loads(body)["queue_id"])
    else:
        record(job_id, "Resuming Venice job", queue_id=remote["queue_id"])

assert remote is not None
ticket = {"model": remote["model"], "queue_id": remote["queue_id"]}
told = False
errors = 0
while True:
    # Without its worker nobody can cancel this, and the next worker resumes the job.
    if os.getppid() == 1:
        sys.exit(1)
    try:
        code, kind, body = call("retrieve", ticket)
        if code == 200 and kind.startswith("video/"):
            break
        if code == 200:
            progress = json.loads(body)
            if progress["status"] == "COMPLETED":
                with urlopen(remote["download_url"], timeout=300) as response:
                    body = response.read()
                break
            if not told:
                told = True
                record(
                    job_id,
                    "Venice is rendering",
                    usually_s=round(progress["average_execution_time"] / 1000),
                )
        else:
            status, refunded = refusal(code, body, charged=True)
            errors += 1
            if (
                refunded is not None
                or (code < 500 and code != 429)
                or (code == 500 and errors >= 5)
            ):
                finish(status)
    except (URLError, HTTPException, TimeoutError, ConnectionError) as error:
        record(job_id, "Lost connection, retrying", error=type(error).__name__)
    time.sleep(8)

output = ROOT / "output" / f"{job_id}.mp4"
partial = output.with_suffix(".part")
partial.write_bytes(body)
with import_module("av").open(str(partial)) as video:
    stream = video.streams.video[0]
    sound = bool(video.streams.audio)
    frame = next(video.decode(stream)).to_image()
    length = float(video.duration / 1_000_000)
partial.replace(output)
# The first frame stands in for the clip wherever the studio shows a picture. It is
# written last, because the studio takes its presence to mean the job finished.
# Some models ignore the length they were asked for.
db.execute(
    "UPDATE jobs SET clip=? WHERE id=?",
    (json.dumps({**clip, "duration": f"{round(length)}s"}), job_id),
)
frame.save(partial, format="PNG")
partial.replace(output.with_suffix(".png"))
record(
    job_id,
    "Clip saved",
    width=frame.width,
    height=frame.height,
    seconds=round(length, 2),
    sound=sound,
    mp4_bytes=len(body),
)
print("ready")
