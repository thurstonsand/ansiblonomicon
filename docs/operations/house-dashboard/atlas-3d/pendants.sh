# pictures of pendants in the room, on pod153's GPU: sh pendants.sh SAMPLES names views times
set -e
W=scratch/atlas-bakes/$(basename "$(git rev-parse --show-toplevel)")  # each checkout has its own
ssh pod153 "mkdir -p $W/model $W/dist"
rsync -a model/*.py pod153:$W/model/
rsync -a dist/house.json pod153:$W/dist/
ssh pod153 "cd $W && rm -rf model/out && ../../atlas-bake/venv/bin/python -u model/room.py living_room 8 $1 --pendants $2 $3 $4" > model/pendants.log 2>&1 || { tail -15 model/pendants.log; exit 1; }
mkdir -p shots; rsync -a pod153:$W/model/out/ shots/
rg '^line' model/pendants.log
