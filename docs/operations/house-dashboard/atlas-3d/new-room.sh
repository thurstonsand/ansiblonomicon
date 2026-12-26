#!/bin/sh
# Makes a checkout for modeling one room beside this one: sh new-room.sh ROOM. Prints the app folder in it.
set -e
cd "$(dirname "$0")"
ROOM=$1
rg -q "\"$ROOM\":" dist/house.json || { echo "no room called $ROOM"; exit 1; }
TOP=$(git rev-parse --show-toplevel)
HERE=$(git rev-parse --show-prefix)
NEW=$(dirname "$TOP")/atlas-$(echo "$ROOM" | tr _ -)
git worktree add -q -b "atlas/$ROOM" "$NEW" HEAD
git config "branch.atlas/$ROOM.pushRemote" no-push-until-release
APP=$NEW/$HERE
for link in site photos scan; do ln -s "$(readlink -f $link)" "$APP$link"; done
ln -s "$(readlink -f tools/bpy)" "${APP}tools/bpy"
cp -r --reflink=auto dist node_modules "$APP"
mkdir -p "photos/$ROOM" "scan/$ROOM"
(cd "$NEW" && mise trust -q)
echo "$APP"
