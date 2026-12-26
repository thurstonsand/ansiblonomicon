import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export const TREE = "light.breakfast_nook_christmas_tree_lights";

/** Whether the Christmas tree stands on a day: from the day after Thanksgiving, the fourth Thursday of November, through January 6. This is the only place that says so. */
export function treeStands(day) {
  const date = day.getDate(), thanksgiving = 28 - ((new Date(day.getFullYear(), 10, 1).getDay() + 2) % 7);
  return { 10: date > thanksgiving, 11: true, 0: date <= 6 }[day.getMonth()] ?? false;
}

/** Leaves no trace of the tree in the house: its fixture, its light and its control all go with it. */
export function putAway(house) {
  delete house.entities[TREE];
  for (const f of house.floors) f.fixtures = f.fixtures.filter((x) => x.entity !== TREE);
  for (const r of Object.values(house.rooms)) {
    r.lights = r.lights.filter((l) => l !== TREE);
    r.controls = r.controls.filter((c) => c.entity !== TREE);
  }
}

/** The tree and its bulbs, standing where its fixture is on the plan. `version` is "full" or "far". model/tree.py makes both. */
export async function loadTree(house, version) {
  const { x, y } = house.floors.flatMap((f) => f.fixtures).find((f) => f.entity === TREE), { scene } = await new GLTFLoader().loadAsync(`tree/${version}.glb`);
  const [body, bulbs] = ["tree", "lights"].map((name) => scene.getObjectByName(name).geometry), at = body.attributes.position, n = at.count, spots = bulbs.attributes.position;
  // six corners to a bulb; how much of their light reaches each corner of the tree, sampled from at most sixty of them
  const lights = [], step = 6 * Math.ceil(spots.count / 360);
  for (let i = 0; i < spots.count; i += step) lights.push([spots.getX(i), spots.getY(i), spots.getZ(i)]);
  const near = Float32Array.from({ length: n }, (_, i) => lights.reduce((sum, [a, b, c]) => sum + 1 / ((at.getX(i) - a) ** 2 + (at.getY(i) - b) ** 2 + (at.getZ(i) - c) ** 2 + 0.012), 0) / lights.length);
  body.setAttribute("near", new THREE.BufferAttribute(near, 1)).setAttribute("kind", new THREE.BufferAttribute(new Float32Array(n), 1));
  for (const g of [body, bulbs]) g.translate(x / 12, 0, y / 12);
  return { body, bulbs };
}

/** The house's own material for the tree. A corner's look is the square root of its color, then what it is made of: 0 plain, 1 needles, 2 the star's punched paper, 3 glitter, 4 shiny. */
export const evergreen = ({ vertexShader, fragmentShader }) => ({
  vertexShader: vertexShader.replace("attribute vec3 color;", "attribute vec4 _look; attribute float near; varying vec2 vUv; varying float vNear, vStuff;").replace("vColor = color;", "vColor = _look.rgb * _look.rgb / 65025.0; vStuff = _look.a; vNear = near; vUv = uv;"),
  fragmentShader: fragmentShader
    .replace("void main() {", `uniform vec3 strung, place; varying vec2 vUv; varying float vNear, vStuff;
/** Whether a sprig's card has a needle here: they slant out from its stem, shorter toward the tip. From afar they run together. */
bool needle(vec2 q) {
  float out_ = abs(q.y - 0.5) * 2.0, row = q.x * 13.0 - out_ * 3.0 + (q.y > 0.5 ? 0.5 : 0.0), blur = fwidth(row), length_ = (1.0 - 0.55 * q.x) * (0.72 + 0.28 * hash(vec2(floor(row), step(0.5, q.y))));
  return out_ < 0.05 || (out_ < length_ && q.x > 0.22 * out_ && abs(fract(row) - 0.5) < mix(0.27 * (1.15 - out_ / length_), 0.5, smoothstep(0.5, 1.1, blur)));
}
void main() {
  float hole = 0.0;
  if (vStuff > 0.5 && vStuff < 1.5 && !needle(vUv)) discard;`)
    .replace("vec3 albedo = vColor;", `vec3 albedo = vColor, eye = normalize(cameraPosition - place - vPos), own = strung * vNear;
  if (dot(n, eye) < 0.0 && vStuff > 1.5 && vStuff < 2.5) n = -n;
  if (vStuff > 1.5 && vStuff < 2.5) { vec2 p = vec2(vUv.x * 9.0, vUv.y * 4.0), d = fract(p) - 0.5; hole = smoothstep(0.26, 0.18, length(d)) * step(0.12, vUv.y) * step(vUv.y, 0.9) * smoothstep(1.0, 0.4, fwidth(p.x)); albedo *= 1.0 - 0.55 * hole; }
  float spark = 0.0;
  if (vStuff > 2.5) {
    vec3 grain = floor(vPos * 90.0); float g = hash(vec2(hash(mod(grain.xy, 61.0)) * 53.0, mod(grain.z, 61.0))), fine = smoothstep(0.03, 0.005, length(fwidth(vPos)));
    spark = vStuff < 3.5 ? 0.5 * g * g * g * fine : pow(1.0 - max(dot(n, eye), 0.0), 3.0) * 0.6;
    if (vStuff < 3.5) albedo *= mix(1.0, 0.6 + 0.9 * g, fine);
  }`)
    .replace("float inside = 0.0;", `lit += own;
  vec3 gleam = vec3(0.0);
  if (vStuff > 3.5) { vec3 r = reflect(-eye, n); gleam = skyColor * 0.5 * smoothstep(0.55, 0.95, r.y) + own * 0.35 * pow(max(dot(n, eye), 0.0), 24.0); }
  float inside = 0.0;`)
    .replace("exp(-albedo * lit * 1.35)", "exp(-(albedo * lit * (1.0 + spark) + (gleam + lit * spark * 0.12) * dim) * 1.35)"),
});
