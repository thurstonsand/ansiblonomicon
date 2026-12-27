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
  
  /** Files plus the four heaviest sun positions of each room, the most a page blends at once; a room with a door to the outside has a second set with it open. */
  const download = (view, what, files, rooms, folder) => {
    let bytes = files.reduce((sum, f) => sum + zlib.gzipSync(fs.readFileSync(`dist/${f}`), { level: 4 }).length, 0);
    for (const r of rooms) for (const { at } of [JSON.parse(fs.readFileSync(`dist/${r}/room.json`))].flatMap((m) => [m.sun, m.sunOpen ?? []].flat())) bytes += at.map((s) => fs.statSync(`dist/${r}/${folder}/${s.file}`).size).sort((a, b) => b - a).slice(0, 4).reduce((a, b) => a + b, 0);
    check(view, what, +(bytes / 1e6).toFixed(1));
  };
  // the page opens with the main floor; pets and the other floors' rooms follow
  const MAIN = ROOMS.filter((r) => rooms[r].floor === "main"), REST = ROOMS.filter((r) => !MAIN.includes(r)), light = (list) => list.flatMap((r) => ["room.json", "far.glb", "far.light", "far.zones"].map((f) => `${r}/${f}`));
  download("page", "first load MB", ["index.html", "hanken.woff2", "app.bundle.js", "app.bundle.css", "house.json", "yard.json", "light.bin", "fan.glb", "pets/pets.json", "tree/far.glb", ...light(MAIN)], MAIN, "sun/far");
  download("page", "afterwards MB", [...fs.readdirSync("dist/pets").filter((f) => f !== "pets.json").map((f) => `pets/${f}`), ...light(REST)], REST, "sun/far");
  for (const r of OPEN) { const all = ROOMS.filter((q) => home(q) === r); download(r, "open room MB", [...all.flatMap((q) => ["full.glb", "full.light", "full.zones"].map((f) => `${q}/${f}`)), ...(r === "breakfast_nook" ? ["tree/full.glb"] : [])], all, "sun"); }
  if (over) process.exitCode = 1;
};
