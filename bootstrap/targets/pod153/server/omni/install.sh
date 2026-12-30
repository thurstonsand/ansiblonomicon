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
