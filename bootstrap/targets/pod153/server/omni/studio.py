"""Persistent image jobs for the prompt page and local API clients."""

import base64
from collections.abc import Iterable
from concurrent.futures import CancelledError, Future, ThreadPoolExecutor
import contextlib
import fcntl
from functools import lru_cache
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from io import BytesIO
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import traceback
from typing import Any, cast
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path.home() / ".local/share/comfyui"
DATABASE = ROOT / "studio.sqlite3"
HERE = Path(__file__).parent
READY = threading.Event()
Image = import_module("PIL.Image")
SIZES = {
    "1:1": (1024, 1024),
    "4:3": (1184, 896),
    "3:4": (896, 1184),
    "3:2": (1248, 832),
    "2:3": (832, 1248),
    "16:9": (1376, 768),
    "9:16": (768, 1376),
}
NO_FOUR_THIRDS = ("seedream-v4", "qwen-image-3-pro")
GENERATORS = {
    "lustify-v8": (
        "Lustify v8",
        1,
        1500,
        "private",
        "pixels",
        "Lustify v8 is version 8 of the Lustify community SDXL checkpoint, built for adult-oriented photorealistic images. It accepts prompts of up to 1,500 characters.",
        "Unrestricted",
    ),
    "chroma": (
        "Chroma",
        1,
        7500,
        "private",
        "pixels",
        "Chroma is an open-weight community text-to-image model based on FLUX.1 schnell, trained for photorealistic generation. It accepts prompts of up to 7,500 characters.",
        "Unrestricted",
    ),
    "wai-Illustrious": (
        "WAI Illustrious",
        1,
        1500,
        "private",
        "pixels",
        "Anime (WAI) is WAI-Illustrious, a community anime checkpoint built on Illustrious XL, for anime illustration, including adult content. It accepts prompts of up to 1,500 characters.",
        "Unrestricted",
    ),
    "seedream-v4": (
        "Seedream V4.5",
        5,
        10000,
        "anonymized",
        "ratio",
        "Seedream V4.5 is ByteDance Seed's image model, served unrestricted, with strong composition and detail. It pairs with Seedream V4.5 Edit for natural-language editing.",
        "Unrestricted",
    ),
    "qwen-image-3-pro": (
        "Qwen Image 3 Pro",
        5,
        10000,
        "anonymized",
        "1K",
        "Qwen Image 3 Pro is the Pro tier of Alibaba's Qwen Image 3.0, built for close prompt adherence and strong text rendering at 1K or 2K. It pairs with Qwen Image 3 Pro Edit.",
        "Frontier",
    ),
    "flux-3-1-image": (
        "FLUX 3.1",
        4,
        7500,
        "anonymized",
        "1K",
        "Generates detailed images up to 4K with precise composition, lifelike textures, and improved text rendering.",
        "Frontier",
    ),
    "gpt-image-2-6-sunburst": (
        "GPT Image 2.6 Sunburst",
        9,
        7500,
        "anonymized",
        "1K",
        "GPT Image 2.6 Sunburst is the high-fidelity tier of OpenAI's GPT Image 2.6, made for campaign and product work where detail matters. It renders at up to 4K and pairs with GPT Image 2.6 Sunburst Edit.",
        "Frontier",
    ),
}
EDITORS = {
    "qwen-edit-uncensored": (
        "Qwen Edit Unrestricted",
        4,
        1500,
        "private",
        "edit",
        "Qwen Edit Unrestricted is an unrestricted image editor based on Alibaba's Qwen image editing model, with improved quality and precision. It changes a source image from a natural-language instruction, without masks.",
        "Unrestricted",
    ),
    "firered-image-edit": (
        "FireRed",
        4,
        1500,
        "private",
        "edit",
        "FireRed is an instruction-following image editor that changes a source image from a natural-language request, with support for several reference images. It accepts prompts of up to 1,500 characters.",
        "Private",
    ),
    "seedream-v4-edit": (
        "Seedream V4.5 Edit",
        5,
        10000,
        "anonymized",
        "edit",
        "Seedream V4.5 Edit is ByteDance Seed's Seedream 4.5 in editing mode, known for well-composed results from natural-language instructions, with up to 14 input images.",
        "Frontier",
    ),
    "qwen-image-3-pro-edit": (
        "Qwen Image 3 Pro Edit",
        5.345,
        10000,
        "anonymized",
        "edit",
        "Qwen Image 3 Pro Edit is the Pro tier of Alibaba's Qwen Image 3.0 for natural-language editing with multiple reference images, at 1K or 2K.",
        "Frontier",
    ),
    "flux-3-1-image-edit": (
        "FLUX 3.1 Edit",
        4,
        32000,
        "anonymized",
        "edit",
        "Makes precise local edits and keeps subjects consistent across up to 10 reference images, with output up to 4K.",
        "Frontier",
    ),
    "gpt-image-2-6-sunburst-edit": (
        "GPT Image 2.6 Sunburst Edit",
        10,
        10000,
        "anonymized",
        "edit",
        "GPT Image 2.6 Sunburst Edit makes high-fidelity edits with OpenAI's GPT Image 2.6 Sunburst, keeping the subject and composition intact. It takes up to 16 input images and renders at up to 4K.",
        "Frontier",
    ),
}
# Animate one image: 480, 720 and 1080 map to the sizes each model offers.
VIDEOS: dict[str, tuple[str, int, str, str, str, Iterable[int], dict[int, str]]] = {
    "minimax-h3-chili-image-to-video": (
        "MiniMax H3 Chili",
        7000,
        "anonymized",
        "MiniMax H3 Chili allows adult content and adds sound. Venice recommends it for adult video, so start here for explicit anime. No anime tests of it turned up. It renders at 768p only.",
        "Unrestricted",
        range(4, 16),
        {720: "768P"},
    ),
    "ovi-image-to-video": (
        "Ovi",
        2500,
        "private",
        "Ovi is Character.AI's open audio and video model, served unrestricted. It renders fast, adds sound and always makes 5 seconds.",
        "Unrestricted",
        (5,),
        {},
    ),
    "wan-2-2-enhanced-image-to-video": (
        "Wan 2.2 Enhanced",
        2500,
        "anonymized",
        "Wan 2.2 Enhanced is Alibaba's Wan 2.2 set up for unrestricted video. It has no sound and makes 5 or 8 seconds.",
        "Unrestricted",
        (5, 8),
        {480: "480p", 720: "720p"},
    ),
    "wan-2-7-enhanced-image-to-video": (
        "Wan 2.7 Enhanced",
        2500,
        "anonymized",
        "Wan 2.7 Enhanced is the newer unrestricted Wan, with sound and up to 1080p.",
        "Unrestricted",
        (5, 10, 15),
        {720: "720p", 1080: "1080p"},
    ),
    "longcat-distilled-image-to-video": (
        "LongCat Distilled",
        2500,
        "private",
        "LongCat Distilled is the fast version of Meituan's open LongCat-Video, and the cheapest here. It has no sound.",
        "Private",
        (5, 10, 15, 20, 30),
        {720: "720p"},
    ),
    "grok-imagine-1-5-lite-image-to-video": (
        "Grok Imagine 1.5 Lite",
        4096,
        "private",
        "Grok Imagine 1.5 Lite is Venice's pick for quick, cheap drafts, with sound.",
        "Private",
        range(1, 16),
        {480: "480p", 720: "720p", 1080: "1080p"},
    ),
    "minimax-h3-max-turbo-image-to-video": (
        "MiniMax H3 Max Turbo",
        10000,
        "private",
        "MiniMax H3 Max Turbo is the faster, half-price version of MiniMax H3 Max, with stereo sound. In one anime test, H3 Max stayed closest to the drawing but moved little. Turbo itself was not tested.",
        "Private",
        range(5, 16),
        {480: "480P", 720: "768P", 1080: "1080P"},
    ),
    "kling-v4-5-preview-image-to-video": (
        "Kling 4.5 Preview",
        52000,
        "anonymized",
        "Kling 4.5 Preview is the first choice for anime: it won three of four comparisons from December 2026, mostly of fight scenes. It adds sound and offers 480p or 1080p.",
        "Frontier",
        range(3, 46),
        {480: "480p", 1080: "1080p"},
    ),
    "happywan-prime-image-to-video": (
        "HappyWan Prime",
        25000,
        "anonymized",
        "HappyWan Prime makes long clips of up to 45 seconds, with sound. HappyWan came second to Kling in one anime comparison, but sometimes froze the background.",
        "Frontier",
        range(2, 46),
        {480: "480p", 720: "720p", 1080: "1080p"},
    ),
    "veo3.1-full-image-to-video": (
        "Veo 3.1",
        2500,
        "anonymized",
        "Veo 3.1 is Google's full-quality video model. It came last in one anime comparison, where it added things nobody asked for. Studio turns its sound off, which halves the price. It makes 4, 6 or 8 seconds.",
        "Frontier",
        (4, 6, 8),
        {720: "720p", 1080: "1080p"},
    ),
    "seedance-2-6-image-to-video-basic": (
        "Seedance 2.6",
        15000,
        "anonymized",
        "Seedance 2.6 is ByteDance's newest cinematic model, with sound. It won one of four anime comparisons and suits big camera moves and acting. It is the most expensive here. Venice may ask for consent on its site before animating faces.",
        "Frontier",
        range(4, 31),
        {720: "720p", 1080: "1080p"},
    ),
}
# Fields that only some video models accept.
VIDEO_EXTRAS = {
    "happywan-prime-image-to-video": {"aspect_ratio": "adaptive"},
    "veo3.1-full-image-to-video": {"audio": False},
}
VENICE = GENERATORS | EDITORS
# Words every new image from a model needs, whether or not its prompt was enhanced:
# an opening that shows the prompt already has them, then the words.
# Anima's depend on its version and settings, so render.py adds those.
LEADS = {
    "anime": ("an anime", "An anime illustration. "),
    "wai-Illustrious": ("masterpiece", "masterpiece, best quality, amazing quality, "),
}
LENGTHS = (5, 10)
HEIGHTS = (480, 720, 1080)
RATINGS = ("safe", "sensitive", "nsfw", "explicit")
# Anima only: name, what it looks like, words added to the prompt, adapter strength.
# Styles with an adapter have a "style-" file in weights.py.
STYLES = {
    "game": (
        "Game CG",
        "Rendered 3D look with soft light, close to an in-game cutscene.",
        "",
        1.0,
    ),
    "raytraced": (
        "Raytraced",
        "Realistic 3D render with deep shadows and visible skin grain. Darker than Game CG.",
        "@lllsuperlllcgi, 3d",
        0.7,
    ),
    "semi-real": (
        "Semi-real",
        "Polished CG between anime and realism, with glossy light on skin and fabric.",
        "@neoanime",
        1.0,
    ),
    "live-action": (
        "Live action",
        "Photo-like skin, fabric and daylight, like a cosplay shoot.",
        "",
        1.0,
    ),
    "zenless": (
        "Zenless",
        "The cool, cel-shaded 3D look of Zenless Zone Zero.",
        "zenlesszonezero_style",
        1.0,
    ),
    "ink": (
        "Ink",
        "Hard ink shadows, bright highlights and watercolor backgrounds. Loses some background detail.",
        "@aniart",
        1.0,
    ),
    "dramatic": (
        "Dramatic",
        "Strong golden backlight and deep shadow. Changes the light more than the drawing.",
        "s1_dram",
        1.0,
    ),
    "tv-anime": (
        "TV anime",
        "Crisp lines and bright cel color, like a frame from a show.",
        "",
        0.6,
    ),
    "flat": (
        "Flat",
        "Muted, flat cel shading with little shine.",
        "",
        1.0,
    ),
    "soft-anime": (
        "Soft anime",
        "Clean, bright modern anime with smooth shading.",
        "",
        1.0,
    ),
    "sakimichan": (
        "Sakimichan",
        "Glossy, painted pin-up realism. An artist tag Anima already knows.",
        "@sakimichan",
        1.0,
    ),
    "wlop": (
        "Wlop",
        "Cool, painterly fantasy art. An artist tag Anima already knows.",
        "@wlop",
        1.0,
    ),
    "yoshida": (
        "Yoshida",
        "Warm, inky shading after Akihiko Yoshida, NieR's character designer. An artist tag.",
        "@yoshida akihiko",
        1.0,
    ),
}
UNDO_SECONDS = 60
# Any other status is a failure, which stays in the queue until dismissed.
SETTLED = (
    "queued",
    "preparing",
    "running",
    "cancelling",
    "cancelled",
    "ready",
    "blurred by Venice",
)


def prompt_limit(models: list[str]) -> int:
    limits = {name: spec[2] for name, spec in VENICE.items()}
    limits |= {name: spec[1] for name, spec in VIDEOS.items()}
    return min(
        [
            8000,
            *(
                limits[name] - len(LEADS.get(name, ("", ""))[1])
                for name in models
                if name in limits
            ),
        ]
    )


def final_prompt(job: sqlite3.Row) -> str:
    prompt = job["rewritten"] or job["prompt"]
    opening, lead = LEADS.get(job["model"], ("", ""))
    if job["parent"] is not None or prompt.lower().startswith(opening):
        return prompt
    return lead + prompt


# Cached by the hour, because Venice changes prices.
@lru_cache(maxsize=512)
def quote(model: str, seconds: int, height: int, hour: int) -> dict[str, Any] | None:
    _, _, _, _, _, lengths, sizes = VIDEOS[model]
    length = min((n for n in lengths if n >= seconds), default=max(lengths))
    clip: dict[str, Any] = {"duration": f"{length}s"}
    if sizes:
        size = max((n for n in sizes if n <= height), default=min(sizes))
        clip["resolution"] = sizes[size]
    request = Request(
        "https://api.venice.ai/api/v1/video/quote",
        json.dumps({"model": model, **clip, **VIDEO_EXTRAS.get(model, {})}).encode(),
        {"Content-Type": "application/json", "User-Agent": "omni"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            return {**clip, "cents": round(json.load(response)["quote"] * 100, 1)}
    except HTTPError as error:
        # Venice retires models often, so the studio hides the ones it cannot price.
        if error.code in (400, 404):
            return None
        raise


def quotes(
    models: Iterable[str], seconds: int, height: int
) -> dict[str, dict[str, Any]]:
    hour = int(time.time() // 3600)
    with ThreadPoolExecutor(max_workers=12) as pool:
        found = {
            name: pool.submit(quote, name, seconds, height, hour) for name in models
        }
        return {name: clip for name, job in found.items() if (clip := job.result())}


def dismiss(db: sqlite3.Connection, job_id: int) -> int:
    return db.execute(
        f"UPDATE jobs SET dismissed=1 WHERE id=? AND status NOT IN ({','.join('?' * len(SETTLED))})",
        (job_id, *SETTLED),
    ).rowcount


def delete(db: sqlite3.Connection, job_id: int) -> int:
    return db.execute(
        """UPDATE jobs SET dismissed=1, deleted=unixepoch() WHERE id=? AND NOT dismissed
        AND status IN ('ready','blurred by Venice','cancelled')
        AND NOT EXISTS (SELECT 1 FROM jobs AS child WHERE child.parent=jobs.id
            AND child.status IN ('queued','preparing','running','cancelling'))""",
        (job_id,),
    ).rowcount


# The row stays: edits still need its prompt, and browsers cache files by job ID.
def purge() -> None:
    with sqlite3.connect(DATABASE) as db:
        # Locks out a restore until the files are gone.
        db.execute("BEGIN IMMEDIATE")
        for (job_id,) in db.execute(
            "SELECT id FROM jobs WHERE dismissed AND deleted < unixepoch() - ?",
            (UNDO_SECONDS,),
        ).fetchall():
            for suffix in ("png", "mp4"):
                (ROOT / "output" / f"{job_id}.{suffix}").unlink(missing_ok=True)
            db.execute("UPDATE jobs SET deleted=NULL WHERE id=?", (job_id,))


def record(job_id: int, event: str, **metrics: object) -> None:
    with sqlite3.connect(DATABASE, autocommit=True) as db:
        db.execute(
            "INSERT INTO events(job,event,metrics) VALUES(?,?,?)",
            (job_id, event, json.dumps(metrics)),
        )


def venice_key() -> str:
    repo = HERE.parents[4]
    return subprocess.check_output(
        [sys.executable, repo / "scripts/fnox-host", "get", "VENICE_API_KEY"],
        cwd=repo,
        env={
            "HOME": str(Path.home()),
            "PATH": f"{Path.home()}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        },
        text=True,
        timeout=60,
    ).strip()


def venice(job: sqlite3.Row, prompt: str, ratio: str) -> str:
    model = job["model"]
    editing = job["parent"] is not None
    endpoint = "/api/v1/image/edit" if editing else "/api/v1/image/generate"
    safe_mode = False
    record(
        job["id"],
        "Venice settings",
        endpoint=endpoint,
        model=model,
        prompt_chars=len(prompt),
        limit=VENICE[model][2],
        estimated_cents=VENICE[model][1],
        safe_mode=safe_mode,
        ratio=ratio,
    )
    if len(prompt) > VENICE[model][2]:
        return "prompt too long"
    payload: dict[str, object] = {
        "model": model,
        "prompt": prompt,
        "safe_mode": safe_mode,
    }
    if editing:
        image_path = ROOT / "output" / f"{job['parent']}.png"
        payload.update(
            image=base64.b64encode(image_path.read_bytes()).decode("ascii"),
            output_format="png",
            aspect_ratio="auto",
        )
    else:
        payload.update(
            seed=job["seed"], format="png", return_binary=True, hide_watermark=True
        )
        if VENICE[model][4] == "pixels":
            width, height = {"16:9": (1280, 720), "9:16": (720, 1280)}.get(
                ratio, SIZES[ratio]
            )
            payload.update(width=width, height=height)
        else:
            payload.update(aspect_ratio=ratio)
            if VENICE[model][4] != "ratio":
                payload.update(resolution=VENICE[model][4])
    key = venice_key()
    conn = HTTPSConnection("api.venice.ai", timeout=300)
    try:
        conn.connect()
        with sqlite3.connect(DATABASE, autocommit=True) as db:
            if not db.execute(
                "UPDATE jobs SET status='running' WHERE id=? AND status='preparing'",
                (job["id"],),
            ).rowcount:
                return "cancelled"
        sent = time.monotonic()
        conn.request(
            "POST",
            endpoint,
            json.dumps(payload),
            {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
        )
        response = conn.getresponse()
        blurred = response.getheader("x-venice-is-blurred")
        violation = response.getheader("x-venice-is-content-violation")
        record(
            job["id"],
            "Venice response",
            http=response.status,
            wait_s=round(time.monotonic() - sent, 2),
            blurred=blurred,
            violation=violation,
            request_id=response.getheader("x-request-id"),
            content_type=response.getheader("content-type"),
            content_bytes=response.getheader("content-length"),
        )
        if response.status == 422:
            error = json.load(response)
            record(
                job["id"],
                "Venice rejection",
                refunded=error.get("credits_refunded"),
                retryable=error.get("retryable"),
            )
            match error:
                case {"credits_refunded": True}:
                    return "blocked · no charge"
                case {"credits_refunded": False}:
                    return "blocked · charged"
                case _:
                    return "blocked · check billing"
        if response.status == 200 and violation and violation.lower() == "true":
            return "blocked · no charge"
        if response.status != 200:
            return f"Venice HTTP {response.status}"
        with Image.open(
            BytesIO(response.read()), formats=["PNG", "WEBP", "JPEG"]
        ) as image:
            output = ROOT / "output" / f"{job['id']}.png"
            partial = output.with_suffix(".part")
            image.save(partial, format="PNG")
            record(
                job["id"],
                "Image saved",
                width=image.width,
                height=image.height,
                png_bytes=partial.stat().st_size,
            )
            partial.replace(output)
        return "blurred by Venice" if blurred and blurred.lower() == "true" else "ready"
    finally:
        conn.close()


class Studio(BaseHTTPRequestHandler):
    def parse_request(self) -> bool:
        if not super().parse_request():
            return False
        if self.headers.get("Host") not in (
            "127.0.0.1:8189",
            "localhost:8189",
            "port-8189--jlnink7vc75u.onamp.dev",
        ):
            self.send_error(403)
            return False
        return True

    def log_request(self, code: int | str = "-", size: int | str = "-") -> None:
        if code != 200:
            super().log_request(code, size)

    def send(
        self,
        data: bytes,
        mime: str,
        code: int = 200,
        cache: str = "private, no-store",
    ) -> None:
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/":
            self.send((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/venice":
            models = {
                name: (
                    *spec[:2],
                    prompt_limit([name]),
                    *spec[3:],
                    name not in NO_FOUR_THIRDS,
                )
                for name, spec in VENICE.items()
            }
            models |= {
                name: (title, 0, limit, privacy, "video", about, group, True)
                for name, (title, limit, privacy, about, group, _, _) in VIDEOS.items()
            }
            self.send(json.dumps(models).encode(), "application/json")
        elif match := re.fullmatch(r"/videos/([0-9]+)s/([0-9]+)p", self.path):
            seconds, height = map(int, match.groups())
            if seconds not in LENGTHS or height not in HEIGHTS:
                self.send_error(404)
                return
            try:
                clips = quotes(VIDEOS, seconds, height)
            except OSError:
                self.send_error(502, "Venice did not return prices")
                return
            self.send(json.dumps(clips).encode(), "application/json")
        elif self.path == "/styles":
            self.send(
                json.dumps({name: spec[:2] for name, spec in STYLES.items()}).encode(),
                "application/json",
            )
        elif (match := re.fullmatch(r"/styles/([a-z-]+)\.jpg", self.path)) and (
            match[1] == "none" or match[1] in STYLES
        ):
            self.send((HERE / f"styles/{match[1]}.jpg").read_bytes(), "image/jpeg")
        elif match := re.fullmatch(r"/jobs/([0-9]+)/events", self.path):
            with sqlite3.connect(DATABASE) as db:
                events = [
                    {"at": at, "event": event, "metrics": json.loads(metrics)}
                    for at, event, metrics in db.execute(
                        "SELECT at,event,metrics FROM events WHERE job=? ORDER BY rowid",
                        (match[1],),
                    )
                ]
            self.send(json.dumps(events).encode(), "application/json")
        elif self.path == "/draft":
            with sqlite3.connect(DATABASE) as db:
                version, form = db.execute("SELECT version,form FROM draft").fetchone()
            self.send(
                json.dumps({"version": version, "form": json.loads(form)}).encode(),
                "application/json",
            )
        elif self.path == "/jobs":
            with sqlite3.connect(DATABASE) as db:
                db.row_factory = sqlite3.Row
                jobs = [
                    dict(
                        row,
                        remote=None,
                        clip=json.loads(row["clip"]) if row["clip"] else None,
                        cancel=f"jobs/{row['id']}"
                        if row["status"] in ("queued", "running", "preparing")
                        else None,
                        dismiss=f"jobs/{row['id']}/dismiss"
                        if row["status"] not in SETTLED
                        else None,
                    )
                    # Deleted originals stay listed, because their edits lead back to them.
                    for row in db.execute(
                        """SELECT jobs.*, (SELECT max(rowid) FROM events WHERE job=jobs.id) AS revision FROM jobs
                        WHERE NOT dismissed OR id IN (SELECT parent FROM jobs) ORDER BY id DESC"""
                    )
                ]
            self.send(json.dumps(jobs).encode(), "application/json")
        elif match := re.fullmatch(r"/([0-9]+)\.mp4", self.path):
            self.send_clip(ROOT / "output" / f"{match[1]}.mp4")
        elif match := re.fullmatch(r"/([0-9]+)\.(png|jpg)", self.path):
            path = ROOT / "output" / f"{match[1]}.png"
            if not path.is_file():
                self.send_error(404)
                return
            # A finished image never changes, and job IDs are never reused.
            cache = "private, max-age=31536000, immutable"
            if match[2] == "png":
                self.send(path.read_bytes(), "image/png", cache=cache)
                return
            thumbnail = BytesIO()
            with Image.open(path) as image:
                image.thumbnail((768, 768))
                image.convert("RGB").save(thumbnail, format="JPEG", quality=80)
            self.send(thumbnail.getvalue(), "image/jpeg", cache=cache)
        else:
            self.send_error(404)

    def send_clip(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        data = path.read_bytes()
        size = len(data)
        # Safari plays video only from servers that answer byte ranges.
        wanted = re.fullmatch(r"bytes=([0-9]*)-([0-9]*)", self.headers.get("Range", ""))
        first, last = 0, size - 1
        if wanted and wanted[1]:
            first = int(wanted[1])
            last = min(int(wanted[2] or last), last)
        elif wanted and wanted[2]:
            first = max(0, size - int(wanted[2]))
        if first > last:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(206 if wanted else 200)
        if wanted:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Content-Length", str(last - first + 1))
        self.send_header("Cache-Control", "private, max-age=31536000, immutable")
        self.end_headers()
        self.wfile.write(data[first : last + 1])

    def upload(self) -> None:
        if self.headers.get_content_type() != "image/png":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 10 * 1024 * 1024:
                raise ValueError
            with Image.open(
                BytesIO(self.rfile.read(length)), formats=["PNG"]
            ) as source:
                if max(source.size) > min(1536, 4 * min(source.size)):
                    raise ValueError
                image = source.convert("RGBA")
        except (OSError, ValueError, Image.DecompressionBombError) as error:
            self.send_error(400, f"Invalid PNG ({type(error).__name__})")
            return
        with sqlite3.connect(DATABASE) as db:
            job_id = db.execute(
                "INSERT INTO jobs(prompt,steps,model,status) VALUES ('Uploaded image',0,'upload','ready')"
            ).lastrowid
            image.save(ROOT / "output" / f"{job_id}.png")
        self.send(json.dumps({"id": job_id}).encode(), "application/json", 201)

    def do_PUT(self) -> None:
        if self.path != "/draft":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 65536:
                raise ValueError
            form = json.loads(self.rfile.read(length))
            if not isinstance(form, dict):
                raise ValueError
        except ValueError:
            self.send_error(400, "Invalid draft")
            return
        with sqlite3.connect(DATABASE) as db:
            version = db.execute(
                "UPDATE draft SET form=?, version=version+1 RETURNING version",
                (json.dumps(form),),
            ).fetchone()[0]
        self.send(json.dumps({"version": version}).encode(), "application/json")

    def do_DELETE(self) -> None:
        match = re.fullmatch(r"/(?:jobs/([0-9]+)|batches/([a-f0-9]{24}))", self.path)
        if not match:
            self.send_error(404)
            return
        with sqlite3.connect(DATABASE) as db:
            changed = db.execute(
                """UPDATE jobs SET status=CASE WHEN status='queued' THEN 'cancelled' ELSE 'cancelling' END
                WHERE (id=? OR comparison=?) AND status IN ('queued','preparing','running')""",
                match.groups(),
            ).rowcount
        self.send(b"", "text/plain", 202 if changed else 409)

    def do_POST(self) -> None:
        if self.path == "/uploads":
            self.upload()
            return
        if match := re.fullmatch(r"/jobs/([0-9]+)/dismiss", self.path):
            with sqlite3.connect(DATABASE) as db:
                changed = dismiss(db, int(match[1]))
            self.send(b"", "text/plain", 200 if changed else 409)
            return
        if match := re.fullmatch(r"/jobs/([0-9]+)/(delete|restore)", self.path):
            with sqlite3.connect(DATABASE) as db:
                if match[2] == "delete":
                    changed = delete(db, int(match[1]))
                else:
                    changed = db.execute(
                        "UPDATE jobs SET dismissed=0, deleted=NULL WHERE id=? AND deleted IS NOT NULL",
                        (match[1],),
                    ).rowcount
            if changed and match[2] == "delete":
                timer = threading.Timer(UNDO_SECONDS + 2, purge)
                timer.daemon = True
                timer.start()
            self.send(b"", "text/plain", 200 if changed else 409)
            return
        if self.path != "/jobs":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 32768:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
            fields = cast(dict[str, object], data)
            prompt = fields.get("prompt")
            parent = fields.get("parent")
            animate = fields.get("animate", False)
            replaces = fields.get("replaces")
            model = fields.get("model", "omni")
            if not isinstance(model, str):
                raise ValueError
            extra = fields.get("compare", [])
            if not isinstance(extra, list) or "pair" in fields:
                raise ValueError
            allowed: dict[str, tuple[int, ...]] = {
                "omni": (8, 4, 35),
                "noct": (25,),
                "anime": (25,),
                "anima-turbo": (10,),
                "anima-base": (30,),
                **dict.fromkeys(EDITORS if parent is not None else GENERATORS, (0,)),
            }
            if animate:
                allowed = dict.fromkeys(VIDEOS, (0,))
            elif parent is None:
                allowed.update(
                    {
                        "klein": (4,),
                        "krea": (8,),
                        "anima-aesthetic": (30,),
                    }
                )
            models = [model]
            for other in cast(list[object], extra):
                if (
                    not isinstance(other, str)
                    or other in models
                    or other not in allowed
                ):
                    raise ValueError
                models.append(other)
            if model not in allowed:
                raise ValueError
            hosted = [name for name in models if name in VENICE or name in VIDEOS]
            choices = allowed[model]
            steps = fields.get("steps", choices[0])
            limit = 10**9 if hosted and parent is None else 2**32
            seed = fields.get("seed", secrets.randbelow(limit))
            enhance = fields.get("enhance", False)
            ratio = fields.get("ratio", "auto")
            rating = fields.get("rating")
            style = fields.get("style")
            length = fields.get("length", LENGTHS[0])
            height = fields.get("height", HEIGHTS[1])
            if (
                not isinstance(prompt, str)
                or len(prompt.strip()) > prompt_limit(models)
                # With enhancement on, the rewriter can choose the motion itself.
                or not (prompt.strip() or (animate and enhance))
                or (animate and parent is None)
                or length not in LENGTHS
                or height not in HEIGHTS
                or not isinstance(enhance, bool)
                or not isinstance(ratio, str)
                or (ratio != "auto" and ratio not in SIZES)
                or (ratio == "4:3" and any(name in NO_FOUR_THIRDS for name in hosted))
                or (
                    parent is not None
                    and (
                        type(parent) is not int
                        or not 0 < parent < 2**63
                        or ratio != "auto"
                    )
                )
                or not (replaces is None or type(replaces) is int)
                or not (rating is None or rating in RATINGS)
                or not (style is None or (isinstance(style, str) and style in STYLES))
                or type(seed) is not int
                or not 0 <= seed < limit
                or type(steps) is not int
                or steps not in choices
            ):
                raise ValueError
        except ValueError:
            self.send_error(400, "Invalid prompt or render settings")
            return
        with sqlite3.connect(DATABASE) as db:
            if (
                parent is not None
                and not db.execute(
                    "SELECT 1 FROM jobs WHERE id=? AND clip IS NULL AND NOT dismissed AND status IN ('ready','blurred by Venice')",
                    (parent,),
                ).fetchone()
            ):
                self.send_error(400, "Select a completed image")
                return
            if parent is not None and hosted:
                path = ROOT / "output" / f"{parent}.png"
                if not path.is_file():
                    self.send_error(400, "Missing reference image")
                    return
                with Image.open(path) as image:
                    if (
                        path.stat().st_size >= 25_000_000
                        or not 16384 <= image.width * image.height <= 33177600
                    ):
                        self.send_error(413, "Reference outside Venice limits")
                        return
            clips: dict[str, dict[str, Any]] = {}
            if animate:
                try:
                    clips = quotes(models, cast(int, length), cast(int, height))
                except OSError:
                    self.send_error(502, "Venice did not return prices")
                    return
                if len(clips) < len(models):
                    self.send_error(400, "Venice no longer offers one of these models")
                    return
            if replaces is not None:
                dismiss(db, replaces)
            comparison = secrets.token_hex(12) if len(models) > 1 else None
            ids = [
                db.execute(
                    "INSERT INTO jobs(prompt,steps,seed,enhance,ratio,parent,model,comparison,clip,rating,style) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        prompt.strip(),
                        steps if variant == model else allowed[variant][0],
                        seed,
                        enhance,
                        ratio,
                        parent,
                        variant,
                        comparison,
                        json.dumps(
                            {**clips[variant], "length": length, "height": height}
                        )
                        if animate
                        else None,
                        *(
                            (rating, style)
                            if variant.startswith("anima-") and parent is None
                            else (None,) * 2
                        ),
                    ),
                ).lastrowid
                for variant in models
            ]
        READY.set()
        response = {"ids": ids} if comparison else {"id": ids[0]}
        self.send(json.dumps(response).encode(), "application/json", 202)


class StudioServer(ThreadingHTTPServer):
    request_queue_size = socket.SOMAXCONN


def serve() -> None:
    server = StudioServer(("127.0.0.1", 8189), Studio)
    db = sqlite3.connect(DATABASE, autocommit=True)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY, prompt TEXT, steps INTEGER, seed INTEGER,
        status TEXT DEFAULT 'queued', started REAL, seconds REAL)""")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='enhance'"
    ).fetchone():
        db.executescript("""BEGIN;
            ALTER TABLE jobs ADD COLUMN enhance INTEGER DEFAULT 0;
            ALTER TABLE jobs ADD COLUMN ratio TEXT DEFAULT '1:1';
            ALTER TABLE jobs ADD COLUMN rewritten TEXT;
            ALTER TABLE jobs ADD COLUMN enhance_seconds REAL;
            COMMIT;""")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='parent'"
    ).fetchone():
        db.executescript("""BEGIN;
            ALTER TABLE jobs ADD COLUMN parent INTEGER REFERENCES jobs(id);
            ALTER TABLE jobs ADD COLUMN model TEXT DEFAULT 'omni';
            COMMIT;""")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='comparison'"
    ).fetchone():
        db.execute("ALTER TABLE jobs ADD COLUMN comparison TEXT")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='load_seconds'"
    ).fetchone():
        db.execute("ALTER TABLE jobs ADD COLUMN load_seconds REAL")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='dismissed'"
    ).fetchone():
        db.execute("ALTER TABLE jobs ADD COLUMN dismissed INTEGER DEFAULT 0")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='style'"
    ).fetchone():
        db.executescript("""BEGIN;
            ALTER TABLE jobs ADD COLUMN rating TEXT;
            ALTER TABLE jobs ADD COLUMN style TEXT;
            COMMIT;""")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='clip'"
    ).fetchone():
        # clip holds what was ordered and its price, remote Venice's ID for the job.
        db.executescript("""BEGIN;
            ALTER TABLE jobs ADD COLUMN clip TEXT;
            ALTER TABLE jobs ADD COLUMN remote TEXT;
            COMMIT;""")
    if not db.execute(
        "SELECT 1 FROM pragma_table_info('jobs') WHERE name='deleted'"
    ).fetchone():
        # When it was deleted, until its files are gone.
        db.execute("ALTER TABLE jobs ADD COLUMN deleted INTEGER")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS draft (
            id INTEGER PRIMARY KEY CHECK (id=1), version INTEGER NOT NULL, form TEXT NOT NULL);
        INSERT OR IGNORE INTO draft VALUES (1,0,'null');
        CREATE TABLE IF NOT EXISTS events (
            job INTEGER NOT NULL REFERENCES jobs(id), at REAL DEFAULT (unixepoch('subsec')),
            event TEXT NOT NULL, metrics TEXT NOT NULL DEFAULT '{}');
        CREATE INDEX IF NOT EXISTS events_by_job ON events(job);
        CREATE TRIGGER IF NOT EXISTS submitted AFTER INSERT ON jobs BEGIN
            INSERT INTO events(job,event,metrics) VALUES(new.id,new.status,
                json_object('model',new.model,'seed',new.seed,'steps',new.steps,'ratio',new.ratio,
                'source',new.parent,'batch',new.comparison,'enhance',new.enhance,'prompt_chars',length(new.prompt)));
        END;
        CREATE TRIGGER IF NOT EXISTS transitioned AFTER UPDATE OF status ON jobs WHEN old.status != new.status BEGIN
            INSERT INTO events(job,event) VALUES(new.id,new.status);
        END;
        CREATE TRIGGER IF NOT EXISTS enhanced AFTER UPDATE OF rewritten ON jobs WHEN new.rewritten IS NOT NULL BEGIN
            INSERT INTO events(job,event,metrics) VALUES(new.id,'Rewrite ready',json_object('seconds',new.enhance_seconds,'chars',length(new.rewritten),'ratio',new.ratio));
        END;
    """)
    purge()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    while True:
        READY.clear()
        if db.execute(
            "SELECT 1 FROM jobs WHERE status IN ('queued','preparing','running','cancelling') LIMIT 1"
        ).fetchone():
            subprocess.run(
                [sys.executable, "-I", __file__, "worker"],
                start_new_session=True,
                check=True,
            )
        else:
            READY.wait()


def finish_cancel(db: sqlite3.Connection, job_id: int) -> None:
    checkpoints = ROOT / "checkpoints" / str(job_id)
    if checkpoints.exists():
        shutil.rmtree(checkpoints)
    for suffix in ("png", "part", "mp4"):
        (ROOT / "output" / f"{job_id}.{suffix}").unlink(missing_ok=True)
    db.execute(
        "UPDATE jobs SET status='cancelled' WHERE id=? AND status='cancelling'",
        (job_id,),
    )


def run_job(job: sqlite3.Row, lock: int) -> None:
    with sqlite3.connect(DATABASE, autocommit=True) as db:
        start = time.monotonic()
        ratio = job["ratio"]
        prompt = final_prompt(job)
        rewriting = job["enhance"] and not job["rewritten"]

        def run(script: str, *args: str, data: str = "") -> str:
            with subprocess.Popen(
                [ROOT / "env/bin/python", HERE / script, *args],
                pass_fds=(lock,),
                start_new_session=True,
                text=True,
                stdin=subprocess.PIPE,
                stdout=None if script == "render.py" else subprocess.PIPE,
            ) as child:
                record(job["id"], script, pid=child.pid)
                while True:
                    try:
                        output, _ = child.communicate(data, timeout=0.5)
                        if child.returncode:
                            raise subprocess.CalledProcessError(
                                child.returncode, child.args
                            )
                        return output or ""
                    except subprocess.TimeoutExpired:
                        data = ""
                        if (
                            db.execute(
                                "SELECT status FROM jobs WHERE id=?", (job["id"],)
                            ).fetchone()[0]
                            != "cancelling"
                        ):
                            continue
                        if (
                            rewriting
                            and db.execute(
                                "SELECT 1 FROM jobs WHERE comparison=? AND status='queued'",
                                (job["comparison"],),
                            ).fetchone()
                        ):
                            continue
                        with contextlib.suppress(ProcessLookupError):
                            os.killpg(
                                child.pid,
                                signal.SIGINT
                                if script == "weights.py"
                                else signal.SIGTERM,
                            )
                        raise CancelledError from None

        try:
            if rewriting:
                models = [
                    row[0]
                    for row in db.execute(
                        "SELECT model FROM jobs WHERE (id=? OR comparison=?) AND status IN ('queued','running')",
                        (job["id"], job["comparison"]),
                    )
                ]
                # Every Anima job in a comparison shares these, but a hosted one may lead it.
                rating, style = db.execute(
                    "SELECT max(rating), max(style) FROM jobs WHERE id=? OR comparison=?",
                    (job["id"], job["comparison"]),
                ).fetchone()
                rewrite = json.loads(
                    run(
                        "enhance.py",
                        data=json.dumps(
                            {
                                **dict(job),
                                "models": models,
                                "rating": rating,
                                "style": style,
                            }
                        ),
                    )
                )
                if ratio == "auto" and job["parent"] is None:
                    ratio = rewrite["ratio"]
                    if ratio == "4:3" and any(
                        name in NO_FOUR_THIRDS for name in models
                    ):
                        ratio = "3:2"
                seconds = round(time.monotonic() - start, 1)
                fitted: list[tuple[object, ...]] = []
                for model, prompt in rewrite["prompts"].items():
                    limit = prompt_limit([model])
                    if len(prompt) > limit:
                        generated = len(prompt)
                        original = job["prompt"]
                        room = limit - len(original) - 1
                        endings = re.finditer(
                            r'[.!?][”"]?(?=\s|$)|[。\uff01\uff1f]', prompt
                        )
                        end = max(
                            (m.end() for m in endings if m.end() <= room), default=0
                        )
                        prompt = original + "\n" + prompt[:end] if end else original
                        if not prompt:
                            raise ValueError("No sentence of the motion fits")
                        record(
                            job["id"],
                            "Fitted rewrite to prompt limit",
                            model=model,
                            generated_chars=generated,
                            used_chars=len(prompt),
                            limit=limit,
                        )
                    fitted.append(
                        (prompt, ratio, seconds, job["id"], job["comparison"], model)
                    )
                # A crash between these would leave siblings to be rewritten again.
                db.execute("BEGIN IMMEDIATE")
                db.executemany(
                    "UPDATE jobs SET rewritten=?, ratio=?, enhance_seconds=?, status='queued', started=NULL WHERE (id=? OR comparison=?) AND model=? AND status IN ('queued','running')",
                    fitted,
                )
                db.execute("COMMIT")
                return
            if ratio == "auto":
                ratio = "1:1"
            if job["model"] in VIDEOS:
                status = run(
                    "video.py", data=json.dumps({**dict(job), "prompt": prompt})
                ).strip()
            elif job["model"] in VENICE:
                status = run("studio.py", "venice", str(job["id"])).strip()
            else:
                loading = time.monotonic()
                files = json.loads(run("weights.py", data=json.dumps(dict(job))))
                db.execute(
                    "UPDATE jobs SET load_seconds=? WHERE id=?",
                    (round(time.monotonic() - loading, 1), job["id"]),
                )
                run(
                    "render.py",
                    data=json.dumps(
                        {
                            **dict(job),
                            "prompt": prompt,
                            "size": SIZES[ratio],
                            "files": files,
                        }
                    ),
                )
                status = "ready"
        except CancelledError:
            return
        except (
            subprocess.SubprocessError,
            ValueError,
            KeyError,
            OSError,
        ) as error:
            record(
                job["id"],
                "Stage error",
                error=type(error).__name__,
                exit_code=getattr(error, "returncode", None),
            )
            if isinstance(
                error, subprocess.CalledProcessError
            ) and error.returncode in (
                -signal.SIGTERM,
                -signal.SIGINT,
                -signal.SIGHUP,
                -signal.SIGKILL,
            ):
                db.execute(
                    """UPDATE jobs SET status=CASE WHEN status='running' AND steps=0 AND remote IS NULL AND (enhance=0 OR rewritten IS NOT NULL)
                        THEN 'interrupted' ELSE 'queued' END, started=NULL WHERE id=? AND status IN ('running','preparing')""",
                    (job["id"],),
                )
                return
            traceback.print_exception(error)
            status = "failed"
            if rewriting:
                refused = db.execute(
                    "SELECT json_extract(metrics,'$.http') FROM events WHERE job=? AND event='Rewrite refused' ORDER BY rowid DESC LIMIT 1",
                    (job["id"],),
                ).fetchone()
                status = "rewrite failed" + (f" · HTTP {refused[0]}" if refused else "")
            db.execute(
                "UPDATE jobs SET status=? WHERE comparison=? AND rewritten IS NULL AND enhance=1 AND status='queued'",
                (status, job["comparison"]),
            )
        db.execute(
            "UPDATE jobs SET status=?, seconds=? WHERE id=? AND status IN ('running','preparing')",
            (
                status,
                round(time.monotonic() - start, 1),
                job["id"],
            ),
        )


def work() -> None:
    # A replacement server can start before the previous session's worker exits.
    with (
        (ROOT / "worker.lock").open("a") as lock,
        sqlite3.connect(DATABASE, autocommit=True) as db,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX)
        db.row_factory = sqlite3.Row
        db.execute(
            "UPDATE jobs SET status='queued', started=NULL WHERE status='preparing'"
        )
        for job in db.execute("SELECT * FROM jobs WHERE status='running'").fetchall():
            status = "queued"
            if (ROOT / "output" / f"{job['id']}.png").is_file():
                blurred = db.execute(
                    "SELECT json_extract(metrics,'$.blurred') FROM events WHERE job=? AND event='Venice response' ORDER BY rowid DESC LIMIT 1",
                    (job["id"],),
                ).fetchone()
                status = (
                    "blurred by Venice"
                    if blurred and str(blurred[0]).lower() == "true"
                    else "ready"
                )
            elif (
                not job["steps"]
                and not job["remote"]
                and not (job["enhance"] and not job["rewritten"])
            ):
                status = "interrupted"
            record(job["id"], "Worker recovery", action=status)
            db.execute(
                "UPDATE jobs SET status=? WHERE id=? AND status='running'",
                (status, job["id"]),
            )

        active: dict[int, tuple[Future[None], bool]] = {}
        rewrites: dict[int, str] = {}
        slots_limit = len(GENERATORS) + len(VIDEOS)
        with ThreadPoolExecutor(max_workers=1 + slots_limit) as pool:
            while True:
                for job_id, (future, _) in list(active.items()):
                    if future.done():
                        future.result()
                        del active[job_id]
                        rewrites.pop(job_id, None)
                for row in db.execute(
                    "SELECT id FROM jobs WHERE status='cancelling'"
                ).fetchall():
                    if row[0] not in active:
                        finish_cancel(db, row[0])
                jobs = db.execute(
                    "SELECT * FROM jobs WHERE status='queued' ORDER BY id"
                ).fetchall()
                if not jobs and not active:
                    return
                for job in jobs:
                    rewriting = job["enhance"] and not job["rewritten"]
                    # One rewrite serves the whole comparison.
                    if rewriting and job["comparison"] in rewrites.values():
                        continue
                    local = bool(job["steps"] and not rewriting)
                    slots = [slot for _, slot in active.values()]
                    if job["id"] in active or (local and any(slots)):
                        continue
                    if not local and slots.count(False) >= slots_limit:
                        continue
                    if db.execute(
                        "UPDATE jobs SET status=?, started=?, load_seconds=NULL WHERE id=? AND status='queued'",
                        (
                            "running" if local or rewriting else "preparing",
                            time.time(),
                            job["id"],
                        ),
                    ).rowcount:
                        if rewriting and job["comparison"]:
                            rewrites[job["id"]] = job["comparison"]
                        active[job["id"]] = (
                            pool.submit(run_job, job, lock.fileno()),
                            local,
                        )
                time.sleep(0.25)


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        work()
    elif sys.argv[1:2] == ["venice"]:
        with sqlite3.connect(DATABASE) as db:
            db.row_factory = sqlite3.Row
            job = db.execute("SELECT * FROM jobs WHERE id=?", (sys.argv[2],)).fetchone()
        print(
            venice(
                job,
                final_prompt(job),
                "1:1"
                if job["ratio"] == "auto" and job["parent"] is None
                else job["ratio"],
            )
        )
    else:
        serve()
