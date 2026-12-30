// Keeps an account of how smoothly the page runs, and why it did not when it did not, and sends it to the server. `node tools/perf.mjs` reads it.
const EDGES = [9, 12, 18, 26, 34, 50, 100, 250], HITCH = 50, now = () => performance.now(), round = (v) => Math.round(v * 10) / 10;
const session = Math.random().toString(36).slice(2, 10), log = [];
let work = [], about = () => ({}), frames, last = 0, tapped, skip = true, resting = false;

/** Tells it how to describe the moment: which view, room and light the page is in. */
export const describe = (how) => { about = how; };
/** Something worth knowing happened. */
export const note = (kind, more = {}) => { log.push({ t: Math.round(now()), kind, ...more }); if (log.length > 2000) log.shift(); };
/** Work that holds up drawing, so that a hitch can be traced to it. */
export function timed(name, does) {
  const start = now();
  try { return does(); } finally { const ms = now() - start; if (ms >= 1) work.push({ name, start, ms }); }
}
/** Leaves out what happens while the page is timing itself. */
export const rest = (on) => { if (on) close(); resting = on; skip = true; };
/** Marks a tap; the next frame drawn says how long the answer took. */
export const tap = (event, what) => { tapped ??= { at: event.timeStamp, what }; };

/** Counts every frame the screen could have shown. `mode` is "camera" while the view moves, "alive" while only the scene does, and nothing at rest. */
export function frame(t, mode, { cpu = 0, ratio, triangles, calls } = {}) {
  const gap = t - last; last = t;
  if (skip || resting) { skip = resting; work = []; return; } // the page was hidden or is just starting
  const where = about(), key = JSON.stringify([where.view, where.room, mode]);
  if (frames && (frames.key !== key || t - frames.from > 10000)) close();
  if (mode) {
    frames ??= { key, from: t, where, mode, count: Array(EDGES.length + 1).fill(0), sum: 0, worst: 0, cpu: 0, worstCpu: 0, ratio: 9 };
    const i = EDGES.findIndex((e) => gap <= e);
    frames.count[i < 0 ? EDGES.length : i]++; frames.sum += gap; frames.worst = Math.max(frames.worst, gap);
    frames.cpu += cpu; frames.worstCpu = Math.max(frames.worstCpu, cpu); frames.ratio = Math.min(frames.ratio, ratio); Object.assign(frames, { triangles, calls });
  }
  if (gap > HITCH) {
    const from = t - gap, by = {};
    for (const { name, start, ms } of work) if (start + ms > from - 5) by[name] = round((by[name] ?? 0) + ms);
    note("hitch", { ms: round(gap), mode, by, ...where });
  }
  work = work.filter(({ start }) => start > t - 5); // what ran after this frame's time counts toward the next
  if (tapped && mode) { note("tap", { ms: round(now() - tapped.at), what: tapped.what }); tapped = undefined; }
}
function close() {
  if (!frames) return;
  const { count, where, mode, sum, worst, cpu, worstCpu, ratio, triangles, calls } = frames, n = count.reduce((a, b) => a + b);
  frames = undefined;
  if (n > 5) note("frames", { ...where, mode, n, count, ms: round(sum / n), worst: round(worst), cpu: round(cpu / n), worstCpu: round(worstCpu), ratio, triangles, calls });
}
export function send() {
  close();
  if (!log.length) return;
  const { build, device } = send, body = JSON.stringify({ session, build, device, sent: Date.now(), at: Math.round(now()), log: log.splice(0) });
  if (!navigator.sendBeacon("metrics", body)) fetch("metrics", { method: "POST", body }).catch(() => {});
}
/** Starts sending. `gl` names the graphics card. */
export function begin(gl) {
  const card = gl.getExtension("WEBGL_debug_renderer_info");
  Object.assign(send, { build: document.querySelector('script[type="module"]').src.split("/").pop().slice(0, 12), device: { screen: [innerWidth, innerHeight, devicePixelRatio], gpu: card ? gl.getParameter(card.UNMASKED_RENDERER_WEBGL) : "unknown" } });
  setInterval(send, 20000);
  document.addEventListener("visibilitychange", () => { skip = true; if (document.hidden) send(); });
  addEventListener("pagehide", send);
  addEventListener("error", (e) => note("error", { what: `${e.message} ${e.filename?.split("/").pop()}:${e.lineno}` }));
  addEventListener("unhandledrejection", (e) => { if (e.reason?.name !== "AbortError") note("error", { what: String(e.reason).slice(0, 200) }); });
}
