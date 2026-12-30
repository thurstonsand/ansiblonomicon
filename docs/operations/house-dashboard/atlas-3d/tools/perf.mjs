// What the page has reported about itself: node tools/perf.mjs [DAYS] [BUILD …]. Groups by build and device, newest last, so a change can be judged against the build before it.
import fs from "node:fs";
const [days = "2", ...builds] = process.argv.slice(2), EDGES = [9, 12, 18, 26, 34, 50, 100, 250, Infinity];
const lines = fs.readdirSync("metrics").sort().slice(-days).flatMap((f) => fs.readFileSync(`metrics/${f}`, "utf8").trim().split("\n").map(JSON.parse)), groups = new Map();
const device = ({ agent, device }) => `${/iPhone|iPad|Android|HeadlessChrome|Macintosh|Linux/.exec(agent)?.[0] ?? "?"} ${device.screen.slice(0, 2).join("x")}@${device.screen[2]}`;
for (const l of lines) {
  if (process.env.ATLAS_SESSION && l.session !== process.env.ATLAS_SESSION) continue;
  if (builds.length && !builds.includes(l.build)) continue;
  const key = `${l.build}  ${device(l)}`, g = groups.get(key) ?? { from: l.sent, log: [], sessions: new Set() };
  groups.set(key, g); g.sessions.add(l.session); g.to = l.sent; g.log.push(...l.log);
}
function mid(list) {
  const sorted = list.toSorted((a, b) => a - b), center = (sorted.length - 1) / 2;
  return (sorted[Math.floor(center)] + sorted[Math.ceil(center)]) / 2;
}
const by = (list, f) => Object.entries(Object.groupBy(list, f)), clock = (t) => new Date(t).toLocaleString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
for (const [key, { from, to, log, sessions }] of [...groups].sort(([, a], [, b]) => a.from - b.from)) {
  const of = (kind) => log.filter((e) => e.kind === kind), say = (what, text) => text && console.log(`  ${what.padEnd(10)}${text}`);
  console.log(`\n${key}  ${sessions.size} visits, ${clock(from)} to ${clock(to)}`);
  for (const [kept, list] of by(of("start"), (e) => (e.fetched > 500 ? "fetching" : "kept"))) say("start", `${kept.padEnd(9)} median HTML response end ${mid(list.map((e) => e.page))} ms, first draw ${mid(list.map((e) => e.ms))} ms, slowest draw ${Math.max(...list.map((e) => e.ms))} ms, ${list.length} times`);
  const cold = of("cold");
  if (cold.length) say("shaders", `median cold preparation ${mid(cold.map((e) => e.ms))} ms across ${cold.length} starts`);
  for (const [where, list] of by(of("frames"), (e) => `${e.mode} ${e.room ?? e.view}, ${e.sun ? "sun" : "dark"}`).sort()) {
    const count = EDGES.map((_, i) => list.reduce((sum, e) => sum + e.count[i], 0)), n = count.reduce((a, b) => a + b), at = (q) => { let sum = 0; return EDGES[count.findIndex((c) => (sum += c) >= q * n)]; }, slow = count.slice(4).reduce((a, b) => a + b);
    say("frames", `${where.padEnd(38)}${(1000 / (list.reduce((s, e) => s + e.ms * e.n, 0) / n)).toFixed(0).padStart(4)} fps, ${((100 * slow) / n).toFixed(1).padStart(5)}% late, 95% within ${at(0.95)} ms, worst ${Math.round(Math.max(...list.map((e) => e.worst)))} ms, script ${(list.reduce((s, e) => s + e.cpu * e.n, 0) / n).toFixed(1)} ms, sharpness ${Math.min(...list.map((e) => e.ratio))}, ${Math.round(list.at(-1).triangles / 1000)}k triangles, ${n} frames`);
  }
  for (const [cause, list] of by(of("hitch"), (e) => { const [name, ms] = Object.entries(e.by).sort((a, b) => b[1] - a[1])[0] ?? []; return `${ms > e.ms / 2 ? name : "outside our code"}${e.mode === "camera" ? " while moving" : e.mode ? "" : " at rest"}`; }).sort((a, b) => b[1].length - a[1].length)) say("hitch", `${cause.padEnd(38)}${String(list.length).padStart(4)} times, typical ${Math.round(mid(list.map((e) => e.ms)))} ms, worst ${Math.round(Math.max(...list.map((e) => e.ms)))} ms`);
  for (const [room, list] of by(of("open"), (e) => `${e.room}${e.ready ? " again" : ""}`)) say("open", `${room.padEnd(38)}${String(mid(list.map((e) => e.ms))).padStart(4)} ms, popped in ${list.filter((e) => e.late > 50).length} of ${list.length}, latest ${Math.max(...list.map((e) => e.late))} ms after the camera stopped`);
  const taps = of("tap").map((e) => e.ms); say("tap", taps.length && `answered in ${mid(taps)} ms, slowest ${Math.max(...taps)} ms, ${taps.length} taps`);
  for (const e of of("cost")) say("cost", `${`${e.view} ${e.hour > 18 ? "night" : "day"}`.padEnd(38)}${String(e.ms).padStart(6)} ms a frame, ${Math.round(e.triangles / 1000)}k triangles, ${e.calls} calls`);
  for (const kind of ["light", "retry", "lost", "error", "shaders", "floor"]) { const list = of(kind); say(kind, list.length && `${list.length} times, last ${JSON.stringify(list.at(-1)).slice(0, 200)}`); }
}
