// From atlas-3d: node build-ha.mjs [path/to/dashboard.json]
// Install ONLY ha-stage/local/atlas in /config/www/atlas (module: /local/atlas/house-atlas-3d.js)
// and ha-stage/media/local/atlas in /media/atlas. Never publish the staging root.
import { build } from "esbuild";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename } from "node:path";
import { brotliDecompressSync, gzipSync } from "node:zlib";

const outdir = "ha-stage/local/atlas", media = "ha-stage/media/local/atlas";
const bundle = async (entry, options = {}) => (await build({
  entryPoints: [entry], bundle: true, format: "esm", target: "es2022", minify: true,
  write: false, outdir, entryNames: "[hash]", ...options,
})).outputFiles;
const [worker] = await bundle("unpack.js");
const [app, css] = await bundle("app.js", {
  loader: { ".webp": "dataurl" },
  banner: { js: `const UNPACK = new URL("/local/atlas/${basename(worker.path)}", document.baseURI);` },
  plugins: [{ name: "ha", setup(b) {
    b.onResolve({ filter: /\.json$/ }, ({ path }) => {
      if (path === "../dashboard.json") return { path, namespace: "dashboard" };
      if (path === "./pets/poses/chance-door.json") return;
      if (!/^\.\/dist\/(house|yard|packed\/rooms)\.json$/.test(path)) throw new Error(`Unexpected JSON: ${path}`);
      return { path: basename(path), namespace: "media" };
    });
    b.onLoad({ filter: /.*/, namespace: "dashboard" }, () => ({ contents: "export default {};" }));
    b.onLoad({ filter: /.*/, namespace: "media" }, ({ path }) => ({
      contents: `export default window.atlasHost.manifests["${path}"];`,
    }));
    b.onLoad({ filter: /\/meter\.js$/ }, () => ({ contents: `
      const host = window.atlasHost;
      export const note = (kind, data) => {
        if (kind === "cold") Object.assign(host.stats, { shaderMs: data.ms, compileMs: data.built });
        if (kind === "shaders") host.stats.newPrograms += data.made;
      };
      export const describe = () => {}, begin = describe, frame = describe, tap = describe, rest = describe;
      export const timed = (key, fn) => {
        if (key !== "upload" && key !== "warm up") return fn();
        const start = performance.now(), result = fn();
        host.stats[key === "upload" ? "uploadMs" : "warmMs"] += performance.now() - start;
        return result;
      }, send = Object.assign(() => {}, { build: host.build });`,
    }));
  } }],
});
const font = readFileSync("node_modules/@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2", "base64");
// Replace the whole preview bootstrap, including cache, metrics and service worker registration.
const html = readFileSync("index.html", "utf8").split("<script")[0]
  .replace("hanken.woff2", `data:font/woff2;base64,${font}`)
  .replace("<!-- styles -->", () => `<style>${css.text}</style>`) + `
<script>
window.atlasHost = frameElement.getRootNode().host;
function failed(error) {
  const wait = document.querySelector("#wait");
  if (!wait || wait.classList.contains("failed")) return;
  wait.classList.add("failed");
  wait.querySelector("b").textContent = "The house did not load";
  const detail = document.createElement("small");
  detail.textContent = error?.message;
  wait.append(detail);
  wait.querySelector("button").onclick = () => window.atlasHost.setConfig(window.atlasHost.config);
  window.atlasHost.classic();
}
setTimeout(() => failed(new Error("Startup exceeded 15 seconds")), 15000);
addEventListener("error", failed);
addEventListener("unhandledrejection", e => { if (e.reason?.name !== "AbortError") failed(e.reason); });
</script>
<script type="module">
const url = await window.atlasHost.loadApp();
try { await import(url); } finally { URL.revokeObjectURL(url); }
</script></html>`;
const code = gzipSync(app.contents);
const integrity = "sha384-" + createHash("sha384").update(code).digest("base64");
rmSync("ha-stage", { recursive: true, force: true });
mkdirSync(outdir, { recursive: true });
mkdirSync(media, { recursive: true });
const manifests = {};
for (const file of ["house.json", "yard.json", "packed/rooms.json"]) {
  let bytes = readFileSync(`dist/${file}`);
  if (file === "house.json" && existsSync("matic.local.json")) {
    const house = JSON.parse(bytes);
    house.maticMaps = JSON.parse(readFileSync("matic.local.json"));
    bytes = Buffer.from(JSON.stringify(house));
  }
  const name = createHash("sha256").update(bytes).digest("hex").slice(0, 12) + ".json";
  manifests[basename(file)] = name;
  writeFileSync(`${media}/${name}.png`, gzipSync(bytes, { level: 1 }));
}
const [card] = await bundle("ha-card.js", { define: { PAGE: JSON.stringify(html), APP: JSON.stringify(basename(app.path) + ".png"), INTEGRITY: JSON.stringify(integrity), MANIFESTS: JSON.stringify(manifests) } });
writeFileSync(`${outdir}/house-atlas-3d.js`, card.contents);
writeFileSync(worker.path, worker.contents);
writeFileSync(`${media}/${basename(app.path)}.png`, code);
const pack = (name, bytes) => writeFileSync(`${media}/${name}.png`, gzipSync(bytes, { level: 1 }));
const assets = new Set(readFileSync("dist/packed/rooms.json", "utf8").match(/[a-f0-9]{12}\.(?:webp|mesh|light|glb)/g));
for (const name of assets) {
  if (name.endsWith(".webp")) copyFileSync(`dist/packed/${name}`, `${media}/${name}`);
  else pack(name, brotliDecompressSync(readFileSync(`dist/packed/${name}.br`)));
}
if (process.argv[2]) {
  copyFileSync(process.argv[2], "ha-stage/dashboard.json");
  copyFileSync("ha-test.html", "ha-stage/test.html");
}
console.log(`${outdir}/house-atlas-3d.js and ${assets.size} packed assets plus metadata in ${media}`);
