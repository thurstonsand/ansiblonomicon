#!/bin/sh
cd "$(dirname "$0")" || exit 1
HA_TOKEN=$(../../../../scripts/fnox-host get HOMEASSISTANT_API_KEY) || exit 1
export HA_TOKEN
exec node server.mjs
