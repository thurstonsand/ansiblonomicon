// Writes dist/yard.json: the lot, the land for 240 feet round it, its roads and neighbors. Public elevation data gives the shape of the land, and the scan of the front yard corrects it wherever Thurston walked.
import fs from "node:fs";
import { ground, survey, buildings, roads } from "./geo.mjs";
import { FRONT } from "./rooms/front_yard.mjs";
import { BACK } from "./rooms/back_yard.mjs";

// Main floor elevation: the garage apron sits half a foot below it.
const LEVEL = 1053.6;
const EXTENT = { x: -185, z: -200, size: 480, step: 6 };
// the curb in the scan stands this much further from the house than the map's road has it, in feet
const CURB = -6.9;
const round = (v) => Math.round(v * 10) / 10, fine = (v) => Math.round(v * 1000) / 1000, tidy = (pts) => pts.map((p) => p.map(round));
const spots = [FRONT, BACK].flatMap(({ spots }) => Array.from({ length: spots.length / 3 }, (_, i) => { const [x, z, y] = spots.slice(i * 3, i * 3 + 3).map((v) => v / 12); return { x, z, off: y - (ground(x, z) - LEVEL) }; }));
/** The land's height in feet above the main floor. Close to where the scan saw it, the scan's; past that it eases into the map's. */
const height = (x, z) => {
  let sum = 0, all = 0;
  for (const s of spots) { const far = ((s.x - x) ** 2 + (s.z - z) ** 2) / 12, near = Math.exp(-far) + 1e-3 * Math.exp(-far / 14); sum += near * s.off; all += near; }
  return ground(x, z) - LEVEL + sum / (all + 1e-5);
};

const n = EXTENT.size / EXTENT.step + 1, heights = [];
for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) heights.push(fine(height(EXTENT.x + i * EXTENT.step, EXTENT.z + j * EXTENT.step)));
const coarse = (x, z) => {
  const a = (x - EXTENT.x) / EXTENT.step, b = (z - EXTENT.z) / EXTENT.step, i = Math.min(n - 2, Math.floor(a)), j = Math.min(n - 2, Math.floor(b)), p = a - i, q = b - j, h = (u, v) => heights[v * n + u];
  return (h(i, j) * (1 - p) + h(i + 1, j) * p) * (1 - q) + (h(i, j + 1) * (1 - p) + h(i + 1, j + 1) * p) * q;
};
// Both yards share one grid, including the seam between bakes.
const rects = [...FRONT.land, ...BACK.land];
const x0 = Math.min(...rects.map(([x]) => x)), z0 = Math.min(...rects.map(([, z]) => z)), w = Math.max(...rects.map(([x, , w]) => x + w)) - x0, d = Math.max(...rects.map(([, z, , d]) => z + d)) - z0;
const within = (x, z) => rects.some(([a, b, c, e]) => x > a && z > b && x < a + c && z < b + e), inner = (x, z) => [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]].every(([a, b]) => within(x + a, z + b));
const interior = heights.flatMap((_, i) => inner(EXTENT.x + (i % n) * EXTENT.step, EXTENT.z + Math.floor(i / n) * EXTENT.step) ? [i] : []);
const near = { x: x0, z: z0, w: w + 1, d: d + 1, rects, interior, heights: [] };
for (let j = 0; j <= d; j++) for (let i = 0; i <= w; i++) near.heights.push(fine((inner(x0 + i, z0 + j) ? height : coarse)(x0 + i, z0 + j)));

fs.writeFileSync("dist/yard.json", JSON.stringify({
  ...EXTENT, n, heights, near,
  lot: tidy([[130, 151], [1030, 202], [972, 1000], [163, 941], [125, 880], [50, 811]].map(survey)),
  roads: roads.map((r) => ({ width: r.kind === "service" ? 11 : 26, line: tidy(r.line.map(([x, z]) => [r.kind === "service" ? x : x + CURB, z])) })),
  buildings: buildings.filter((b) => b.every(([x, z]) => Math.abs(x - 55) < 235 && Math.abs(z - 40) < 235)).map((b) => ({ points: tidy(b), base: round(Math.min(...b.map((p) => ground(...p))) - LEVEL), top: round(Math.max(...b.map((p) => ground(...p))) - LEVEL) })),
}));
