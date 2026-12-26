#!/bin/sh
# Runs one of these scripts on pod153's GPU and brings back what it wrote: sh remote.sh picture.py mochi-sit --layers bones,fur
set -e
cd "$(dirname "$0")"
W=scratch/atlas-pets
ssh pod153 "mkdir -p $W"
rsync -a --exclude __pycache__ --exclude out ./ "pod153:$W/"
ssh pod153 "cd $W && mkdir -p out live && ../atlas-bake/venv/bin/python -u $*"
rsync -a --exclude '*.pickle' "pod153:$W/out" "pod153:$W/live" "pod153:$W/poses" ./
