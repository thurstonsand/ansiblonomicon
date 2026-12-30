# Runs one of capture/webkit/ in WebKit on pod153, the engine an iPhone uses: PORT=… sh capture/webkit.sh [bench|open|hop|ablate] [QUERY]. Chromium hides what Safari trips over.
set -eu
W=scratch/atlas-webkit WHAT=${1:-bench}
case $WHAT in bench|open|hop|ablate) ;; *) echo "Unknown WebKit test: $WHAT" >&2; exit 2 ;; esac
case ${PORT:?} in *[!0-9]*) exit 2 ;; esac
case ${2:-} in *"'"*) echo 'Encode single quotes in QUERY' >&2; exit 2 ;; esac
rsync -a capture/webkit/ "pod153:$W/"
report=$(timeout 15m ssh -o ExitOnForwardFailure=yes -R "$PORT:127.0.0.1:$PORT" pod153 "cd $W && { [ page -nt page.swift ] || swiftc -O page.swift -o page; } && ./page 'http://127.0.0.1:$PORT/?${2:-$WHAT}' 1 951 649 $WHAT.js") || {
  status=$?; printf '%s\n' "$report" >&2; exit "$status"
}
printf '%s\n' "$report" | node capture/webkit/report.mjs "$WHAT"
