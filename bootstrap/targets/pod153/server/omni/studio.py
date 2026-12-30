"""Persistent image jobs for the prompt page and local API clients."""

from concurrent.futures import CancelledError, Future, ThreadPoolExecutor
import contextlib
import fcntl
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
from typing import cast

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
VENICE = {
    "lustify-v8": (
        "Lustify v8",
        1,
        1500,
        "private",
        "pixels",
        "Lustify v8 is version 8 of the Lustify community SDXL checkpoint, built for adult-oriented photorealistic images. It accepts prompts of up to 1,500 characters.",
    ),
    "chroma": (
        "Chroma",
        1,
        7500,
        "private",
        "pixels",
        "Chroma is an open-weight community text-to-image model based on FLUX.1 schnell, trained for photorealistic generation. It accepts prompts of up to 7,500 characters.",
    ),
    "flux-3-1-image": (
        "FLUX 3.1",
        4,
        7500,
        "anonymized",
        "1K",
        "Generates detailed images up to 4K with precise composition, lifelike textures, and improved text rendering.",
    ),
    "gpt-image-2-6-sunburst": (
        "GPT Image 2.6 Sunburst",
        9,
        7500,
        "anonymized",
        "1K",
        "GPT Image 2.6 Sunburst is the high-fidelity tier of OpenAI's GPT Image 2.6, made for campaign and product work where detail matters. It renders at up to 4K and pairs with GPT Image 2.6 Sunburst Edit.",
    ),
}


def venice(job: sqlite3.Row, prompt: str, ratio: str) -> str:
    model = job["model"]
    if len(prompt) > VENICE[model][2]:
        return "prompt too long"
    payload = {
        "model": model,
        "prompt": prompt,
        "seed": job["seed"],
        "format": "png",
        "return_binary": True,
        "hide_watermark": True,
    }
    if VENICE[model][4] == "pixels":
        width, height = {"16:9": (1280, 720), "9:16": (720, 1280)}.get(
            ratio, SIZES[ratio]
        )
        payload.update(width=width, height=height)
    else:
        payload.update(aspect_ratio=ratio, resolution=VENICE[model][4])
    repo = HERE.parents[4]
    key = subprocess.check_output(
        [sys.executable, repo / "scripts/fnox-host", "get", "VENICE_API_KEY"],
        cwd=repo,
        env={
            "HOME": str(Path.home()),
            "PATH": f"{Path.home()}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        },
        text=True,
        timeout=60,
    ).strip()
    conn = HTTPSConnection("api.venice.ai", timeout=300)
    try:
        conn.connect()
        with sqlite3.connect(DATABASE, autocommit=True) as db:
            if not db.execute(
                "UPDATE jobs SET status='running' WHERE id=? AND status='preparing'",
                (job["id"],),
            ).rowcount:
                return "cancelled"
        conn.request(
            "POST",
            "/api/v1/image/generate",
            json.dumps(payload),
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        if response.status == 422:
            error = json.load(response)
            match error:
                case {"credits_refunded": True}:
                    return "blocked · no charge"
                case {"credits_refunded": False}:
                    return "blocked · charged"
                case _:
                    return "blocked · check billing"
        if response.getheader("x-venice-is-content-violation") == "true":
            return "blocked · check billing"
        if response.status != 200:
            return f"Venice HTTP {response.status}"
        with Image.open(
            BytesIO(response.read()), formats=["PNG", "WEBP", "JPEG"]
        ) as image:
            output = ROOT / "output" / f"{job['id']}.png"
            partial = output.with_suffix(".part")
            image.save(partial, format="PNG")
            partial.replace(output)
        return "ready"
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

    def send(self, data: bytes, mime: str, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "private, no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/":
            self.send((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/venice":
            self.send(json.dumps(VENICE).encode(), "application/json")
        elif self.path == "/jobs":
            with sqlite3.connect(DATABASE) as db:
                db.row_factory = sqlite3.Row
                jobs = [
                    dict(
                        row,
                        cancel=f"jobs/{row['id']}"
                        if row["status"] in ("queued", "running", "preparing")
                        else None,
                    )
                    for row in db.execute("SELECT * FROM jobs ORDER BY id DESC")
                ]
            self.send(json.dumps(jobs).encode(), "application/json")
        elif re.fullmatch(r"/[0-9]+\.png", self.path):
            image = ROOT / "output" / self.path[1:]
            if not image.is_file():
                self.send_error(404)
                return
            self.send(image.read_bytes(), "image/png")
        else:
            self.send_error(404)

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

    def do_DELETE(self) -> None:
        match = re.fullmatch(r"/jobs/([0-9]+)", self.path)
        if not match:
            self.send_error(404)
            return
        with sqlite3.connect(DATABASE) as db:
            changed = db.execute(
                """UPDATE jobs SET status=CASE WHEN status='queued' THEN 'cancelled' ELSE 'cancelling' END
                WHERE id=? AND status IN ('queued','preparing','running')""",
                (match[1],),
            ).rowcount
        self.send(b"", "text/plain", 202 if changed else 409)

    def do_POST(self) -> None:
        if self.path == "/uploads":
            self.upload()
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
                "klein": (4,),
                "krea": (8,),
                **dict.fromkeys(VENICE, (0,)),
            }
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
            hosted = [name for name in models if name in VENICE]
            choices = allowed[model]
            steps = fields.get("steps", choices[0])
            limit = 10**9 if hosted else 2**32
            seed = fields.get("seed", secrets.randbelow(limit))
            enhance = fields.get("enhance", False)
            ratio = fields.get("ratio", "auto")
            if (
                not isinstance(prompt, str)
                or not 0 < len(prompt.strip()) <= 8000
                or not isinstance(enhance, bool)
                or not isinstance(ratio, str)
                or (ratio != "auto" and ratio not in SIZES)
                or (
                    parent is not None
                    and (
                        type(parent) is not int
                        or not 0 < parent < 2**63
                        or ratio != "auto"
                        or any(name not in ("omni", "noct", "anime") for name in models)
                    )
                )
                or any(len(prompt.strip()) > VENICE[name][2] for name in hosted)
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
                    "SELECT 1 FROM jobs WHERE id=? AND status='ready'", (parent,)
                ).fetchone()
            ):
                self.send_error(400, "Select a completed image")
                return
            comparison = secrets.token_hex(12) if len(models) > 1 else None
            ids = [
                db.execute(
                    "INSERT INTO jobs(prompt,steps,seed,enhance,ratio,parent,model,comparison) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        prompt.strip(),
                        steps if variant == model else allowed[variant][0],
                        seed,
                        enhance,
                        ratio,
                        parent,
                        variant,
                        comparison,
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
    for suffix in ("png", "part"):
        (ROOT / "output" / f"{job_id}.{suffix}").unlink(missing_ok=True)
    db.execute(
        "UPDATE jobs SET status='cancelled' WHERE id=? AND status='cancelling'",
        (job_id,),
    )


def run_job(job: sqlite3.Row, lock: int) -> None:
    with sqlite3.connect(DATABASE, autocommit=True) as db:
        start = time.monotonic()
        ratio = job["ratio"]
        prompt = job["rewritten"] or job["prompt"]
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
                rewrite = json.loads(run("enhance.py", data=json.dumps(dict(job))))
                prompt = rewrite["prompt"]
                if ratio == "auto" and job["parent"] is None:
                    ratio = rewrite["ratio"] if rewrite["ratio"] in SIZES else "1:1"
                db.execute(
                    "UPDATE jobs SET rewritten=?, ratio=?, enhance_seconds=?, status='queued', started=NULL WHERE (id=? OR comparison=?) AND status IN ('queued','running')",
                    (
                        prompt,
                        ratio,
                        round(time.monotonic() - start, 1),
                        job["id"],
                        job["comparison"],
                    ),
                )
                return
            if ratio == "auto":
                ratio = "1:1"
            if job["model"] in VENICE:
                status = run("studio.py", "venice", str(job["id"])).strip()
            else:
                loading = time.monotonic()
                files = json.loads(run("weights.py", job["model"], str(job["steps"])))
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
            if isinstance(
                error, subprocess.CalledProcessError
            ) and error.returncode in (
                -signal.SIGTERM,
                -signal.SIGINT,
                -signal.SIGHUP,
                -signal.SIGKILL,
            ):
                db.execute(
                    """UPDATE jobs SET status=CASE WHEN status='running' AND steps=0 AND (enhance=0 OR rewritten IS NOT NULL)
                        THEN 'interrupted' ELSE 'queued' END, started=NULL WHERE id=? AND status IN ('running','preparing')""",
                    (job["id"],),
                )
                return
            traceback.print_exception(error)
            status = "failed"
            db.execute(
                "UPDATE jobs SET status='failed' WHERE comparison=? AND rewritten IS NULL AND enhance=1 AND status='queued'",
                (job["comparison"],),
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
                status = "ready"
            elif not job["steps"] and not (job["enhance"] and not job["rewritten"]):
                status = "interrupted"
            db.execute(
                "UPDATE jobs SET status=? WHERE id=? AND status='running'",
                (status, job["id"]),
            )

        active: dict[int, tuple[Future[None], bool]] = {}
        with ThreadPoolExecutor(max_workers=1 + len(VENICE)) as pool:
            while True:
                for job_id, (future, _) in list(active.items()):
                    if future.done():
                        future.result()
                        del active[job_id]
                for row in db.execute(
                    "SELECT id FROM jobs WHERE status='cancelling'"
                ).fetchall():
                    if row[0] not in active:
                        finish_cancel(db, row[0])
                jobs = db.execute("""SELECT * FROM jobs WHERE status='queued'
                    ORDER BY (steps=0 AND enhance=1 AND rewritten IS NULL) DESC, id""").fetchall()
                if not jobs and not active:
                    return
                for job in jobs:
                    local = bool(
                        job["steps"] or (job["enhance"] and not job["rewritten"])
                    )
                    slots = [slot for _, slot in active.values()]
                    if job["id"] in active or (local and any(slots)):
                        continue
                    if not local and slots.count(False) >= len(VENICE):
                        continue
                    if db.execute(
                        "UPDATE jobs SET status=?, started=?, load_seconds=NULL WHERE id=? AND status='queued'",
                        ("running" if local else "preparing", time.time(), job["id"]),
                    ).rowcount:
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
                job["rewritten"] or job["prompt"],
                "1:1" if job["ratio"] == "auto" else job["ratio"],
            )
        )
    else:
        serve()
