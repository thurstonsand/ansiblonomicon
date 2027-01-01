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
# render.py edits with Anima through this node. Upgrade with a sample edit.
snapref=f8274d11fd58036bc8b0f8e0ae25724e48fd6879
if [[ $(git -C "$root/snapref" rev-parse HEAD 2>/dev/null) != "$snapref" ]]; then
  if [[ ${1:-} == --check ]]; then
    echo "Would install SnapRef $snapref"
  else
    git init --quiet "$root/snapref"
    git -C "$root/snapref" fetch --depth 1 https://github.com/ArcAnima/SnapRef.git "$snapref"
    git -C "$root/snapref" checkout --quiet --detach FETCH_HEAD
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
