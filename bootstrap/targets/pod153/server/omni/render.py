"""Run a single generation or reference edit in ComfyUI's environment."""

import gc
from importlib import import_module
import json
from pathlib import Path
import shutil
import sys
import time
from typing import Any

from studio import STYLES, record

root = Path.home() / ".local/share/comfyui"
job = json.load(sys.stdin)
steps = job["steps"]
width, height = job["size"]
variant = job["model"]
files = job["files"]
anima = variant.startswith("anima-")
editing = job["parent"] is not None
encoder = (
    "stable_diffusion"
    if anima
    else {"klein": "flux2", "krea": "krea2"}.get(variant, "qwen_image")
)
avoid = {
    "omni": " " if steps == 35 else "",
    "noct": "artifacts, gpt-image, washed-out colors, low quality, low resolution, AI slop, deviantart, sloppy lines, rough sketch, blurry, indistinct, missing fingers, badly drawn hands, wrong number of fingers",
    "anime": "low quality, low resolution, blurry, jpeg artifacts, washed-out colors, sloppy lines, messy line art, extra fingers, missing fingers, badly drawn hands, deformed anatomy, 3d render, photograph, photorealistic",
    **dict.fromkeys(
        ("anima-turbo", "anima-base"),
        "worst quality, low quality, score_1, score_2, score_3, artist name, censored, mosaic censoring, blurry, jpeg artifacts, chromatic aberration",
    ),
    "anima-aesthetic": "worst quality, low quality, artist name, censored, mosaic censoring, blurry, jpeg artifacts, chromatic aberration",
}
strength = 1.0
if anima and not editing:
    # Anima looks plain without quality tags. Aesthetic's card advises against scores.
    score = "" if variant == "anima-aesthetic" else "score_7, "
    lead = f"masterpiece, best quality, {score}"
    if job["rating"]:
        lead += f"{job['rating']}, "
    if job["style"]:
        _, _, trigger, strength = STYLES[job["style"]]
        lead += f"{trigger}, " if trigger else ""
    job["prompt"] = lead + job["prompt"]
sys.path.insert(0, str(root / "app"))
sys.argv = [
    sys.argv[0],
    "--base-directory",
    str(root),
    "--bf16-text-enc",
    "--use-pytorch-cross-attention",
]
import_module("comfy.options").enable_args_parsing()
nodes = import_module("nodes")
memory = import_module("comfy.model_management")
qwen = import_module("comfy_extras.nodes_qwen")
torch = import_module("torch")
checkpoints = root / "checkpoints" / str(job["id"])
prediction = 0


def checkpoint(execute: Any, x: Any, *args: Any, **kwargs: Any) -> Any:
    # Replay predictions through the seeded sampler to reconstruct ER-SDE's
    # multistep history and noise stream without running the network again.
    global prediction
    prediction += 1
    path = checkpoints / f"{prediction}.pt"
    if path.exists():
        record(job["id"], "Replayed step", step=prediction)
        return torch.load(path, weights_only=True).to(x.device)
    began = time.monotonic()
    result = execute(x, *args, **kwargs)
    partial = path.with_suffix(".part")
    torch.save(result.cpu(), partial)
    partial.replace(path)
    record(
        job["id"],
        "Sampling",
        step=prediction,
        steps=steps,
        seconds=round(time.monotonic() - began, 2),
        metal_gb=round(torch.mps.driver_allocated_memory() / 1e9, 2),
    )
    return result


def release() -> None:
    memory.unload_all_models()
    gc.collect()
    torch.mps.empty_cache()


with torch.inference_mode():
    record(job["id"], "Encoding", encoder=encoder)
    start = time.monotonic()
    (clip,) = nodes.CLIPLoader().load_clip(files["text_encoders"], encoder)
    image: Any = None
    if editing:
        source = import_module("PIL.Image").open(
            root / "output" / f"{job['parent']}.png"
        )
        pixels = import_module("numpy").array(source.convert("RGBA"))
        image = torch.from_numpy(pixels).float().unsqueeze(0) / 255
    if anima and editing:
        image = image[..., :3] * image[..., 3:] + 1 - image[..., 3:]
        height, width = image.shape[1:3]
        scale = (1024 * 1024 / (width * height)) ** 0.5
        width, height = (round(side * scale / 16) * 16 for side in (width, height))
        # SnapRef never enlarges, and a reference smaller than the output reframes it.
        (image,) = nodes.ImageScale().upscale(
            image, "lanczos", width, height, "disabled"
        )
    if encoder != "qwen_image":
        (positive,) = nodes.CLIPTextEncode().encode(clip, job["prompt"])
        negative = positive
        if anima:
            (negative,) = nodes.CLIPTextEncode().encode(clip, avoid[variant])
        if variant == "klein":
            flux2 = import_module("comfy_extras.nodes_flux")
            (latent,) = flux2.EmptyFlux2LatentImage.execute(width, height).result
        else:
            (latent,) = nodes.EmptyLatentImage().generate(width, height)
    elif editing:
        (vae,) = nodes.VAELoader().load_vae(files["vae"])
        positive, negative, latent = qwen.TextEncodeQwenImage21.execute(
            clip, job["prompt"], avoid[variant], vae=vae, images={"image_1": image}
        ).result
        height, width = (n * 16 for n in latent["samples"].shape[-2:])
        del vae
    else:
        positive, negative, latent = qwen.TextEncodeQwenImage21.execute(
            clip, job["prompt"], avoid[variant]
        ).result
        latent["samples"] = torch.zeros(
            [1, 64, height // 16, width // 16], device=memory.intermediate_device()
        )
    del clip
    release()
    encoded = time.monotonic()
    record(
        job["id"],
        "Encoded",
        seconds=round(encoded - start, 2),
        width=width,
        height=height,
    )
    print(f"Encoded in {encoded - start:.2f}s", flush=True)
    (model,) = nodes.UNETLoader().load_unet(files["diffusion_models"], "default")
    if anima and editing:
        sys.path.insert(0, str(root / "snapref/comfyui_nodes"))
        (vae,) = nodes.VAELoader().load_vae(files["vae"])
        (clip,) = nodes.CLIPLoader().load_clip(files["text_encoders"], encoder)
        (model,) = (
            import_module("snapref")
            .SnapRef()
            .apply(model, clip, vae, image, files["loras"], "cs", False, 1.1)
        )
        del clip, vae
    elif "loras" in files:
        loader = import_module(
            "comfy_extras.nodes_lora_debug"
        ).LoraLoaderBypassModelOnly()
        (model,) = loader.load_lora_model_only(model, files["loras"], strength)
        if not model.get_injections("bypass_lora"):
            raise ValueError(f"Adapter did not attach: {files['loras']}")
        del loader
    if encoder == "qwen_image":
        (model,) = qwen.QwenImage21Cache.execute(model, "auto", "default").result
    if variant == "omni":
        flux = import_module("comfy_extras.nodes_model_advanced").ModelSamplingFlux()
        (model,) = flux.patch(model, 0.6935483870967742, 0.5, width, height)
    checkpoints.mkdir(parents=True, exist_ok=True)
    model.add_wrapper_with_key(
        import_module("comfy.patcher_extension").WrappersMP.PREDICT_NOISE,
        "omni_checkpoint",
        checkpoint,
    )
    if variant == "klein":
        custom = import_module("comfy_extras.nodes_custom_sampler")
        (sigmas,) = (
            import_module("comfy_extras.nodes_flux")
            .Flux2Scheduler.execute(steps, width, height)
            .result
        )
        (sampler,) = custom.KSamplerSelect.execute("euler").result
        samples, _ = custom.SamplerCustom.execute(
            model, True, job["seed"], 1.0, positive, negative, sampler, sigmas, latent
        ).result
    else:
        (samples,) = nodes.KSampler().sample(
            model,
            job["seed"],
            steps,
            # A higher strength makes Anima edits flat and oversaturated.
            1.0
            if anima and editing
            else {35: 5.0, 30: 4.5, 25: 3.0, 10: 1.0, 8: 1.0, 4: 1.0}[steps],
            "er_sde"
            if variant in ("omni", "anima-aesthetic", "anima-base")
            and not (anima and editing)
            else "euler",
            "simple",
            positive,
            negative,
            latent,
        )
    torch.mps.synchronize()
    record(job["id"], "Decoding", sampling_s=round(time.monotonic() - encoded, 2))
    print(
        f"Sampled in {time.monotonic() - encoded:.2f}s, Metal driver {torch.mps.driver_allocated_memory()} bytes",
        flush=True,
    )
    del model, positive, negative, latent
    release()
    (vae,) = nodes.VAELoader().load_vae(files["vae"])
    (images,) = nodes.VAEDecode().decode(vae, samples)
    pixels = images[0].cpu().mul(255).clamp(0, 255).byte().numpy()
    output = root / "output" / f"{job['id']}.png"
    partial = output.with_suffix(".part")
    import_module("PIL.Image").fromarray(pixels).save(partial, format="PNG")
    record(
        job["id"],
        "Image saved",
        width=pixels.shape[1],
        height=pixels.shape[0],
        png_bytes=partial.stat().st_size,
        cpu_s=round(time.process_time(), 2),
    )
    partial.replace(output)
    shutil.rmtree(checkpoints)
