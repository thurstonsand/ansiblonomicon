# bakes a room on pod153's GPU: sh bake-remote.sh ROOM SIZE SAMPLES
set -e
W=scratch/atlas-bakes/$(basename "$(git rev-parse --show-toplevel)")  # each checkout has its own
ssh pod153 "mkdir -p $W/model $W/dist $W/site"
rsync -a --delete model/*.py model/cars pod153:$W/model/
rsync -a py.sh pyproject.toml uv.lock pod153:$W/
rsync -a dist/house.json dist/yard.json pod153:$W/dist/
rsync -a site/home.json pod153:$W/site/
ssh pod153 "cd $W && sh py.sh model/room.py $*" > "model/$1.log" 2>&1 || { tail -15 "model/$1.log"; exit 1; }
rsync -a --delete "pod153:$W/dist/$1/" "dist/$1/"
rg '^sun|paper|line |culled|texel|buried|mean|triangles' "model/$1.log"
