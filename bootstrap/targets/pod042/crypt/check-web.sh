#!/bin/bash
# Run on 9S over YoRHa. Directory reads account metadata without opening mail.
set -euo pipefail
origin=https://mail.thurstons.house
jar=$(mktemp)
trap 'rm -f "$jar"' EXIT

expect() {
  local status
  status=$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' "$origin$2" "${@:3}")
  echo "$2: $status (expected $1)"
  [[ $status == "$1" ]]
}

directory=(--json '{"command":"Directory"}')
expect 401 /api/command -H "Origin: $origin" "${directory[@]}"
expect 200 /api/info -b 'crypt_session=expired' -c "$jar"
grep -q $'^#HttpOnly_mail.thurstons.house\tFALSE\t/\tTRUE\t0\tcrypt_session\t' "$jar"
expect 403 /api/command -b "$jar" -H 'Origin: https://example.org' "${directory[@]}"
expect 200 /api/command -b "$jar" -H "Origin: $origin" "${directory[@]}"
expect 200 /auth/logout -b "$jar" -H "Origin: $origin" -X POST
expect 401 /api/command -b "$jar" -H "Origin: $origin" "${directory[@]}"
