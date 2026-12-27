# The one cell a Colab runtime runs to bake rooms for bake-colab.sh. KEY is the SHA-256 of the caller's token.
import hashlib
import http.server
import io
import os
import pathlib
import re
import subprocess
import tarfile
import threading
import time
import urllib.request

# Colab takes back a runtime whose cell has finished, even while the GPU bakes, so this cell runs until the work is done.
KEY, IDLE = "KEY_HASH", 15 * 60
ROOT = pathlib.Path("/content/atlas")
ROOT.mkdir(exist_ok=True)
subprocess.run(
    "pip install -q uv; uv venv -q --clear --python 3.13 venv && uv pip install -q --python venv bpy==5.3.1 numpy scipy pillow",
    shell=True,
    check=True,
    cwd=ROOT,
)
jobs, last = {}, time.time()


class Worker(http.server.BaseHTTPRequestHandler):
    def reply(self, code, body=b""):
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        global last
        last = time.time()
        ok = hashlib.sha256(self.headers.get("X-Token", "").encode()).hexdigest() == KEY
        return ok or self.reply(403)

    def do_POST(self):  # /ROOM/SIZE/SAMPLES[/--few], with the model code as a tar
        if not self.allowed():
            return
        args = self.path.strip("/").split("/")
        name = f"{args[0]}-{len(jobs)}"
        at = ROOT / name / "app"
        at.mkdir(parents=True)
        tarfile.open(
            fileobj=io.BytesIO(self.rfile.read(int(self.headers["Content-Length"])))
        ).extractall(at, filter="data")
        jobs[name] = (
            args[0],
            subprocess.Popen(
                [ROOT / "venv/bin/python", "-u", "model/room.py", *args],
                cwd=at,
                stdout=open(at / "log", "w"),
                stderr=subprocess.STDOUT,
            ),
        )
        self.reply(200, name.encode())

    def do_GET(
        self,
    ):  # /JOB: 202 while it bakes, 500 with its log if it failed, 200 with dist/ROOM and the log as a tar
        if not self.allowed():
            return
        room, job = jobs[self.path.strip("/")]
        at = ROOT / self.path.strip("/") / "app"
        if job.poll() is None:
            return self.reply(202, (at / "log").read_bytes()[-300:])
        if job.returncode:
            return self.reply(500, (at / "log").read_bytes()[-3000:])
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w") as tar:
            tar.add(at / "log", "log")
            tar.add(at / "dist" / room, room)
        self.reply(200, out.getvalue())

    def log_message(self, *_):
        pass


def rest():  # gives the runtime back once nothing has asked for it in a while
    while any(j.poll() is None for _, j in jobs.values()) or time.time() - last < IDLE:
        time.sleep(20)
    from google.colab import runtime

    runtime.unassign()


threading.Thread(
    target=http.server.ThreadingHTTPServer(("127.0.0.1", 8790), Worker).serve_forever,
    daemon=True,
).start()
urllib.request.urlretrieve(
    "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
    ROOT / "cloudflared",
)
os.chmod(ROOT / "cloudflared", 0o755)
tunnel = subprocess.Popen(
    [
        ROOT / "cloudflared",
        "tunnel",
        "--no-autoupdate",
        "--protocol",
        "http2",  # the default, QUIC, moved 100 KB/s out of Colab; this moves 20 MB/s
        "--url",
        "http://127.0.0.1:8790",
    ],
    stderr=subprocess.PIPE,
    text=True,
)
(ROOT / "url").write_text(
    next(
        m[0]
        for line in tunnel.stderr
        if (m := re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line))
    )
)
threading.Thread(target=lambda: [None for _ in tunnel.stderr], daemon=True).start()
print(
    subprocess.run(
        "nvidia-smi --query-gpu=name,driver_version --format=csv,noheader; nproc; ls /usr/lib64-nvidia /usr/lib/x86_64-linux-gnu | grep -i optix",
        shell=True,
        capture_output=True,
        text=True,
    ).stdout
)
rest()
