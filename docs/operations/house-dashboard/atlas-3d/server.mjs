// Serves the prototype plus two read-only facts from Home Assistant: the weather, and who or what is at the front door. It has no path that sends commands.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const { HA_TOKEN, PORT } = process.env, root = path.resolve("dist");
if (!HA_TOKEN || !PORT) throw new Error("HA_TOKEN and PORT are required");
const { lat, lon } = JSON.parse(fs.readFileSync("site/home.json"));
const TYPES = { ".webp": "image/webp", ".woff2": "font/woff2", ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json", ".bin": "application/octet-stream" };
async function state(entity) {
  const r = await fetch(`https://ha.thurstons.house/api/states/${entity}`, { headers: { Authorization: `Bearer ${HA_TOKEN}` }, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`Home Assistant answered ${r.status}`);
  return r.json();
}
/** What `read` finds out, asked for again once it is `ttl` ms old. */
const fact = (ttl, read) => {
  let at = 0, body;
  return async () => {
    if (Date.now() - at >= ttl) { body = JSON.stringify(await read()); at = Date.now(); }
    return body;
  };
};
let seen = 0;
const FACTS = {
  "/weather.json": fact(120000, async () => {
    const { state: condition, attributes: a } = await state("weather.forecast_home");
    return { lat, lon, condition, cloud: a.cloud_coverage, temperature: a.temperature, wind: a.wind_speed, from: a.wind_bearing };
  }),
  // when the doorbell last saw a person, and when it saw a package that is still outside: opening the door is taken as bringing it in
  "/door.json": fact(8000, async () => {
    const [bell, parcel, door] = await Promise.all(["event.front_door_doorbell_motion", "input_button.front_door_package", "binary_sensor.front_door_contact"].map(state));
    // an event's state is its time, and plain motion or a sound may come after a person; a button never pressed is "unknown"
    if (bell.attributes.event_type === "camera_person") seen = Date.parse(bell.state);
    const left = Date.parse(parcel.state);
    return { seen, parcel: left && door.state !== "on" && Date.parse(door.last_changed) < left ? left : 0 };
  }),
};
http.createServer(async (req, res) => {
  const { pathname, searchParams } = new URL(req.url, "http://x");
  if (req.method !== "GET") return res.writeHead(405).end();
  if (pathname === "/bench") {
    fs.appendFileSync("bench.log", `${JSON.stringify({ at: new Date().toISOString(), agent: String(req.headers["user-agent"]).slice(0, 200), result: (searchParams.get("result") ?? "").slice(0, 600) })}\n`);
    return res.writeHead(204).end();
  }
  if (Object.hasOwn(FACTS, pathname)) {
    try { res.writeHead(200, { "content-type": TYPES[".json"], "cache-control": "no-store" }).end(await FACTS[pathname]()); }
    catch (error) { console.error(error); if (!res.headersSent) res.writeHead(502); res.end(); }
    return;
  }
  const file = path.join(root, pathname === "/" ? "index.html" : path.normalize(pathname));
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] ?? "text/plain", "content-encoding": "gzip", "cache-control": "no-cache" });
  fs.createReadStream(file).pipe(zlib.createGzip({ level: 4 })).pipe(res);
}).listen(PORT, "127.0.0.1");
