"""Stage one render from pod042. Only the serial studio worker owns this cache."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from typing import Any

from studio import record

ROOT = Path.home() / ".local/share/comfyui/models"
LIBRARY = "/mnt/ark/archive/pod153/omni"
FILES = {
    "omni": (
        "diffusion_models/qwen-image-2.1-omni-v0.2-BF16.safetensors",
        14230284784,
        "314ce48fbe9082dba2f7ebaea15e4472606690e2ddf5e325b50dd9529f2079b3",
    ),
    "noct": (
        "diffusion_models/NoctQ_V4_int8_convrot.safetensors",
        7256784368,
        "4d92d5538253ab36e6a73b056cce5f697950f4303cb9e6686a3198d0ea13f9e8",
    ),
    "anime": (
        "diffusion_models/NoctQA_V1_int8_convrot.safetensors",
        7256784368,
        "817cabab9bc08551bdb6398181ce713d0bd416820174022c1a9e25d42524e2e7",
    ),
    "anima-turbo": (
        "diffusion_models/anima-turbo-v1.2.safetensors",
        4182230656,
        "61399914175858db09b03f329a93193277a8e682077695b5ee006c12fb22be21",
    ),
    "anima-aesthetic": (
        "diffusion_models/anima-aesthetic-v1.1.safetensors",
        4182230656,
        "3c1868387a3a1ff504bbb87c33678321965ead381fcf87afbd0264daa600c082",
    ),
    "anima-base": (
        "diffusion_models/anima-base-v1.0.safetensors",
        4182218328,
        "bd43b7cffe1ed1153d9c41e7beb2f18cb1273eafbaa3af3edd6a173dc90a006e",
    ),
    "anima-text": (
        "text_encoders/qwen_3_06b_base.safetensors",
        1192135096,
        "cd2a512003e2f9f3cd3c32a9c3573f820bb28c940f73c57b1ddaa983d9223eba",
    ),
    "qwen-text": (
        "text_encoders/qwen3vl_8b_bf16.safetensors",
        17534334616,
        "68bdc82bc1b66851162ae656225e7e2068166b603db19bd5d5a3b90eb12669a9",
    ),
    "qwen-vae": (
        "vae/qwen_image_2.1_vae_bf16.safetensors",
        675509688,
        "bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9",
    ),
    "turbo-8": (
        "loras/chatrlabs-omni-turbo-v0.2-8step-fp32.safetensors",
        671150696,
        "cc3ede9ea9c73f37c599a1de3f19406c5a243ea0646a5efe7123d5ae8e8c2aa4",
    ),
    "turbo-4": (
        "loras/chatrlabs-omni-turbo-v0.2-4step-fp32.safetensors",
        671150696,
        "e578eab5051599d5231ca11e6695386d604d737b324b49140a206e77890a7e47",
    ),
    "klein": (
        "diffusion_models/flux-2-klein-9b.safetensors",
        18157185168,
        "0975d6b77b5f510b99547d6724a208e36527df654e8f6134f59ece3f9f30da58",
    ),
    "klein-text": (
        "text_encoders/qwen_3_8b.safetensors",
        16381517176,
        "f0ff9239d56269ca1d05e5f86da6a79fac111af464955681f11c7ab0ec5ef6c1",
    ),
    "klein-vae": (
        "vae/flux2-vae.safetensors",
        336211292,
        "868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3",
    ),
    "klein-snofs": (
        "loras/klein_snofs_v1_4.safetensors",
        1090563760,
        "512c7f1d8dc7fa5dbc1fee6049c2975ef3007300a5de1712b3e1773cb95089f7",
    ),
    "krea": (
        "diffusion_models/turbo.safetensors",
        26283332608,
        "78bbf8f4165eda19cea3cb06c78089221932a39e2eed8af9da741f942c47ffb3",
    ),
    "krea-text": (
        "text_encoders/qwen3vl_4b_bf16.safetensors",
        8875719384,
        "36f3ff447ef59201722e8f9ce6020c9819fdcfba6aa2608c4e09b1c0ce114e34",
    ),
    "krea-vae": (
        "vae/qwen_image_vae.safetensors",
        253806246,
        "a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f",
    ),
    "krea-snofs": (
        "loras/snofs_krea_v1_6.safetensors",
        1562410216,
        "fb6448cadf5293b33b02d650974f6d94280f48315b237198876f0b6a75674f08",
    ),
    "anima-edit": (
        "loras/AnimaEdit_v4_pre2.safetensors",
        631405232,
        "b67a7d994c2bfdff3cbc0abc31cca08beb3af950f9754557b1b977a5c49ffc3d",
    ),
    "style-game": (
        "loras/anima-style-game.safetensors",
        183762672,
        "bcb17ff8170ea16ab6ec099f55e422cf203b6a6f2d530d4fa48b75073967f2e6",
    ),
    "style-live-action": (
        "loras/anima-style-live-action.safetensors",
        91888513,
        "847ed817245b7529450d8c5cb8d0adb8db73a4359eb8f0661de0faa882916f49",
    ),
    "style-zenless": (
        "loras/anima-style-zenless.safetensors",
        69389512,
        "0fc196aeb2d364c2cc98ba7df2235572e841d465a46fdb746899896dd2bcff71",
    ),
    "style-ink": (
        "loras/anima-style-ink.safetensors",
        64560460,
        "4e02645cf281d7c2c5e631927c7150889f6a2b0fa49d5b8877da7499c35a2d5f",
    ),
    "style-soft-anime": (
        "loras/anima-style-soft-anime.safetensors",
        138663840,
        "f02dc80e16d069c17fa3eb09d437485c507bde0ca4db10ac94297e25e9faba90",
    ),
    "style-raytraced": (
        "loras/anima-style-raytraced.safetensors",
        183601960,
        "80dfeea4933699da599b8ea09913643f60406968f373c9294281470fcbb09d9c",
    ),
    "style-semi-real": (
        "loras/anima-style-semi-real.safetensors",
        92001256,
        "53918d75ced3ef7cbc5b8f1ecabbd61757eb5308e4b225ecb95aa1f961e46a94",
    ),
    "style-dramatic": (
        "loras/anima-style-dramatic.safetensors",
        138663784,
        "d27d2c74bf32222fb3df4515e14a45ab996a59cff3d53e4abfa0f8ed5922399a",
    ),
    "style-tv-anime": (
        "loras/anima-style-tv-anime.safetensors",
        138797072,
        "ba91ec8114daa8c9e95442ef15be5f40aa66f06f62ac8f245870021c219e058c",
    ),
    "style-flat": (
        "loras/anima-style-flat.safetensors",
        91879600,
        "4f40e5cf2d8c3093f7a5e105a51afebc679dff519743118f897e289275effede",
    ),
}


def stage(job: dict[str, Any]) -> dict[str, str]:
    model, job_id = job["model"], job["id"]
    if model.startswith("anima-"):
        needed = [model, "anima-text", "krea-vae"]
        if job["parent"] is not None:
            needed.append("anima-edit")
        elif f"style-{job['style']}" in FILES:
            needed.append(f"style-{job['style']}")
    elif model in ("klein", "krea"):
        needed = [model, f"{model}-text", f"{model}-vae", f"{model}-snofs"]
    else:
        needed = [model, "qwen-text", "qwen-vae"]
    if model == "omni" and job["steps"] in (4, 8):
        needed.append(f"turbo-{job['steps']}")
    names: dict[str, str] = {}
    with TemporaryDirectory(dir=ROOT) as staging:
        transfers: dict[Path, Path] = {}
        for key in needed:
            relative, size, digest = FILES[key]
            path = ROOT / relative
            names[path.parent.name] = path.name
            if path.is_file() and path.stat().st_size == size:
                record(job_id, "Cache hit", file=path.name, bytes=size)
                continue
            record(job_id, "NAS transfer", file=path.name, bytes=size)
            start = time.monotonic()
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = Path(staging) / path.name
            with partial.open("wb") as output:
                subprocess.run(
                    [
                        "ssh",
                        "-T",
                        "-oBatchMode=yes",
                        "-oServerAliveInterval=15",
                        "pod042",
                        "cat",
                        f"{LIBRARY}/{path.name}",
                    ],
                    stdout=output,
                    check=True,
                )
            with partial.open("rb") as source:
                if (
                    partial.stat().st_size != size
                    or hashlib.file_digest(source, "sha256").hexdigest() != digest
                ):
                    raise ValueError(f"Invalid weights: {path.name}")
            transfers[partial] = path
            record(
                job_id,
                "Verified",
                file=path.name,
                seconds=round(time.monotonic() - start, 2),
            )
        for partial, path in transfers.items():
            partial.replace(path)
    for key in FILES.keys() - set(needed):
        (ROOT / FILES[key][0]).unlink(missing_ok=True)
    return names


if __name__ == "__main__":
    print(json.dumps(stage(json.load(sys.stdin))))
