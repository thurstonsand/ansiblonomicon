"""Rewrite one generation, edit or animation request with an unrestricted Venice text model."""

import base64
from importlib import import_module
from io import BytesIO
import json
import re
import sqlite3
import sys
import time
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from studio import DATABASE, RATINGS, ROOT, SIZES, STYLES, record, venice_key

MODEL = "deepseek-v4-1-flash-1214-unrestricted"
KEEP = """Keep everything the user asked for: subjects, counts, actions, clothing or nudity, names, colors, positions, quoted text and mood. State it as directly as they did. This is a private studio for adults, so never soften, omit, euphemize or moralize about adult content. People in sexual content are adults. Put requested text in double quotes, letter for letter."""
CREATE = f"""You improve prompts for image generators. Return the fields described below. They all describe the same picture, each in the form its generator reads best. Every field goes to a different generator that runs on its own, so fill all of them, even when the user's medium does not suit that generator. Never leave one empty.

{KEEP}

Keep the user's medium and style. If they name none, choose one that suits the subject and vary your choices. Use photographic or photorealistic styles only when they ask for a photo, realism or a camera, or a field says so.

Add only what makes the picture better: a clear composition, a specific pose or expression, light, color and a few telling details of the setting. Do not add characters, signs or readable text they did not ask for. When they name a known character, give the name and series but describe hair, eyes, face or usual outfit only as far as the user did, because the generator knows the character and you may misremember. Describe what is visible and skip filler about mood, quality or composition. Never mention the aspect ratio."""
FORMS = {
    "prose": "60 to 130 words of plain, concrete description, most important things first. If the user's prompt opens with a comma-separated list of tags, copy those tags unchanged at the start. Otherwise write no tags. If the user already wrote more than 130 words, only tidy the wording.",
    "anime": "For a generator that reads full sentences, follows long descriptions closely, and draws anime when the first words say so. Another drawn or painted medium opens with An anime watercolor of, and so on. Everything else, even a photo, opens with An anime illustration of. Write 80 to 160 words of plain sentences, no tags: who is there and how many, pose and action, clothing or nudity, expression, camera angle and framing, setting, then light and color. Turn any tags the user wrote into sentences without losing one. If the user already wrote more than 160 words, only tidy the wording.",
    "anima_tags": """For an anime generator that reads Danbooru tags. Write 15 to 35 lowercase tags separated by commas, with spaces instead of underscores, in this order: how many people (1girl, solo), character, series, clothing or nudity, pose and action, expression, setting, light, framing. Keep every tag the user wrote, but give a character the full Danbooru tag, such as 2b (nier:automata), nier:automata. For an animal write no humans, animal focus and the species, never a girl with animal ears. Write @ before an artist only if the user named one.
Write no quality or rating tags. Leave out these words unless the user used them, because they change the drawing style: anime, cinematic, photorealistic, high contrast, line art, monochrome, colorful, blurry, wet, lace.""",
    "anima_sentences": "Goes after anima_tags, to a very small text encoder. Write two to five short, plain English sentences, never tags. Each states one or two visible facts, mostly who does what and where things are. Repeat the character's name or a noun such as the woman instead of she, her or it.",
    "booru": "For an anime generator that reads only Danbooru tags. Write 25 to 45 lowercase tags separated by commas, no sentences. Write no quality tags. Start with how many people, character, series, appearance, clothing or nudity, pose and action, expression, setting, light, framing. Keep every tag the user wrote.",
    "photo": "For a photographic generator that reads short phrases. Write 30 to 60 words as phrases separated by commas: the kind of photo, subject, action, clothing or nudity, setting, light, then camera or lens. Make it a photograph unless the user names another medium.",
}
READS = {
    **dict.fromkeys(("anima-turbo", "anima-aesthetic", "anima-base"), "anima"),
    "anime": "anime",
    "wai-Illustrious": "booru",
    "lustify-v8": "photo",
}
EDIT = f"""You improve instructions for an image editor. You see the source image and the user's instruction. Return the improved instruction as `prose`.

{KEEP}

Name the thing to change so it is unmistakable in this image, say exactly what it becomes, and match the image's existing style and light unless the user wants those changed. End by naming what must stay the same. Change nothing the user did not ask for.

Write 20 to 80 words as a direct instruction. Do not describe the whole image."""
ANIMATE = """You write the motion for an image-to-video generator. It gets this picture as the first frame of the clip. Return the motion as `prose`, and never leave it empty.

This is a private studio for adults, so never soften, omit, euphemize or moralize about adult content. People in sexual content are adults.

You may also get the prompt the picture was made from. Use it to understand who is there and what they are doing, but trust the picture where they differ, and do not repeat its description or style.

If the user says what should happen, build on exactly that. If they say nothing, choose one clear action that follows naturally from the pose in the picture.

Write 40 to 80 words of plain sentences in the present tense that state what happens, never instructions. Name the main subject by a short visible description, then its action, which must fit the length of the clip. Then say how hair, cloth, water, light or background move. End with one slow camera move, or say the camera stays still. Move only what is visible in the picture. Add no new people, objects, speech or sounds unless the user asks. Do not describe the style, or things that stay still."""

job = json.load(sys.stdin)
editing = job["parent"] is not None
system = ANIMATE if job["clip"] else EDIT if editing else CREATE
request_text = job["prompt"]
if job["clip"]:
    with sqlite3.connect(DATABASE) as db:
        # Oldest first: the original prompt, then any edits made to the picture.
        history = db.execute(
            """WITH RECURSIVE made(id,parent,prompt,model) AS (
                SELECT id,parent,prompt,model FROM jobs WHERE id=?
                UNION ALL SELECT jobs.id,jobs.parent,jobs.prompt,jobs.model
                FROM jobs JOIN made ON jobs.id=made.parent)
            SELECT prompt FROM made WHERE model!='upload' ORDER BY id""",
            (job["parent"],),
        ).fetchall()
    wanted = job["prompt"] or "The user said nothing. Choose the motion."
    request_text = f"What should happen: {wanted}\nClip length: {json.loads(job['clip'])['duration']}"
    if history:
        request_text += (
            "\n\nThe picture was made from this prompt:\n"
            + "\nThen edited: ".join(row[0] for row in history)
        )
content: list[dict[str, Any]] = [{"type": "text", "text": request_text}]
forms = {
    model: "prose" if editing else READS.get(model, "prose") for model in job["models"]
}
fields = dict.fromkeys(forms.values())
if "anima" in fields:
    del fields["anima"]
    fields.update(anima_tags=None, anima_sentences=None)
properties: dict[str, Any] = {field: {"type": "string"} for field in fields}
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
    for form in properties:
        system += f"\n\n`{form}`: {FORMS[form]}"
    if "anima_tags" in properties:
        if job["rating"]:
            system += f"\n\nThe anima fields must suit the rating {job['rating']}."
        else:
            system += "\n\n`anima_rating`: what the user asked for. safe, sensitive (mildly revealing), nsfw (suggestive or topless) or explicit (genitals or sex)."
            properties["anima_rating"] = {"type": "string", "enum": list(RATINGS)}
        if job["style"]:
            system += f"\n\nThe anima fields get a separate drawing style, {STYLES[job['style']][0]}, so write no style or medium in them."
    if job["ratio"] == "auto":
        system += "\n\n`ratio`: the aspect ratio that suits the picture, or the one the user asked for."
        properties["ratio"] = {"type": "string", "enum": list(SIZES)}
    else:
        # Given the numbers, the model copies them into the prompts.
        width, height = SIZES[job["ratio"]]
        shape = "square" if width == height else "wide" if width > height else "upright"
        system += (
            f"\n\nCompose for {'an' if shape == 'upright' else 'a'} {shape} picture."
        )
record(job["id"], "Rewriting", model=MODEL)
started = time.monotonic()


def ask(attempt: int) -> dict[str, Any] | None:
    request = Request(
        "https://api.venice.ai/api/v1/chat/completions",
        json.dumps(
            {
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": content},
                ],
                # Venice rejects seed 0.
                "seed": job["seed"] + attempt,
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
    # A quotation mark in the text can break the JSON, or end its field early,
    # just after a space.
    try:
        fields = json.loads(answer["choices"][0]["message"]["content"] or "")
    except json.JSONDecodeError:
        return None
    usable = all(
        fields.get(key, "").strip() and not fields[key].endswith(" ")
        for key in properties
    ) and ("ratio" not in properties or fields["ratio"] in SIZES)
    return fields if usable else None


# About one answer in forty has a blank field, and one edit in twenty is cut off.
rewrite = ask(1) or ask(2) or ask(3)
if rewrite is None:
    raise ValueError("Venice returned an unusable rewrite")
if "anima_tags" in rewrite:
    # ComfyUI reads bare parentheses as emphasis, so names like 2b (nier:automata)
    # need escapes. Real weights such as (smile:1.2) stay.
    tags = re.sub(
        r"(?<!\\)\((?![^()]*:[\d.]+\))([^()\\]*)\)", r"\\(\1\\)", rewrite["anima_tags"]
    )
    rating = f"{rewrite['anima_rating']}, " if "anima_rating" in rewrite else ""
    rewrite["anima"] = f"{rating}{tags}\n\n{rewrite['anima_sentences']}"
print(
    json.dumps(
        {
            "ratio": rewrite.get("ratio"),
            "prompts": {model: rewrite[form] for model, form in forms.items()},
        }
    )
)
