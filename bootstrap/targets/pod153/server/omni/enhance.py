"""Rewrite one generation or edit request on Metal before the image worker starts."""

from collections.abc import Callable
from importlib import import_module
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from typing import Any

from studio import record

root = Path.home() / ".local/share/comfyui"
sys.path.insert(0, str(root / "models/pe-t2i"))
pe = import_module("pe_core")
sampling = import_module("mlx_lm.sample_utils")
job = json.load(sys.stdin)
import_module("mlx.core").random.seed(job["seed"])
editing = job["parent"] is not None
checkpoint = root / ("models/pe-i2i" if editing else "models/pe-t2i")
profile = pe.PROFILES["edit" if editing else "t2i"]
images: list[object] = []
if editing:
    Image = import_module("PIL.Image")
    source = root / "output" / f"{job['parent']}.png"
    with Image.open(source) as picture:
        if picture.has_transparency_data:
            # Match the white background ComfyUI shows the vision encoder, not the VAE.
            opaque = Image.new("RGB", picture.size, "white")
            rgba = picture.convert("RGBA")
            opaque.paste(rgba, mask=rgba.getchannel("A"))
            buffer = BytesIO()
            opaque.save(buffer, format="PNG")
            images.append(pe.load_image(buffer, profile.image_max_pixels))
        else:
            images.append(pe.load_image(source, profile.image_max_pixels))
messages = pe.build_messages(
    (checkpoint / "system_prompt.txt").read_text(), job["prompt"], images
)
mlx = import_module("mlx_vlm" if editing else "mlx_lm")
record(
    job["id"],
    "Loading rewriter",
    model=checkpoint.name,
    token_limit=profile.max_new_tokens,
)
model, tokenizer = mlx.load(str(checkpoint))
tokens = tokenizer.apply_chat_template(
    messages, add_generation_prompt=True, tokenize=not editing
)
started = time.monotonic()

# Qwen penalizes only generated tokens and applies top-k before normalizing for top-p.
processors: list[Callable[[Any, Any], Any]] = [
    lambda _, scores: sampling.apply_top_k(scores, profile.top_k),
]
options = {
    "max_tokens": profile.max_new_tokens,
    "sampler": sampling.make_sampler(temp=profile.temperature, top_p=profile.top_p),
    "logits_processors": processors,
}
if editing:
    tokenizer.tokenizer.stopping_criteria.reset(model.config.eos_token_id)
    options["image"] = images
else:
    penalize = sampling.make_presence_penalty(
        profile.presence_penalty, profile.max_new_tokens
    )
    processors.insert(
        0, lambda history, scores: penalize(history[len(tokens) :], scores)
    )
stream = mlx.stream_generate(model, tokenizer, prompt=tokens, **options)
response = next(stream)
parts = [response.text]
for response in stream:
    parts.append(response.text)
    if response.generation_tokens % 128 == 0:
        record(
            job["id"],
            "Rewriting",
            tokens=response.generation_tokens,
            tokens_per_s=round(response.generation_tps, 2),
            peak_gb=round(response.peak_memory, 2),
        )
_, answer = pe.split_thinking("".join(parts))
record(
    job["id"],
    "Rewrite decoded",
    tokens=response.generation_tokens,
    tokens_per_s=round(response.generation_tps, 2),
    peak_gb=round(response.peak_memory, 2),
    seconds=round(time.monotonic() - started, 2),
    cpu_s=round(time.process_time(), 2),
)
result = pe.parse_answer(answer, profile)
if not result["parse_ok"]:
    raise ValueError("Qwen did not return a valid prompt")
print(json.dumps({"prompt": result["positive_prompt"], "ratio": result["wh_ratio"]}))
