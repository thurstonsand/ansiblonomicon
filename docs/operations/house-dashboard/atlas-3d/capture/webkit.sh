# Runs one of capture/webkit/ in WebKit on pod153, the engine an iPhone uses: PORT=… sh capture/webkit.sh [bench|open|hop|ablate] [QUERY]. Chromium hides what Safari trips over.
set -e
W=scratch/atlas-webkit WHAT=${1:-bench}
rsync -a capture/webkit/ "pod153:$W/"
ssh -o ExitOnForwardFailure=yes -R "$PORT:127.0.0.1:$PORT" pod153 "cd $W && { [ page -nt page.swift ] || swiftc -O page.swift -o page 2>/dev/null; } && ./page 'http://127.0.0.1:$PORT/?${2:-$WHAT}' 1 951 649 $WHAT.js" | grep -v '^END' | grep -v ' a frame$' || true
if [ "$WHAT" = bench ]; then node tools/perf.mjs 1 "$(basename "$(ls dist/*.js.br | xargs -n1 basename | while read -r f; do grep -q "${f%.br}" dist/index.html && echo "$f"; done)" .js.br)"; fi
