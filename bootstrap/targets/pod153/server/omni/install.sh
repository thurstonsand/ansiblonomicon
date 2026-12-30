#!/bin/bash
set -euo pipefail
root="$HOME/.local/share/comfyui"
# render.py calls ComfyUI's internal node APIs directly. Upgrade with a sample render.
version=v0.50.0
if [[ ! -d $root/app/.git ]]; then
  if [[ ${1:-} == --check ]]; then
    echo "Would install ComfyUI $version"
  else
    git clone --depth 1 --branch "$version" https://github.com/Comfy-Org/ComfyUI.git "$root/app"
  fi
elif [[ $(git -C "$root/app" describe --tags --always) != "$version" ]]; then
  if [[ -n $(git -C "$root/app" status --porcelain) ]]; then
    echo "Local changes in $root/app prevent switching to $version" >&2
    exit 1
  elif [[ ${1:-} == --check ]]; then
    echo "Would switch ComfyUI to $version"
  else
    git -C "$root/app" fetch --depth 1 origin tag "$version"
    git -C "$root/app" switch --detach "$version"
  fi
fi
check=${1:-}
if [[ $check != --check ]]; then
  mkdir -p "$root/output"
  [[ -x $root/env/bin/python ]] || uv venv --python 3.13 "$root/env"
fi
if [[ -x $root/env/bin/python && -f $root/app/requirements.txt ]]; then
  uv pip install ${check:+--dry-run} --python "$root/env/bin/python" -r "$root/app/requirements.txt" mlx-lm mlx-vlm json-repair
else
  echo "Would install the Omni Python environment"
fi

enhancer() {
  local pe="$root/models/pe-$1" revision=$2
  if [[ -f $pe/$revision ]]; then return; fi
  if [[ $check == --check ]]; then
    echo "Would install $pe"
  else
    "$root/env/bin/hf" download "Qwen/Qwen-Image-2.1-PE-$3" --revision "$revision" --local-dir "$pe"
    touch "$pe/$revision"
  fi
}
enhancer t2i f3ed7985c788ad75b3ab7223e0c4c51e2a43545b T2I
enhancer i2i 72927bc08afc99b7888ceb7d7d51a12db3700bbd I2I
pe="$root/models/pe-t2i"
parser=fd9732bbba71468fb24bd81de5c209f0db2941f01d1e556d52b5a6deba0f1fe5
if [[ ! -f $pe/pe_core.py || $(shasum -a 256 "$pe/pe_core.py") != "$parser "* ]]; then
  if [[ ${1:-} == --check ]]; then
    echo "Would install Qwen's prompt parser"
  else
    curl -fsSL --retry 3 https://raw.githubusercontent.com/QwenLM/Qwen-Image-2.1/9bc59e9051f41c3baa1249aa7fbe4aa1af7e99dc/prompt_rewrite/pe_core.py -o "$pe/pe_core.py.part"
    echo "$parser  $pe/pe_core.py.part" | shasum -a 256 -c -
    mv "$pe/pe_core.py.part" "$pe/pe_core.py"
  fi
fi

omni=https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized/resolve/main/omni_v0.2
base=https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main
weight() {
  local file="$root/models/$1" url=$2 digest=$3 size=$4
  if [[ -f $file && $(stat -f %z "$file") == "$size" ]]; then return; fi
  if [[ $check == --check ]]; then echo "Would download $file"; return; fi
  mkdir -p "$(dirname "$file")"
  curl -fsSL --retry 3 -o "$file.part" "$url"
  echo "$digest  $file.part" | shasum -a 256 -c -
  mv "$file.part" "$file"
}
weight diffusion_models/NoctQ_V4_int8_convrot.safetensors https://huggingface.co/Noctaluna/Noct-Q-Uncensored-Qwen-Image-2.1/resolve/main/NoctQ_V4_int8_convrot.safetensors 4d92d5538253ab36e6a73b056cce5f697950f4303cb9e6686a3198d0ea13f9e8 7256784368
weight diffusion_models/NoctQA_V1_int8_convrot.safetensors https://huggingface.co/Noctaluna/Noct-Q-Anime-Uncensored-Qwen-Image-2.1/resolve/main/NoctQA_V1_int8_convrot.safetensors 817cabab9bc08551bdb6398181ce713d0bd416820174022c1a9e25d42524e2e7 7256784368
weight diffusion_models/qwen-image-2.1-omni-v0.2-BF16.safetensors "$omni/qwen-image-2.1-omni-v0.2-BF16/diffusion_pytorch_model.safetensors" 314ce48fbe9082dba2f7ebaea15e4472606690e2ddf5e325b50dd9529f2079b3 14230284784
weight text_encoders/qwen3vl_8b_bf16.safetensors "$base/text_encoders/qwen3vl_8b_bf16.safetensors" 68bdc82bc1b66851162ae656225e7e2068166b603db19bd5d5a3b90eb12669a9 17534334616
weight vae/qwen_image_2.1_vae_bf16.safetensors "$base/vae/qwen_image_2.1_vae_bf16.safetensors" bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9 675509688
weight loras/chatrlabs-omni-turbo-v0.2-8step-fp32.safetensors "$omni/chatrlabs-omni-turbo-v0.2-8step-fp32.safetensors" cc3ede9ea9c73f37c599a1de3f19406c5a243ea0646a5efe7123d5ae8e8c2aa4 671150696
weight loras/chatrlabs-omni-turbo-v0.2-4step-fp32.safetensors "$omni/chatrlabs-omni-turbo-v0.2-4step-fp32.safetensors" e578eab5051599d5231ca11e6695386d604d737b324b49140a206e77890a7e47 671150696
