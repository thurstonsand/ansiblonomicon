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
  uv pip install ${check:+--dry-run} --python "$root/env/bin/python" -r "$root/app/requirements.txt"
else
  echo "Would install the Omni Python environment"
fi
