#!/bin/sh
# Runs one of these scripts on pod153's GPU and brings back what it wrote: sh remote.sh picture.py mochi-sit --layers bones,fur
# The masters are large and stay there until asked for: sh remote.sh masters DIR
set -e
cd "$(dirname "$0")"
W=scratch/atlas-pets
if [ "$1" = masters ]; then
	mkdir -p "$2"
	rsync -a "pod153:$W/master/" "$2/"
	exit
fi
ssh pod153 "mkdir -p $W"
rsync -a --exclude __pycache__ --exclude out --exclude master ./ ../py.sh ../pyproject.toml ../uv.lock "pod153:$W/"
ssh pod153 "cd $W && mkdir -p out live master && sh py.sh $*"
rsync -a --exclude '*.pickle' "pod153:$W/out" "pod153:$W/live" "pod153:$W/poses" ./
