set -e
node_modules/.bin/esbuild app.js --bundle --format=esm --minify --target=es2022 --outfile=dist/app.bundle.js --log-level=warning
node_modules/.bin/esbuild unpack.js --bundle --format=esm --minify --target=es2022 --outfile=dist/unpack.js --log-level=warning
cp index.html dist/
cp node_modules/@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2 dist/hanken.woff2
