# bakes a room on a Colab GPU running colab-worker.py: WORKER=https://... sh bake-colab.sh ROOM SIZE SAMPLES [--few]
set -e
TOKEN="X-Token: $(cat ~/.config/atlas-colab-token)"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
jq "{lat}" site/home.json > "$T/home.json"  # the sun needs the latitude; the rest of the address stays here
tar czf "$T/in" --transform "s,.*home.json,site/home.json," py.sh pyproject.toml uv.lock model/*.py model/cars dist/house.json dist/yard.json -C "$T" home.json
JOB=$(curl -sS --fail-with-body --retry 5 -H "$TOKEN" --data-binary "@$T/in" "$WORKER/$(echo "$*" | tr ' ' /)")
while :; do
  GOT=$(curl -sS --connect-timeout 10 --speed-limit 1000 --speed-time 60 --retry 8 --retry-all-errors -H "$TOKEN" -o "$T/out" -w '%{http_code}' "$WORKER/$JOB")
  [ "$GOT" = 202 ] || break
  sleep 5
done
[ "$GOT" = 200 ] || { cat "$T/out"; exit 1; }
tar xf "$T/out" -C "$T"
mv "$T/log" "model/$1.log"
rsync -a --delete "$T/$1/" "dist/$1/"
rg '^sun|paper|line |culled|texel|buried|mean|triangles|^baking' "model/$1.log"
