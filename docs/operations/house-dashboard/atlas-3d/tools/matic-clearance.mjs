import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { between, recording } from "../matic-track.js";

// Plan inches: lower corner, width, depth, bottom and top. Openings are
// already cut from house.walls; only windows have a solid sill below them.
export function obstacles(floor) {
  const solids = floor.walls.map((rect) => ["wall", ...rect, 0, 98]);
  for (const [x, z, x2, z2, sill = 30] of floor.windows) {
    const w = Math.max(5, Math.abs(x2 - x)), d = Math.max(5, Math.abs(z2 - z));
    solids.push(["wall", (x + x2 - w) / 2, (z + z2 - d) / 2, w, d, 0, sill]);
  }
  if (floor.id === "second") {
    for (const x of [465, 531.7]) {
      solids.push(["Thurston desk foot", x - 1.4, 595.9, 2.8, 27, 0.6, 1.9]);
      for (const z of [604, 615.5]) solids.push(["Thurston desk post", x - 1, z - 1.5, 2, 3, 1.8, 25.1]);
    }
    for (const x of [406, 458]) {
      solids.push(["Yanie desk foot", x - 1.7, 395, 3.4, 23, 0.32, 1.8], ["Yanie desk post", x - 1.675, 404.75, 3.35, 3.5, 1.8, 18]);
    }
    for (const x of [827.9, 843.5]) for (const z of [612.7, 628.3]) solids.push(["guest nightstand leg", x - 0.5, z - 0.5, 1, 1, 0.3, 22.5]);
    return solids.concat([
      ["guest bed", 755, 626.65, 66, 2.1, 0, 39.4], ["guest bed", 755, 545.6, 66, 2, 0, 15],
      ["guest bed", 755, 547.5, 66, 79, 8.25, 15],
    ]);
  }
  solids.push(["vanity", 429.7, 474.6, 72.8, 17.8, 6, 29], ["vanity", 430.4, 473.4, 71.4, 1, 6, 7.4]);
  for (const x of [429.6, 500.8]) for (const z of [473.4, 490.6]) solids.push(["vanity post", x, z, 1.8, 1.8, 0.3, 34.7]);
  solids.push(["shower curb", 428, 389.5, 42, 6.3, 0.3, 4.8], ["shower curb", 428, 389.2, 42, 7.1, 4.8, 5.8]);
  // model/furniture.py: the two steel frames have low cross feet, not four isolated posts.
  solids.push(["tabletop", 856, 234, 38, 86, 27.5, 30]);
  for (const z of [249, 305]) {
    solids.push(["table foot", 862.7, z - 1.5, 24.6, 3, 0, 0.7]);
    for (const x of [863, 887]) solids.push(["table leg", x - 0.35, z - 1.5, 0.7, 3, 0, 27.3]);
  }
  solids.push(["couch", 776.5, 219, 31.5, 70, 6.7, 12], ["couch", 738.5, 289, 69.5, 45, 6.7, 12]);
  for (const [x, z] of [[805, 223], [780, 223], [742, 330], [742, 293], [805, 330]]) solids.push(["couch leg", x - 1.5, z - 1.5, 3, 3, 0, 7]);
  solids.push(["bed", 356.5, 219, 1.6, 101, 3.7, 32], ["bed", 356.7, 235.5, 90, 70, 5.3, 11.1], ["bed", 444.1, 237.5, 1.4, 66, 0.5, 5.3]);
  for (const z of [236.9, 302.7]) solids.push(["bed", 358.2, z, 86, 1.4, 0.5, 5.3]);
  for (const z of [385.1, 419.9]) solids.push(["trim", 634.95, z - 1.7, 1.1, 3.4, 0, 83]);
  for (const x of [778.2, 809.4]) solids.push(["jamb", x, 464.6, 0.4, 2, 0, 80]);
  solids.push(["dishwasher", 944.8, 580, 20.2, 24, 0, 34.3], ["dishwasher", 943.6, 580.5, 1.2, 23, 4.1, 32.3], ["tower", 790.6, 509, 24.5, 29.4, 0, 96], ["tower", 790.5, 602.7, 26.5, 29.8, 0, 96]);
  // kitchen.py models the carcass to the floor. Test a four-inch setback
  // separately from the known cabinet fronts until the recess is measured.
  for (const [face, core, recess] of [
    [[790.5, 538.4, 25, 64.3], [790.5, 538.4, 21, 64.3], [811.5, 538.4, 4, 64.3]],
    [[944, 522.4, 24, 57.2], [948, 522.4, 20, 57.2], [944, 522.4, 4, 57.2]],
    [[896.9, 607.4, 48.1, 24.2], [896.9, 611.4, 48.1, 20.2], [896.9, 607.4, 48.1, 4]],
    [[861.4, 498, 83.6, 25.8], [861.4, 498, 83.6, 21.8], [861.4, 519.8, 83.6, 4]],
  ]) {
    solids.push(["cabinet", ...face, 4, 34.4], ["plinth (4 in setback assumed)", ...core, 0, 4], ["uncertain toe zone", ...recess, 0, 4]);
  }
  solids.push(["counter ledge", 859.6, 487.2, 108.4, 37.1, 34.4, 36], ["counter ledge", 943.3, 524.3, 24.7, 83, 34.4, 36], ["counter ledge", 896.8, 607.1, 71.2, 24.5, 34.4, 36], ["counter ledge", 791.3, 538.5, 25, 64.1, 34.4, 36]);
  return solids;
}

// model/furniture.py, raised 0.3 inches as in house.js. Rounded corners
// shorten the projection on oblique axes. These are conservative envelopes.
const footprint = [
  // part, forward offset, half width/depth, bottom, top, corner radius
  ["body", 0, 4.37, 5.5, 0.68, 8.1, 1.35],
  ["wheels", 1.08, 4.7, 3.1, 0.3, 6.5, 0],
  ["neck", 5.88, 1.85, 0.38, 0.9, 2.98, 0],
  ["head", 7.93, 4.7, 1.67, 0.34, 3.31, 0.64],
];

export function contacts({ x, z, yaw }, solids) {
  const s = Math.sin(yaw), c = Math.cos(yaw), hits = [];
  const a = Math.abs(c), b = Math.abs(s);
  for (const [part, offset, width, half, bottom, height, radius] of footprint) {
    const corner = radius * (a + b - 1);
    for (const [name, left, top, w, d, low, high] of solids) {
      if (low >= height || high <= bottom) continue;
      const u = x - offset * s - left - w / 2, v = z - offset * c - top - d / 2;
      if (Math.abs(u) + Math.abs(v) > w + d + 16) continue;
      const depth = Math.min(
        w / 2 + a * width + b * half - corner - Math.abs(u),
        d / 2 + b * width + a * half - corner - Math.abs(v),
        width + (w * a + d * b) / 2 - Math.abs(u * c - v * s),
        half + (w * b + d * a) / 2 - Math.abs(u * s + v * c),
      );
      if (depth > 0.001) hits.push({ name, part, depth });
    }
  }
  return hits;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const read = (path) => JSON.parse(readFileSync(path));
  const [id, ...paths] = process.argv.slice(2), floor = read("dist/house.json").floors.find((f) => f.id === id);
  const map = read("matic.local.json")[id], solids = obstacles(floor), rooms = {}, measured = {}, swept = {};
  let fixes = 0, cuts = 0;
  for (const path of paths) {
    const points = recording(map, read(path));
    for (const [i, p] of points.entries()) {
      fixes++;
      const room = floor.slabs.find(({ rect: [x, z, w, d] }) => p.x >= x && p.x <= x + w && p.z >= z && p.z <= z + d)?.room ?? "between slabs";
      rooms[room] = (rooms[room] ?? 0) + 1;
      const hits = contacts(p, solids);
      for (const name of new Set(hits.map((h) => h.name))) {
        const row = measured[name] ??= { count: 0, max: 0 };
        row.count++;
        const worst = hits.filter((h) => h.name === name).sort((a, b) => b.depth - a.depth)[0];
        if (worst.depth > row.max) Object.assign(row, { max: worst.depth, part: worst.part, at: p });
      }
      if (!i) continue;
      if (p.cut) { cuts++; continue; }
      const a = points[i - 1], crossing = new Set();
      const steps = Math.ceil(Math.hypot(p.x - a.x, p.z - a.z) + 11 * Math.abs(between(a, p, 1).yaw - a.yaw));
      for (let j = 1; j < steps; j++) for (const hit of contacts(between(a, p, j / steps), solids)) crossing.add(hit.name);
      for (const hit of [...hits, ...contacts(a, solids)]) crossing.delete(hit.name);
      for (const name of crossing) swept[name] = (swept[name] ?? 0) + 1;
    }
  }
  console.log(JSON.stringify({ fixes, cuts, rooms, measured, swept }, null, 2));
}
