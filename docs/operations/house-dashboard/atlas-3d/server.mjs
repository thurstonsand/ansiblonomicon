// Serves the prototype plus what Home Assistant knows of the weather and the front door: who or what is there, its photo, and the doorbell's live video. It has no path that sends commands.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const { HA_TOKEN, PORT } = process.env, root = path.resolve("dist");
if (!HA_TOKEN || !PORT) throw new Error("HA_TOKEN and PORT are required");
const { lat, lon } = JSON.parse(fs.readFileSync("site/home.json"));
const TYPES = { ".webp": "image/webp", ".woff2": "font/woff2", ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json" };
async function state(entity) {
  const r = await fetch(`https://ha.thurstons.house/api/states/${entity}`, { headers: { Authorization: `Bearer ${HA_TOKEN}` }, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw new Error(`Home Assistant answered ${r.status}`);
  return r.json();
}
/** What `read` finds out, asked for again once it is `ttl` ms old. When Home Assistant does not answer, what it said in the last ten minutes stands. */
const fact = (ttl, read) => {
  let at = 0, body;
  return async () => {
    if (Date.now() - at >= ttl) try { body = JSON.stringify(await read()); at = Date.now(); } catch (error) { if (Date.now() - at > 600000) throw error; console.error(error); }
    return body;
  };
};
let seen = 0;
const FACTS = {
  "/weather.json": fact(120000, async () => {
    const { state: condition, attributes: a } = await state("weather.forecast_home");
    return { lat, lon, condition, cloud: a.cloud_coverage, temperature: a.temperature, dewPoint: a.dew_point, humidity: a.humidity, wind: a.wind_speed, from: a.wind_bearing };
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
const KINDS = { person: "motion", package: "package" };
/** The photo the "Front door snapshot" automation took at `at` ms, or null until it is there. Its file names repeat after 1000 seconds, so an older file is not the one. */
async function photo(kind, at) {
  const r = await fetch(`https://ha.thurstons.house/media/local/doorbell/${KINDS[kind]}-${Math.floor(at / 1000) % 1000}.jpg`, { headers: { Authorization: `Bearer ${HA_TOKEN}` }, signal: AbortSignal.timeout(10000) });
  if (r.status === 404 || Date.parse(r.headers.get("last-modified")) < Math.floor(at / 1000) * 1000) return null;
  if (!r.ok) throw new Error(`Home Assistant answered ${r.status}`);
  return Buffer.from(await r.arrayBuffer());
}
/** Trades a browser's video offer for the doorbell's answer; the video itself goes straight from Google to the browser. Home Assistant keeps the doorbell sending until this response is closed. */
function live(offer, res) {
  const ha = new WebSocket("wss://ha.thurstons.house/api/websocket"), fail = (why) => { console.error("doorbell video:", why); ha.close(); res.destroy(); };
  res.writeHead(200, { "content-type": "application/x-ndjson", "cache-control": "no-store" });
  res.on("close", () => ha.close());
  ha.onerror = () => res.closed || fail("no connection to Home Assistant");
  ha.onclose = () => res.end();
  ha.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.type === "auth_required") ha.send(JSON.stringify({ type: "auth", access_token: HA_TOKEN }));
    else if (m.type === "auth_ok") ha.send(JSON.stringify({ id: 1, type: "camera/webrtc/offer", entity_id: "camera.front_door_doorbell", offer }));
    else if (m.type === "auth_invalid" || m.success === false || m.event?.type === "error") fail(JSON.stringify(m));
    else if (m.event?.type === "answer") res.write(`${JSON.stringify({ answer: m.event.answer })}\n`);
  };
}
http.createServer({ keepAliveTimeout: 65000 }, async (req, res) => {
  const { pathname, searchParams } = new URL(req.url, "http://x");
  if (req.method === "POST" && pathname === "/porch/live") {
    let offer = "";
    for await (const part of req) if ((offer += part).length > 100000) return res.writeHead(413).end();
    return live(offer, res);
  }
  // what meter.js counted, one line per message, a file a day for a month
  if (req.method === "POST" && pathname === "/metrics") {
    let sent = "";
    for await (const part of req) if ((sent += part).length > 500000) return res.writeHead(413).end();
    try { sent = JSON.stringify({ ...JSON.parse(sent), agent: String(req.headers["user-agent"]).slice(0, 200) }); } catch { return res.writeHead(400).end(); }
    const today = new Date().toISOString().slice(0, 10);
    if (!fs.existsSync(`metrics/${today}.ndjson`)) { fs.mkdirSync("metrics", { recursive: true }); for (const f of fs.readdirSync("metrics").sort().slice(0, -29)) fs.rmSync(`metrics/${f}`); }
    fs.appendFileSync(`metrics/${today}.ndjson`, `${sent}\n`);
    return res.writeHead(204).end();
  }
  if (req.method !== "GET") return res.writeHead(405).end();
  if (Object.hasOwn(FACTS, pathname)) {
    try { res.writeHead(200, { "content-type": TYPES[".json"], "cache-control": "no-store" }).end(await FACTS[pathname]()); }
    catch (error) { console.error(error); if (!res.headersSent) res.writeHead(502); res.end(); }
    return;
  }
  if (pathname === "/porch/photo.jpg" && Object.hasOwn(KINDS, searchParams.get("kind")) && +searchParams.get("at") > 0) {
    try {
      const image = await photo(searchParams.get("kind"), +searchParams.get("at"));
      res.writeHead(image ? 200 : 404, { "content-type": "image/jpeg", "cache-control": image ? "private, max-age=600" : "no-store" }).end(image);
    } catch (error) { console.error(error); res.writeHead(502).end(); }
    return;
  }
  // these names are made from the contents, so what one stands for never changes
  if (/^\/(packed\/)?[0-9a-f]{12}\.\w+$/.test(pathname)) {
    const plain = path.join(root, pathname), squeezed = fs.existsSync(`${plain}.br`), file = squeezed ? `${plain}.br` : plain;
    if (!fs.existsSync(file)) return res.writeHead(404).end();
    res.writeHead(200, { "content-type": TYPES[path.extname(plain)] ?? "application/octet-stream", "content-length": fs.statSync(file).size, "cache-control": "public, max-age=31536000, immutable", ...(squeezed && { "content-encoding": "br" }) });
    return fs.createReadStream(file).pipe(res);
  }
  const file = path.join(root, pathname === "/" ? "index.html" : path.normalize(pathname));
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return res.writeHead(404).end();
  res.writeHead(200, { "content-type": TYPES[path.extname(file)] ?? "text/plain", "content-encoding": "gzip", "cache-control": "no-cache" });
  fs.createReadStream(file).pipe(zlib.createGzip({ level: 4 })).pipe(res);
}).listen(PORT, "127.0.0.1");
