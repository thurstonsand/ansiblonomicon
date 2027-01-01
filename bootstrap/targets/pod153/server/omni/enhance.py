"""Rewrite one generation or edit request with an unrestricted Venice text model."""

import base64
from importlib import import_module
from io import BytesIO
import json
import sys
import time
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from studio import ROOT, SIZES, record, venice_key

MODEL = "deepseek-v4-1-flash-1214-unrestricted"
KEEP = """Keep everything the user asked for: subjects, counts, actions, clothing or nudity, names, colors, positions, quoted text and mood. State it as directly as they did. This is a private studio for adults, so never soften, omit, euphemize or moralize about adult content. People in sexual content are adults. Put requested text in double quotes, letter for letter."""
CREATE = f"""You improve prompts for an image generator. Return the improved prompt and an aspect ratio.

{KEEP}

Keep the user's medium and style. If they name none, choose one that suits the subject and vary your choices. Use photographic or photorealistic styles only when they ask for a photo, realism or a camera. If the prompt opens with a comma-separated list of tags, copy those tags unchanged at the start. Otherwise write no tags.

Add only what makes the picture better: a clear composition, a specific pose or expression, light, color and a few telling details of the setting. Do not add characters, signs or readable text they did not ask for.

Write 60 to 130 words of plain, concrete description, most important things first. Describe what is visible. Skip filler about mood, quality or composition. If the user already wrote more than 130 words, only tidy the wording.

Never mention the aspect ratio in the prompt. Pick the ratio that suits the picture, or the one they asked for."""
EDIT = f"""You improve instructions for an image editor. You see the source image and the user's instruction. Return the improved instruction.

{KEEP}

Name the thing to change so it is unmistakable in this image, say exactly what it becomes, and match the image's existing style and light unless the user wants those changed. End by naming what must stay the same. Change nothing the user did not ask for.

Write 20 to 80 words as a direct instruction. Do not describe the whole image."""

job = json.load(sys.stdin)
editing = job["parent"] is not None
system = EDIT if editing else CREATE
content: list[dict[str, Any]] = [{"type": "text", "text": job["prompt"]}]
properties: dict[str, Any] = {"prompt": {"type": "string"}}
if editing:
    Image = import_module("PIL.Image")
    source = Image.open(ROOT / "output" / f"{job['parent']}.png").convert("RGBA")
    # ComfyUI shows its vision encoder transparency as white.
    picture = Image.new("RGB", source.size, "white")
    picture.paste(source, mask=source)
    picture.thumbnail((1024, 1024))
    buffer = BytesIO()
    picture.save(buffer, format="JPEG", quality=88)
    image = base64.b64encode(buffer.getvalue()).decode("ascii")
    content.append(
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/jpeg;base64,{image}"},
        }
    )
else:
    properties["ratio"] = {"type": "string", "enum": list(SIZES)}
    if job["ratio"] != "auto":
        system += f" The user chose {job['ratio']}."
record(job["id"], "Rewriting", model=MODEL)
started = time.monotonic()
request = Request(
    "https://api.venice.ai/api/v1/chat/completions",
    json.dumps(
        {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": content},
            ],
            "seed": job["seed"],
            "reasoning_effort": "none",
            "max_completion_tokens": 4000,
            "venice_parameters": {"include_venice_system_prompt": False},
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "rewrite",
                    "strict": True,
                    "schema": {
                        "type": "object",
                        "properties": properties,
                        "required": list(properties),
                        "additionalProperties": False,
                    },
                },
            },
        }
    ).encode(),
    {
        "Authorization": f"Bearer {venice_key()}",
        "Content-Type": "application/json",
        "User-Agent": "omni",
    },
)
try:
    with urlopen(request, timeout=60) as response:
        answer = json.load(response)
except HTTPError as error:
    record(job["id"], "Rewrite refused", http=error.code)
    raise
record(
    job["id"],
    "Rewrite decoded",
    seconds=round(time.monotonic() - started, 2),
    prompt_tokens=answer["usage"]["prompt_tokens"],
    tokens=answer["usage"]["completion_tokens"],
)
rewrite = json.loads(answer["choices"][0]["message"]["content"])
if not rewrite["prompt"].strip() or (not editing and rewrite["ratio"] not in SIZES):
    raise ValueError("Venice returned an unusable rewrite")
print(json.dumps(rewrite))
