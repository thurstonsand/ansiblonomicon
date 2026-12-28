// What a visit costs a phone: bytes and seconds to the first picture and to each room, what the graphics card holds after a walk round the house, and the longest freeze on the way.
// HOUR=22 DATE=1-15 LINK=home NAME=before node capture/shot.mjs /tmp/m ./measure.mjs   appends to measured.jsonl; QUERY adds to the page's address
import fs from "node:fs";
const LINKS = { home: { mbps: 60, ms: 25 }, away: { mbps: 12, ms: 70 } };
const { HOUR = "22", DATE = "1-15", LINK = "home", NAME = "unnamed", QUERY = "", TOUR = "living_room,kitchen,garage,main_bedroom,foyer,main_bath,main_floor_w_i_c,kitchen", CPU = "4" } = process.env;

/** Runs in the page before anything else: counts what WebGL is given and gives back, and times every frame. */
const COUNT = () => {
  const held = (window.held = { textures: 0, buffers: 0, peak: 0, textureOf: new Map(), bufferOf: new Map() }), P = WebGL2RenderingContext.prototype, bound = new Map(), bytes = new Map();
  const BPP = { 0x8229: 1, 0x8058: 4, 0x8c43: 4, 0x881a: 8, 0x8814: 16, 0x81a6: 4, 0x8cac: 4, 0x81a5: 2, 0x822b: 2, 0x8051: 4, 0x1908: 4, 0x1907: 4, 0x822d: 2, 0x822e: 4 }, PACKED = { 0x93b0: 1, 0x93b4: 16 / 25, 0x93b7: 16 / 36, 0x93bb: 16 / 64, 0x9278: 1, 0x9274: 0.5, 0x9270: 0.5, 0x9272: 1 };
  const note = (kind, key, size) => { const of = held[`${kind}Of`]; held[`${kind}s`] += size - (of.get(key) ?? 0); if (size) of.set(key, size); else of.delete(key); held.peak = Math.max(held.peak, held.textures + held.buffers); };
  const wrap = (name, before) => { const was = P[name]; P[name] = function (...a) { before.call(this, ...a); return was.apply(this, a); }; };
  const per = (f) => { const v = BPP[f] ?? PACKED[f]; if (!v) throw new Error(`unknown texture format 0x${f.toString(16)}`); return v; };
  let unit = 0; const slot = (target) => `${unit}:${target >= 0x8515 && target <= 0x851a ? 0x8513 : target}`;
  wrap("activeTexture", (u) => { unit = u; });
  wrap("bindTexture", (target, t) => bound.set(slot(target), t));
  wrap("texStorage2D", (target, levels, f, w, h) => note("texture", bound.get(slot(target)), w * h * per(f) * (levels > 1 ? 4 / 3 : 1)));
  wrap("texStorage3D", (target, levels, f, w, h, d) => note("texture", bound.get(slot(target)), w * h * d * per(f) * (levels > 1 ? 4 / 3 : 1)));
  wrap("texImage2D", (...a) => { if (a.length > 6 && a[1] === 0) note("texture", bound.get(slot(a[0])), a[3] * a[4] * per(a[2])); });
  wrap("deleteTexture", (t) => held.textureOf.has(t) && note("texture", t, 0));
  const buffers = new Map(); wrap("bindBuffer", (target, b) => buffers.set(target, b)); wrap("bufferData", (target, data) => note("buffer", buffers.get(target), data.byteLength ?? data)); wrap("deleteBuffer", (b) => held.bufferOf.has(b) && note("buffer", b, 0));
  window.gaps = []; let was; requestAnimationFrame(function frame(t) { if (was) gaps.push(t - was); was = t; requestAnimationFrame(frame); });
  const look = () => { if (window.atlas?.draws) window.firstView = performance.now(); else requestAnimationFrame(look); }; requestAnimationFrame(look);
};

export default async ({ run, send, sleep, on, logs }) => {
  const link = LINKS[LINK], open = new Set(); let bytes = 0, busy = Date.now();
  // the worker's own script starts in the page and ends outside it
  on("Network.requestWillBeSent", ({ requestId, request }) => { if (!request.url.endsWith("unpack.js")) open.add(requestId); busy = Date.now(); });
  for (const end of ["loadingFinished", "loadingFailed"]) on(`Network.${end}`, ({ requestId, encodedDataLength = 0 }) => { bytes += encodedDataLength; open.delete(requestId); busy = Date.now(); });
  const quiet = async (still = 1500) => { for (const from = Date.now(); open.size > 0 || Date.now() - busy < still;) { if (Date.now() - from > 240000) throw new Error("network never went quiet"); await sleep(50); } };
  const MB = (v) => +(v / 1e6).toFixed(1), memory = async () => { await send("HeapProfiler.collectGarbage"); const { result } = await send("Runtime.getHeapUsage"), h = JSON.parse(await run("JSON.stringify({ t: held.textures, b: held.buffers, p: held.peak })")); return { textures: MB(h.t), meshes: MB(h.b), peak: MB(h.p), script: MB(result.usedSize + (result.backingStorageSize ?? 0)) }; };
  await send("Network.enable"); await send("HeapProfiler.enable");
  await send("Network.clearBrowserCache");
  await send("Network.emulateNetworkConditions", { offline: false, latency: link.ms, downloadThroughput: (link.mbps * 1e6) / 8, uploadThroughput: 1e6 });
  await send("Emulation.setCPUThrottlingRate", { rate: +CPU });
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `(${COUNT})()` });
  await send("Emulation.setDeviceMetricsOverride", { width: 402, height: 874, deviceScaleFactor: 2, mobile: true });
  const out = { name: NAME, hour: +HOUR, date: DATE, link: LINK, rooms: [] }, from = `hour=${HOUR}&date=${DATE}&${QUERY}`;
  await send("Page.navigate", { url: `http://127.0.0.1:${process.env.PORT}/index.html?${from}` });
  while (!(await run("window.firstView"))) await sleep(20);
  out.first = { seconds: +((await run("firstView")) / 1000).toFixed(2), MB: MB(bytes) };
  await quiet(); await sleep(1500); out.settled = { MB: MB(bytes), ...(await memory()) };
  for (const room of TOUR.split(",")) {
    const before = bytes, start = await run("gaps.length = 0, performance.now()"); let sharp;
    await run(`atlas.setView("main", "${room}")`);
    // sharp is when the full room is on screen, not only asked for
    while (!sharp) { sharp = await run(`(() => { const m = atlas.floors.main.modeled.get("${room}"); return m.shown !== m.far && performance.now(); })()`); if (!sharp) await sleep(20); }
    await quiet(700); await sleep(400);
    const gaps = JSON.parse(await run("JSON.stringify(gaps)"));
    out.rooms.push({ room, seconds: +((sharp - start) / 1000).toFixed(2), MB: MB(bytes - before), freeze: Math.round(Math.max(...gaps)), dropped: Math.round(gaps.filter((g) => g > 50).reduce((a, b) => a + b - 16.7, 0)), ...(await memory()) });
  }
  await run('atlas.setView("main", null)'); await sleep(4000);
  out.back = await memory(); out.total = MB(bytes); out.problems = [...new Set(logs)];
  // opened again, as a wall tablet or a phone does all day
  bytes = 0; await send("Page.navigate", { url: "about:blank" }); await sleep(500); bytes = 0;
  await send("Page.navigate", { url: `http://127.0.0.1:${process.env.PORT}/index.html?${from}` });
  while (!(await run("window.firstView"))) await sleep(20);
  out.again = { seconds: +((await run("firstView")) / 1000).toFixed(2), MB: MB(bytes) };
  fs.appendFileSync("measured.jsonl", `${JSON.stringify(out)}\n`);
  const { rooms, ...rest } = out; console.log(JSON.stringify(rest, null, 1)); console.table(rooms);
};
