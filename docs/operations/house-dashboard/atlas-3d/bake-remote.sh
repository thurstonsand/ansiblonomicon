# bakes on pod153's GPU: sh bake-remote.sh SIZE SAMPLES
set -e
W=scratch/atlas-bake
rsync -a --delete model/room.py model/kit.py model/furniture.py pod153:$W/model/
rsync -a dist/house.json pod153:$W/dist/
ssh pod153 "mkdir -p $W/site"; rsync -a site/home.json pod153:$W/site/
rm -rf dist/sun
ssh pod153 "cd $W && venv/bin/python -u model/room.py $*" > model/bake.log 2>&1 || { tail -15 model/bake.log; exit 1; }
rsync -a pod153:$W/dist/room.glb pod153:$W/dist/room.json pod153:$W/dist/room.light pod153:$W/dist/room.far.glb pod153:$W/dist/room.far.light pod153:$W/dist/room.zones pod153:$W/dist/room.far.zones pod153:$W/dist/sun dist/
rg '^sun|paper|line |culled|texel|buried|mean' model/bake.log
