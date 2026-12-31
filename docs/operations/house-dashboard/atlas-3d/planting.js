// The plants in front of the house, where Thurston photographed them, and the trees round them. Shapes are made here from a few leaves each: a bush is a dark heart covered in sprigs, or canes with leaves along them. Where each stands, and how big it is, is in rooms/front_yard.mjs.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const FT = 1 / 12, UP = new THREE.Vector3(0, 1, 0), v3 = (x, y, z) => new THREE.Vector3(x, y, z);
const seeded = (s) => () => (s = (s * 16807) % 2147483647) / 2147483647;
const linear = (hex) => new THREE.Color(hex);

/** Leaves by kind: how many to a sprig, their length and width in inches, how far they stand up from the bush, how much they droop, and their colors. */
const LEAVES = {
  aucuba: { count: 6, long: 6.2, wide: 2.5, rise: 0.42, droop: 0.65, tones: [0x82973b, 0x96a847, 0x506c27, 0xa7ae4d] },
  fatsia: { count: 9, long: 7, wide: 3.4, rise: 0.48, droop: 0.55, tones: [0x4f7227, 0x769131, 0x39571c, 0x9ba949] },
  camellia: { count: 7, long: 2.9, wide: 1.45, rise: 0.5, droop: 0.12, tones: [0x243a22, 0x375132, 0x172c19, 0x475d36] },
  holly: { count: 7, long: 2.1, wide: 1.05, rise: 0.55, droop: 0.1, tones: [0x2f3d1f, 0x3f4e29, 0x222d17, 0x555f33, 0x4a4426] },
  rhododendron: { count: 8, long: 3.9, wide: 1.25, rise: 0.3, droop: 0.25, tones: [0x36421f, 0x4a5629, 0x283218, 0x5e6334, 0x57482a] },
  laurel: { count: 7, long: 3.1, wide: 0.95, rise: 0.6, droop: 0.15, tones: [0x4a5a2b, 0x616f38, 0x37451f, 0x7d8746] },
  cypress: { count: 10, long: 9, wide: 0.55, rise: 0.8, droop: 1.15, tones: [0x7f8a34, 0x99a044, 0x5f6c2a, 0xaeb055] },
  loropetalum: { count: 5, long: 1.7, wide: 1.0, rise: 0.3, droop: 0.1, tones: [0x4a2c38, 0x5c3a45, 0x38242e, 0x6d4a4c] },
  rose: { count: 5, long: 1.7, wide: 1.0, rise: 0.4, droop: 0.15, tones: [0x5c7038, 0x76863f, 0x455a30, 0x8f8a48] },
  sunny: { count: 6, long: 1.8, wide: 1.1, rise: 0.5, droop: 0.05, tones: [0xa2a448, 0xbab852, 0x7c8638, 0x8a9440] },
  azalea: { count: 8, long: 2.0, wide: 1.05, rise: 0.4, droop: 0.05, tones: [0x5f5a34, 0x67492f, 0x55592f, 0x745238, 0x6c6638], summer: [0x3f5c2c, 0x55713a, 0x334b26, 0x688248] },
  liriope: { count: 9, long: 11, wide: 0.55, rise: 0.9, droop: 0.6, tones: [0x55692f, 0x6f8240, 0x465a2a, 0x9a9a58] },
  magnolia: { count: 7, long: 7.5, wide: 3.0, rise: 0.4, droop: 0.1, tones: [0x33452a, 0x43552f, 0x5d4a2c, 0x26351f] },
  hemlock: { count: 9, long: 9, wide: 2.4, rise: 0.15, droop: 0.45, tones: [0x4f6a35, 0x65803f, 0x3b5430, 0x839348] },
  oak: { count: 6, long: 8.5, wide: 5.2, rise: 0.35, droop: 0.2, tones: [0x3f5c35, 0x4e6b3c, 0x33502e, 0x5b7742], fall: [0x8a5a2c, 0xa06a34, 0x6e4424, 0x96502a] },
};
/** How each bush grows: `dense` ones as a dark heart under so many sprigs to the square foot, the others as canes. */
const HABIT = {
  aucuba: { canes: 13, along: 6, lean: 0.84 }, fatsia: { canes: 7, along: 4, lean: 0.8 }, camellia: { sprigs: 18, square: 2, rough: 0.22, heart: 0.74 },
  holly: { sprigs: 24, square: 2.7, rough: 0.09 }, rhododendron: { sprigs: 13, square: 2.6, rough: 0.14 }, laurel: { sprigs: 18, square: 2.1, rough: 0.18 }, cypress: { sprigs: 14, square: 1.7, rough: 0.34, heart: 0.66 }, azalea: { sprigs: 42, square: 2.4, rough: 0.2, heart: 0.86, wood: 0x6e5a3c },
  loropetalum: { canes: 26, along: 15, lean: 0.75 }, rose: { canes: 22, along: 9, lean: 0.95 }, sunny: { canes: 24, along: 22, lean: 0.6 },
};
/** The leaves still lying on hedges and walks. */
const FALLEN = [0x7a4a2c, 0x8f5f3c, 0x5c3a26, 0x86502e, 0x4c3426, 0xa08060, 0x743620];

const colored = (g, color) => { const n = g.attributes.position.count, out = new Float32Array(n * 3); for (let i = 0; i < n; i++) color.toArray(out, i * 3); g.setAttribute("color", new THREE.BufferAttribute(out, 3)); return g; };
/** A few leaves growing from one point, up from it, each folded along its middle unless it is `flat`. Their normals lean the way the sprig does, so a bush shades as one round thing. */
function sprig({ count, long, wide, rise, droop, flat }, seed) {
  const random = seeded(seed), position = [], normal = [], color = [], index = [];
  for (let i = 0; i < count; i++) {
    const turn = (i / count) * 6.283 + random() * 0.8, lift = rise * (0.5 + random()), l = long * FT * (0.75 + 0.5 * random()), w = (wide * FT * (0.85 + 0.3 * random())) / 2;
    const out = v3(Math.cos(turn), lift, Math.sin(turn)).normalize(), side = v3(-Math.sin(turn), 0, Math.cos(turn)), over = side.clone().cross(out).normalize();
    if (over.y < 0) over.negate();
    const root = v3(0, 0, 0).addScaledVector(out, 0.12 * l), mid = root.clone().addScaledVector(out, 0.5 * l), tip = root.clone().addScaledVector(out, l).add(v3(0, -droop * l * 0.6, 0)), a = mid.clone().addScaledVector(side, w).addScaledVector(over, w * 0.35), b = mid.clone().addScaledVector(side, -w).addScaledVector(over, w * 0.35);
    mid.addScaledVector(over, -w * 0.1);
    const n = over.clone().multiplyScalar(0.55).add(v3(0, 0.75, 0)).addScaledVector(out, 0.25).normalize(), tone = 0.82 + 0.36 * random();
    const start = position.length / 3;
    for (const j of flat ? [0, 1, 2, 0, 2, 3] : [0, 1, 4, 4, 1, 2, 0, 4, 3, 4, 2, 3]) index.push(start + j);
    for (const [p, k] of [[root, 0.72], [a, 1], [tip, 1.12], [b, 1], ...flat ? [] : [[mid, 0.9]]]) { position.push(p.x, p.y, p.z); normal.push(n.x, n.y, n.z); color.push(tone * k, tone * k, tone * k); }
  }
  const g = new THREE.BufferGeometry();
  g.setIndex(index);
  for (const [name, list] of [["position", position], ["normal", normal], ["color", color]]) g.setAttribute(name, new THREE.Float32BufferAttribute(list, 3));
  return g;
}
/** One dry oak leaf lying down, its lobes curled a little off the ground. */
function leaf(long) {
  const half = [[0, 0.02], [0.14, 0.09], [0.2, 0.2], [0.27, 0.1], [0.4, 0.31], [0.48, 0.13], [0.62, 0.36], [0.7, 0.14], [0.82, 0.22], [0.88, 0.1], [1, 0]], position = [], color = [], at = ([t, w], s) => [(t - 0.5) * long * FT, (0.55 * w * w + 0.12 * (t - 0.5) ** 2) * long * FT, s * w * long * FT];
  for (const s of [-1, 1]) half.slice(1).forEach((b, i) => { const a = half[i], mid = (p) => at([p[0], 0], 1); for (const [p, k] of s > 0 ? [[mid(a), 0.8], [at(a, s), 1.05], [mid(b), 0.8], [mid(b), 0.8], [at(a, s), 1.05], [at(b, s), 1.1]] : [[mid(a), 0.8], [mid(b), 0.8], [at(a, s), 1.05], [mid(b), 0.8], [at(b, s), 1.1], [at(a, s), 1.05]]) { position.push(...p); color.push(k, k, k); } });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(color, 3));
  g.computeVertexNormals();
  return g;
}
/** Grow all the limbs into one mesh instead of making a geometry for every twig. */
function branches() {
  const position = [], normal = [], index = [], colors = [];
  function add(points, sides, color, r0, r1) {
    const n = points.length, way = v3(), u = v3(), w = v3(), d = v3();
    points.forEach((p, i) => {
      way.subVectors(points[Math.min(n - 1, i + 1)], points[Math.max(0, i - 1)]).normalize();
      u.copy(Math.abs(way.y) > 0.9 ? v3(1, 0, 0) : UP).cross(way).normalize();
      w.crossVectors(way, u);
      const r = Array.isArray(r0) ? r0[i] : r0 + ((r1 - r0) * i) / (n - 1), previous = position.length / 3 - sides;
      for (let k = 0; k < sides; k++) {
        const angle = (k / sides) * 6.283;
        d.copy(u).multiplyScalar(Math.cos(angle)).addScaledVector(w, Math.sin(angle));
        position.push(p.x + d.x * r, p.y + d.y * r, p.z + d.z * r);
        normal.push(d.x, d.y, d.z);
        colors.push(color.r, color.g, color.b);
        if (i) {
          const a = previous + k, b = previous + ((k + 1) % sides);
          index.push(a, b, a + sides, b, b + sides, a + sides);
        }
      }
    });
  }
  function mesh() {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    g.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    g.setIndex(index);
    return g;
  }
  return { add, mesh };
}
function stick(points, r0, r1, sides, color) {
  const branch = branches();
  branch.add(points, sides, color, r0, r1);
  return branch.mesh();
}
/** An oak without its leaves, a foot tall for each foot of `high`, and where twigs end. */
function oak(high, r, seed) {
  const kids = [11, 6, 4, 4], bends = 4;
  const random = seeded(seed), parts = branches(), tips = [], bark = linear(0x584b3f), pale = linear(0x75695e);
  const limb = (from, way, long, thick, depth) => {
    const points = [from], steps = depth ? bends : 9, at = from.clone(), dir = way.clone();
    for (let i = 0; i < steps; i++) { dir.add(v3(random() - 0.5, (random() - 0.35) * 0.6, random() - 0.5).multiplyScalar(depth ? 0.42 : 0.045)).normalize(); at.addScaledVector(dir, long / steps); points.push(at.clone()); }
    if (!depth) points.unshift(from.clone().add(v3(0, -1, 0)));
    const end = depth ? 0.38 : 0.34;
    parts.add(points, depth === 0 ? 3 * bends + 2 : depth === 1 ? bends + 3 : depth === 2 ? bends + 1 : 3, depth > 1 ? pale : bark, thick, thick * end);
    if (depth === kids.length) { tips.push(...points.slice(bends / 2)); return; }
    const some = kids[depth];
    for (let k = 0; k < some; k++) {
      const t = depth === 0 ? 0.42 + (0.58 * (k + random() * 0.6)) / some : 0.3 + (0.7 * (k + random())) / some, spot = Math.min(points.length - 1.001, t * (points.length - 1)), i = Math.floor(spot), start = points[i].clone().lerp(points[i + 1], spot - i), turn = k * 2.4 + random() * 1.1, tilt = depth === 0 ? 0.55 + 0.45 * (1 - t) + 0.25 * random() : 0.5 + 0.5 * random();
      const side = v3(Math.cos(turn), 0, Math.sin(turn)), up = depth ? points[i + 1].clone().sub(points[i]).normalize() : UP.clone(), next = up.multiplyScalar(Math.cos(tilt)).addScaledVector(side, Math.sin(tilt)).normalize();
      limb(start, next, long * (depth === 0 ? 0.42 * (1.25 - 0.6 * t) : 0.62) * (0.8 + 0.4 * random()), thick * (1 - (1 - end) * t) * (depth === 0 ? 0.42 : 0.55), depth + 1);
    }
  };
  limb(v3(0, 0, 0), v3(0.02, 1, 0.01).normalize(), high * 0.92, r, 0);
  // roots spread at its foot
  parts.add([v3(0, -1, 0), v3(0, 0, 0), v3(0, 0.7, 0), v3(0, 2.2, 0)], 14, bark, r * 1.75, r * 0.98);
  return { wood: parts.mesh(), tips };
}

/** One asymmetric crown, turned and stretched differently by each instance in the wood. */
function woodlandOak() {
  const random = seeded(9), parts = branches(), tips = [], bark = linear(0x584b3f), pale = linear(0x75695e);
  function grow(start, way, length, level) {
    const points = [start], steps = [12, 5, 3, 2][level], phase = random() * 6.28;
    for (let i = 1; i <= steps; i++) {
      const bend = level ? 0.56 : i < 5 ? 0.06 : 0.29;
      way.addScaledVector(v3(random() - 0.5, 0.18, random() - 0.5), bend).normalize();
      points.push(points.at(-1).clone().addScaledVector(way, length / steps));
    }
    if (level === 3) tips.push(points[1], points[2]);
    // Work back from the tips, keeping the longest path through each fork.
    const radii = [];
    let reach = 0;
    for (let i = steps; i >= 0; i--) {
      if (i < steps) reach += length / steps;
      if (level < 3 && i >= (level ? 1 : 4)) {
        const turn = phase + i * 2.4 + random() * 0.7, side = v3(Math.cos(turn), 0, Math.sin(turn));
        const dir = points[i].clone().sub(points[i - 1]).normalize();
        const spread = level ? 0.55 + random() : 2.5 - 2.1 * i / steps;
        const span = level ? length * 0.59 : 14 - 6 * i / steps;
        reach = Math.max(reach, grow(points[i], dir.addScaledVector(side, spread).normalize(), span * (0.74 + random() * 0.52), level + 1));
      }
      radii[i] = 0.017 + 0.61 * (reach / 45) ** 1.17;
    }
    if (level === 3 && length < 3.6) { points.splice(1, 1); radii.splice(1, 1); }
    parts.add(points, [8, 4, 3, 3][level], level > 1 ? pale : bark, radii);
    return reach;
  }
  grow(v3(0, -1, 0), UP.clone(), 33, 0);
  return { wood: parts.mesh(), tips };
}

/** The trees of the wood beyond, a foot tall and light enough to stand by the hundred: their bark, and their leaves in the months they have any. */
export function wood(month) {
  const random = seeded(23), winter = month < 2 || month > 10, turning = month === 9 || month === 10, tree = (put) => { const leaves = []; put((at, way, size, kind, tones, light) => { const g = sprig({ ...LEAVES[kind], count: 4, flat: true }, 3 + leaves.length % 7), c = linear(tones[Math.floor(random() * tones.length)]).multiplyScalar(light), k = g.attributes.color; g.applyMatrix4(new THREE.Matrix4().compose(at, new THREE.Quaternion().setFromUnitVectors(UP, way), v3(size, size, size))); for (let i = 0; i < k.count; i++) k.setXYZ(i, k.getX(i) * c.r, k.getY(i) * c.g, k.getZ(i) * c.b); leaves.push(g); }); return leaves.length ? mergeGeometries(leaves) : undefined; };
  const small = (g) => g?.scale(1 / 40, 1 / 40, 1 / 40), { wood: bark, tips } = woodlandOak();
  const pine = stick([v3(0, -1, 0), v3(0.1, 14, 0), v3(-0.1, 27, 0.1), v3(0, 38, 0)], 0.62, 0.08, 7, linear(0x5d4a3c));
  return {
    hardwood: { bark: small(bark), leaves: small(tree((put) => { if (!winter) for (const tip of tips) for (let i = 0; i < 3; i++) if (month !== 10 || random() < 0.4) put(tip.clone().add(v3(random() - 0.5, random() - 0.5, random() - 0.5).multiplyScalar(4)), v3(random() - 0.5, 0.9, random() - 0.5).normalize(), 1.5 + 0.8 * random(), "oak", turning ? LEAVES.oak.fall : LEAVES.oak.tones, 0.7 + 0.4 * random()); })) },
    pine: { bark: small(pine), leaves: small(tree((put) => { for (let i = 0; i < 520; i++) { const t = i / 520, y = 12 + 27.5 * t, a = i * 2.39996, out = 8.2 * (1 - t) ** 0.75 * (0.35 + 0.65 * Math.sqrt(random())) * Math.min(1, 0.45 + 4 * t); put(v3(Math.cos(a) * out, y - 0.16 * out, Math.sin(a) * out), v3(Math.cos(a) * 0.7, 0.75, Math.sin(a) * 0.7).normalize(), 1.7 + 1.0 * random(), "hemlock", [0x35452a, 0x415232, 0x2a3822, 0x4c5a38], 0.55 + 0.45 * (out / 8)); } })) },
  };
}

export class Planting {
  /** `material(kind)` gives the yard's own surface for "leaves", "wood" or "tree". */
  constructor({ plants, trees }, month, heightAt, material, lies) {
    this.group = new THREE.Group();
    this.shading = [];
    const winter = month < 2 || month > 10, falling = month > 8 || month < 3, turning = month === 9 || month === 10, bushes = new Map(), hearts = [], fallen = [];
    const put = (kind, matrix, color) => { if (!bushes.has(kind)) bushes.set(kind, []); bushes.get(kind).push([matrix, color]); };
    const pose = (at, way, turn, size) => new THREE.Matrix4().compose(at, new THREE.Quaternion().setFromUnitVectors(UP, way).multiply(new THREE.Quaternion().setFromAxisAngle(UP, turn)), v3(size, size, size));
    const tint = (tones, random, light) => linear(tones[Math.floor(random() * tones.length)]).multiplyScalar(light * (0.85 + 0.3 * random()));
    const core = new THREE.IcosahedronGeometry(1, 4).attributes.position;
    plants.forEach((p, order) => {
      const random = seeded(101 + order * 977), { kind } = p, habit = HABIT[kind], leaves = LEAVES[kind], tones = (!winter && leaves.summer) || leaves.tones, foot = v3(p.x * FT, heightAt(p.x * FT, p.z * FT), p.z * FT), half = v3((p.w * FT) / 2, (p.high * FT) / 2, (p.d * FT) / 2), swing = new THREE.Matrix4().makeRotationY((-(p.turn ?? 0) * Math.PI) / 180), place = (q) => { q.applyMatrix4(swing).add(foot); return q; };
      if (kind === "liriope") { for (let i = 0; i < 26; i++) { const a = random() * 6.283, s = Math.sqrt(random()), at = v3(Math.cos(a) * s * half.x, 0, Math.sin(a) * s * half.z); place(at); at.y = heightAt(at.x, at.z); put(kind, pose(at, v3(random() - 0.5, 2.6, random() - 0.5).normalize(), random() * 6, (0.8 + 0.4 * random()) * (p.high / 11)), tint(tones, random, 1)); } return; }
      if (habit.sprigs) {
        if (kind === "camellia") for (const x of [-1, 0, 1]) hearts.push(stick([place(v3(0, -0.3, 0)), place(v3(x * 0.1, 0.45, 0)), place(v3(x * half.x * 0.45, half.y, x * 0.18))], 0.07, 0.024, 7, linear(0x584433)));
        const bumps = Array.from({ length: 9 }, () => [v3(random() - 0.5, random() - 0.4, random() - 0.5).normalize(), 0.5 + random()]), lump = (d) => bumps.reduce((sum, [way, size]) => sum + size * Math.exp(6 * (d.dot(way) - 1)), 0) / 1.6;
        /** How far out the bush reaches one way: a box with round shoulders, uneven, narrower at its foot. */
        const reach = (d) => { const e = habit.square, r = (Math.abs(d.x) ** e + Math.abs(d.y) ** e + Math.abs(d.z) ** e) ** (-1 / e) * (1 - habit.rough + 2 * habit.rough * lump(d)), under = p.low ? 0.12 : 0.24; return v3(d.x * r * half.x, 0, d.z * r * half.z).multiplyScalar(d.y < 0 ? 1 + under * d.y : 1).setY((d.y * r + 1.02) * half.y); };
        const heart = new THREE.BufferGeometry(), at = core.clone(), q = v3(), size = habit.heart ?? 0.88;
        for (let i = 0; i < at.count; i++) { q.fromBufferAttribute(at, i).normalize(); const o = reach(q); o.set(o.x * size, half.y + (o.y - half.y) * size, o.z * size); place(o); at.setXYZ(i, o.x, o.y, o.z); }
        heart.setAttribute("position", at); heart.computeVertexNormals();
        this.shading.push(heart);
        hearts.push(colored(heart, linear(habit.wood ?? tones[2]).multiplyScalar(0.3)));
        const area = 4 * Math.PI * (((half.x * half.y) ** 1.6 + (half.x * half.z) ** 1.6 + (half.y * half.z) ** 1.6) / 3) ** (1 / 1.6), n = Math.round(area * habit.sprigs * 1.12);
        for (let i = 0; i < n; i++) {
          const y = 1 - (2 * (i + 0.5)) / n, r = Math.sqrt(1 - y * y), a = i * 2.39996 + random() * 0.5, d = v3(Math.cos(a) * r, y, Math.sin(a) * r), o = reach(d), depth = 0.90 + 0.12 * random();
          if (o.y < 0.12 * half.y) continue;
          o.set(o.x * depth, half.y + (o.y - half.y) * depth, o.z * depth);
          const way = v3(d.x / half.x, d.y / half.y, d.z / half.z).normalize().add(v3((random() - 0.5) * 0.5, 0.35 + (random() - 0.5) * 0.3, (random() - 0.5) * 0.5)).normalize(), light = (0.45 + 0.55 * Math.min(1, o.y / (1.1 * half.y))) * (0.55 + 0.45 * ((depth - 0.9) / 0.12));
          place(o); way.applyMatrix4(swing);
          put(kind, pose(o, way, random() * 6.283, 0.85 + 0.4 * random()), tint(tones, random, light));
          if (kind === "camellia" && (month >= 10 || month < 3) && d.y > -0.55 && random() < 0.045) put("bloom", pose(o.clone().addScaledVector(way, 0.17), way, random() * 6, 1.15), tint([0xf07794, 0xcc325b, 0xf4a6ac], random, 1));
          if (falling && d.y > 0.2 && ["holly", "rhododendron"].includes(kind) && random() < 0.10 * d.y) fallen.push([pose(o.clone().addScaledVector(way, 0.08), way, random() * 6, 0.8 + 0.5 * random()), tint(FALLEN, random, 0.9)]);
        }
        return;
      }
      const bark = linear(kind === "loropetalum" ? 0x4c4038 : kind === "rose" ? 0x7c6a48 : 0x71654c);
      for (let c = 0; c < habit.canes; c++) {
        const a = random() * 6.283, far = Math.sqrt(random()), tall = p.high * FT * (0.62 + 0.42 * random()), start = v3(Math.cos(a) * 0.22 * half.x * far, 0, Math.sin(a) * 0.22 * half.z * far), top = v3(Math.cos(a) * half.x * far * habit.lean * 1.15, tall, Math.sin(a) * half.z * far * habit.lean * 1.15), points = [0, 0.25, 0.5, 0.75, 1].map((t) => v3(start.x + (top.x - start.x) * t ** 1.5, tall * t ** 0.85, start.z + (top.z - start.z) * t ** 1.5).add(v3((random() - 0.5) * 0.12, 0, (random() - 0.5) * 0.12))).map(place);
        hearts.push(stick(points, 0.028, 0.009, 4, bark));
        if (c % 3 === 0) this.shading.push(hearts.at(-1));
        const some = Math.round(habit.along * (kind === "rose" && winter ? 0.7 : 1));
        for (let i = 0; i < some; i++) {
          const t = 0.22 + 0.78 * Math.sqrt((i + random()) / some), k = Math.min(3.999, t * 4), j = Math.floor(k), at = points[j].clone().lerp(points[j + 1], k - j).add(v3(random() - 0.5, random() - 0.5, random() - 0.5).multiplyScalar(kind === "sunny" ? 0.62 : 0.4));
          put(kind, pose(at, v3(random() - 0.5, 0.35 + random() * 0.6, random() - 0.5).normalize(), random() * 6, 0.8 + 0.5 * random()), tint(tones, random, 0.6 + 0.4 * t));
        }
        if (kind === "rose" && c % 4 === 0) put("bloom", pose(points[4], UP, random() * 6, 0.9), tint([0xd8627a, 0xe58a92], random, 1));
      }
    });
    // a scatter of leaves the wind has carried onto grass, walks and drive
    if (falling) {
      const random = seeded(6007);
      for (let i = 0; i < 2600; i++) { const x = -24 + random() * 104, z = 14 + random() * 72, y = lies(x, z); if (y === undefined) continue; fallen.push([pose(v3(x, y + 0.03, z), v3((random() - 0.5) * 0.7, 1, (random() - 0.5) * 0.7).normalize(), random() * 6, 0.8 + 0.6 * random()), tint(FALLEN, random, 0.95)]); }
    }

    /** Many of one shape; a tree's pieces also say which tree they belong to. */
    const scattered = (geometry, some, kind) => {
      const mesh = new THREE.InstancedMesh(geometry, material(kind), some.length);
      some.forEach(([matrix, color], i) => { mesh.setMatrixAt(i, matrix); mesh.setColorAt(i, color); });
      if (some[0][2]) geometry.setAttribute("stem", new THREE.InstancedBufferAttribute(Float32Array.from(some.flatMap(([, , stem]) => stem)), 4));
      this.group.add(mesh);
      return mesh;
    };
    for (const [kind, some] of bushes) {
      const geometry = kind === "bloom" ? sprig({ count: 9, long: 1.5, wide: 1.5, rise: 0.8, droop: 0 }, 5) : sprig(LEAVES[kind], 31);
      for (const patch of Map.groupBy(some, ([m]) => `${Math.floor(m.elements[12] / 16)},${Math.floor(m.elements[14] / 16)}`).values()) scattered(geometry, patch, "leaves");
    }
    if (fallen.length) scattered(leaf(4.6), fallen, "leaves");
    this.group.add(new THREE.Mesh(mergeGeometries(hearts.map((g) => (g.index ? g.toNonIndexed() : g))), material("wood")));

    // three oaks grown once and turned to look like many
    const grown = [0, 1, 2].map((i) => oak(58, 1.12, 51 + i * 40)), stands = grown.map(() => []), foliage = [], random = seeded(77);
    const needles = (kind, matrix, light, stem) => foliage.push([kind, matrix, tint(LEAVES[kind].tones, random, light), stem]);
    trees.forEach(({ kind, x, z, r, high }, i) => {
      const foot = v3(x * FT, heightAt(x * FT, z * FT), z * FT), stem = [...foot, high];
      if (kind === "oak") {
        const matrix = new THREE.Matrix4().compose(foot, new THREE.Quaternion().setFromAxisAngle(UP, i * 2.1), v3((r / 13.4), high / 58, r / 13.4)), { wood, tips } = grown[i % 3];
        stands[i % 3].push([matrix, linear(0xffffff).multiplyScalar(0.92 + 0.16 * random()), stem]);
        this.shading.push(wood.clone().applyMatrix4(matrix));
        if (!winter) for (const tip of tips) if (random() < (month === 10 ? 0.35 : 1) * 0.62) foliage.push(["oak", pose(tip.clone().applyMatrix4(matrix), v3(random() - 0.5, 0.9, random() - 0.5).normalize(), random() * 6, 1.6 + 1.1 * random()), tint(turning ? LEAVES.oak.fall : LEAVES.oak.tones, random, 0.75 + 0.35 * random()), stem]);
        return;
      }
      const trunk = stick([0, 0.3, 0.6, 1].map((t) => foot.clone().add(v3(0.4 * Math.sin(t * 3), t * high * 0.94 - 0.6 * +!t, 0.3 * t))), (r * FT) * 1.1, 0.08, 9, linear(0x5d5046)), wide = kind === "hemlock" ? 0.2 * high : 0.3 * high;
      this.shading.push(trunk);
      stands.push([[new THREE.Matrix4(), linear(0xffffff), stem], trunk]);
      for (let k = 0; k < (kind === "hemlock" ? 1500 : 1300); k++) {
        const t = random() ** 0.8, y = kind === "hemlock" ? 0.12 + 0.88 * t : 0.26 + 0.74 * t, across = kind === "hemlock" ? wide * (1 - y) ** 0.8 * 1.1 + 0.4 : wide * Math.sqrt(Math.max(0, 1 - ((y - 0.52) / 0.5) ** 2)), a = random() * 6.283, s = Math.sqrt(0.12 + 0.88 * random()), at = foot.clone().add(v3(Math.cos(a) * across * s, y * high - (kind === "hemlock" ? 0.25 * across * s : 0), Math.sin(a) * across * s));
        needles(kind, pose(at, v3(Math.cos(a) * 0.8, 0.6, Math.sin(a) * 0.8).normalize(), random() * 6, 1 + 0.6 * random()), 0.4 + 0.6 * s * (0.6 + 0.4 * y), stem);
      }
    });
    stands.forEach((some, i) => { if (!some.length) return; if (grown[i]) scattered(grown[i].wood, some, "tree"); else scattered(some[1], [some[0]], "tree"); });
    this.crowns = [...Map.groupBy(foliage, ([, , , stem]) => stem).values()].map((crown) => scattered(sprig(LEAVES[crown[0][0]], 91), crown.map(([, ...rest]) => rest), "canopy"));
  }

  /** What of the plants stops the sun: the trunks and bushes as one shape, and every sprig of the trees' crowns. */
  casters(material) {
    const crowns = this.crowns.map(({ geometry, instanceMatrix, count }) => Object.assign(new THREE.InstancedMesh(geometry, material, count), { instanceMatrix, frustumCulled: false }));
    return [new THREE.Mesh(mergeGeometries(this.shading.map((g) => { const own = new THREE.BufferGeometry(); own.setAttribute("position", (g.index ? g.toNonIndexed() : g).attributes.position); return own; })), material), ...crowns];
  }
}
