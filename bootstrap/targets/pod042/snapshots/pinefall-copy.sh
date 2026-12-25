#!/bin/bash
# Copy the live Pinefall exchange into the snapshotted archive dataset.
set -euo pipefail
umask 077

source=$HOME/.local/share/pinefall/christmas-2026
dataset=ark/archive

# Staying inside the directory keeps ZFS from unmounting it during the run.
cd /mnt/ark/archive/pod042/pinefall
mounted=$(findmnt --noheadings --output SOURCE --target .)
if [[ $mounted != "$dataset" ]]; then
	echo "$PWD is on $mounted, not $dataset" >&2
	exit 1
fi

# At startup Pinefall takes builds from the village history but pending requests from
# the database, so a build that lands between the two copies would be built again.
revision=$(git -C "$source/exchange.sqlite.world" rev-parse --verify HEAD)

for name in exchange.sqlite notifications.sqlite; do
	rm -f "$name.new"
	sqlite3 -bail -readonly "$source/$name" '.timeout 60000' ".backup '$name.new'"
	[[ $(sqlite3 -readonly "$name.new" 'PRAGMA integrity_check') == ok ]]
	mv "$name.new" "$name"
done

rsync --archive --delete \
	--exclude='/*.sqlite' --exclude='/*.sqlite-journal' --exclude='/exchange.sqlite.backups/.pending-*' \
	"$source/" ./
git -C exchange.sqlite.world fsck --full --no-dangling --no-progress
if [[ $(git -C exchange.sqlite.world rev-parse --verify HEAD) != "$revision" ]]; then
	echo "A build landed during the copy; run it again" >&2
	exit 1
fi
