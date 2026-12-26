// Fails when the house grows past what a tablet should carry. An iPhone held 59 fps at 134k triangles and 109 draws; the limits leave a little room above that. Raise one only after ?bench holds up on the slowest device.
import fs from "node:fs";
import zlib from "node:zlib";
const LIMITS = { triangles: 140000, draws: 140, "first load MB": 8, "open room MB": 13 };
export default async ({ open, run }) => {
  let over = false;
  const check = (view, what, got) => { const ok = got <= LIMITS[what]; over ||= !ok; console.log(ok ? "ok  " : "OVER", view.padEnd(12), what.padEnd(14), got, "of", LIMITS[what]); };
  for (const [name, query] of [["living room", "view=main&room=living_room"], ["main floor", "view=main"], ["whole house", "view=all"], ["yard", "view=yard"]]) {
    await open(`still=1&hour=19&${query}`, 1280, 800);
    check(name, "triangles", await run("atlas.info.render.triangles")); check(name, "draws", await run("atlas.info.render.calls"));
  }
  const { sun } = JSON.parse(fs.readFileSync("dist/room.json"));
  const download = (what, files, folder) => {
    const bytes = files.reduce((sum, f) => sum + zlib.gzipSync(fs.readFileSync(`dist/${f}`), { level: 4 }).length, 0), suns = sun.at.map((s) => fs.statSync(`dist/${folder}/${s.file}`).size).sort((a, b) => b - a);
    check("download", what, +((bytes + suns.slice(0, 4).reduce((a, b) => a + b, 0)) / 1e6).toFixed(1));
  };
  download("first load MB", ["index.html", "hanken.woff2", "app.bundle.js", "app.bundle.css", "house.json", "yard.json", "light.bin", "room.json", "room.far.glb", "fan.glb", "room.far.light", "room.far.zones"], "sun/far");
  download("open room MB", ["room.glb", "room.light", "room.zones"], "sun");
  if (over) process.exitCode = 1;
};
