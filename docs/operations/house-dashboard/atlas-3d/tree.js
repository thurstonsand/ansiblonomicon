import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { SCENES } from "./scenes.js";

export const TREE = "light.breakfast_nook_christmas_tree_lights";

/** Whether the Christmas tree stands on a day: from the day after Thanksgiving, the fourth Thursday of November, through January 6. This is the only place that says so. */
export function treeStands(day) {
  const date = day.getDate(), thanksgiving = 28 - ((new Date(day.getFullYear(), 10, 1).getDay() + 2) % 7);
  return { 10: date > thanksgiving, 11: true, 0: date <= 6 }[day.getMonth()] ?? false;
}

/** Leaves no trace of the tree in the house: its fixture, its light, its control and its place in the room's scenes all go with it. */
export function putAway(house) {
  delete house.entities[TREE];
  for (const f of house.floors) f.fixtures = f.fixtures.filter((x) => x.entity !== TREE);
  for (const r of Object.values(house.rooms)) {
    r.lights = r.lights.filter((l) => l !== TREE);
    r.controls = r.controls.filter((c) => c.entity !== TREE);
  }
  delete SCENES.christmas;
  for (const key of ["evening", "silent"]) SCENES[key].palette = [];
}

/** The tree and its bulbs, standing where its fixture is on the plan. `version` is "full" or "far". model/tree.py makes both. */
export async function loadTree(house, version) {
  const { x, y } = house.floors.flatMap((f) => f.fixtures).find((f) => f.entity === TREE), { scene } = await new GLTFLoader().loadAsync(`tree/${version}.glb`);
  const [body, bulbs] = ["tree", "lights"].map((name) => scene.getObjectByName(name).geometry), at = body.attributes.position, n = at.count, spots = bulbs.attributes.position;
  // four corners to a bulb, and in `which` the one of the string's five colors it shows
  const which = Float32Array.from({ length: spots.count }, (_, i) => bulbs.attributes._look.getW(i)), lights = [];
  for (let i = 0; i < spots.count; i += 4) lights.push([spots.getX(i), spots.getY(i), spots.getZ(i), which[i]]);
  // how much light of each color reaches each corner of the tree; the needles let little past a hand's width
  const near = new Float32Array(5 * n), p = at.array, stride = p.length / n;
  for (let i = 0; i < n; i++) {
    const x = p[i * stride], y = p[i * stride + 1], z = p[i * stride + 2];
    for (const [a, b, c, k] of lights) {
      const far = (x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2;
      if (far < 1) near[i * 5 + k] += Math.exp(-5 * Math.sqrt(far)) / (far + 0.006) / 400;
    }
  }
  const strands = new THREE.InterleavedBuffer(near, 5);
  body.setAttribute("near", new THREE.InterleavedBufferAttribute(strands, 3, 0)).setAttribute("nearer", new THREE.InterleavedBufferAttribute(strands, 2, 3)).setAttribute("kind", new THREE.BufferAttribute(new Float32Array(n), 1));
  bulbs.setAttribute("which", new THREE.BufferAttribute(which, 1));
  for (const g of [body, bulbs]) g.translate(x / 12, 0, y / 12);
  return { body, bulbs };
}

/** The house's own material for the tree. A corner's look is the square root of its color, then what it is made of: 0 plain, 1 needles, 2 the star's punched paper, 3 glitter, 4 shiny. */
export const evergreen = ({ vertexShader, fragmentShader }) => ({
  vertexShader: vertexShader.replace("attribute vec3 color;", "attribute vec4 _look; attribute vec3 near; attribute vec2 nearer; uniform vec3 strung[5]; varying vec2 vUv; varying vec3 vOwn; varying float vStuff;").replace("vColor = color;", "vColor = _look.rgb * _look.rgb / 65025.0; vStuff = _look.a; vUv = uv; vOwn = strung[0] * near.x + strung[1] * near.y + strung[2] * near.z + strung[3] * nearer.x + strung[4] * nearer.y;"),
  fragmentShader: fragmentShader
    .replace("void main() {", `uniform vec3 place; uniform float fill; uniform vec2 foot; varying vec2 vUv; varying vec3 vOwn; varying float vStuff;
/** Whether a sprig's card has a needle here: they slant out from its stem, shorter toward the tip. From afar they run together. */
bool needle(vec2 q) {
  float out_ = abs(q.y - 0.5) * 2.0, row = q.x * 13.0 - out_ * 3.0 + (q.y > 0.5 ? 0.5 : 0.0), blur = fwidth(row), length_ = (1.0 - 0.55 * q.x) * (0.72 + 0.28 * hash(vec2(floor(row), step(0.5, q.y))));
  return out_ < 0.05 || (out_ < length_ && q.x > 0.22 * out_ && abs(fract(row) - 0.5) < mix(0.27 * (1.15 - out_ / length_), 0.5, smoothstep(0.5, 1.1, blur)));
}
void main() {
  float hole = 0.0;
  if (vStuff > 0.5 && vStuff < 1.5 && !needle(vUv)) discard;`)
    .replace("vec3 albedo = vColor;", `vec3 albedo = vColor, eye = normalize(cameraPosition - place - vPos), own = vOwn;
  if (dot(n, eye) < 0.0 && vStuff > 1.5 && vStuff < 2.5) n = -n;
  if (vStuff > 1.5 && vStuff < 2.5) { vec2 p = vec2(vUv.x * 9.0, vUv.y * 4.0), d = fract(p) - 0.5; hole = smoothstep(0.26, 0.18, length(d)) * step(0.12, vUv.y) * step(vUv.y, 0.9) * smoothstep(1.0, 0.4, fwidth(p.x)); albedo *= 1.0 - 0.55 * hole; }
  float spark = 0.0;
  if (vStuff > 2.5) {
    vec3 grain = floor(vPos * 90.0); float g = hash(vec2(hash(mod(grain.xy, 61.0)) * 53.0, mod(grain.z, 61.0))), fine = smoothstep(0.03, 0.005, length(fwidth(vPos)));
    spark = vStuff < 3.5 ? 0.5 * g * g * g * fine : pow(1.0 - max(dot(n, eye), 0.0), 3.0) * 0.6;
    if (vStuff < 3.5) albedo *= mix(1.0, 0.6 + 0.9 * g, fine);
  }`)
    .replace("vec3 lit = vec3(0.034, 0.038, 0.045) + skyColor *", "vec3 lit = vec3(0.034, 0.038, 0.045) * fill + skyColor * fill *")
    .replace("vec3 d = lightPos[i] - vPos;", "if (distance(lightPos[i].xz, foot) < 0.1) continue; vec3 d = lightPos[i] - vPos;") // its own bulbs light it one by one
    .replace("lit += lightColor[i] *", "lit += 0.4 * lightColor[i] *") // the lamps here shine up and away from it
    .replace("float inside = 0.0;", `lit += own;
  vec3 gleam = vec3(0.0);
  if (vStuff > 3.5) { vec3 r = reflect(-eye, n); gleam = skyColor * 0.5 * smoothstep(0.55, 0.95, r.y) + own * 0.35 * pow(max(dot(n, eye), 0.0), 24.0); }
  float inside = 0.0;`)
    .replace("exp(-albedo * lit * 1.35)", "exp(-(albedo * lit * (1.0 + spark) + (gleam + lit * spark * 0.12) * dim) * 1.35)"),
});
