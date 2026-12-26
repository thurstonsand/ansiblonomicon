#!/bin/sh
# Fetches the bones, muscles and generic skins the pets are built on: sh fetch.sh
set -e
cd "$(dirname "$0")"
mkdir -p source
for animal in cat dog; do
  for layer in skeletal muscular integumentary; do
    curl -fsSL -o "source/$animal-$layer.glb" "https://raw.githubusercontent.com/Ketbome/vet-atlas/424cfcc9a559da87847575bbfb5c0e780847d25f/public/models/$animal/$layer.glb"
  done
done
