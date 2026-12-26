// Serves the prototype plus one read-only fact from Home Assistant: the weather. It has no path that sends commands.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const { HA_TOKEN, PORT } = process.env, root = path.resolve("dist");
if (!HA_TOKEN || !PORT) throw new Error("HA_TOKEN and PORT are required");
const { lat, lon } = JSON.parse(fs.readFileSync("site/home.json"));
const TYPES = { ".webp": "image/webp", ".woff2": "font/woff2", ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".bin": "application/octet-stream" };
let cached = { at: 0 };
async function weather() {
  if (Date.now() - cached.at < 120000) return cached.body;
  const r = await fetch("https://ha.thurstons.house/api/states/weather.forecast_home", { headers: { Authorization: `Bearer ${HA_TOKEN}` }, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`Home Assistant answered ${r.status}`);
  const { state, attributes: a } = await r.json();
  cached = { at: Date.now(), body: JSON.stringify({ lat, lon, condition: state, cloud: a.cloud_coverage, temperature: a.temperature, wind: a.wind_speed, from: a.wind_bearing }) };
  return cached.body;
}
http.createServer(async (req, res) => {
  const { pathname, searchParams } = new URL(req.url, "http://x");
  if (req.method !== "GET") return res.writeHead(405).end();
  if (pathname === "/bench") {
    fs.appendFileSync("bench.log", `${JSON.stringify({ at: new Date().toISOString(), agent: String(req.headers["user-agent"]).slice(0, 200), result: (searchParams.get("result") ?? "").slice(0, 600) })}\n`);
    return res.writeHead(204).end();
  }
  if (pathname === "/weather.json") {
    try { res.writeHead(200, { "content-type": TYPES[".json"], "cache-control": "no-store" }).end(await weather()); }
    catch (error) { console.error(error); if (!res.headersSent) res.writeHead(502); res.end(); }
    return;
  }
  const file = path.join(root, pathname === "/" ? "index.html" : path.normalize(pathname));
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] ?? "text/plain", "content-encoding": "gzip", "cache-control": "no-cache" });
  fs.createReadStream(file).pipe(zlib.createGzip({ level: 4 })).pipe(res);
}).listen(PORT, "127.0.0.1");
