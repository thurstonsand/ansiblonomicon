// Turns what the bakes leave in dist/ROOM/ and dist/pets/ into what the page fetches, in dist/packed/: meshes already merged and laid out for the graphics card, one file for each layer of light, and rooms.json, which names them all.
// Names come from the contents, so a browser may keep a file for good, and a rerun only packs what changed. Run it after every bake and after patch-house.mjs.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import { promisify } from "node:util";
import zlib from "node:zlib";
import { MeshoptEncoder } from "meshoptimizer";
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { hinged, paint } from "./house.js";

globalThis.self = globalThis; // GLTFLoader looks for it
await MeshoptEncoder.ready;
const OUT = "dist/packed", brotli = promisify(zlib.brotliCompress), used = new Set(["rooms.json"]);
fs.mkdirSync(OUT, { recursive: true });
/** Writes a file under a name made from its contents, and returns the name. Pictures are packed already; anything else is stored as Brotli and served as such. */
async function put(bytes, ext) {
  const name = `${createHash("sha256").update(bytes).digest("hex").slice(0, 12)}.${ext}`, packed = ext === "webp", file = `${OUT}/${name}${packed ? "" : ".br"}`;
  used.add(file.slice(OUT.length + 1));
  if (!fs.existsSync(file)) fs.writeFileSync(file, packed ? bytes : await brotli(bytes, { params: { [zlib.constants.BROTLI_PARAM_SIZE_HINT]: bytes.length } }));
  return name;
}
const bytes = (a) => new Uint8Array(a.buffer, a.byteOffset, a.byteLength);

// ---- meshes
// How each modeled surface answers light: planks or plain, how sharp its highlight is, and how strong.
// 2 is the living room rug, whose arches were measured off the scan; 3 spalted maple; 4 the backlit canvas and 4.5 its frame; 5 a faded rug; 6 cowhide; 7 quilting; 8 where the ceiling is cut away, drawn like the tops of the walls; 9 marble-look floor tile; 10 fluted wood-look wall tile in tall panels and 11 in short courses; 12 penny tile; 13 woven cane, open between its strands; 14 the main closet's drilled shelf panels and 14.3 the litter closet's; 15 the laundry's slate-look floor tile; 16 long fur, light and dark in patches; 17 the powder room's granite; 18 a plaid towel; 19 what glows on its own; 20 the kitchen's veined stone, 21 its glazed wall tile and 22 the oak under its bar, its grain upright; 23 the porch's lap siding, 24 the stained boards over it, which show only from below, as does 24.4, what lines its skylights, 25 its woven outdoor carpet and 26 the grooves turned into its spinning chair; 27 the open deck's boards and 28 its rails and chairs, whose grain runs along each rail for 1, along z for 2 and upright for 3; all of these get wet and gather snow; 29 the eaves over it, which fade when seen from above and are drawn like cut walls for 2, and 30 their vents.
// 33 is polished: paint, chrome and lamp glass that show the room in them, its second number how much of it, in hundredths, seen square on; 34 the garage's flecked epoxy.
// 0.25 is a wall's single face, which is not drawn from behind: when its wall is lowered, the room shows through, and a vault modeled the same way shows only from under it, as does the plate of the bath's chandelier, so its crystals can be seen from above; 0.27 marks a pier, or anything standing off a wall, that goes down with the wall on the low-x side, as 4.5 does with the one on the high-z side; 0.24 is a ceiling that goes with the walls on the high sides, which it springs from. A material named after another and a wall, like "trim, north", looks like that one and goes down with that wall wherever it stands: 0.27, 0.277, 0.284 and 0.291 for south, north, west and east, or 8.1 to 8.4 for what is cut away; tile adds 0.1 to 0.4 instead, and tile, like a wall, is not drawn from behind. 0.255 is a face up in a ceiling, which nothing above it sees.
// 40 is open ground, drawn by yard.js wherever it is; 41 concrete, its second number 1 for bare pebbles and 2 for a broomed face; 42 and 43 painted wood out of doors and 44 raw pine; 45 anything plain that stands out in the yard; 46 the house's upright siding and 47 the shingles round its door. From 40 up, all of it gets wet and gathers snow, and 40, 41, 44 and 45 stay when a room opens.
const FINISH = { earth: [40, 1, 0], "drive old": [41, 1, 0], "drive new": [41, 2, 0], walk: [41, 1, 0], "walk pale": [41, 2, 0], crack: [45, 1, 0], void: [45, 1, 0], "door frame": [0, 50, 0.3], brick: [45, 1, 0], "mail black": [45, 40, 0.3], "mail red": [45, 1, 0], "porch boards": [42, 1, 0], "porch timber": [43, 1, 0], "stair timber": [43, 1, 0], "fence pine": [44, 1, 0], "gate iron": [45, 40, 0.2], cladding: [46, 1, 0], shingles: [47, 1, 0], "carriage door": [0, 24, 0.12], strap: [0, 40, 0.3], planter: [0, 30, 0.2], slat: [0, 34, 0.2], "lantern black": [0, 50, 0.4], bulb: [0, 60, 0.4], bell: [0, 50, 0.3], gutter: [0, 30, 0.15], decking: [27, 1, 0], railing: [28, 1, 0], driftwood: [28, 3, 0], "driftwood brown": [28, 2, 0], "driftwood grey": [28, 2, 0], eave: [29, 1, 0], "eave cut": [29, 2, 0], vent: [30, 1, 0], pearl: [33, 5, 0], candy: [33, 5, 0], jet: [33, 5, 0], brightwork: [33, 60, 0], "car bowl": [33, 45, 0], "lamp housing": [33, 6, 0], "car beam": [33, 55, 0], alloy: [33, 26, 0], turbine: [33, 5, 0], ruby: [33, 6, 0], "amber lens": [33, 5, 0], "charger silver": [33, 12, 0], "dahon green": [33, 5, 0], epoxy: [34, 40, 0.3], "brown lid": [0, 24, 0.12], "dark bin": [0, 24, 0.12], oled: [19, 1, 0], stainless: [0, 26, 0.5], aluminum: [0, 40, 0.5], galvanized: [0, 30, 0.4], kenmore: [0, 40, 0.25], ubbi: [0, 40, 0.25], "liftmaster red": [0, 40, 0.3], "door steel": [0, 24, 0.12], "helmet mint": [0, 60, 0.35], resin: [0, 20, 0.12], tire: [0, 12, 0.08], siding: [23, 1, 0], stained: [24, 30, 0.15], batten: [24.4, 24, 0.1], whitewash: [24.4, 24, 0.1], carpet: [25, 1, 0], plum: [26, 14, 0.55], taupe: [0, 24, 0.06], acacia: [0, 34, 0.2], "acacia light": [0, 34, 0.2], "acacia dark": [0, 34, 0.2], wall: [0.25, 1, 0], vault: [0.25, 1, 0], canopy: [0.25, 45, 0.9], barrel: [0.24, 1, 0], tread: [0, 40, 0.35], cap: [0, 40, 0.35], iron: [0, 40, 0.3], gilt: [0, 45, 0.6], cobalt: [0, 40, 0.35], lime: [0, 40, 0.35], azure: [0, 40, 0.3], forest: [0, 40, 0.3], rim: [0, 90, 0.7], bamboo: [0, 34, 0.25], screen: [0, 120, 0.7], puffer: [0, 30, 0.2], oyster: [0, 40, 0.3], pier: [0.27, 1, 0], "pier trim": [0.27, 1, 0], rug: [2, 1, 0], canvas: [4, 1, 0], frame: [4.5, 30, 0.2], haze: [5, 1, 0], hide: [6, 14, 0.12], quilt: [7, 1, 0], cut: [8, 1, 0], marble: [9, 60, 0.45], ribs: [10, 18, 0.12], courses: [11, 24, 0.18], penny: [12, 40, 0.2], cane: [13, 20, 0.15], drilled: [14, 24, 0.12], pinned: [14.3, 24, 0.12], "blue glow": [19, 1, 0], brownstone: [20, 60, 0.4], zellige: [21, 60, 0.4], "oak slat": [22, 24, 0.12], aloft: [0.255, 1, 0], canted: [0.255, 1, 0], joinery: [0, 30, 0.12], jade: [0, 90, 0.5], enamel: [0, 80, 0.4], honey: [0, 45, 0.8], "blue litter": [19, 1, 0], slate: [15, 40, 0.15], fur: [16, 1, 0], sack: [16, 1, 0], granite: [17, 70, 0.4], plaid: [18, 1, 0], holder: [0.27, 50, 0.4], roll: [0.27, 1, 0], sconce: [4.5, 50, 0.4], beaded: [4.5, 50, 0.4], frost: [4.5, 40, 0.3], glazing: [4.5, 1, 0], melamine: [0, 24, 0.12], bronze: [0, 50, 0.4], porcelain: [0, 90, 0.5], gold: [0, 45, 0.9], smoked: [0, 120, 0.7], chrome: [0, 70, 1.4], maple: [3, 40, 0.25], teak: [0, 30, 0.25], smoke: [0, 90, 0.4], leather: [0, 24, 0.3], walnut: [0, 34, 0.3], bench: [0, 34, 0.25], floor: [1, 46, 0.5], wood: [0, 34, 0.3], metal: [0, 60, 0.5], steel: [0, 60, 0.6], dark: [0, 90, 0.35] };
const HUNG = ["south", "north", "west", "east"];
const finishOf = (name) => { const [like, wall] = name.split(", "), [kind, sharp, strong] = FINISH[like] ?? [0, 1, 0]; return [wall ? (kind > 19.5 ? kind + 0.1 * (HUNG.indexOf(wall) + 1) : kind === 8 ? 8.1 + 0.1 * HUNG.indexOf(wall) : 0.27 + 0.007 * HUNG.indexOf(wall)) : kind, sharp, strong]; };

/** Which of the page's ways of drawing glass each of these takes. */
const LOOK = { netting: 2, scrim: 2, wire: 3, shutters: 4, reflective: 5, leaded: 6 };
const CAR = ["tint", "car dusk", "car lens"];
// How each kind of glass looks: how much of it shows when seen square on. 2 marks a stained-glass window, which is drawn from its picture. Netting is a window screen's; scrim is the same where the room behind it draws it too, and is left out of floor views, and glazed is a window seen from the bright side. Glass goes down with a wall it is named after, like any other piece.
const GLASS = { wire: 0.10, shutters: 1, reflective: 1, leaded: 1, tint: 0.32, "car dusk": 0.86, "car lens": 0.1, netting: 0.34, scrim: 0.34, glazed: 0.42, pane: 0.1, globe: 0.18, lantern: 0.18, crystal: 0.42, stain: 2 };
const FLOORS = ["floor", "marble", "slate", "carpet", "epoxy", "decking"].map((name) => FINISH[name][0]);
/** The floor a room covers, given in four-sided pieces, in six-inch squares. Each corner lists the nearest open floor on four sides of it, by place in the light map and weight. */
const bareFloor = ({ surface, light }, floor, layers, sunk) => {
  const { position, normal, uv, tint, gloss } = surface.attributes, index = surface.index.array, { data, width } = light.image, open = [];
  const traced = [...layers].filter(([id]) => id !== "sky").map(([, l]) => l), read = (u, v) => { const texel = Math.min(width - 1, Math.floor(v * width)) * width + Math.min(width - 1, Math.floor(u * width)); return traced.map(({ index, scale }) => (data[index * width * width + texel] / 255) ** 2 * scale); };
  for (let t = 0; t < index.length; t += 3) {
    const [a, b, c] = index.subarray(t, t + 3);
    if (!FLOORS.includes(gloss.getX(a)) || normal.getY(a) < 0.95 || Math.abs(position.getY(a) + sunk) > 0.04) continue;
    const [ax, az, bx, bz, cx, cz] = [a, b, c].flatMap((i) => [position.getX(i), position.getZ(i)]), whole = (bx - ax) * (cz - az) - (cx - ax) * (bz - az), step = 1 / 3;
    if (!whole) continue;
    for (let x = Math.ceil(Math.min(ax, bx, cx) / step) * step; x <= Math.max(ax, bx, cx); x += step) for (let z = Math.ceil(Math.min(az, bz, cz) / step) * step; z <= Math.max(az, bz, cz); z += step) {
      const q = ((x - ax) * (cz - az) - (cx - ax) * (z - az)) / whole, r = ((bx - ax) * (z - az) - (x - ax) * (bz - az)) / whole;
      if (q < 0 || r < 0 || q + r > 1) continue;
      const at = [uv.getX(a), uv.getY(a)].map((from, k) => from + q * (uv.getComponent(b, k) - from) + r * (uv.getComponent(c, k) - from));
      open.push({ x, z, at, a, seen: read(...at) });
    }
  }
  const most = traced.map((_, k) => open.map((o) => o.seen[k]).sort((a, b) => a - b)[Math.floor(open.length * 0.9)]), lamps = traced.map((_, k) => k).filter((k) => k && most[k] > 0.03);
  // open to the room above, and not in a shadow some lamp casts: half as bright as the floor within a yard of it
  const lit = open.filter((o) => o.seen[0] > 0.85 * most[0]).filter((o, _, clear) => lamps.every((k) => !clear.some((p) => p.seen[k] * 0.5 > o.seen[k] && (p.x - o.x) ** 2 + (p.z - o.z) ** 2 < 9)));
  if (!lit.length) throw new Error("a modeled room has no open floor");
  const parts = floor.map((points) => {
    const [a, b, c, d] = points.map(([x, z]) => new THREE.Vector2(x / 12, z / 12)), long = (p, q, r, s) => Math.ceil(2 * Math.max(p.distanceTo(q), r.distanceTo(s))), g = new THREE.PlaneGeometry(1, 1, long(a, b, d, c), long(a, d, b, c)).rotateX(-Math.PI / 2).translate(0.5, 0, 0.5), at = g.attributes.position, n = at.count, near = new THREE.Vector2(), far = new THREE.Vector2();
    for (let i = 0; i < n; i++) { const [u, v] = [at.getX(i), at.getZ(i)]; near.lerpVectors(a, b, u).lerp(far.lerpVectors(d, c, u), v); at.setXYZ(i, near.x, -sunk, near.y); }
    const lists = { near: [4, []], far: [4, []], share: [4, []], tint: [3, []], gloss: [3, []] };
    for (let i = 0; i < n; i++) {
      const x = g.attributes.position.getX(i), z = g.attributes.position.getZ(i), sides = Array(4).fill({ away: 1e6, of: lit[0] });
      for (const of of lit) { const dx = of.x - x, dz = of.z - z, side = (dx + dz > 0) * 2 + (dx - dz > 0), away = dx * dx + dz * dz; if (away < sides[side].away) sides[side] = { away, of }; }
      const shares = sides.map(({ away }) => 1 / (away + 0.05)), all = shares.reduce((a, b) => a + b), { a } = sides.reduce((a, b) => (b.away < a.away ? b : a)).of;
      lists.near[1].push(...sides[0].of.at, ...sides[1].of.at);
      lists.far[1].push(...sides[2].of.at, ...sides[3].of.at);
      lists.share[1].push(...shares.map((v) => v / all));
      for (const [name, from] of [["tint", tint], ["gloss", gloss]]) lists[name][1].push(from.getX(a), from.getY(a), from.getZ(a));
    }
    for (const [name, [size, list]] of Object.entries(lists)) g.setAttribute(name, new THREE.Float32BufferAttribute(list, size));
    return g;
  });
  return mergeGeometries(parts);
};

/** The place in the light map of the surface found at a spot, in plan inches, that faces `way`. */
function probe(surfaces, [x, y, z, ...way]) {
  let best = { off: Infinity };
  const at = new THREE.Vector3(x, y, z).divideScalar(12), face = new THREE.Vector3(...way), tri = new THREE.Triangle(), near = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Vector3();
  for (const g of surfaces) {
    const { position, uv } = g.attributes, index = g.index.array;
    for (let t = 0; t < index.length; t += 3) {
      const [a, b, c] = index.subarray(t, t + 3);
      tri.setFromAttributeAndIndices(position, a, b, c);
      if (tri.closestPointToPoint(at, near).distanceToSquared(at) >= best.off || tri.getNormal(n).dot(face) < 0.9 || !tri.getBarycoord(near, q)) continue;
      best = { off: near.distanceToSquared(at), uv: new THREE.Vector2(...[0, 1].map((k) => q.x * uv.getComponent(a, k) + q.y * uv.getComponent(b, k) + q.z * uv.getComponent(c, k))) };
    }
  }
  return best.uv;
}

const REACH = 2.5; // feet
/** What light there is round a pet, read off the traced light of the furniture beside it. For each layer: how much arrives whichever way a surface faces, and how that leans along x, y and z. */
function surroundings({ surface, light, shares }, box) {
  const { position, normal, uv } = surface.attributes, { index } = surface, size = light.image.width, layers = light.image.depth, zones = shares.image;
  const m = new THREE.Matrix4().set(...Array(16).fill(0)), sums = Array.from({ length: layers }, () => [0, 0, 0, 0]), split = Array.from({ length: zones.depth }, () => [0, 0, 0, 0]);
  const taps = Array.from({ length: 6 }, () => new THREE.Vector3()), best = Array(6).fill(0), corner = [0, 1, 2].map(() => new THREE.Vector3()), face = new THREE.Triangle(...corner), hull = new THREE.Box3(), near = box.clone().expandByScalar(REACH);
  const p = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Vector2(), at = new THREE.Vector3();
  let total = 0;
  for (let i = 0, end = index ? index.count : position.count; i < end; i += 3) {
    const ids = [0, 1, 2].map((k) => (index ? index.getX(i + k) : i + k));
    corner.forEach((c, k) => c.fromBufferAttribute(position, ids[k]));
    if (!hull.setFromPoints(corner).intersectsBox(near)) continue;
    const long = Math.max(corner[0].distanceTo(corner[1]), corner[1].distanceTo(corner[2]), corner[2].distanceTo(corner[0])), cuts = Math.min(24, Math.ceil(long / 0.35)), area = face.getArea() / cuts ** 2;
    for (let a = 0; a < cuts; a++) for (let b = 0; a + b < cuts; b++) {
      at.set((a + 1 / 3) / cuts, (b + 1 / 3) / cuts, 0).setZ(1 - at.x - at.y);
      p.set(0, 0, 0); n.set(0, 0, 0); q.set(0, 0);
      ids.forEach((id, k) => { const w = at.getComponent(k); p.addScaledVector(corner[k], w); n.x += w * normal.getX(id); n.y += w * normal.getY(id); n.z += w * normal.getZ(id); q.x += w * uv.getX(id); q.y += w * uv.getY(id); });
      const far = box.distanceToPoint(p);
      if (far > REACH) continue;
      n.normalize();
      const w = (area * (1 - far / REACH)) / (far * far + 0.1), row = [1, n.x, n.y, n.z], cell = (s) => Math.min(s - 1, Math.floor(q.y * s)) * s + Math.min(s - 1, Math.floor(q.x * s));
      for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) m.elements[r * 4 + c] += w * row[r] * row[c];
      const here = cell(size);
      for (let l = 0; l < layers; l++) { const v = w * (light.image.data[l * size * size + here] / 255) ** 2; for (let k = 0; k < 4; k++) sums[l][k] += v * row[k]; }
      const zone = cell(zones.width);
      for (let z = 0; z < zones.depth; z++) for (let k = 0; k < 4; k++) split[z][k] += (w * zones.data[(z * zones.width * zones.width + zone) * 4 + k]) / 255;
      total += w;
      for (let s = 0; s < 6; s++) { const good = w * Math.max(0, (s % 2 ? -1 : 1) * row[1 + (s >> 1)]) ** 4; if (good > best[s]) { best[s] = good; taps[s].set(q.x, q.y, 1); } }
    }
  }
  for (let k = 1; k < 4; k++) m.elements[k * 5] += 0.05 * total; // where nothing faces some way, assume no lean
  m.invert();
  const solve = (v) => { const r = new THREE.Vector4(...v).applyMatrix4(m); return [r.x, r.y, r.z, r.w]; };
  return { taps, layers: sums.map(solve), split: split.map((s) => { const parts = s.map((v) => v / total); return [...parts, Math.max(0, 1 - parts.reduce((a, b) => a + b))]; }) };
}

/** One attribute laid out for the graphics card: a 4-byte-aligned array, and how to read it. Positions travel as 16 bits across the piece they belong to, a hundredth of an inch in the largest room, and are unfolded on arrival. */
function layout(name, attribute, plain) {
  const { count, itemSize: size } = attribute, read = Float32Array.from({ length: count * size }, (_, i) => attribute.getComponent(Math.floor(i / size), i % size)), inside = read.every((v) => v >= 0 && v <= 1);
  const spread = (make, wide, scale) => { const out = new make(count * wide); for (let i = 0; i < count; i++) for (let k = 0; k < size; k++) out[i * wide + k] = scale(read[i * size + k], k); return out; };
  if (name === "position") {
    const low = [0, 1, 2].map((k) => { let v = Infinity; for (let i = k; i < read.length; i += 3) v = Math.min(v, read[i]); return v; }), step = Math.max(...[0, 1, 2].map((k) => { let v = -Infinity; for (let i = k; i < read.length; i += 3) v = Math.max(v, read[i]); return v - low[k]; })) / 65535 || 1;
    return { data: spread(Uint16Array, 4, (v, k) => Math.round((v - low[k]) / step)), wide: 4, type: "place", low, step };
  }
  if (plain && name !== "walls") return { data: read, wide: size, type: "f32" }; // the page merges these with shapes of its own
  if (name === "normal") return { data: spread(Int16Array, 4, (v) => Math.round(v * 4095) * 8), wide: 4, type: "i16" };
  if (name === "walls") return { data: spread(Uint8Array, 4, (v) => v), wide: 4, type: "u8" };
  if (name === "gloss") return { data: spread(Uint16Array, 4, (v) => THREE.DataUtils.toHalfFloat(v)), wide: 4, type: "f16" };
  if (["uv", "tint", "color", "near", "far", "share"].includes(name) && inside) { const wide = size + (size % 2); return { data: spread(Uint16Array, wide, (v) => Math.round(v * 65535)), wide, type: "u16" }; }
  return { data: read, wide: size, type: "f32" };
}
/** Geometries by name as one file: a header, then each array in meshoptimizer's coding. `loose` ones may be reordered to draw and pack better; in the others, see-through ones, the order is what shows in front. */
function pack(geometries) {
  const parts = [], blocks = []; let at = 0;
  const add = (data, count, stride, mode) => { const block = MeshoptEncoder.encodeGltfBuffer(bytes(data), count, stride, mode); blocks.push(block); const from = at; at += block.length; return { from, length: block.length, count, stride, mode }; };
  for (const [name, g] of Object.entries(geometries)) {
    if (!g.attributes.position) { parts.push({ name, attributes: [] }); continue; }
    g.computeBoundingSphere(); g.computeBoundingBox();
    let index = g.index ? Uint32Array.from(g.index.array) : Uint32Array.from({ length: g.attributes.position.count }, (_, i) => i), order;
    const count = g.attributes.position.count, plain = /^(loose|shade) /.test(name), attributes = Object.entries(g.attributes).map(([name, a]) => ({ name, size: a.itemSize, ...layout(name, a, plain) }));
    // corners that came out identical are drawn once
    const seen = new Map(), same = new Uint32Array(count), views = attributes.map(({ data, wide }) => [bytes(data), wide * data.BYTES_PER_ELEMENT]); let unique = 0; const keep = [];
    for (let i = 0; i < count; i++) { let key = ""; for (const [b, w] of views) for (let k = 0; k < w; k += 2) key += String.fromCharCode(b[i * w + k] | (b[i * w + k + 1] << 8)); let to = seen.get(key); if (to === undefined) { seen.set(key, (to = unique++)); keep.push(i); } same[i] = to; }
    index = index.map((i) => same[i]);
    const solid = name === "surface" || name.startsWith("body");
    if (solid) order = MeshoptEncoder.reorderMesh(index, true, true);
    const total = order ? order[1] : unique;
    parts.push({
      name, paper: g.userData.paper, sphere: [...g.boundingSphere.center.toArray(), g.boundingSphere.radius], box: [g.boundingBox.min.toArray(), g.boundingBox.max.toArray()], index: add(index, index.length, 4, solid ? "TRIANGLES" : "INDICES"),
      attributes: attributes.map(({ name, size, data, wide, type, low, step }) => {
        const out = new data.constructor(total * wide);
        for (let i = 0; i < unique; i++) { const to = order ? order[0][i] : i; if (to !== 0xffffffff) out.set(data.subarray(keep[i] * wide, (keep[i] + 1) * wide), to * wide); }
        return { name, size, type, low, step, ...add(out, total, wide * data.BYTES_PER_ELEMENT, "ATTRIBUTES") };
      }),
    });
  }
  const head = Buffer.from(JSON.stringify(parts)), length = Buffer.alloc(4);
  length.writeUInt32LE(head.length);
  return Buffer.concat([length, head, ...blocks]);
}
const load = async (file) => { const b = fs.readFileSync(file); return new GLTFLoader().parseAsync(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength), ""); };

/** A baked room's file as the pieces the page draws. */
async function pieces(file) {
  const gltf = await load(file);
  gltf.scene.updateMatrixWorld(true);
  const surfaces = [], panes = [], shades = {}, loose = {}, moves = {};
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const geometry = o.geometry.applyMatrix4(o.matrixWorld).scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048), glow = [o, o.parent].find((p) => p.name.startsWith("glow")), own = [o.parent, o].find((p) => /^(matic|leaf)/.test(p.name))?.name.replace(/\d{3}$/, "");
    if (own) (loose[own] ??= []).push(own.startsWith("leaf") ? hinged(paint(geometry, o.material.color, "wall")) : paint(geometry, o.material.color));
    else if (glow) (shades[glow.name.replace(/\d{3}$/, "")] ??= []).push(geometry);
    else {
      const n = geometry.attributes.position.count, { r, g, b } = o.material.color, [like, wall] = o.material.name.split(", "), glass = GLASS[like];
      for (const [name, v] of [["tint", [r, g, b]], ["gloss", glass ? [glass, wall ? -1 - HUNG.indexOf(wall) : +(like === "crystal"), CAR.includes(like) ? -1 : LOOK[like] ?? +(like === "lantern")] : finishOf(o.material.name)]]) geometry.setAttribute(name, new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => v[i % 3]), 3));
      const mover = [o.parent, o].map((p) => /^move(glass)?_(.+?)(_\d+)?$/.exec(p.name)).find(Boolean);
      if (mover) (moves[mover[2]] ??= { surface: [], panes: [] })[mover[1] ? "panes" : "surface"].push(geometry);
      else if (o.material.name === "stain") panes.unshift(geometry); // glass writes no depth, so the opaque window goes first or it would cover the crystals in front of it
      else (glass ? panes : surfaces).push(geometry);
    }
  });
  for (const [key, parts] of Object.entries(shades)) {
    const paper = parts.every((g) => g.attributes.color);
    for (const g of parts) for (const name of Object.keys(g.attributes)) if (!["position", "normal", ...(paper ? ["color"] : [])].includes(name)) g.deleteAttribute(name);
    shades[key] = Object.assign(mergeGeometries(parts), { userData: { paper } });
  }
  const clear = (panes) => (panes.length ? mergeGeometries(panes.map((g) => { for (const name of Object.keys(g.attributes)) if (!["position", "normal", "tint", "gloss"].includes(name)) g.deleteAttribute(name); return g; })) : new THREE.BufferGeometry());
  return { surface: mergeGeometries(surfaces), panes: clear(panes), moves: Object.fromEntries(Object.entries(moves).map(([key, of]) => [key, { surface: mergeGeometries(of.surface), panes: clear(of.panes) }])), loose: Object.fromEntries(Object.entries(loose).map(([name, parts]) => [name, mergeGeometries(parts)])), shades };
}
const named = (kind, of) => Object.fromEntries(Object.entries(of).map(([name, g]) => [`${kind} ${name}`, g]));

// ---- light
/** A light map's layers, as the bake wrote them: `depth` pictures `size` across, each row stored as its difference from the one above. */
const stack = (file, size, depth, channels) => { const data = new Uint8Array(fs.readFileSync(file)), row = size * channels; if (data.length !== row * size * depth) throw new Error(`${file} is not ${depth} layers of ${size}`); for (let i = row; i < data.length; i++) data[i] += data[i - row]; return data; };
/** Each layer as a file of its own, so a page fetches only the lamps that are lit. */
const split = (data, size, depth, channels) => Promise.all(Array.from({ length: depth }, (_, l) => {
  const row = size * channels, from = l * row * size, out = data.slice(from, from + row * size);
  for (let i = out.length - 1; i >= row; i--) out[i] -= out[i - row];
  return put(out, "light");
}));

// ---- everything
const house = JSON.parse(fs.readFileSync("dist/house.json")), haunts = JSON.parse(fs.readFileSync("dist/pets/pets.json")), rooms = {}, pets = {}, coats = {};
const posed = {};
for (const name of Object.keys(haunts)) {
  pets[name] = {};
  for (const [version, file] of [["far", `${name}.far`], ["full", name]]) {
    const { scene } = await load(`dist/pets/${file}.glb`), part = (kind) => scene.getObjectByName(`${kind}-${name}`).geometry.scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048), body = part("pet");
    pets[name][version] = await put(pack({ body, shade: part("shade") }), "mesh");
    posed[name] = new THREE.Box3().setFromBufferAttribute(body.attributes.position);
  }
}
for (const who of new Set(Object.keys(haunts).map((n) => n.split("-")[0]))) {
  const picture = (name) => put(fs.readFileSync(name), "webp"), small = (name) => { const to = `dist/pets/${name}.small.webp`; execFileSync("tools/bpy/bin/python", ["-c", "import sys; from PIL import Image; i = Image.open(sys.argv[1]); i.resize((1024, 1024), Image.BOX).save(sys.argv[2], quality=92, method=6)", `dist/pets/${name}.webp`, to]); return picture(to); };
  coats[who] = { full: [await picture(`dist/pets/${who}.webp`), await picture(`dist/pets/${who}-relief.webp`)], far: [await small(who), await small(`${who}-relief`)] };
}
await Promise.all(Object.keys(house.modeled).map(async (id) => {
  const meta = JSON.parse(fs.readFileSync(`dist/${id}/room.json`)), home = house.rooms[id].within ?? id, depth = meta.layers.length, zones = meta.layers.filter((l) => l.zones).length, versions = {}, near = {};
  for (const [version, size, zoned] of [["far", meta.far, meta.far], ["full", meta.size, meta.size / 2]]) {
    const parts = await pieces(`dist/${id}/${version}.glb`), light = stack(`dist/${id}/${version}.light`, size, depth, 1), shares = stack(`dist/${id}/${version}.zones`, zoned, Math.max(1, zones), 4), bare = {};
    if (version === "far" && id === home && !meta.grounds) bare.bare = bareFloor({ ...parts, light: { image: { data: light, width: size } } }, house.floors.flatMap((f) => f.decks?.find((d) => d.room === home)?.parts ?? f.slabs.filter((s) => (house.rooms[s.room].within ?? s.room) === home).map(({ rect: [x, z, w, d] }) => [[x - 3.5, z - 3.5], [x + w + 3.5, z - 3.5], [x + w + 3.5, z + d + 3.5], [x - 3.5, z + d + 3.5]])), new Map(meta.layers.map((l, index) => [l.id, { index, scale: l.scale }])), (meta.sunk ?? 0) / 12);
    for (const [name, room] of Object.entries(haunts)) if (room === id) (near[name] ??= {})[version] = surroundings({ surface: parts.surface, light: { image: { data: light, width: size, depth } }, shares: { image: { data: shares, width: zoned, depth: Math.max(1, zones) } } }, posed[name]);
    const probes = meta.motion?.probes?.map((p) => probe([parts.surface, ...Object.values(parts.moves).map((m) => m.surface)], p).toArray());
    const moves = Object.fromEntries(Object.entries(parts.moves).flatMap(([name, m]) => [[`move ${name}`, m.surface], [`glass ${name}`, m.panes]]));
    versions[version] = { size, zoned, probes, mesh: await put(pack({ surface: parts.surface, panes: parts.panes, ...moves, ...named("loose", parts.loose), ...named("shade", parts.shades), ...bare }), "mesh"), layers: await split(light, size, depth, 1), zones: zones ? await split(shares, zoned, zones, 4) : [] };
  }
  const suns = async (grid) => grid && { ...grid, at: await Promise.all(grid.at.map(async ({ file, ...at }) => ({ ...at, far: await put(fs.readFileSync(`dist/${id}/sun/far/${file}`), "webp"), full: await put(fs.readFileSync(`dist/${id}/sun/${file}`), "webp") }))) };
  rooms[id] = { ...meta, ...versions, sun: await suns(meta.sun), sunOpen: await suns(meta.sunOpen), near, ...(meta.stain && { stain: { ...meta.stain, image: await put(fs.readFileSync(`dist/${id}/${meta.stain.image}`), "webp") } }) };
}));
const whole = (file, ext) => put(fs.readFileSync(`dist/${file}`), ext), plain = { light: await whole("light.bin", "light"), fan: await whole("fan.glb", "glb"), tree: { full: await whole("tree/full.glb", "glb"), far: await whole("tree/far.glb", "glb") } };
fs.writeFileSync(`${OUT}/rooms.json`, JSON.stringify({ plain, rooms, pets, coats, haunts }));
for (const file of fs.readdirSync(OUT)) if (!used.has(file)) fs.rmSync(`${OUT}/${file}`);
console.log("packed", Object.keys(rooms).length, "rooms in", used.size, "files");
