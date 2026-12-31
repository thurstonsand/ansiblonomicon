// A clean SSH exit alone doesn't mean WebKit finished or the preview received the tour.
import assert from "node:assert/strict";
import fs from "node:fs";
import { execFileSync } from "node:child_process";

const test = process.argv[2], rows = fs.readFileSync(0, "utf8").trim().split(/\r?\n/), end = rows.pop();
for (const row of rows) console.log(row);
if (test === "bench") {
  const [, session, batches, count] = /^END ([a-z0-9]+) (\d+) (\d+)$/.exec(end) ?? [];
  assert(session && !rows.length, `Incomplete WebKit bench: ${end}`);
  const build = /<script type="module" src="([0-9a-f]{12})\.js"/.exec(fs.readFileSync("dist/index.html", "utf8"))[1];
  const { modeled, rooms } = JSON.parse(fs.readFileSync("dist/house.json"));
  const ids = Object.keys(modeled).filter((id) => !rooms[id].within);
  const expected = [14.5, 21].flatMap((hour) => ["floor", ...ids].map((id) => `${id} ${hour}`));
  assert.equal(+count, expected.length, "Wrong number of timed views");
  const reports = fs.readdirSync("metrics").sort().slice(-2).flatMap((file) => fs.readFileSync(`metrics/${file}`, "utf8").trim().split("\n").map(JSON.parse))
    .filter((r) => r.session === session && r.build === build);
  assert.equal(reports.length, +batches, `Missing telemetry for ${session} build ${build}`);
  const log = reports.flatMap((r) => r.log), of = (kind) => log.filter((e) => e.kind === kind);
  assert(!of("error").length && !of("lost").length, "WebKit reported an error or context loss");
  assert(of("start").length, "Missing startup");
  for (const mode of ["camera", "orbit"]) assert(of("frames").some((e) => e.mode === mode), `Missing ${mode} timings`);
  assert.deepEqual(of("open").map((e) => e.room).sort(), Array(4).fill(ids).flat().sort(), "Incomplete room opens");
  for (const pass of [1, 2]) {
    const visits = of("visit").filter((e) => e.pass === pass);
    assert.deepEqual(visits.map((e) => `${e.room} ${e.hour}`).sort(), expected.filter((s) => !s.startsWith("floor ")).sort(), "Incomplete room cache measurements");
    assert(visits.every((e) => [e.hits, e.misses].every((n) => Number.isInteger(n) && n >= 0)), "Invalid room cache counts");
    assert(visits.some((e) => e.hits + e.misses > 0), "No room file requests measured");
    console.log(`Pass ${pass}: ${visits.filter((e) => e.misses === 0).length}/${visits.length} opens without cache misses`);
  }
  assert.deepEqual(of("cost").filter((e) => e.ms > 0).map((e) => `${e.view} ${e.hour}`).sort(), expected.sort(), "Incomplete frame timings");
  console.log(`WebKit ${session}: ${count} timings, ${of("open").length} opens`);
  execFileSync(process.execPath, ["tools/perf.mjs", "2", build], { stdio: "inherit", env: { ...process.env, ATLAS_SESSION: session } });
} else {
  assert.equal(end, "END", `Incomplete WebKit ${test}`);
  if (test === "hop") {
    assert.equal(rows.length, 1);
    assert.match(rows[0], /^(ui|without) +at rest \d+ tags; .*late frames [\d.]+%$/);
  } else {
    const open = test === "open";
    const ids = open ? ["living_room", "kitchen", "garage", "main_bedroom", "main_bath", "foyer", "screened_porch"] : ["floor", "living_room", "kitchen", "garage", "main_bedroom"];
    const expected = (open ? [21, 14.5] : ["day", "night"]).flatMap((hour) => ids.map((id) => `${id} ${hour}`));
    assert.deepEqual(rows.map((row) => row.split(/\s+/).slice(0, 2).join(" ")), expected);
    for (const row of rows) assert.match(row, open ? / dressed \d+ landed \d+ longest gap \d+ \| (0 files 0 kB|[1-9]\d* files \d+ kB, first asked -?\d+, last in -?\d+)$/ : / base [\d.]+ .* half [\d.]+$/);
  }
}
