set -e
node_modules/.bin/esbuild app.js --bundle --format=esm --minify --target=es2022 --outfile=dist/app.bundle.js --log-level=warning
cp index.html dist/
