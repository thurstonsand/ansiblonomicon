#!/bin/sh
# Python with the packages in uv.lock, installed or updated first when they differ: sh py.sh model/fan.py
APP=$(dirname "$0")
# said outright, because mise gives uv the rest of the repository's Python, which Blender cannot run on
exec uv run -q --locked --project "$APP" --python "$(sed -n 's/^requires-python = "\(.*\)"/\1/p' "$APP/pyproject.toml")" python -u "$@"
