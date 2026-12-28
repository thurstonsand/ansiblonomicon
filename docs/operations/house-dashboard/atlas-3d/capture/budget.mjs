// Fails when the house grows past what a tablet should carry. An iPhone held 59 fps at 134k triangles and 109 draws; the limits leave a little room above that. Raise one only after ?bench holds up on the slowest device.
import fs from "node:fs";
import zlib from "node:zlib";
const LIMITS = { triangles: 140000, draws: 140, "first load MB": 10, "afterwards MB": 12, "open room MB": 13 };
export default async ({ open, run }) => {
  let over = false;
  const check = (view, what, got) => { const ok = got <= LIMITS[what]; over ||= !ok; console.log(ok ? "ok  " : "OVER", view.padEnd(28), what.padEnd(14), got, "of", LIMITS[what]); };
  const { modeled, rooms } = JSON.parse(fs.readFileSync("dist/house.json")), ROOMS = Object.keys(modeled), home = (r) => rooms[r].within ?? r, OPEN = ROOMS.filter((r) => home(r) === r);
  const views = [...OPEN.map((r) => [r, `view=${rooms[r].floor}&room=${r}`]), ["main floor", "view=main"], ["whole house", "view=all"], ["yard", "view=yard"]];
  // December 26, so the Christmas tree counts; an upright phone takes in more of the house round a room; ?pets because a pet may be in any of its spots
  for (const [name, query, w, h, phone] of [...views.map((v) => [...v, 1280, 800, false]), ...views.slice(0, OPEN.length).map(([n, q]) => [`${n}, phone`, q, 402, 874, true])]) {
    await open(`still=1&hour=19&date=12-26&pets&${query}`, w, h, phone);
    check(name, "triangles", await run("atlas.info.render.triangles")); check(name, "draws", await run("atlas.info.render.calls"));
  }
  
  const packed = JSON.parse(fs.readFileSync("dist/packed/rooms.json")), sizes = new Map(fs.readdirSync("dist/packed").map((f) => [f.replace(/\.br$/, ""), fs.statSync(`dist/packed/${f}`).size]));
  const download = (view, what, names, plain = []) => check(view, what, +((names.reduce((sum, n) => sum + sizes.get(n), 0) + plain.reduce((sum, f) => sum + zlib.gzipSync(fs.readFileSync(`dist/${f}`), { level: 4 }).length, 0)) / 1e6).toFixed(1));
  /** What a room needs with all its lights on and the garage shut, plus its four heaviest sun positions, the most a page blends at once. */
  const needs = (r, version) => { const m = packed.rooms[r], v = m[version], shut = m.layers.map((l, i) => [l, v.layers[i]]).filter(([l]) => !/:open$|^trash:/.test(l.id)); return [v.mesh, ...shut.map(([, file]) => file), ...v.zones, ...m.sun.at.map((s) => s[version]).sort((a, b) => sizes.get(b) - sizes.get(a)).slice(0, 4)]; };
  // the page opens with the main floor; pets and the other floors' rooms follow
  const MAIN = ROOMS.filter((r) => rooms[r].floor === "main"), REST = ROOMS.filter((r) => !MAIN.includes(r));
  download("page", "first load MB", MAIN.flatMap((r) => needs(r, "far")), ["index.html", "hanken.woff2", "app.bundle.js", "app.bundle.css", "unpack.js", "packed/rooms.json", "house.json", "yard.json", "light.bin", "fan.glb", "tree/far.glb"]);
  download("page", "afterwards MB", [...Object.values(packed.pets).map((p) => p.far), ...Object.values(packed.coats).flatMap((c) => c.far), ...REST.flatMap((r) => needs(r, "far"))]);
  for (const r of OPEN) download(r, "open room MB", [...ROOMS.filter((q) => home(q) === r).flatMap((q) => needs(q, "full")), ...Object.entries(packed.haunts).filter(([, at]) => at === r).flatMap(([pet]) => [packed.pets[pet].full, ...packed.coats[pet.split("-")[0]].full])], r === "breakfast_nook" ? ["tree/full.glb"] : []);
  if (over) process.exitCode = 1;
};
