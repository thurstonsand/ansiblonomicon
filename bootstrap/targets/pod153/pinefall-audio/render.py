"""Render one JSON request on stdin to a stereo PCM WAV on stdout."""

import fcntl
from importlib import import_module
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).parent
STABLE = {"sfx": "stable-audio-3-small-sfx", "music": "stable-audio-3-medium"}


def request() -> tuple[str, str, float, int]:
    try:
        data: dict[str, object] | list[object] | str | float | None = json.load(
            sys.stdin
        )
    except ValueError as exc:
        raise SystemExit("Expected one JSON object") from exc
    if not isinstance(data, dict) or data.keys() != {
        "model",
        "prompt",
        "seconds",
        "seed",
    }:
        raise SystemExit("Expected model, prompt, seconds and seed")
    model, prompt, seconds, seed = (
        data[k] for k in ("model", "prompt", "seconds", "seed")
    )
    if not isinstance(model, str) or model not in ("sfx", "music", "ace"):
        raise SystemExit("Unknown model")
    if not isinstance(prompt, str) or not prompt.strip():
        raise SystemExit("Expected non-empty prompt")
    low, high = (1, 10) if model == "sfx" else (10, 60)
    if (
        isinstance(seconds, bool)
        or not isinstance(seconds, (int, float))
        or not low <= seconds <= high
    ):
        raise SystemExit(f"Expected {low}-{high} seconds")
    if type(seed) is not int:
        raise SystemExit("Expected integer seed")
    return model, prompt, seconds, seed % 2**32


def generate(model: str, prompt: str, seconds: float, seed: int) -> bytes:
    # The MLX environment exists only on pod153, not in the repo toolchain.
    np = import_module("numpy")
    sf = import_module("soundfile")

    if model == "ace":
        pipeline = import_module("mlx_music.models.acestep.pipeline")

        weights = ROOT / "ace"
        # The pipeline silently substitutes untrained layers for absent files.
        for path in (
            "dit/model.safetensors",
            "dit/silence_latent.safetensors",
            "vae/model.safetensors",
        ):
            if not (weights / path).is_file():
                raise SystemExit(f"Missing ACE-Step weights: {path}")
        ace = pipeline.AceStepPipeline(str(weights))
        ace.load_models()
        with tempfile.NamedTemporaryFile(dir=ROOT, suffix=".wav") as wav:
            ace.generate(
                caption=prompt, duration=math.ceil(seconds), seed=seed, output=wav.name
            )
            audio, rate = sf.read(wav.name, dtype="float32")
            audio = audio[: round(seconds * rate)]
    else:
        load = import_module("mlx_audio.music").load

        result = next(
            load(ROOT / STABLE[model]).generate(
                text=prompt, duration=seconds, seed=seed
            )
        )
        audio, rate = np.asarray(result.audio), result.sample_rate

    if (
        audio.shape != (round(seconds * rate), 2)
        or not np.isfinite(audio).all()
        or np.abs(audio).max() < 0.0001
    ):
        raise SystemExit("Invalid or silent audio")
    output = io.BytesIO()
    sf.write(output, audio, rate, format="WAV", subtype="PCM_16")
    return output.getvalue()


if __name__ == "__main__":
    # Redirect even native-library stdout before importing any model code.
    with os.fdopen(os.dup(1), "wb") as stream:
        os.dup2(2, 1)
        args = request()
        os.environ.update(
            HF_HOME=str(ROOT / "hf"), HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1"
        )
        with (ROOT / "render.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            stream.write(generate(*args))
