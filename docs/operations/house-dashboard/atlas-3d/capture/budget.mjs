// Fails when the house grows past what a tablet should carry. An iPhone held 59 fps at 134k triangles and 109 draws; the limits leave a little room above that. Raise one only after ?bench holds up on the slowest device.
import fs from "node:fs";
import zlib from "node:zlib";
const LIMITS = { triangles: 140000, draws: 140, "first load MB": 10, "afterwards MB": 12, "open room MB": 13 };
export default async ({ open, run, send, settle, expect, on, sleep }) => {
  let over = false;
  const check = (view, what, got) => { const ok = got <= LIMITS[what]; over ||= !ok; console.log(ok ? "ok  " : "OVER", view.padEnd(28), what.padEnd(14), got, "of", LIMITS[what]); };
  const { modeled, rooms } = JSON.parse(fs.readFileSync("dist/house.json")), ROOMS = Object.keys(modeled), home = (r) => rooms[r].within ?? r, OPEN = ROOMS.filter((r) => home(r) === r);
  const views = [...OPEN.map((r) => [r, `view=${rooms[r].floor}&room=${r}`]), ["main floor", "view=main"], ["whole house", "view=all"], ["yard", "view=yard"]];
  // Cold preview, without the service worker or idle tour of every room. Keep ordinary HTTP
  // caching and the lamps stashed on entry. Compare encoded bodies, not decoded GPU input.
  const command = async (method, params) => {
    const { error } = await send(method, params);
    if (error) throw Error(`${method}: ${error.message}`);
  };
  await command("Network.enable");
  await command("Network.setBypassServiceWorker", { bypass: true });
  await command("Page.addScriptToEvaluateOnNewDocument", { source: `
    performance.setResourceTimingBufferSize(10000);
    Object.defineProperty(navigator, 'serviceWorker', { value: undefined });
    Object.defineProperty(navigator.connection, 'saveData', { value: true });
    addEventListener('resourcetimingbufferfull', () => window.overflow = true);
  ` });
  // dress() starts lamp and zone requests without awaiting them. Don't close a room's
  // accounting window (including the last one) until their bodies have arrived.
  const pending = new Map();
  on("Network.requestWillBeSent", ({ requestId, request }) => {
    const path = new URL(request.url).pathname;
    if (path.startsWith("/packed/")) pending.set(requestId, path);
  });
  on("Network.loadingFinished", ({ requestId }) => pending.delete(requestId));
  on("Network.loadingFailed", ({ requestId, errorText }) => {
    if (pending.has(requestId)) throw Error(`${pending.get(requestId)}: ${errorText}`);
  });
  const trace = async () => {
    for (const end = Date.now() + 30000; pending.size; ) {
      if (Date.now() > end) throw Error(`Still downloading: ${[...pending.values()]}`);
      await sleep(25);
    }
    return run(`(() => {
      if (window.overflow) throw Error('incomplete network trace');
      return [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')]
        .map(({name, responseEnd, responseStatus, transferSize, encodedBodySize}) =>
          ({path: new URL(name).pathname, responseEnd, responseStatus, transferSize, encodedBodySize}));
    })()`);
  };
  for (const hour of [14.5, 21]) {
    await command("Storage.clearDataForOrigin", { origin: `http://127.0.0.1:${process.env.PORT}`, storageTypes: "all" });
    await command("Network.clearBrowserCache");
    await open(`hour=${hour}&date=12-26&view=main`, 1280, 800);
    const drawn = await run(`performance.getEntriesByName('drawn')[0].startTime`), seen = new Set();
    const download = (view, what, entries) => {
      let demand = 0, wire = 0, transfer = 0;
      for (const { path, responseStatus, transferSize, encodedBodySize } of entries) {
        if (path === "/metrics" || path === "/favicon.ico") continue;
        if (responseStatus !== 200 || !encodedBodySize) throw Error(`${path}: incomplete response (${responseStatus})`);
        if (transferSize) wire += encodedBodySize;
        transfer += transferSize;
        if (seen.has(path)) continue;
        seen.add(path);
        const file = `dist${path}`;
        if (fs.existsSync(`${file}.br`)) demand += fs.statSync(`${file}.br`).size;
        else if (/\/[0-9a-f]{12}\.\w+$/.test(path)) demand += fs.statSync(file).size;
        else if (fs.existsSync(file)) demand += zlib.gzipSync(fs.readFileSync(file), { level: 4 }).length;
        else demand += encodedBodySize; // live weather and door
      }
      if (!demand || !wire) throw Error(`Missing ${what} trace for ${view}`);
      console.log(`${hour}h ${view}: ${demand} B unique demand, ${wire} B wire bodies, ${transfer} B including estimated headers`);
      check(`${view} ${hour}h`, what, Math.max(demand, wire) / 1e6);
    };
    const page = await trace();
    download("page", "first load MB", page.filter((e) => e.responseEnd <= drawn));
    download("page", "afterwards MB", page.filter((e) => e.responseEnd > drawn));
    for (const r of OPEN) {
      const detail = await run(`performance.clearResourceTimings(); atlas.setView('${rooms[r].floor}', '${r}'); atlas.aimed().then(() => atlas.full())`);
      expect(`detail ${r}`, detail, r);
      await settle();
      download(r, "open room MB", (await trace()).slice(1));
    }
  }
  await command("Network.disable");
  // December 26, so the Christmas tree counts; an upright phone takes in more of the house round a room; ?pets because a pet may be in any of its spots
  for (const [name, query, w, h, phone] of [...views.map((v) => [...v, 1280, 800, false]), ...views.slice(0, OPEN.length).map(([n, q]) => [`${n}, phone`, q, 402, 874, true])]) {
    await open(`still=1&hour=19&date=12-26&pets&${query}`, w, h, phone);
    check(name, "triangles", await run("atlas.info.render.triangles")); check(name, "draws", await run("atlas.info.render.calls"));
  }
  if (over) process.exitCode = 1;
};
