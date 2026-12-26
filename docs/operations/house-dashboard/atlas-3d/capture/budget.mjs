// Fails when the house grows past what a tablet should carry. An iPhone held 59 fps at 134k triangles and 109 draws; the limits leave a little room above that. Raise one only after ?bench holds up on the slowest device.
import fs from "node:fs";
import zlib from "node:zlib";
const LIMITS = { triangles: 140000, draws: 140, "first load MB": 8, "open room MB": 13 };
export default async ({ open, run }) => {
  let over = false;
  const check = (view, what, got) => { const ok = got <= LIMITS[what]; over ||= !ok; console.log(ok ? "ok  " : "OVER", view.padEnd(12), what.padEnd(14), got, "of", LIMITS[what]); };
  for (const [name, query] of [["living room", "view=main&room=living_room"], ["bedroom", "view=main&room=main_bedroom"], ["main floor", "view=main"], ["whole house", "view=all"], ["yard", "view=yard"]]) {
    await open(`still=1&hour=19&${query}`, 1280, 800);
    check(name, "triangles", await run("atlas.info.render.triangles")); check(name, "draws", await run("atlas.info.render.calls"));
  }
  const ROOMS = ["living_room", "main_bedroom"];
  /** Files plus the four heaviest sun positions of each room, the most a page blends at once. */
  const download = (view, what, files, rooms, folder) => {
    let bytes = files.reduce((sum, f) => sum + zlib.gzipSync(fs.readFileSync(`dist/${f}`), { level: 4 }).length, 0);
    for (const r of rooms) bytes += JSON.parse(fs.readFileSync(`dist/${r}/room.json`)).sun.at.map((s) => fs.statSync(`dist/${r}/${folder}/${s.file}`).size).sort((a, b) => b - a).slice(0, 4).reduce((a, b) => a + b, 0);
    check(view, what, +(bytes / 1e6).toFixed(1));
  };
  download("page", "first load MB", ["index.html", "hanken.woff2", "app.bundle.js", "app.bundle.css", "house.json", "yard.json", "light.bin", "fan.glb", ...ROOMS.flatMap((r) => ["room.json", "far.glb", "far.light", "far.zones"].map((f) => `${r}/${f}`))], ROOMS, "sun/far");
  for (const r of ROOMS) download(r, "open room MB", ["full.glb", "full.light", "full.zones"].map((f) => `${r}/${f}`), [r], "sun");
  if (over) process.exitCode = 1;
};
