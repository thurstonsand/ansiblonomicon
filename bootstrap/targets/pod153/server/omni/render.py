"""Run one Qwen Image 2.1 generation or reference edit in ComfyUI's environment."""

import gc
from importlib import import_module
import json
from pathlib import Path
import sys
import time

root = Path.home() / ".local/share/comfyui"
job = json.load(sys.stdin)
steps = job["steps"]
width, height = job["size"]
variant = job["model"]
weights, avoid = {
    "omni": ("qwen-image-2.1-omni-v0.2-BF16.safetensors", " " if steps == 35 else ""),
    "noct": (
        "NoctQ_V4_int8_convrot.safetensors",
        "artifacts, gpt-image, washed-out colors, low quality, low resolution, AI slop, deviantart, sloppy lines, rough sketch, blurry, indistinct, missing fingers, badly drawn hands, wrong number of fingers",
    ),
    "anime": (
        "NoctQA_V1_int8_convrot.safetensors",
        "low quality, low resolution, blurry, jpeg artifacts, washed-out colors, sloppy lines, messy line art, extra fingers, missing fingers, badly drawn hands, deformed anatomy, 3d render, photograph, photorealistic",
    ),
}[variant]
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


def release() -> None:
    memory.unload_all_models()
    gc.collect()
    torch.mps.empty_cache()


with torch.inference_mode():
    start = time.monotonic()
    (clip,) = nodes.CLIPLoader().load_clip("qwen3vl_8b_bf16.safetensors", "qwen_image")
    if job["parent"] is not None:
        source = (
            import_module("PIL.Image")
            .open(root / "output" / f"{job['parent']}.png")
            .convert("RGBA")
        )
        image = (
            torch.from_numpy(import_module("numpy").array(source)).float().unsqueeze(0)
            / 255
        )
        (vae,) = nodes.VAELoader().load_vae("qwen_image_2.1_vae_bf16.safetensors")
        positive, negative, latent = qwen.TextEncodeQwenImage21.execute(
            clip, job["prompt"], avoid, vae=vae, images={"image_1": image}
        ).result
        height, width = (n * 16 for n in latent["samples"].shape[-2:])
        del source, image, vae
    else:
        positive, negative, latent = qwen.TextEncodeQwenImage21.execute(
            clip, job["prompt"], avoid
        ).result
        latent["samples"] = torch.zeros(
            [1, 64, height // 16, width // 16], device=memory.intermediate_device()
        )
    del clip
    release()
    encoded = time.monotonic()
    print(f"Encoded in {encoded - start:.2f}s", flush=True)
    (model,) = nodes.UNETLoader().load_unet(weights, "default")
    if steps in (4, 8):
        loader = import_module(
            "comfy_extras.nodes_lora_debug"
        ).LoraLoaderBypassModelOnly()
        (model,) = loader.load_lora_model_only(
            model, f"chatrlabs-omni-turbo-v0.2-{steps}step-fp32.safetensors", 1.0
        )
        del loader
    (model,) = qwen.QwenImage21Cache.execute(model, "auto", "default").result
    if variant == "omni":
        flux = import_module("comfy_extras.nodes_model_advanced").ModelSamplingFlux()
        (model,) = flux.patch(model, 0.6935483870967742, 0.5, width, height)
    (samples,) = nodes.KSampler().sample(
        model,
        job["seed"],
        steps,
        {35: 5.0, 25: 3.0, 8: 1.0, 4: 1.0}[steps],
        "er_sde" if variant == "omni" else "euler",
        "simple",
        positive,
        negative,
        latent,
    )
    torch.mps.synchronize()
    print(
        f"Sampled in {time.monotonic() - encoded:.2f}s, Metal driver {torch.mps.driver_allocated_memory()} bytes",
        flush=True,
    )
    del model, positive, negative, latent
    release()
    (vae,) = nodes.VAELoader().load_vae("qwen_image_2.1_vae_bf16.safetensors")
    (images,) = nodes.VAEDecode().decode(vae, samples)
    pixels = images[0].cpu().mul(255).clamp(0, 255).byte().numpy()
    import_module("PIL.Image").fromarray(pixels).save(
        root / "output" / f"{job['id']}.png"
    )
