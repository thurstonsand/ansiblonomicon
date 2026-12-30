// The rooms from where Thurston's night photos of Dec 28 were taken, with only the photographed light on: ONLY=tree,porch PORT=... node capture/shot.mjs OUT ./match.mjs
const RGB = (x, y) => { const Y = 1, X = (x / y) * Y, Z = ((1 - x - y) / y) * Y, l = [3.2406 * X - 1.5372 * Y - 0.4986 * Z, -0.9689 * X + 1.8758 * Y + 0.0415 * Z, 0.0557 * X - 0.204 * Y + 1.057 * Z].map((v) => Math.max(0, v)), m = Math.max(...l); return l.map((v) => { v /= m; return Math.round(255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055)); }); };
const PENSIVE = [[0.4575, 0.4031], [0.518, 0.41], [0.5182, 0.3734], [0.5393, 0.3518], [0.242, 0.1755]].map((p) => RGB(...p)), WASH = [[0.1753, 0.0585], [0.38, 0.18], [0.5894, 0.2587], [0.43, 0.18], [0.2675, 0.1029]].map((p) => RGB(...p)), WHITE = Array(5).fill(RGB(0.3691, 0.3719));
export const VIEWS = {
  tree: ["main", "breakfast_nook", [[826, 60, 648], [834, 47, 745], 67.3], "christmas_tree_lights", WHITE, 900, 1200],
  porch: ["main", "screened_porch", [[703, 64, 152], [600, 38, 84], 53], "string_lights", PENSIVE],
  "wash-left": ["second", "thurston_office", [[466, 160, 655], [425, 142, 750], 53], "wall_wash_left", WASH],
  "wash-right": ["second", "thurston_office", [[487, 160, 672], [530, 142, 750], 53], "wall_wash_right", WASH],
  panel: ["main", "kitchen", [[850, 60, 470], [905, 60, 560], 53], "kitchen_ceiling_light"],
  pendants: ["main", "kitchen", [[850, 60, 600], [905, 62, 510], 53], "kitchen_pendants"],
  door: ["main", "front_yard", [[679, 58, 815], [679, 48, 709], 53], "front_door_lanterns"],
  opener: ["main", "garage", [[606, 58, 676], [511, 35.6, 654], 55], "garage_opener_light"],
  bulbs: ["main", "garage", [[606, 58, 676], [511, 44, 654], 55], "garage_bare_bulbs"],
};
export default async ({ open, shot, run, settle }) => {
  for (const n of (process.env.ONLY ?? Object.keys(VIEWS).join()).split(",")) {
    const [view, room, stand, lit, segments, w = 1200, h = 900] = VIEWS[n];
    await open(`still=1&view=${view}&room=${room}&hour=22.4&date=12-28`, w, h);
    await run(`for (const k in atlas.states) if (k.startsWith("light.")) { const s = atlas.states[k]; s.state = k.endsWith(${JSON.stringify(lit)}) ? "on" : "off"; if (s.state === "on") { s.brightness = 255; s.scene = undefined; const seg = ${JSON.stringify(segments ?? null)}; if (seg) { s.segments = seg; s.rgb = seg[0]; } } } for (const q of ["#panel", "#top", "#tools", "#tags", "#nav"]) document.querySelector(q).style.visibility = "hidden"; atlas.refresh()`);
    await settle(); await run(`atlas.stand(${stand.map((s) => JSON.stringify(s))})`); await settle(); await shot(n);
  }
};
