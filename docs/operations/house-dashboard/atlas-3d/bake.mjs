import fs from "node:fs";
import jpeg from "jpeg-js";
import { ground, survey, buildings, roads } from "./geo.mjs";

const STUDIO = "/mnt/black-box/docker/layout-studio";
const CELL = 3;
const MARGIN = 72;

const sheets = JSON.parse(fs.readFileSync(`${STUDIO}/floors.json`)).floors;
const marks = JSON.parse(fs.readFileSync(`${STUDIO}/marks.json`));
const card = JSON.parse(fs.readFileSync("../dashboard.json")).views[0].cards[0];
const live = Object.fromEntries((await (await fetch("https://ha.thurstons.house/api/states", { headers: { Authorization: `Bearer ${process.env.HA_TOKEN}` } })).json()).map((s) => [s.entity_id, s]));

// Inches that bring each sheet onto the main sheet's axes, from walls the floors share.
const SHIFT = { main: [0, 0], second: [159, 157], basement: [114.5, 10.7] };

// Schematic breakpoints on the 2D card -> pixels on the measured sheet, per room.
const WARP = {
  main: {
    screened_porch: [[10, 230], [274, 586], [10, 80], [27, 137]],
    main_bedroom: [[10, 180], [276, 461], [80, 220], [146, 262]],
    living_room: [[180, 350], [488, 712], [80, 220], [146, 284]],
    main_bath: [[10, 95], [277, 394], [220, 320], [268, 378]],
    main_floor_w_i_c: [[95, 180], [398, 491], [220, 320], [268, 378]],
    foyer: [[180, 250], [511, 577], [220, 500], [291, 545]],
    garage: [[10, 180], [273, 468], [320, 500], [386, 582]],
    kitchen: [[315, 390], [634, 748], [220, 410], [291, 488]],
    breakfast_nook: [[250, 390], [582, 711], [410, 500], [495, 602]],
  },
  second: {
    thurston_office: [[10, 105], [277, 406], [180, 390], [318, 600]],
    landing: [[175, 230], [478, 609], [180, 295], [288, 371]],
  },
  basement: { basement: [[10, 180, 260, 390], [231, 477, 611, 777], [95, 260, 300, 470], [168, 350, 463, 742]] },
};
// The 2D basement squares off the stair hall, so these two bulbs have no schematic equivalent.
const AT = {
  "light.basement_entryway_front_bulb": [565, 610],
  "light.basement_entryway_rear_bulb": [545, 400],
  "lock.basement_door": [736, 165],
  "lock.foyer_front_door": [525, 546],
  "cover.garage_door": [273, 484],
};
const ROOMS = {
  main: { "Screened Porch": "screened_porch", "Wood Deck": "wood_deck", "Master Bedroom": "main_bedroom", "Living Room": "living_room", "Primary Bath": "main_bath", "W.I.C.": "main_floor_w_i_c", Foyer: "foyer", Laundry: "laundry", Kitchen: "kitchen", Garage: "garage", "Hall Bath": "main_floor_hall_bath", "Breakfast Nook": "breakfast_nook" },
  second: { "Marianne Office": "yanie_office", "Linen Closet": "linen_closet", Landing: "landing", "Guest W.I.C.": "second_floor_w_i_c", "Guest Bath": "guest_bath", "Guest Bedroom": "guest_bedroom", "Thurston Office": "thurston_office", "Hall Bath": "second_floor_hall_bath" },
  basement: { "Covered Deck": "covered_deck", "Under Primary": "basement", "Under Living Room": "basement", "Under Kitchen": "basement", "Stair Hall": "basement", "Little Room": "basement" },
};
// Openings drawn as thin lines, read off the sheets: [x1, y1, x2, y2].
const WINDOWS = {
  main: [[319, 141, 391, 141], [585, 141, 658, 141], [273, 270, 273, 298], [273, 314, 273, 364], [752, 303, 752, 371], [752, 417, 752, 458], [288, 584, 317, 584], [427, 584, 457, 584], [613, 605, 678, 605]],
  second: [[561, 26, 590, 26], [670, 26, 700, 26], [254, 259, 254, 311], [254, 350, 254, 380], [254, 451, 254, 478], [770, 420, 770, 472], [322, 605, 363, 605], [504, 555, 581, 555]],
  basement: [[327, 165, 379, 165], [526, 165, 556, 165], [636, 165, 667, 165], [778, 234, 778, 286], [797, 395, 797, 447], [797, 514, 797, 566]],
};

// Double-height spaces with no floor of their own on this sheet: [x, y, w, h].
const VOIDS = { main: [], second: [[493, 29, 277, 188], [522, 376, 88, 177], [448, 494, 76, 58]], basement: [] };
// Exterior doorways, so walls close above them at full height.
const DOORS = {
  main: [[499, 546, 551, 546], [273, 403, 273, 565], [401, 141, 430, 141], [551, 141, 579, 141]],
  second: [],
  basement: [[707, 165, 766, 165]],
};
// Things that light a room without being lamps: [x, y, facing, spread] on the sheet.
const SCREENS = { main: { "media_player.living_room_living_room": ["living_room", 499, 211, 0, 150] }, second: {}, basement: {} };
const WATCHED = ["binary_sensor.front_door_contact", "binary_sensor.basement_door_contact", "binary_sensor.garage_beetle_parked", "binary_sensor.garage_tesla_parked", "sensor.nausea_charging", "sensor.nausea_battery_level", "media_player.living_room_living_room"];

const lerp = (from, to, v) => {
  let i = 0;
  while (i < from.length - 2 && v > from[i + 1]) i++;
  return to[i] + ((v - from[i]) / (from[i + 1] - from[i])) * (to[i + 1] - to[i]);
};
const round = (v) => Math.round(v * 10) / 10;

const out = { cell: CELL, floors: [], entities: {}, rooms: {} };
const blobs = [];
let offset = 0;

for (const id of ["basement", "main", "second"]) {
  const sheet = sheets.find((s) => s.id === id);
  const ipp = sheet.inchesPerPx;
  const [sx, sy] = SHIFT[id];
  const img = jpeg.decode(fs.readFileSync(`${STUDIO}/plans/${id}.jpg`), { useTArray: true });
  const { width: W, height: H } = img;
  const { x: cx, y: cy, w: cw, h: ch } = sheet.crop;
  const dark = new Uint8Array(W * H);
  for (let y = cy; y < cy + ch; y++) for (let x = cx; x < cx + cw; x++) dark[y * W + x] = img.data[(y * W + x) * 4] < 110 ? 1 : 0;
  const filter = (src, all) => {
    const dst = new Uint8Array(W * H);
    for (let y = 1; y < H - 1; y++)
      for (let x = 1; x < W - 1; x++) {
        let n = 0;
        for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) n += src[(y + j) * W + x + i];
        dst[y * W + x] = all ? +(n === 9) : +(n > 0);
      }
    return dst;
  };
  const wall = filter(filter(dark, true), false);

  const left = wall.slice();
  const walls = [];
  for (;;) {
    let best = null;
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++) {
        if (!left[y * W + x] || left[y * W + x - 1] && left[(y - 1) * W + x]) continue;
        let maxW = Infinity;
        for (let h = 0; left[(y + h) * W + x]; h++) {
          let w = 0;
          while (w < maxW && left[(y + h) * W + x + w]) w++;
          maxW = w;
          const area = w * (h + 1);
          if (!best || area > best.area) best = { x, y, w, h: h + 1, area };
        }
      }
    if (!best || best.area < 12) break;
    for (let j = 0; j < best.h; j++) left.fill(0, (best.y + j) * W + best.x, (best.y + j) * W + best.x + best.w);
    if (Math.min(best.w, best.h) >= 2) walls.push([best.x, best.y, best.w, best.h]);
  }

  const X = (px) => round(px * ipp + sx);
  const Y = (py) => round(py * ipp + sy);
  const rect = ([x, y, w, h]) => [X(x), Y(y), round(w * ipp), round(h * ipp)];

  const place = (entity, p) => {
    if (AT[entity]) return AT[entity];
    const [ax, bx, ay, by] = WARP[id][p.room];
    return [lerp(ax, bx, p.x), lerp(ay, by, p.y)];
  };
  const fixtures = [];
  for (const [entity, p] of Object.entries(card.placements)) {
    if (p.floor !== id) continue;
    for (const [n, q] of [p, ...(p.extraPoints || [])].entries()) {
      const [px, py] = place(entity, { ...p, ...q });
      fixtures.push({ entity, room: p.room, icon: p.icon, x: X(px), y: Y(py), px, py, beam: (n ? q : p).beam, fallback: p.fallbackColor, extra: n > 0 });
    }
  }
  for (const [entity, m] of Object.entries(card.matics)) {
    if (m.floor !== id) continue;
    const [room, x, y] = m.dock;
    const [px, py] = place(entity, { room, x, y });
    fixtures.push({ entity, room, x: X(px), y: Y(py), px, py });
  }

  for (const [entity, [room, px, py, angle, spread]] of Object.entries(SCREENS[id])) fixtures.push({ entity, room, x: X(px), y: Y(py), px, py, beam: { angle, spread } });

  const x0 = X(cx) - MARGIN, y0 = Y(cy) - MARGIN;
  const gw = Math.ceil((cw * ipp + 2 * MARGIN) / CELL), gh = Math.ceil((ch * ipp + 2 * MARGIN) / CELL);
  const solid = (ix, iy) => {
    const px = Math.round((ix - sx) / ipp), py = Math.round((iy - sy) / ipp);
    return px >= 0 && py >= 0 && px < W && py < H && wall[py * W + px];
  };
  const layers = [];
  const occ = new Float32Array(gw * gh);
  for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) occ[j * gw + i] = solid(x0 + (i + 0.5) * CELL, y0 + (j + 0.5) * CELL) ? 1 : 0;
  const ao = new Uint8Array(gw * gh);
  for (let j = 0; j < gh; j++)
    for (let i = 0; i < gw; i++) {
      let s = 0, t = 0;
      for (let b = -5; b <= 5; b++) for (let a = -5; a <= 5; a++) {
        const k = Math.exp(-(a * a + b * b) / 12);
        t += k;
        s += k * (occ[Math.min(gh - 1, Math.max(0, j + b)) * gw + Math.min(gw - 1, Math.max(0, i + a))]);
      }
      ao[j * gw + i] = 255 * (1 - Math.min(1, (s / t) * 1.5));
    }
  layers.push(ao);
  const jitter = [[0, 0], [5, 0], [-5, 0], [0, 5], [0, -5]];
  for (const f of fixtures.filter((f) => /^(light|media_player)\./.test(f.entity))) {
    const map = new Uint8Array(gw * gh);
    const spots = jitter.map(([a, b]) => [f.x + a, f.y + b]).filter(([a, b]) => !solid(a, b));
    if (!spots.length && f.entity.startsWith("media_player.")) for (let a = 0; a < 6.28; a += 0.4) if (!solid(f.x + 12 * Math.cos(a), f.y + 12 * Math.sin(a))) spots.push([f.x + 12 * Math.cos(a), f.y + 12 * Math.sin(a)]);
    if (!spots.length) throw new Error(`${f.entity} sits inside a wall`);
    for (let j = 0; j < gh; j++)
      for (let i = 0; i < gw; i++) {
        const tx = x0 + (i + 0.5) * CELL, ty = y0 + (j + 0.5) * CELL;
        let hit = 0;
        for (const [ox, oy] of spots) {
          const d = Math.hypot(tx - ox, ty - oy), n = Math.ceil(d / 2);
          let open = 1;
          for (let k = 1; k < n; k++) if (solid(ox + ((tx - ox) * k) / n, oy + ((ty - oy) * k) / n)) { open = 0; break; }
          hit += open;
        }
        map[j * gw + i] = (255 * hit) / spots.length;
      }
    f.layer = layers.push(map) - 1;
  }
  // Daylight: 255 outdoors, and indoors the share of sky each window sends to that spot.
  const inside = [...sheet.rooms.filter((r) => !card.floors.find((f) => f.id === id).rooms.find((q) => q.id === ROOMS[id][r.name])?.outdoor).map((r) => [r.x, r.y, r.w, r.h]), ...VOIDS[id]].map(rect);
  const panes = [];
  for (const [a, b, c, d] of WINDOWS[id]) {
    const len = Math.hypot(c - a, d - b) * ipp, n = Math.max(2, Math.round(len / 9));
    for (let k = 0; k < n; k++) panes.push({ x: X(a + ((c - a) * (k + 0.5)) / n), y: Y(b + ((d - b) * (k + 0.5)) / n), nx: a === c ? 1 : 0, ny: a === c ? 0 : 1, size: len / n / 12 });
  }
  const daylight = new Uint8Array(gw * gh);
  for (let j = 0; j < gh; j++)
    for (let i = 0; i < gw; i++) {
      const tx = x0 + (i + 0.5) * CELL, ty = y0 + (j + 0.5) * CELL;
      if (!inside.some(([x, y, w, h]) => tx > x - 4 && ty > y - 4 && tx < x + w + 4 && ty < y + h + 4)) { daylight[j * gw + i] = 255; continue; }
      let sum = 0;
      for (const p of panes) {
        const dx = (tx - p.x) / 12, dy = (ty - p.y) / 12, d = Math.hypot(dx, dy), n = Math.ceil(d * 6);
        let open = 1;
        for (let k = 2; k < n - 1; k++) if (solid(p.x + (dx * 12 * k) / n, p.y + (dy * 12 * k) / n)) { open = 0; break; }
        sum += (open * p.size * 4.5 * Math.abs(dx * p.nx + dy * p.ny)) / (d + 0.1) / (d * d + 10);
      }
      daylight[j * gw + i] = 200 * (1 - Math.exp(-sum * 1.5));
    }
  const dayLayer = layers.push(daylight) - 1;
  for (const l of layers) blobs.push(Buffer.from(l));

  const missing = sheet.rooms.filter((r) => !ROOMS[id][r.name]);
  if (missing.length) throw new Error(`Unmapped rooms: ${missing.map((r) => r.name)}`);
  out.floors.push({
    id,
    walls: walls.map(rect),
    windows: WINDOWS[id].map(([a, b, c, d]) => [X(a), Y(b), X(c), Y(d)]),
    doors: DOORS[id].map(([a, b, c, d]) => [X(a), Y(b), X(c), Y(d)]),
    voids: VOIDS[id].map(rect),
    slabs: sheet.rooms.map((r) => ({ room: ROOMS[id][r.name], rect: rect([r.x, r.y, r.w, r.h]) })),
    furniture: marks.filter((m) => m.floor === id && m.status === "existing").map((m) => ({ kind: m.kind, label: m.label || m.fixture, x: X(m.x), y: Y(m.y), w: m.w ?? 4, d: m.d ?? 4, rot: m.rot })),
    fixtures: fixtures.map(({ px, py, ...f }) => f),
    grid: { x: x0, y: y0, w: gw, h: gh, layers: layers.length, offset, day: dayLayer },
  });
  offset += gw * gh * layers.length;
  console.log(id, "walls", walls.length, "fixtures", fixtures.length, "grid", gw, gh, layers.length);
}

for (const floor of card.floors) {
  if (floor.id === "grounds") continue;
  for (const r of floor.rooms)
    out.rooms[r.id] = { floor: floor.id, name: r.name, outdoor: !!r.outdoor, lights: r.lights || [], controls: r.controls || [], vehicles: r.vehicles };
}
const wanted = new Set([...WATCHED, ...Object.keys(card.placements), ...Object.keys(card.matics)]);
for (const r of Object.values(out.rooms)) for (const c of r.controls) wanted.add(c.entity);
for (const id of wanted) {
  const s = live[id];
  if (!s) throw new Error(`No live entity ${id}`);
  out.entities[id] = { state: s.state, name: s.attributes.friendly_name, members: s.attributes.entity_id, temperature: s.attributes.current_temperature, area: s.attributes.current_area };
}
fs.mkdirSync("dist", { recursive: true });
fs.writeFileSync("model/house-before.json", JSON.stringify(out));
fs.writeFileSync("dist/light.bin", Buffer.concat(blobs));
console.log("light.bin", offset, "bytes");

// Main floor elevation: the garage apron sits half a foot below it.
const LEVEL = 1053.6;
const EXTENT = { x: -185, z: -200, size: 480, step: 6 };
const n = EXTENT.size / EXTENT.step + 1;
const tidy = (pts) => pts.map((p) => p.map(round));
const heights = [];
for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) heights.push(round(ground(EXTENT.x + i * EXTENT.step, EXTENT.z + j * EXTENT.step) - LEVEL));
fs.writeFileSync("dist/yard.json", JSON.stringify({
  ...EXTENT, n, heights,
  lot: tidy([[130, 151], [1030, 202], [972, 1000], [163, 941], [125, 880], [50, 811]].map(survey)),
  paved: [
    [[617, 712], [743, 712], [735, 810], [727, 960], [752, 1085], [580, 1070], [612, 960], [617, 810]],
    [[735, 775], [790, 720], [815, 650], [810, 580], [775, 545], [800, 520], [838, 570], [842, 650], [820, 740], [770, 790], [737, 812]],
    [[617, 785], [540, 770], [426, 726], [426, 762], [540, 805], [617, 810]],
    [[70, 300], [40, 900], [-10, 880], [-5, 640], [30, 480]],
  ].map((p) => tidy(p.map(survey))),
  porch: tidy([[727, 493], [808, 493], [772, 545], [755, 563], [727, 563]].map(survey)),
  roads: roads.map((r) => ({ width: r.kind === "service" ? 11 : 26, line: tidy(r.line) })),
  buildings: buildings.filter((b) => b.every(([x, z]) => Math.abs(x - 55) < 235 && Math.abs(z - 40) < 235)).map((b) => ({ points: tidy(b), base: round(Math.min(...b.map((p) => ground(...p))) - LEVEL), top: round(Math.max(...b.map((p) => ground(...p))) - LEVEL) })),
}));
