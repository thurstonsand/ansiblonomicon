# Bundles the page into dist/. Everything it loads is named by its contents, so browsers keep it for good; only index.html is asked for again.
set -e
b() { node_modules/.bin/esbuild "$@" --bundle --format=esm --minify --target=es2022 --log-level=warning; }
# moves a file to a name made from its contents, and says it
name() { n="$(sha256sum "$1" | cut -c1-12).$2"; mv "$1" "dist/$n"; echo "$n"; }
T=$(mktemp -d)
b unpack.js --outfile="$T/unpack.js"
find dist -maxdepth 1 -regextype posix-extended -regex 'dist/[0-9a-f]{12}\.(js\.br|woff2)' -delete
UNPACK=$(name "$T/unpack.js" js)
b app.js --loader:.webp=dataurl --outfile="$T/app.js" --define:UNPACK="\"$UNPACK\""
cp node_modules/@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2 "$T/font"
FONT=$(name "$T/font" woff2) APP=$(name "$T/app.js" js) CSS="$T/app.css" UNPACK="$UNPACK" node -e '
const fs = require("fs"), zlib = require("zlib"), { FONT, APP, CSS, UNPACK } = process.env;
fs.writeFileSync("dist/index.html", fs.readFileSync("index.html", "utf8").replace("hanken.woff2", FONT).replace("<!-- styles -->", () => `<style>${fs.readFileSync(CSS, "utf8")}</style>\n<link rel="modulepreload" href="${APP}">\n<link rel="preload" as="font" type="font/woff2" href="${FONT}" crossorigin>`).replace("app.bundle.js", APP));
for (const f of [APP, UNPACK]) { fs.writeFileSync(`dist/${f}.br`, zlib.brotliCompressSync(fs.readFileSync(`dist/${f}`))); fs.rmSync(`dist/${f}`); }'
b glass-bench.js --outfile=dist/glass-bench.js
cp sw.js glass.html dist/
rm -r "$T"
