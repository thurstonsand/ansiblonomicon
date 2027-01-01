import * as THREE from "three";
import { SATIN_REFLECTION } from "./finishes.js";
import { FUR, kindle, loadPet, petCoat } from "./pets.js";
import { expected } from "./stream.js";
import { TREE, evergreen } from "./tree.js";
import { garage } from "./garage.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const FT = 1 / 12;
export const CUT = 50;
export const FULL = 98;
// How high, in feet, an open room leaves the walls the viewer looks over.
export const OUTLINE = 0.15;
const SILL = 30;
const HEAD = 84;
const LOW = 73; // a wall lower than this carries nothing over its openings; the lowest head is the arched window in the office
/** Main floor: 35 fixtures plus the raised strip, two passing lights, four media lights and both pickup reminders. */
export const MAX_LIGHTS = 44;
const BRIGHTNESS = 2.1;
/** The share of its full light a lamp gives at a brightness of 0 to 255. Its measured `curve`, where it has one, pairs settings with the watts drawn there. */
const output = (curve, level) => {
  if (!curve) return 0.15 + 0.85 * (level / 255);
  const i = Math.max(1, curve.findIndex(([at]) => at >= level)), [[a, p], [b, q]] = [curve[i - 1], curve[i]];
  return (p + (q - p) * Math.max(0, (level - a) / (b - a))) / curve.at(-1)[1];
};
/** A lit paper shade. Each vertex carries how much light the bulbs inside push through it; see glowing() in furniture.py. */
const PAPER = {
  vertexShader: `attribute vec4 color; varying vec3 vGlow, vNormal, vEye;
void main() { vec4 p = modelMatrix * vec4(position, 1.0); vGlow = color.rgb; vNormal = mat3(modelMatrix) * normal; vEye = cameraPosition - p.xyz; gl_Position = projectionMatrix * viewMatrix * p; }`,
  fragmentShader: `uniform vec3 glow, around; uniform float opacity; varying vec3 vGlow, vNormal, vEye; // a tinted shade has a tinted glow
void main() {
  float facing = abs(dot(normalize(vNormal), normalize(vEye)));
  vec3 c = 1.0 - exp(-(glow * vGlow * PAPER_EXPOSURE + around * vGlow / max(vGlow.r, 1e-6)) * mix(0.62, 1.0, facing));
  c = mix(c, vec3(1.0, 0.97, 0.9), 0.4 * smoothstep(0.5, 1.0, c.g) * smoothstep(0.0, 0.2, glow.r)); // a film highlight runs to white, not to yellow
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity);
}`.replace("PAPER_EXPOSURE", "150.0"),
};
/** A gradient light's own tube or glass: the zone colors it reports, blended along its height. */
const BANDS = {
  vertexShader: "uniform vec2 span; varying float along; void main() { along = clamp((position.y - span.x) / (span.y - span.x), 0.0, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: "uniform vec3 bands[5]; uniform float opacity; varying float along; void main() { float t = along * 4.0; int i = int(min(floor(t), 3.0)); gl_FragColor = vec4(mix(bands[i], bands[i + 1], t - float(i)), opacity); }",
};
/** A milky glass shade: tinted by its own color and lit by the room's other lamps until its bulb is on, then nearly white. */
const MILK = {
  vertexShader: PAPER.vertexShader.replace("attribute vec4 color; varying vec3 vGlow, vNormal, vEye;", "varying vec3 vNormal, vEye;").replace("vGlow = color.rgb; ", ""),
  fragmentShader: "uniform vec3 glass, lamp; uniform float lit, opacity; varying vec3 vNormal, vEye; void main() { float facing = abs(dot(normalize(vNormal), normalize(vEye))); gl_FragColor = vec4(mix(glass * mix(0.5, 1.0, facing), lamp, lit), opacity); }",
};
/** A string of globes: each bulb holds one of the five colors the string reports, and `bulbs` has where it hangs and which. */
const GLOBES = (bulbs) => ({
  uniforms: { bulbs: { value: bulbs } },
  vertexShader: `uniform vec4 bulbs[${bulbs.length}]; uniform vec3 bands[5]; varying vec3 vColor; void main() { float near = 1e6; for (int i = 0; i < ${bulbs.length}; i++) { float d = distance(position, bulbs[i].xyz); if (d < near) { near = d; vColor = bands[int(bulbs[i].w + 0.5)]; } } gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
  fragmentShader: "uniform float opacity; varying vec3 vColor; void main() { gl_FragColor = vec4(vColor, opacity); }",
});
/** The Christmas tree's bulbs. Each is a card that faces the viewer: a white heart in a glow of one of the string's five colors. */
const STRING = {
  vertexShader: "attribute float which; uniform vec3 bands[5]; varying vec3 vColor; varying vec2 q; void main() { vColor = bands[int(which + 0.5)]; q = uv * 2.0 - 1.0; vec4 p = modelViewMatrix * vec4(position, 1.0); p.xyz *= 1.0 - 0.06 / length(p.xyz); p.xy += q * 0.11; gl_Position = projectionMatrix * p; }",
  fragmentShader: "uniform float opacity, level; varying vec3 vColor; varying vec2 q; void main() { float d = length(q), blur = fwidth(d), heart = 1.0 - smoothstep(0.17 - blur * 0.5, 0.17 + blur, d); gl_FragColor = vec4(mix(vColor, vec3(1.0), 0.2 * level) * heart + vColor * (level * 0.75 * pow(max(0.0, 1.0 - d), 2.5)) * (1.0 - heart), heart) * opacity; }",
};
/** The bloom an eye sees round a bright lamp: a soft card that faces the viewer, pulled forward so the wall and floor behind do not slice it. */
const HALO = {
  vertexShader: `uniform vec2 size; varying vec2 q;
void main() { q = position.xy; vec4 c = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); c.xy += position.xy * size; vec4 p = projectionMatrix * c; c.z += 3.0; vec4 near = projectionMatrix * c; p.z = near.z / near.w * p.w; gl_Position = p; }`,
  fragmentShader: `uniform vec3 glow; uniform float opacity; varying vec2 q;
void main() { float d = length(q); gl_FragColor = vec4(pow(glow, vec3(0.6)) * 0.3 * opacity * pow(max(0.0, 1.0 - d), 2.2), 0.0); // only adds light: any alpha here would black out the page's sky behind the canvas
}`,
};
const TV = "media_player.living_room_living_room", TV_STRIP = "light.living_room_tv";
export const tvOn = (states) => !["off", "standby", "unavailable", "unknown"].includes(states[TV].state);
// Thurston's timings and tape measure: seconds out from the wall, seconds down, and the wall itself in plan inches.
const MOUNT = { out: 5, down: 15, wall: 631.4 };
// Walls, caps and headers are built at full height; the vertex shader cuts them, so the cut can animate.
const KIND = { plain: 0, wood: 1, tile: 2, deck: 3, wall: 4, cap: 5, header: 6, lintel: 7 };
const SURFACE = {
  main_bath: ["tile", 0xb9c2c5], laundry: ["tile", 0xb0babd],
  guest_bath: ["tile", 0xb9c2c5], second_floor_hall_bath: ["tile", 0xb9c2c5],
  garage: ["plain", 0x9a9d9e], basement: ["plain", 0x9b9c9a],
  screened_porch: ["plain", 0x7f766a], covered_deck: ["deck", 0x8f7355],
};
const WOOD = ["wood", 0xc6976a];
/** Walls are built this tall; an open room raises its own to its ceiling. */
const RAISED = 204;
/** The living room ceiling from the scan, in inches: 8 ft at its windows, climbing toward the ridge. */
const vault = (z) => Math.min(204, 96 + 0.83 * (z - 190));
const TALL = { "dining table": 30, "couch chaise": 17, couch: 30, tv: 48, bed: 24, "LC4 Chaise": 20, table: 30, "cooktop counter": 36, "sink counter": 36, "fridge counter": 36, fridge: CUT + 14, cooktop: 37, sink: 36.5, "full height cabinet": CUT + 14, oven: CUT + 14 };
const TINT = { couch: 0x7f8b92, "couch chaise": 0x7f8b92, bed: 0xd9d6cf, tv: 0x1b1e20, "dining table": 0x7a5a40, table: 0x7a5a40, "LC4 Chaise": 0x3a3d3f, cooktop: 0x202325, sink: 0x8f979b, oven: 0x3b4043, fridge: 0xa9b0b3 };
// Inches off the floor for the bulb, by fixture symbol.
const BULB = { "mdi:lightbulb": 74, "mdi:chandelier": 74, "mdi:vanity-light": 58, "mdi:image-frame": 50, "hue:table-shade": 34, "mdi:lamp": 40, "hue:signe-gradient-table": 40, "hue:iris": 34, "hue:floor-spot": 8, "mdi:pine-tree": 46, "mdi:light-recessed": 74, "mdi:ceiling-light": 74, "hue:signe-gradient-floor": 34 };

const vertexShader = `
#ifdef MATIC
attribute float roughness;
varying vec3 axle;
varying vec4 casing;
#endif
attribute vec3 color; attribute float kind, roof; attribute vec4 walls; uniform float cut, base, storey, focus; uniform vec4 sides; uniform vec3 place;
varying vec3 vColor, vPos, vNormal, vWorld; varying float vKind;
void main() {
  vec3 q = position;
  float top = cut;
  if (roof > 0.0) { // a wall of the open room, up to its ceiling unless the viewer looks over it
    vec4 lowered = walls * (1.0 - sides);
    top = mix(cut, mix(roof, ${OUTLINE}, max(max(lowered.x, lowered.y), max(lowered.z, lowered.w))), focus);
  }
  if (kind > 6.5) q.y = top > ${(LOW / 12).toFixed(2)} ? q.y + top - ${(FULL / 12).toFixed(4)} : -0.4;
  else if (kind > 5.5) q.y = top > ${(LOW / 12).toFixed(2)} ? min(q.y, top) : -0.4;
  else if (kind > 4.5) q.y += top - ${(FULL / 12).toFixed(4)};
  else if (kind > 3.5) q.y = clamp(q.y, base, top);
  vec4 p = modelMatrix * vec4(q, 1.0);
  vColor = color; vKind = kind; vNormal = mat3(modelMatrix) * normal;
#ifdef MATIC
  casing = vec4(position * 12.0, roughness);
  axle = modelMatrix[0].xyz;
#endif
  vPos = p.xyz - place; vWorld = vPos + vec3(0.0, storey, 0.0);
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
/** The sun through the porch's screens. Whoever uses it has the sun's direction. */
export const SCREENED = `
uniform vec4 net; uniform vec2 mesh; // the porch's screens: its low and high x, where along z they stand and where the house does; how high they reach and how much light they let by
/** What is left of the sun at a spot once it has come through the porch's screens. */
float screened(vec3 p) {
  float left = 1.0, t = (net.z - p.z) / sunDir.z; vec3 hit = p + sunDir * t;
  if (t > 0.0 && hit.x > net.x && hit.x < net.y && hit.y > 0.0 && hit.y < mesh.x) left *= mesh.y;
  for (int i = 0; i < 2; i++) { t = (net[i] - p.x) / sunDir.x; hit = p + sunDir * t; if (t > 0.0 && hit.z > net.z && hit.z < net.w && hit.y > 0.0 && hit.y < mesh.x) left *= mesh.y; }
  return left;
}`;
/** Shared by the house and the yard: the sky, and a sun that only passes real openings. */
export const SUNLIGHT = `
uniform sampler2DShadow shadowMap; uniform mat4 shadowMatrix; uniform vec3 sunDir, sunColor, skyColor; uniform float snow, wet;
${SCREENED}
float softly(sampler2DShadow map, vec3 s) {
#ifdef LEAF
  return texture(map, s); // a leaf is too small to show how soft a shadow is
#endif
  float sum = 0.0, texel = 1.5 / float(textureSize(map, 0).x);
  for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) sum += texture(map, vec3(s.xy + vec2(i, j) * texel, s.z));
  return sum / 25.0;
}
float sunlight(vec3 world, vec3 n) {
  if (sunColor.r < 0.002) return 0.0;
  vec3 s = (shadowMatrix * vec4(world + n * 0.28, 1.0)).xyz;
  if (any(lessThan(s, vec3(0.0))) || any(greaterThan(s, vec3(1.0)))) return 1.0;
  return softly(shadowMap, vec3(s.xy, s.z - 0.0005)) * screened(world);
}`;
export const PLANKS = `
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
vec3 boards(vec3 c, vec2 q, float w, float broken) {
  float row = floor(q.y / w), board = floor((q.x + hash(vec2(row, 3.0)) * 7.0) / 5.0);
  c *= 0.88 + 0.2 * hash(vec2(row, mix(1.0, board, broken)));
  float edge = abs(fract(q.y / w) - 0.5) * 2.0, soft = fwidth(q.y / w) * 2.0;
  return c * (1.0 - 0.22 * smoothstep(0.92 - soft, 1.0, edge) * clamp(1.0 - soft, 0.0, 1.0));
}
vec3 planks(vec3 c, vec2 q) { return boards(c, q, 0.27, 1.0); }
uniform float endwise; // 1 where the boards run along z
vec2 laid(vec2 q) { return endwise > 0.5 ? q.yx : q; }`;
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
#ifdef MATIC
varying vec4 casing;
varying vec3 axle;
uniform vec3 place;
uniform vec2 roll;
uniform bool localLamp[${MAX_LIGHTS}];
float glint(vec3 n, vec3 eye, vec3 l, float rough) {
  float nh = clamp(dot(n, normalize(l + eye)), 0.0, 1.0);
  float a = rough * rough, d = 1.0 + nh * nh * (a * a - 1.0);
  return max(dot(n, l), 0.0) * min(0.65, 0.01 * a * a / (d * d));
}
#endif
${SUNLIGHT}
uniform sampler2DArray maps; uniform vec4 grid; uniform int count; uniform float opacity, dayLayer, dim, focus;
uniform vec3 lightPos[${MAX_LIGHTS}]; uniform vec3 lightColor[${MAX_LIGHTS}];
uniform vec4 beam[${MAX_LIGHTS}]; uniform int layer[${MAX_LIGHTS}];
uniform vec3 focusBox[6]; uniform vec3 focusSize[6];
varying vec3 vColor, vPos, vNormal, vWorld; varying float vKind;
${PLANKS}
void main() {
  vec3 n = normalize(vNormal);
  vec3 albedo = vColor;
#ifdef MATIC
  float rough = casing.w;
  vec3 eye = normalize(cameraPosition - place - vPos);
  if (abs(vKind + 1.0) < 0.5) {
    vec2 radial = casing.yz - vec2(3.1, -1.08);
    float angle = atan(radial.y, radial.x) + (casing.x > 0.0 ? roll.x : roll.y);
    float rib = angle * (56.0 / 6.2831853);
    float width = fwidth(rib), detail = 1.0 - smoothstep(0.18, 0.65, width);
    float edge = smoothstep(2.98, 3.08, length(radial));
    float flank = fract(rib) - 0.5;
    float groove = 1.0 - smoothstep(0.035, 0.17 + 0.25 * width, abs(flank));
    vec3 tangent = cross(axle, n);
    n = normalize(n - tangent * sign(flank) * groove * (1.0 - groove) * 2.4 * edge * detail);
    albedo *= 0.74 + edge * (0.42 - 0.88 * detail * groove);
  } else if (vKind < -2.5) {
    vec2 pixel = casing.xz * 9.0;
    float dotMask = 1.0 - smoothstep(0.12, 0.4, length(fract(pixel) - 0.5));
    albedo += vec3(0.04, 0.07, 0.09) * dotMask * (1.0 - smoothstep(0.28, 0.7, fwidth(pixel.x)));
  }
#endif
  if (vKind > 0.5 && vKind < 3.5 && n.y > 0.5) {
    if (vKind < 1.5) albedo = planks(albedo, laid(vPos.xz));
    else if (vKind > 2.5) albedo = boards(albedo, vPos.zx, 0.5, 0.0);
    else {
      vec2 t = abs(fract(vPos.xz) - 0.5) * 2.0; float soft = fwidth(vPos.x) * 2.0;
      albedo *= 1.0 - 0.16 * smoothstep(0.93 - soft, 1.0, max(t.x, t.y)) * clamp(1.0 - soft, 0.0, 1.0);
    }
  }
  vec2 uv = (vPos.xz + n.xz * 0.45 - grid.xy) / grid.zw;
  float capped = max(step(4.5, vKind) * step(vKind, 5.5), step(6.5, vKind));
  float ao = n.y > 0.5 && vPos.y > 0.4 ? 1.0 : mix(1.0, texture(maps, vec3(uv, 0.0)).r, 0.55);
  float day = mix(texture(maps, vec3(uv, dayLayer)).r, 0.35, capped), outdoors = smoothstep(0.88, 0.98, day);
  if (vKind < 5.5) albedo = mix(albedo * (1.0 - 0.3 * wet * outdoors * step(0.5, n.y)), vec3(0.86, 0.9, 0.95), snow * outdoors * smoothstep(0.4, 0.8, n.y) * step(2.5, vKind));
  vec3 lit = vec3(0.034, 0.038, 0.045) + skyColor * mix(0.3 + 1.1 * day, 1.0, outdoors) * (0.7 + 0.3 * n.y) * ao;
  vec3 direct = sunColor * sunlight(vWorld, n) * (1.0 - capped);
  lit += direct * max(dot(n, sunDir), 0.0);
#ifdef MATIC
  vec3 ray = reflect(-eye, n);
  float nv = clamp(dot(n, eye), 0.0, 1.0), f = 0.04 + (0.96 - rough) * pow(1.0 - nv, 5.0);
  float ceiling = smoothstep(-rough, rough, ray.y);
  albedo = albedo * (1.0 - f) + ${SATIN_REFLECTION};
  vec3 sheen = direct * glint(n, eye, sunDir, rough);
#endif
  for (int i = 0; i < ${MAX_LIGHTS}; i++) {
    if (i >= count) break;
#ifdef MATIC
    if (layer[i] < 0 && !localLamp[i]) continue;
#else
    if (layer[i] < 0) continue;
#endif
    vec3 d = lightPos[i] - vPos; float r2 = dot(d, d); vec3 l = d / sqrt(r2 + 0.01);
    float seen = layer[i] < 0 ? 1.0 : texture(maps, vec3(uv, float(layer[i]))).r;
    float shape = 1.0;
    if (beam[i].z > 0.0) shape = 0.75 + 2.4 * smoothstep(beam[i].z, 1.0, dot(-normalize(l.xz + 1e-4), beam[i].xy));
    lit += lightColor[i] * seen * shape * (0.25 + 0.75 * max(dot(n, l), 0.0)) * 34.0 / (r2 + 14.0);
#ifdef MATIC
    sheen += lightColor[i] * seen * shape * glint(n, eye, l, rough) * 34.0 / (r2 + 14.0);
#endif
  }
#ifdef MATIC
  albedo = albedo * lit + sheen;
  if (abs(vKind + 2.0) < 0.5) albedo += 1.65 * vColor;
  lit = vec3(1.0);
#endif
  float inside = 0.0;
  for (int i = 0; i < 6; i++) {
    vec2 q = abs(vPos.xz - focusBox[i].xy) - focusSize[i].xy;
    inside = max(inside, 1.0 - smoothstep(0.0, 0.5, max(q.x, q.y)));
  }
  lit *= mix(1.0, mix(0.3, 1.0, inside), focus) * dim;
  vec3 c = 1.0 - exp(-albedo * lit * 1.35);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity);
}`;

const EVERGREEN = evergreen({ vertexShader, fragmentShader });

/** The shadow a pet leaves on what it lies on, baked into the alpha of its corners. */
const PET_SHADE = {
  vertexShader: "attribute vec4 color; varying float dark;\nvoid main() { dark = color.a; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: "varying float dark; uniform float opacity;\nvoid main() { gl_FragColor = vec4(0.0, 0.0, 0.0, dark * opacity); }",
};

/** Readies a geometry for the house's own material, in one color. */
export const paint = (geometry, color, kind = "plain") => {
  const g = geometry.index ? geometry.toNonIndexed() : geometry;
  const n = g.attributes.position.count;
  const c = new THREE.Color(color), colors = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) colors.set([c.r, c.g, c.b], i * 3);
  g.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  g.setAttribute("kind", new THREE.BufferAttribute(new Float32Array(n).fill(KIND[kind]), 1));
  g.deleteAttribute("uv");
  return g;
};
const box = (x, z, w, d, y0, y1, color, kind, rot = 0) =>
  paint(new THREE.BoxGeometry(w * FT, (y1 - y0) * FT, d * FT).rotateY((-rot * Math.PI) / 180).translate(x * FT, ((y0 + y1) / 2) * FT, z * FT), color, kind);
const slab = ([x, z, w, d], y0, y1, color, kind) => box(x + w / 2, z + d / 2, w, d, y0, y1, color, kind);
/** Bends a slab's top to follow a height in inches along z. Given a thickness, the underside follows and the top rides that far above. */
const follow = (g, height, thick) => {
  const p = g.attributes.position, box = new THREE.Box3().setFromBufferAttribute(p), mid = (box.min.y + box.max.y) / 2;
  for (let i = 0; i < p.count; i++) if (thick || p.getY(i) > mid) p.setY(i, (height(p.getZ(i) / FT) + (thick && p.getY(i) > mid ? thick : 0)) * FT);
  return g;
};
/** An upright outline of (x, y) points in inches, given depth from z0 to z1: a gable, or a vaulted ceiling seen end on. */
const prism = (points, z0, z1, color, kind) =>
  paint(new THREE.ExtrudeGeometry(new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x * FT, y * FT))), { depth: (z1 - z0) * FT, bevelEnabled: false }).translate(0, 0, z0 * FT), color, kind);
/** An outline of (x, z) points in inches, lying flat, given height from y0 to y1. */
const flat = (points, y0, y1, color, kind) =>
  paint(new THREE.ExtrudeGeometry(new THREE.Shape(points.map(([x, z]) => new THREE.Vector2(x * FT, -z * FT))), { depth: (y1 - y0) * FT, bevelEnabled: false }).rotateX(-Math.PI / 2).translate(0, y0 * FT, 0), color, kind);
/** How high an open room's ceiling is at a spot, in inches. Its roof is [top, foot, slope, start], climbing with z from `start`; or, with a ridge as the fifth number, climbing with x to that ridge from `start` inches either side. A sixth is the z the ridge begins at; before it the ceiling is flat at `top`. */
const ceilingAt = ([top, foot, slope, start, ridge, from = -1e6], x, z) => z < from ? top : Math.min(top, Math.max(foot - 1, foot + slope * (ridge ? start - Math.abs(x - ridge) : z - start)));
/** The same where a flat ceiling climbs into a well round sloped glass: along its `line` of (x, y) corners inside its rectangle and the walls round it, and flat outside. */
const wellAt = ({ rect: [a, b, , d], line }, x, z) => {
  if (x <= a || z > b + d) return line[0][1];
  const i = Math.max(1, line.findIndex(([at]) => at >= x)), [[x0, y0], [x1, y1]] = x > line.at(-1)[0] ? [line.at(-1), line.at(-1)] : [line[i - 1], line[i]];
  return y0 + ((y1 - y0) * (x - x0)) / (x1 - x0 || 1);
};
/** What is left of a rectangle, as rectangles, once another is cut out of it. */
const without = ([x, z, w, d], [hx, hz, hw, hd]) => {
  const a = Math.max(x, hx), b = Math.min(x + w, hx + hw), c = Math.max(z, hz), e = Math.min(z + d, hz + hd);
  return a >= b || c >= e ? [[x, z, w, d]] : [[x, z, a - x, d], [b, z, x + w - b, d], [a, z, b - a, c - z], [a, e, b - a, z + d - e]].filter(([, , p, q]) => p > 0.01 && q > 0.01);
};
/** An end wall's outline, (z, y) points in inches, given depth from x0 to x1. */
const endwise = (points, x0, x1) => { const g = prism(points, x0, x1, 0), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getZ(i), p.getY(i), p.getX(i)); return g; };
const rod = (x, z, r, y0, y1, color, top = r) =>
  paint(new THREE.CylinderGeometry(top * FT, r * FT, (y1 - y0) * FT, 20).translate(x * FT, ((y0 + y1) / 2) * FT, z * FT), color);

/** Where the front door's visitors and packages are, in inches; `floor` is the porch's height. */
export const PORCH = { entity: "camera.front_porch", x: 668, z: 738, floor: -3.6 };

/** A soft dark patch, `w` by `d` inches, under something that moves and so has no baked shadow. */
const shadow = (w, d, opacity) => new THREE.Mesh(new THREE.PlaneGeometry(w * FT, d * FT).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { opacity }, vertexShader: "varying vec2 q; void main() { q = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }", fragmentShader: "varying vec2 q; uniform float opacity; void main() { gl_FragColor = vec4(0.0, 0.0, 0.0, 0.5 * opacity * smoothstep(1.0, 0.45, length(q))); }" }));

/** One leaf of a modeled front door, which stands to its full height in the open room and is cut with the walls otherwise. */
export const hinged = (g, side = 3) => { const n = g.attributes.position.count; return g.setAttribute("roof", new THREE.BufferAttribute(new Float32Array(n).fill(94 / 12), 1)).setAttribute("walls", new THREE.BufferAttribute(Uint8Array.from({ length: n * 4 }, (_, i) => +(i % 4 === side)), 4)); };
/** Walls of the open room rise to its ceiling; until then every wall stops at the floor's cut. */
const raisable = (g) => { const n = g.attributes.position.count; return g.setAttribute("roof", new THREE.BufferAttribute(new Float32Array(n), 1)).setAttribute("walls", new THREE.BufferAttribute(new Uint8Array(n * 4), 4)); };

// Only the standalone demo drives lanes. A room report gives no route between fixes.
function placeMatic(f, robot) {
  robot.visible = f.reported !== null;
  if (!robot.visible) return true;
  if (!f.reported) return false;
  robot.position.set(f.reported[0] * FT, 0.3 * FT, f.reported[1] * FT);
  robot.rotation.y = f.yaw ?? f.parked ?? 0;
  return true;
}

export class Floor {
  constructor(data, rooms, lightmap, shared, buildFan, modeled) {
    Object.assign(this, { rooms, modeled: new Map(modeled.map((m) => [m.id, m])), buildFan, fans: [] });
    this.data = data;
    this.id = data.id;
    this.group = new THREE.Group();
    const { grid } = data;
    const texture = new THREE.DataArrayTexture(lightmap.subarray(grid.offset, grid.offset + grid.w * grid.h * grid.layers), grid.w, grid.h, grid.layers);
    texture.format = THREE.RedFormat;
    texture.minFilter = texture.magFilter = THREE.LinearFilter;
    texture.unpackAlignment = 1;
    texture.needsUpdate = true;
    const array = (make) => Array.from({ length: MAX_LIGHTS }, make);
    this.uniforms = {
      ...shared, cut: { value: CUT * FT }, base: { value: -0.5 }, beside: { value: new THREE.Vector4() }, storey: { value: 0 }, endwise: { value: +(data.id === "second") }, place: { value: this.group.position }, dayLayer: { value: grid.day }, dim: { value: 1 },
      maps: { value: texture },
      grid: { value: new THREE.Vector4(grid.x * FT, grid.y * FT, grid.w * 3 * FT, grid.h * 3 * FT) },
      count: { value: 0 }, opacity: { value: 1 },
      lightPos: { value: array(() => new THREE.Vector3()) }, lightColor: { value: array(() => new THREE.Vector3()) },
      beam: { value: array(() => new THREE.Vector4()) }, layer: { value: new Int32Array(MAX_LIGHTS) },
      focus: { value: 0 },
      focusBox: { value: Array.from({ length: 6 }, () => new THREE.Vector3()) },
      focusSize: { value: Array.from({ length: 6 }, () => new THREE.Vector3(-99, -99, 0)) },
    };
    this.material = new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader, fragmentShader, transparent: true });
    this.glows = [];
    this.furred = [];
    this.lamps = [];
    this.extras = [];
    this.updates = [];
    this.time = 0;
    this.build(rooms);
  }

  mesh(geometry) {
    const mesh = new THREE.Mesh(geometry, this.material);
    this.group.add(mesh);
    return mesh;
  }

  build(rooms) {
    const { walls, windows, slabs, furniture, fixtures, gables = [], wells = [], stops = [], passing = [], heads = {}, decks = [] } = this.data;
    const parts = [], inside = slabs.filter((s) => !s.open);
    const wallColor = 0xd9d0c0;
    if (this.id === "second") {
      // Close the unoccupied parts of the section, leaving the stair and the two double-height spaces open. Heights are relative to the upstairs deck.
      const slate = 0x49484a, kitchen = this.data.wellsBelow.find((w) => w.room === "kitchen");
      const { rect: [, start, , depth], line: [left, peak, right], glass } = kitchen;
      const lip = [glass.from, wellAt(kitchen, glass.from, start)];
      const lid = (points, from, to, color) => prism([...points, ...points.toReversed().map(([x, y]) => [x, y + 9])], from, to, color).translate(0, -107 * FT, 0);
      const cuts = [start - 4, ...glass.z.flat(), start + depth + 4];
      for (let i = 1; i < cuts.length; i++) parts.push(lid([lip, right], cuts[i - 1], cuts[i], i % 2 ? slate : 0x658398));
      parts.push(
        slab([350, 182, 277, 150], -8, -1, wallColor),
        lid([[908, left[1]], left, peak, lip], cuts[0], cuts.at(-1), slate),
        slab([908, cuts.at(-1), 67, 638 - cuts.at(-1)], -8, -1, wallColor),
        slab([750, 636, 178, 151], -8, -1, wallColor),
        slab([350, 332, 43, 311], -8, -1, wallColor),
        slab([551, 641, 38, 121], -8, -1, wallColor),
        prism([[321, -12], [391, 49], [391, -20], [321, -20]], 468, 644, slate),
        prism([[321, -12], [410, 65], [410, 57], [321, -20]], 644, 773, slate),
        prism([[350, -12], [410, -12], [410, 57], [350, 5]], 644, 761, 0x887e72),
        prism([[551, 54], [629, -12], [629, -20], [551, 46]], 711, 773, slate),
        prism([[551, -12], [608, -12], [608, -2], [551, 46]], 711, 761, 0x887e72),
        prism([[551, 54], [588, 23], [588, -20], [551, -20]], 642, 711, slate),
        prism([[773, 26], [835.8, 82], [943.6, -14], [943.6, -22], [835.8, 74], [773, 18]], 636.5, 801, slate),
        prism([[728, -14], [773, 26], [773, 18], [728, -22]], 711, 801, slate),
      );
    }
    // remembers which wall or opening a piece belongs to, for raising it when a room opens; `reach` is how far it may stand from the room it bounds
    const bounding = (rect, reach, ...pieces) => { for (const g of pieces) g.userData = { rect, reach }; parts.push(...pieces); };
    const bends = [...this.modeled.values()].filter((m) => m.roof[2] && !m.roof[4]).map(({ roof: [top, foot, slope, start] }) => start + (top - foot) / slope);
    for (const [x, z, w, d] of walls) {
      const cuts = [z, ...[...bends, ...stops.map(([, at]) => at)].filter((b) => z < b && b < z + d).sort((a, b) => a - b), z + d];
      cuts.slice(1).forEach((to, i) => { const r = [x, cuts[i], w, to - cuts[i]]; bounding([x, z, w, d], 1.2, slab(r, this.id === "main" ? -40 : -6, RAISED, wallColor, "wall"), slab(r, FULL, FULL + 0.6, 0x4b5358, "cap")); });
    }
    for (const { room, rect: [x, z, w, d] } of inside) {
      if (decks.some((deck) => deck.room === room)) continue;
      const [kind, color] = SURFACE[room] || WOOD;
      // Basement slabs meet across an 8½-inch gap under the partition.
      const grow = rooms[room].outdoor ? 0 : this.id === "basement" ? 4.5 : 3.5;
      const low = rooms[room].sunk ?? 0, r = [x - grow, z - grow, w + grow * 2, d + grow * 2];
      parts.push(slab(r, -6 - low, -low, color, kind));
      if (low) for (const side of [[r[0], r[1], 3, r[3]], [r[0] + r[2] - 3, r[1], 3, r[3]], [r[0], r[1], r[2], 3], [r[0], r[1] + r[3] - 3, r[2], 3]]) {
        const out = this.data.doors.find(([x1, z1, x2, z2]) => x1 === x2 && side[2] === 3 && Math.abs(x1 - side[0]) < 6 && z1 > side[1] && z2 < side[1] + side[3] && z2 - z1 > 100);
        for (const at of out ? [[side[0], side[1], 3, out[1] - side[1]], [side[0], out[3], 3, side[1] + side[3] - out[3]]] : [side]) parts.push(slab(at, -low, -5, wallColor));
      } // the house stands on a step round it
    }
    // what spans an opening needs a corner under a ridge, to follow it
    const ridges = [...[...this.modeled.values()].flatMap((m) => m.roof[4] ?? []), ...wells.map((w) => w.line[1][0])], split = ([x, z, w, d]) => { const r = ridges.find((r) => x - w / 2 < r && r < x + w / 2); return r ? [[x - w / 2, r], [r, x + w / 2]].map(([a, b]) => [(a + b) / 2, z, b - a, d]) : [[x, z, w, d]]; };
    for (const [x1, z1, x2, z2, low = SILL, high = HEAD] of windows) {
      const long = [(x1 + x2) / 2, (z1 + z2) / 2, Math.max(Math.abs(x2 - x1), 5), Math.max(Math.abs(z2 - z1), 5)];
      bounding([Math.min(x1, x2), Math.min(z1, z2), Math.abs(x2 - x1), Math.abs(z2 - z1)], 5, box(...long, this.id === "main" ? -40 : -6, low, wallColor, "wall"), ...split(long).flatMap((at) => [...(high < FULL ? [box(...at, high, RAISED, wallColor, "header")] : []), box(...at, FULL, FULL + 0.6, 0x4b5358, "lintel")]));
    }
    for (const { fronts } of gables) for (const { z: [z0, z1], over = [] } of fronts) for (const shape of over) { const xs = shape.map(([x]) => x), x = Math.min(...xs); bounding([x, (z0 + z1) / 2, Math.max(...xs) - x, 0], 5, prism(shape, z0, z1, wallColor, "header")); }
    for (const [x1, z1, x2, z2, high = HEAD] of this.data.doors) {
      const at = [(x1 + x2) / 2, (z1 + z2) / 2, x2 - x1 || 6, z2 - z1 || 6];
      const from = parts.length, only = heads[[x1, z1]]; // the one room that raises what is over this door, where the wall it belongs to does not rise with the other
      bounding([x1, z1, x2 - x1, z2 - z1], 5, ...split(at).flatMap((at) => [box(...at, high, RAISED, wallColor, "header"), box(...at, FULL, FULL + 0.6, 0x4b5358, "lintel")]));
      if (only) for (const g of parts.slice(from)) g.userData.only = only;
    }
    const room = (x, z) => slabs.find(({ rect: [a, b, w, d] }) => x > a && z > b && x < a + w && z < b + d)?.room;
    for (const f of furniture) {
      const own = room(f.x, f.y);
      if (this.modeled.has(own)) continue;
      if (f.kind === "light") {
        if (f.label === "chandelier" || f.label === "pendant") parts.push(rod(f.x, f.y, 0.6, 62, 84, 0x565d61), rod(f.x, f.y, f.label === "chandelier" ? 11 : 6, 56, 63, 0xc9c5ba, 3));
        continue;
      }
      if (f.label.startsWith("overhead")) continue;
      const h = TALL[f.label];
      if (!h) throw new Error(`No height for "${f.label}"`);
      const tint = TINT[f.label] ?? 0xc8c9c5;
      if (f.label === "bed") {
        parts.push(box(f.x, f.y, f.w, f.d, 0, 14, 0x6c5442), box(f.x + 2, f.y, f.w - 6, f.d - 4, 14, h, tint));
        for (const s of [-1, 1]) parts.push(box(f.x - f.w / 2 + 14, f.y + s * 16, 16, 24, h, h + 5, 0xf2f0ea));
        parts.push(box(f.x - f.w / 2, f.y, 3, f.d + 4, 0, 42, 0x6c5442));
      } else if (f.label.includes("table")) {
        parts.push(box(f.x, f.y, f.w, f.d, h - 2, h, tint, "plain", f.rot));
        const wide = f.rot === 90 ? [f.d, f.w] : [f.w, f.d];
        for (const a of [-1, 1]) for (const b of [-1, 1]) parts.push(box(f.x + a * (wide[0] / 2 - 4), f.y + b * (wide[1] / 2 - 4), 3, 3, 0, h - 2, tint));
      } else if (f.label.startsWith("couch")) {
        parts.push(box(f.x, f.y, f.w, f.d, 3, 17, tint, "plain", f.rot));
        if (f.label === "couch") parts.push(box(f.x + f.w / 2 - 4, f.y, 8, f.d, 17, h, tint));
      } else if (f.label === "tv") parts.push(box(f.x, f.y, 16, f.d + 6, 0, 18, 0x5d4a3a), box(f.x, f.y, 3, f.d, 21, 60, tint));
      else {
        parts.push(box(f.x, f.y, f.w, f.d, 0, h, tint, "plain", f.rot));
        if (f.label.endsWith("counter")) parts.push(box(f.x, f.y, f.w + 1, f.d + 1, h, h + 1.2, 0x44494b));
      }
    }
    for (const f of fixtures) if (f.entity.startsWith("light.")) this.lamp(f, parts);
    let from = 0;
    this.bounds = [];
    for (const g of parts) { const n = g.attributes.position.count; if (g.userData.rect) this.bounds.push({ ...g.userData, from, to: from + n }); from += n; }
    this.shell = raisable(mergeGeometries(parts));
    this.standing = this.mesh(this.shell);
    for (const m of this.modeled.values()) { const { boards } = rooms[m.room]; this.group.add(Object.assign(m.build(boards ? { ...this.uniforms, endwise: { value: +(boards === "z") } } : this.uniforms, { value: 0 }), { name: m.id })); }
    for (const fan of this.data.fans) this.ceilingFan(fan);

    const own = ([x1, z1, x2, z2]) => inside.some(({ room, rect: [x, z, w, d] }) => this.modeled.has(room) && Math.max(x1, x) - Math.min(x2, x + w) < 8 && Math.max(z1, z) - Math.min(z2, z + d) < 8); // a modeled room has its own glass
    const panes = windows.filter((w) => !own(w)).map(([x1, z1, x2, z2, low = SILL]) => box((x1 + x2) / 2, (z1 + z2) / 2, Math.max(Math.abs(x2 - x1), 2), Math.max(Math.abs(z2 - z1), 2), low, CUT, 0xffffff, "header"));
    if (panes.length) this.group.add(this.windows = new THREE.Mesh(raisable(mergeGeometries(panes)), new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader, fragmentShader: "uniform float opacity; void main() { gl_FragColor = vec4(0.61, 0.77, 0.87, 0.2 * opacity); }", transparent: true, depthWrite: false })));

    this.targets = new THREE.Group();
    this.targets.visible = false;
    for (const { room, rect: [x, z, w, d] } of slabs) {
      const target = new THREE.Mesh(new THREE.BoxGeometry(w * FT, 0.1, d * FT));
      target.position.set((x + w / 2) * FT, 0, (z + d / 2) * FT);
      target.userData.room = room;
      this.targets.add(target);
    }
    this.group.add(this.targets);

    this.devices(fixtures);
    // lights on the other storey have their lamps there, and here only what they throw
    for (const f of passing) this.glows.push({ fixture: Object.assign(f, { height: f.high }), mesh: new THREE.Mesh(), level: 0, color: new THREE.Color(1, 1, 1) });
    for (const m of this.modeled.values()) if (m.far.loose.tree) this.tree(m);
  }

  emissive(geometry, color) {
    const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color, transparent: true }));
    this.group.add(mesh);
    this.lamps.push(mesh);
    return mesh;
  }

  /** The foyer's modeled front doors, hung on their hinges. The one with the lock opens into the house. */
  frontDoor({ entity: lock, room }, contact) {
    const foyer = this.modeled.get(room), yard = this.modeled.get("front_yard"), lifted = { value: 0 }, sides = { value: new THREE.Vector4(1, 1, 1, 1) }, [x0, z, x1] = this.data.doors.find((d) => d[4]), wide = 27.8, uniforms = { ...this.uniforms, lifted, sides };
    const material = new THREE.ShaderMaterial({ uniforms, vertexShader: vertexShader.replaceAll("focus", "lifted"), fragmentShader, transparent: true });
    // rippled glass: it lets the day in, shows no more of the yard than its color, and goes dark at night once the foyer is lit
    const glass = new THREE.ShaderMaterial({ uniforms: { ...uniforms, fill: foyer.uniforms.fill }, vertexShader: material.vertexShader, transparent: true, depthWrite: false, side: THREE.DoubleSide, fragmentShader: `${SUNLIGHT} uniform float opacity, fill; uniform int count; uniform vec3 lightPos[${MAX_LIGHTS}], lightColor[${MAX_LIGHTS}]; varying vec3 vPos, vWorld;
float drop(vec2 p) { vec2 i = floor(p); p -= i; p = p * p * (3.0 - 2.0 * p); vec4 h = fract(sin(vec4(dot(i, vec2(12.99, 78.23)), dot(i + vec2(1.0, 0.0), vec2(12.99, 78.23)), dot(i + vec2(0.0, 1.0), vec2(12.99, 78.23)), dot(i + 1.0, vec2(12.99, 78.23)))) * 43758.5); return mix(mix(h.x, h.y, p.x), mix(h.z, h.w, p.x), p.y); }
void main() { vec3 lit = vec3(0.0); if (cameraPosition.z > vWorld.z) for (int i = 0; i < ${MAX_LIGHTS}; i++) { if (i >= count) break; vec3 d = lightPos[i] - vPos; lit += lightColor[i] * step(d.z, 0.0) * 8.0 / (dot(d, d) + 9.0); } // from outside, whatever burns in the foyer
float dusk = cameraPosition.z > vWorld.z ? min(1.0, 1.4 * skyColor.b) : 1.0; // and at night next to nothing of the sky
float wave = mix(0.55 * drop(vPos.xy * vec2(7.0, 3.0)) + 0.45 * drop(vPos.xy * vec2(19.0, 9.0)), 0.5, clamp(4.0 * fwidth(vPos.x), 0.0, 1.0)); vec3 c = 1.0 - exp(-(dusk * skyColor * fill * mix(vec3(0.6, 0.72, 0.62), vec3(1.6), smoothstep(2.0, 7.0, vPos.y + wave)) * (0.7 + 0.6 * wave) + sunColor * 0.04 + 0.02 + lit) * 1.35); gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), 0.78 * opacity); }` });
    const hang = (name, x, way) => {
      const door = new THREE.Mesh(foyer.shown.loose[name], material), pane = new THREE.Mesh(hinged(box((-way * wide) / 2, 0, wide - 5, 0.5, 8, 89, 0xffffff, "wall")), glass);
      door.name = name;
      door.position.set(x * FT, 0, z * FT);
      pane.renderOrder = 4; // over the yard and the room, which it does not hide
      this.group.add(door.add(pane));
      return door;
    };
    hang("leaf_fixed", x0 + 1.7, -1);
    const swing = hang("leaf", x1 - 1.7, 1), bolt = this.emissive(paint(new THREE.CylinderGeometry(0.75 * FT, 0.75 * FT, 5 * FT, 20).rotateX(Math.PI / 2), 0xffffff), 0xffffff);
    bolt.position.set((2.6 - wide) * FT, 48.6 * FT, 0);
    swing.add(bolt);
    this.updates.push((states) => {
      const outside = yard.uniforms.inFocus.value;
      lifted.value = this.uniforms.focus.value * Math.max(foyer.uniforms.inFocus.value, outside);
      sides.value.w = outside ? this.uniforms.sides.value.z : this.uniforms.sides.value.w; // the yard's north is the foyer's south
      bolt.visible = sides.value.w > 0.5 || lifted.value < 0.5;
      bolt.material.color.set(states[lock].state === "locked" ? 0x5abb88 : 0xff5a36);
      return { on: swing.rotation, key: "y", to: states[contact].state === "on" ? -1.3 : 0 };
    });
  }

  /** What a wall thermostat shows: its room's temperature while it rests, and where it is heading on orange or blue while it works. It goes with the wall it hangs on. */
  thermostat({ entity, room, x, y: z, high, facing }) {
    const canvas = Object.assign(document.createElement("canvas"), { width: 128, height: 128 }), pen = canvas.getContext("2d"), map = new THREE.CanvasTexture(canvas), { inFocus } = this.modeled.get(room).uniforms;
    const face = new THREE.Mesh(new THREE.CircleGeometry(1.68 * FT, 40), new THREE.MeshBasicMaterial({ map, transparent: true }));
    face.position.set(x * FT, high * FT, (z + facing * 0.12) * FT);
    if (facing < 0) face.rotation.y = Math.PI;
    this.group.add(face);
    this.lamps.push(face);
    let drawn;
    this.updates.push((states) => {
      const s = states[entity], busy = { heating: "#e8684a", cooling: "#3f9fe0" }[s.action], goal = s.state === "heat_cool" ? (s.action === "cooling" ? s.target_temp_high : s.target_temp_low) : s.temperature, key = [busy, goal, s.current_temperature].join();
      face.visible = this.uniforms.focus.value * inFocus.value * this.uniforms.sides.value.getComponent(facing > 0 ? 2 : 3) > 0.9;
      if (key === drawn) return;
      drawn = key;
      pen.fillStyle = busy ?? "#0b0d0f"; pen.fillRect(0, 0, 128, 128);
      pen.fillStyle = busy ? "#fff" : "#aeb6b9"; pen.textAlign = "center"; pen.textBaseline = "middle"; pen.font = "500 52px Hanken Grotesk Variable, sans-serif"; pen.fillText(Math.round(busy ? goal : s.current_temperature), 64, 67);
      map.needsUpdate = true;
    });
  }

  /** Two leaves; the one that opens hangs from the +x jamb. `inward` is the side it swings to: 1 for +z, -1 for -z. */
  doubleDoor(lock, contact, leaf, inward, color) {
    const { x, y: z } = this.data.fixtures.find((f) => f.entity === lock);
    const panels = (cx) => [box(cx, 0, leaf - 0.4, 1.8, 0.5, 10, color, "wall"), box(cx, 0, leaf - 0.4, 1.8, 75, 82, color, "wall"), ...[-1, 1].map((s) => box(cx + s * (leaf / 2 - 2.2), 0, 4, 1.8, 10, 75, color, "wall"))];
    const deck = this.modeled.get("covered_deck"), sides = { value: new THREE.Vector4(1, 1, 1, 1) };
    const material = new THREE.ShaderMaterial({ uniforms: { ...this.uniforms, sides }, vertexShader, fragmentShader, transparent: true });
    const hang = (...parts) => new THREE.Mesh(hinged(mergeGeometries([...panels(-leaf / 2), ...parts]), 2), material);
    const fixed = hang(box(0, -1, 1, 0.45, 0.5, 80, color, "wall"));
    fixed.position.set(x * FT, 0, z * FT);
    const handle = -leaf + 2.5;
    const swing = hang(box(handle, 0, 3.4, 3.5, 39, 44, 0x46423e, "wall"), box(handle, 0, 2.7, 4, 33, 36, 0x46423e, "wall"), box(handle, -2.5, 2.2, 2.8, 33.4, 35.6, 0x615a50, "wall"));
    swing.position.set((x + leaf) * FT, 0, z * FT);
    this.walkout = [fixed, swing];
    this.group.add(fixed, swing);
    const bolt = this.emissive(paint(new THREE.SphereGeometry(0.42 * FT, 12, 10), 0xffffff), 0xffffff);
    bolt.position.set(handle * FT, 42 * FT, -1.76 * FT);
    swing.add(bolt);
    this.updates.push((states) => {
      sides.value.z = deck.uniforms.inFocus.value ? this.uniforms.sides.value.w : this.uniforms.sides.value.z;
      bolt.visible = sides.value.z > 0.5 || this.uniforms.focus.value < 0.5;
      bolt.material.color.set(states[lock].state === "locked" ? 0x5abb88 : 0xff5a36);
      const to = states[contact].state === "on" ? 1.3 * inward : 0;
      return { on: swing.rotation, key: "y", to, recast: swing.rotation.y !== to };
    });
  }

  devices(fixtures) {
    const at = (entity) => fixtures.find((f) => f.entity === entity);
    if (this.id === "main") {
      this.frontDoor(at("lock.foyer_front_door"), "binary_sensor.front_door_contact");
      garage(this);
      // a package on the front porch, taped along its top, with a label
      const parcel = this.mesh(mergeGeometries([box(0, 0, 19, 14, 0, 12, 0xb98a58), box(0, 0, 19.2, 2.2, 0.1, 12.2, 0xd9b98c), box(4.5, 3.8, 6, 4, 12, 12.25, 0xf1efe9)]).rotateY(0.3));
      parcel.position.set(PORCH.x * FT, PORCH.floor * FT, PORCH.z * FT);
      this.updates.push((states) => { parcel.visible = states[PORCH.entity].parcel; });
      this.television(at(TV));
      this.speaker(at("media_player.main_bedroom_homepod"), [rod(0, 0, 2.8, 29, 35.4, 0x2c3033, 2.6)], rod(0, 0, 1.6, 35.4, 35.8, 0xffffff));
      // the lit face of the display on the counter, over the one in model/kitchen.py
      const face = () => box(0, 0, 6.2, 0.06, 0, 3.85, 0xffffff).rotateX(-Math.PI / 9).rotateY((-46 * Math.PI) / 180).translate(-0.97 * FT, 36.8 * FT, 0.94 * FT);
      this.speaker(at("media_player.kitchen_homeview"), [face()], face().translate(-0.08 * FT, 0, 0.08 * FT));
      const brew = at("switch.espresso_machine_power");
      // the ring round its power button, on the machine in model/kitchen.py
      const lamp = this.emissive(paint(new THREE.TorusGeometry(0.62 * FT, 0.09 * FT, 6, 24).rotateY(Math.PI / 2), 0xffffff), 0xffffff);
      lamp.position.set(brew.x * FT, 47.6 * FT, brew.y * FT);
      this.updates.push((states) => { lamp.material.color.set(states[brew.entity].state === "on" ? 0xffa43a : 0x3a3024); });
    }
    if (this.id === "basement") this.doubleDoor("lock.basement_door", "binary_sensor.basement_door_contact", 30.7, 1, 0xc4bcae);
    if (this.id === "second") {
      // the lit face of the Nest Hub on his desk, over the one in model/thurston_office.py
      const face = () => box(0, 0, 6.2, 0.06, 0, 3.85, 0xffffff).rotateX(-Math.PI / 9).rotateY((24 * Math.PI) / 180).translate(0.36 * FT, 27.8 * FT, 1.55 * FT);
      this.speaker(at("media_player.thurston_office_nest_hub"), [face()], face().translate(0.04 * FT, 0, 0.08 * FT));
    }
    for (const f of fixtures.filter((f) => f.entity.startsWith("climate."))) {
      if (f.facing) { this.thermostat(f); continue; }
      const ring = this.emissive(paint(new THREE.TorusGeometry(3 * FT, 0.8 * FT, 10, 28).rotateX(Math.PI / 2).translate(f.x * FT, 46 * FT, f.y * FT), 0xffffff), 0xffffff);
      this.mesh(rod(f.x, f.y, 2.6, 45, 46.6, 0x1b1e20));
      this.updates.push((states) => { ring.material.color.set({ heating: 0xe8684a, cooling: 0x6db4e6 }[states[f.entity].action] ?? 0x5d666b); });
    }
    for (const f of fixtures.filter((f) => f.entity.startsWith("vacuum."))) {
      if (this.modeled.get(f.room)?.far.loose.matic) { this.matic(f); continue; }
      const robot = this.mesh(mergeGeometries([rod(0, 0, 8, 1, 8, 0xe7e6e1), rod(0, 0, 4, 8, 9, 0x3a3f42)]));
      this.mesh(box(f.x, f.y, 15, 5, 0, 13, 0xd2d2cd));
      this.updates.push((states, time) => {
        if (placeMatic(f, robot)) return;
        const cleaning = states[f.entity].state === "cleaning", a = cleaning ? time * 0.6 : 0, r = cleaning ? 20 : 0;
        robot.position.set((f.x + r * Math.sin(a)) * FT, 0, (f.y + 14 + r * (1 - Math.cos(a))) * FT);
        return { live: cleaning };
      });
    }
  }

  /** The TV hangs above the mantel until it is on; then its mount brings it out from the wall and down to seat height. */
  television(tv) {
    const strip = this.glows.find((g) => g.fixture.entity === TV_STRIP);
    // The diffuser is packed in its lowered pose. Measure color along the U
    // from the viewer's left (+z), not by height as on a vertical tube.
    const { min, max } = strip.mesh.geometry.boundingBox;
    strip.mesh.material.uniforms.run = { value: new THREE.Vector2((max.z + min.z) / 2, max.z - min.z + 2 * (max.y - min.y)) };
    strip.mesh.material.vertexShader = `uniform vec2 span, run; varying float along;
      void main() {
        float across = run.x - position.z;
        along = clamp(0.5 + (across + sign(across) * (span.y - position.y)) / run.y, 0.0, 1.0);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }`;
    const body = this.mesh(mergeGeometries([box(0, tv.y, 2, 66, -19, 19, 0x111315), box(-1.6, tv.y, 1.6, 26, -9, 9, 0x24282b)])), screen = this.emissive(box(1.05, tv.y, 0.2, 64.6, -18.3, 18.3, 0xffffff), 0x0c0e10);
    let trip = {};
    const arms = [-9, 9].map((dz) => { const arm = this.mesh(box(6, tv.y + dz, 12, 1.6, -1, 1, 0x2b2f32)); return arm; });
    this.updates.push((states, time, dt) => {
      const to = tvOn(states) ? MOUNT.out + MOUNT.down : 0;
      if (to !== trip.to) trip = { to, from: trip.to === undefined ? to : this.mount, start: time };
      const gap = to - trip.from;
      this.mount = trip.from + Math.sign(gap) * (dt >= 1 ? Math.abs(gap) : Math.min(Math.abs(gap), time - trip.start));
      const ease = (v) => { const t = Math.min(1, Math.max(0, v)); return t * t * (3 - 2 * t); }, out = ease(this.mount / MOUNT.out), down = ease((this.mount - MOUNT.out) / MOUNT.down);
      const x = MOUNT.wall + 10 + 10 * out, y = 88 - 26 * down, open = this.uniforms.focus.value * this.modeled.get(tv.room).uniforms.inFocus.value > 0.6;
      this.lowered = (out + 3 * down) / 4;
      for (const m of [body, screen]) { m.position.set(x * FT, y * FT, 0); m.visible = open; }
      strip.mesh.position.set((x - MOUNT.wall - 20) * FT, (y - 62) * FT, 0);
      strip.mesh.visible = open;
      strip.fixture.x = x - 1;
      strip.fixture.height = y;
      const from = [MOUNT.wall + 1, 74], dx = x - 2 - from[0], dy = y - from[1];
      for (const arm of arms) { arm.position.set(from[0] * FT, from[1] * FT, 0); arm.rotation.z = Math.atan2(dy, dx); arm.scale.x = Math.hypot(dx, dy) / 12; arm.visible = open; }
      screen.material.color.copy(this.glow(TV, states, 0x0c0e10));
      return { live: this.mount !== to };
    });
  }

  /** A robot vacuum modeled in Blender. It idles in its dock, or works the open floor its room gives it. */
  matic(f) {
    const robot = this.mesh(this.modeled.get(f.room).far.loose.matic), here = new THREE.Vector2(f.x, f.y);
    const roll = new THREE.Vector2(), localLamp = new Int32Array(MAX_LIGHTS);
    robot.material = new THREE.ShaderMaterial({ uniforms: { ...this.uniforms, roll: { value: roll }, localLamp: { value: localLamp } }, defines: { MATIC: 1 }, vertexShader, fragmentShader, transparent: true });
    // Lamps baked only into room surfaces have no visibility layer for a moving object.
    this.lightMatic = (homes, count) => {
      const x = robot.position.x / FT, z = robot.position.z / FT;
      const room = this.data.slabs.find(({ rect: [a, b, w, d] }) => x >= a && x <= a + w && z >= b && z <= b + d)?.room;
      for (let i = 0; i < count; i++) localLamp[i] = !!room && homes[i] === room;
    };
    const line = new THREE.BufferGeometry(), xyz = new THREE.BufferAttribute(new Float32Array(48 * 6), 3), rgba = new THREE.BufferAttribute(new Float32Array(48 * 8), 4);
    line.setAttribute("position", xyz).setAttribute("color", rgba);
    const trail = new THREE.LineSegments(line, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, depthWrite: false }));
    trail.frustumCulled = false;
    this.group.add(trail);
    const shade = shadow(20, 24, this.uniforms.opacity);
    shade.position.y = 0.04 * FT;
    robot.name = "matic";
    robot.add(shade);
    const { lane, parked: rest } = f;
    let heading = rest, leg = 0;
    this.updates.push((states, time, dt) => {
      trail.visible = f.trail?.length > 1;
      if (trail.visible) {
        let n = 0;
        for (let i = 1; i < f.trail.length; i++) {
          if (f.trail[i].cut) continue;
          for (const point of [f.trail[i - 1], f.trail[i]]) {
            xyz.setXYZ(n, point.x * FT, 1.05 * FT, point.z * FT);
            rgba.setXYZW(n++, 0.16, 0.85, 1, 0.72 * (1 - point.age / 30));
          }
        }
        xyz.needsUpdate = rgba.needsUpdate = true;
        line.setDrawRange(0, n);
        trail.material.opacity = this.uniforms.opacity.value;
      }
      if (placeMatic(f, robot)) return;
      const cleaning = states[f.entity].state === "cleaning", goal = cleaning ? lane[leg % lane.length] : [f.x, f.y], gap = new THREE.Vector2(...goal).sub(here), reach = gap.length();
      if (dt >= 1) here.set(...goal);
      else if (reach > 0.5) {
        const want = Math.atan2(-gap.x, -gap.y), turn = Math.atan2(Math.sin(want - heading), Math.cos(want - heading));
        heading += Math.sign(turn) * Math.min(Math.abs(turn), dt * 2.2);
        if (Math.abs(turn) < 0.3) here.addScaledVector(gap, Math.min(1, (dt * 11) / reach));
      } else if (cleaning) leg++;
      const parked = !cleaning && reach <= 0.5;
      if (parked) { const turn = Math.atan2(Math.sin(rest - heading), Math.cos(rest - heading)); heading += Math.sign(turn) * Math.min(Math.abs(turn), dt * 2.2); }
      robot.position.set(here.x * FT, 0.3 * FT, here.y * FT);
      robot.rotation.y = heading;
      return { live: cleaning || !parked || Math.abs(Math.sin((heading - rest) / 2)) > 0.002 };
    });
    const last = new THREE.Vector3();
    let yaw = 0;
    this.updates.push(() => {
      const angle = robot.rotation.y, turn = Math.atan2(Math.sin(angle - yaw), Math.cos(angle - yaw));
      const travel = ((last.x - robot.position.x) * Math.sin(angle) + (last.z - robot.position.z) * Math.cos(angle)) / FT;
      roll.x += (travel + 4.25 * turn) / 3.1;
      roll.y += (travel - 4.25 * turn) / 3.1;
      last.copy(robot.position);
      yaw = angle;
    });
  }

  /** The Christmas tree. It is only here in season, so the room's bake knows nothing of it but the light it throws. */
  tree(room) {
    const strung = { value: Array.from({ length: 5 }, () => new THREE.Vector3()) }, { x, y } = this.data.fixtures.find((f) => f.entity === TREE), glow = this.glows.find((g) => g.fixture.entity === TREE);
    const tree = new THREE.Mesh(room.far.loose.tree, new THREE.ShaderMaterial({ uniforms: { ...this.uniforms, strung, fill: room.uniforms.fill, foot: { value: new THREE.Vector2(x * FT, y * FT) } }, ...EVERGREEN, transparent: true, side: THREE.DoubleSide, forceSinglePass: true })), shade = shadow(66, 66, this.uniforms.opacity);
    tree.name = "tree";
    tree.renderOrder = shade.renderOrder = 1;
    shade.position.set(x * FT, 0.6 * FT, y * FT);
    this.group.add(shade, tree);
    this.updates.push(() => { strung.value.forEach((v, i) => v.set(...glow.bands[i].toArray()).multiplyScalar(glow.level * 9)); });
  }

  /** Mochi and Chance fade in and out of the places they like as their day goes on. `haunts` gives the room each spot is in, and `showing` says whether a pet is in a spot now. Like its room, a pet has a light version and a full one for when the room is open; each is fetched the first time it is wanted, and `loaded` told. */
  pets({ haunts, pets, coats }, showing, loaded) {
    for (const [name, room] of Object.entries(haunts)) {
      const inside = this.modeled.get(room);
      if (!inside) continue;
      const opacity = { value: 0 }, [who, where] = name.split("-"), versions = {};
      const version = (kind) => {
        const own = (versions[kind] ??= {});
        own.coming ??= expected(Promise.all([loadPet(pets[name][kind]), petCoat(who, kind, coats[who][kind])]).then(([{ body, shade, bytes }, { coat, relief, leave }]) => {
          const { uniforms, relight } = kindle(inside, inside.near[name]);
          const pet = new THREE.Mesh(body, new THREE.ShaderMaterial({ uniforms: { ...inside.uniforms, ...uniforms, opacity, coat: { value: coat }, relief: { value: relief } }, vertexShader: FUR.vertexShader, fragmentShader: FUR.fragmentShader.replace("SUNLIGHT", SUNLIGHT), transparent: true, side: THREE.DoubleSide, forceSinglePass: true, userData: { sheer: true } }));
          pet.add(new THREE.Mesh(shade, new THREE.ShaderMaterial({ uniforms: { opacity }, ...PET_SHADE, transparent: true, depthWrite: false })));
          pet.name = `pet-${name}-${kind}`;
          pet.renderOrder = pet.children[0].renderOrder = 1; // over the room, which is see-through too while it fades
          const lit = () => { if (pet.visible) relight(); };
          this.furred.push(lit);
          this.group.add(pet);
          const gone = () => { this.group.remove(pet); this.furred.splice(this.furred.indexOf(lit), 1); for (const m of [pet, ...pet.children]) { m.geometry.dispose(); m.material.dispose(); } leave(); delete versions[kind]; };
          // the full version goes when its room does, and one that came too late goes at once
          if (kind === "full") { if (inside.whole) { inside.left.push(gone); inside.whole.weight += bytes + coat.bytes + relief.bytes; } else return gone(); }
          own.pet = pet;
          loaded();
        }));
        return own.pet;
      };
      let there;
      this.updates.push((states, time, dt) => {
        const goal = showing(who, where) ? 1 : 0;
        if (!goal && !there) { there = 0; return { live: false }; }
        const light = version("far"), full = inside.shown !== inside.far && version("full"), pet = full || light;
        if (!pet) return { live: true };
        there = there === undefined || dt >= 1 ? goal : there + Math.sign(goal - there) * Math.min(Math.abs(goal - there), dt * 0.8);
        opacity.value = there * this.uniforms.opacity.value;
        for (const own of Object.values(versions)) if (own.pet) own.pet.visible = own.pet === pet && opacity.value > 0;
        return { live: there !== goal || full === undefined };
      });
    }
  }

  /** Seen from above a fan thins to a ghost that hides nothing; from a low angle it is solid. It shows only while its room is open. */
  ceilingFan({ entity, room, x, z, y, blades, span, ceiling, style }) {
    const open = { value: 0 }, uniforms = { ...this.uniforms, inFocus: open, cut: { value: 99 }, hub: { value: y * FT } };
    const ghost = "gl_FragColor.a *= focus * inFocus * mix(1.0, 0.2, smoothstep(0.38, 0.62, normalize(cameraPosition - vWorld).y)) * (1.0 - smoothstep(1.05, 2.85, vPos.y - hub)); // the rod fades where the ceiling is cut away\n}";
    const material = new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader: `uniform float inFocus, hub;\n${fragmentShader.replace(/}\s*$/, ghost)}`, transparent: true, depthFunc: THREE.LessEqualDepth });
    // depth first, so its own far blades never show through the near ones
    const depth = material.clone(), fan = new THREE.Group(), geometry = this.buildFan({ style, blades, span, rod: ceiling - y });
    material.userData.sheer = depth.userData.sheer = true;
    Object.assign(depth, { colorWrite: false, uniforms });
    [depth, material].forEach((m, i) => { const mesh = new THREE.Mesh(geometry, m); mesh.renderOrder = 6 + i; fan.add(mesh); });
    fan.position.set(x * FT, y * FT, z * FT);
    this.group.add(fan);
    this.fans.push({ room, open });
    let speed = 0;
    this.updates.push((states, time, dt) => {
      const goal = states[entity].state === "on" ? 4.2 : 0;
      speed = dt >= 1 ? 0 : speed + Math.sign(goal - speed) * Math.min(Math.abs(goal - speed), dt * 1.4);
      fan.rotation.y += speed * dt;
      fan.visible = this.uniforms.focus.value * open.value > 0.01;
      return { live: fan.visible && (speed > 0 || goal > 0) };
    });
  }

  speaker(f, body, face) {
    const shell = this.mesh(mergeGeometries(body)), screen = this.emissive(face, 0x20262a);
    shell.position.set(f.x * FT, 0, f.y * FT);
    screen.position.copy(shell.position);
    this.updates.push((states) => { screen.material.color.copy(this.glow(f.entity, states, 0x2b3236)); });
  }

  /** What a screen or speaker casts: an uneven flicker for the TV, a steady wash of the artwork's color for music. */
  glow(entity, states, idle) {
    const s = states[entity];
    if (s.state !== "playing") return new THREE.Color(idle);
    if (s.rgb) return new THREE.Color().setRGB(...s.rgb.map((v) => v / 255), THREE.SRGBColorSpace);
    const t = this.time, scene = Math.floor(t * 0.7 + Math.sin(t * 0.31)), h = (n) => { const v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v); };
    const level = 0.55 + 0.35 * h(scene) + 0.08 * Math.sin(t * 5.3) * h(scene + 9);
    return new THREE.Color().setHSL(0.54 + 0.14 * h(scene + 3), 0.45 + 0.4 * h(scene + 5), 0.5).multiplyScalar(level * 1.4);
  }

  /** Full-height geometry that blocks the sun, whatever is cut away on screen. */
  casters() {
    const { walls, windows, doors, slabs, voids, gables = [], wells = [] } = this.data, wide = (a, b, t) => Math.max(Math.abs(b - a), t), parts = [];
    const living = ([x, z]) => this.id === "second" && x > 630 && x < 900 && z < 186;
    for (const w of walls) {
      if (living(w)) continue;
      if (this.id !== "second" || w[0] !== 920.3) { parts.push(slab(w, this.id === "main" ? -14 : -6, FULL + 9, 0)); continue; }
      const [x, z, t, d] = w;
      parts.push(slab([x, z, t, 245 - z], -6, FULL + 9, 0), slab([x, 307, t, z + d - 307], -6, FULL + 9, 0), slab([x, 245, t, 62], -6, 13, 0), follow(slab([x, 245, t, 62], 0, 1, 0), (at) => 31 + (at - 245) * 0.645, 60));
    }
    if (this.id === "main") {
      const edges = [626, 710, 732, 801, 824, 928];
      edges.slice(1).forEach((to, i) => { for (const [a, b] of i % 2 ? [[182, 222], [250, 320]] : [[182, 320]]) parts.push(follow(slab([edges[i], a, to - edges[i], b - a], 0, 1, 0), vault, 8)); });
      parts.push(slab([626, 320, 302, 58], 204, 211, 0));
    }
    for (const { rect: [x, z, w, d], ridge, foot, slope, fronts } of gables) {
      const reach = Math.max(ridge - x, x + w - ridge) + 9, at = (a, lift) => [a, foot + slope * (w / 2 - Math.abs(a - ridge)) + lift], roof = [ridge - reach, ridge, ridge + reach];
      parts.push(prism([...roof.map((a) => at(a, 0)), ...roof.reverse().map((a) => at(a, 9))], z - 9, z + d + 9, 0));
      for (const { z: [z0, z1], solid } of fronts) for (const shape of solid) parts.push(prism(shape, z0, z1, 0));
    }
    for (const { rect: [, z, , d], line: [a, peak, b], glass } of wells) {
      const on = (x) => [x, peak[1] + ((b[1] - peak[1]) * (x - peak[0])) / (b[0] - peak[0])], lip = on(glass.from), lid = (run, z0, z1) => prism([...run, ...run.toReversed().map(([x, y]) => [x, y + 9])], z0, z1, 0), edges = [z - 4, ...glass.z.flat(), z + d + 4];
      parts.push(lid([[a[0] - 6, a[1]], a, peak, lip], z - 4, z + d + 4));
      for (let i = 0; i < edges.length; i += 2) parts.push(lid([lip, on(b[0] + 6)], edges[i], edges[i + 1]));
      for (const from of [z - 4, z + d]) parts.push(prism([a, peak, b], from, from + 4, 0));
    }
    for (const p of this.data.porches ?? []) parts.push(...this.porch(p));
    for (const { rails, balusters, posts, eaves } of this.data.decks ?? []) parts.push(...[...rails, ...eaves].map(([points, y0, y1]) => flat(points, y0, y1, 0)), ...balusters.map(([x, z, turn]) => box(x, z, 1.5, 1.5, -4, 37.3, 0, "plain", turn)), ...posts.map(([x, z, turn]) => box(x, z, 3.5, 3.5, -10, 37.3, 0, "plain", turn)));
    for (const [x1, z1, x2, z2, low = SILL, high = HEAD] of windows) {
      if (living([x1, z1])) continue;
      const at = [(x1 + x2) / 2, (z1 + z2) / 2, wide(x1, x2, 5), wide(z1, z2, 5)];
      parts.push(box(...at, -6, low, 0), ...(high < FULL ? [box(...at, high, FULL + 9, 0)] : []));
    }
    for (const [x1, z1, x2, z2, high] of doors) {
      if (x1 === x2 && x1 < 360 && z1 > 500 && this.id === "main") { parts.push(box(x1, (z1 + z2) / 2, 5, z2 - z1, HEAD, FULL + 9, 0)); continue; } // the overhead door casts its own shadow, wherever it is
      const solid = z1 > 700 || (x1 === x2 && x1 < 360); // the way out, not between rooms
      parts.push(box((x1 + x2) / 2, (z1 + z2) / 2, wide(x1, x2, 5), wide(z1, z2, 5), high ?? (solid ? 0 : HEAD), FULL + 9, 0));
      // its leaves shade what their glass does not light
      if (high) for (const [name, x] of [["leaf", x2 - 1.7], ["leaf_fixed", x1 + 1.7]]) { const leaf = paint(this.modeled.get("foyer").far.loose[name].clone(), 0).translate(x * FT, 0, z1 * FT); for (const extra of ["roof", "walls"]) leaf.deleteAttribute(extra); parts.push(leaf); }
    }
    // a ceiling reaches over its walls, but not out the far side into a gabled room
    const grow = ([x, z, w, d]) => {
      let [right, end] = [x + w + 9, z + d + 9];
      for (const { rect: [a, b, c, e] } of gables) if (x - 9 < a + c && right > a && z - 9 < b + e && end > b) { if (z < b) end = b; else if (x < a) right = a; }
      return slab([x - 9, z - 9, right - x + 9, end - z + 9], FULL, FULL + 9, 0);
    };
    const shafts = this.data.shafts ?? [];
    for (const shaft of shafts) for (const [section, a, b] of shaft.walls) parts.push(prism(section, a, b, 0));
    const openings = [...wells, ...shafts];
    for (const s of slabs) if (!s.open && !["wood_deck", "covered_deck"].includes(s.room)) parts.push(...this.ceiling(s, grow, openings));
    for (const v of voids) if (v[0] !== 630.9) parts.push(grow(v));
    return mergeGeometries(parts);
  }

  /** The front ridges follow model/front_yard.py. The connecting roof is an estimate, not the interior ceilings used for sun tests. */
  exterior() {
    const slate = 0x49484a, gable = (left, peak, right, foot, high, from, to) => prism([[left, foot], [peak, high], [right, foot], [right, foot - 8], [peak, high - 8], [left, foot - 8]], from, to, slate);
    const cross = (section, left, right, color) => prism(section, 0, right - left, color).rotateY(-Math.PI / 2).translate(right * FT, 0, 0);
    return mergeGeometries([
      cross([[180, 92], [349, 235], [472, 235], [708, 146], [708, 92]], 350, 926, 0x887e72),
      cross([[164, 91], [349, 248], [472, 248], [697, 163], [697, 152], [472, 237], [349, 237], [164, 80]], 337, 939, slate),
      cross([[361, 140], [654, 92], [654, 84], [361, 132]], 908, 982, slate),
      gable(321, 473, 629, 95, 227, 468, 773),
      gable(600, 680, 760, 154, 231, 495, 723),
      gable(728, 835.8, 943.6, 93, 189, 536, 801),
      ...this.data.porches.flatMap((p) => this.porchRoof(p.roof, slate)),
    ]);
  }

  porchRoof({ start, foot, slope, over: [x, z, w, d], skylights }, color) {
    const under = (at) => foot + slope * (at - start), lid = (a, b, from, to) => follow(slab([a, from, b - a, to - from], 0, 1, color), under, 8), edges = [x, ...skylights.flatMap(([a, , wide]) => [a, a + wide]), x + w];
    return edges.slice(1).flatMap((to, i) => { const [, from, , deep] = skylights[(i - 1) / 2] ?? [0, z + d, 0, 0]; return [lid(edges[i], to, z, from), ...(deep ? [lid(edges[i], to, from + deep, z + d)] : [])]; });
  }

  porch({ inside: [, , , back], roof, posts, beams, rails, ends }) {
    const { start, foot, slope, over: [x, , w] } = roof;
    return [
      ...this.porchRoof(roof, 0),
      slab([x, back, w, 6], FULL, foot + slope * (back - start) + 9, 0), // the house goes on up behind it
      ...[...posts, ...beams].map(([a, b, c, e, y0, y1]) => slab([a, b, c, e], y0, y1, 0)),
      ...ends.flatMap(({ x: [x0, x1], shapes }) => shapes.map((shape) => endwise(shape, x0, x1))),
      ...rails.flatMap(([x1, z1, x2, z2]) => {
        const n = Math.round(Math.hypot(x2 - x1, z2 - z1) / 6.5), at = (t) => [x1 + (x2 - x1) * t, z1 + (z2 - z1) * t], long = (deep, y0, y1) => box(...at(0.5), Math.abs(x2 - x1) || deep, Math.abs(z2 - z1) || deep, y0, y1, 0);
        return [long(6, 31.5, 33), long(1.5, 29.7, 31.5), long(3, 1.5, 3), ...Array.from({ length: n - 1 }, (_, i) => box(...at((i + 1) / n), 1.5, 1.5, 3, 30, 0))];
      }),
    ];
  }

  // The two double-height rooms open into the storey above instead of having a ceiling, and what lies under a gable has its own.
  ceiling({ room, rect }, grow, wells) {
    return (this.id === "main" && (room === "living_room" || room === "foyer")) || this.data.porches?.some((p) => p.room === room) || this.data.gables?.some(({ room: own, rect: [x, z, w, d] }) => own === room && Math.abs(rect[0] + rect[2] / 2 - x - w / 2) < w / 2 && Math.abs(rect[1] + rect[3] / 2 - z - d / 2) < d / 2) ? [] : wells.reduce((left, w) => left.flatMap((r) => without(r, w.rect)), [rect]).map((r) => (r === rect ? grow(r) : slab(r, FULL, FULL + 9, 0)));
  }

  lamp(f, parts) {
    const metal = 0x4a5155, h = f.high ?? BULB[f.icon] ?? 58;
    f.height = h;
    const shade = this.modeled.get(f.room)?.shown.shade(f.entity);
    if (shade) return this.lightUp(f, shade);
    const glow = [];
    const add = (g) => glow.push(g);
    if (f.icon === "hue:floor-spot") add(rod(f.x, f.y, 3.5, 0, 9, 0xffffff));
    else if (f.icon === "hue:signe-gradient-floor") { parts.push(rod(f.x, f.y, 5, 0, 1.5, metal)); add(rod(f.x, f.y, 1.4, 1.5, 58, 0xffffff)); }
    else if (f.icon === "hue:signe-gradient-table") { parts.push(box(f.x, f.y, 16, 16, 0, 28, 0x7a5a40)); add(rod(f.x, f.y, 1.4, 28, 50, 0xffffff)); }
    else if (f.icon === "mdi:image-frame") add(box(f.x, f.y + 4, 44, 2.5, 34, 62, 0xffffff));
    else if (f.icon === "mdi:vanity-light") add(box(f.x, f.y + 2, 34, 3, 54, 60, 0xffffff));
    else if (h > 70) { parts.push(rod(f.x, f.y, 0.4, h, h + 12, metal)); add(paint(new THREE.SphereGeometry((f.icon === "mdi:chandelier" ? 7 : 3.4) * FT, 16, 12).translate(f.x * FT, h * FT, f.y * FT), 0xffffff)); }
    else if (h < 45) { parts.push(box(f.x, f.y, 18, 18, 0, h - 12, 0x7a5a40), rod(f.x, f.y, 3, h - 12, h - 4, metal, 1)); add(rod(f.x, f.y, 6.5, h - 4, h + 7, 0xffffff, 4.5)); }
    else { parts.push(rod(f.x, f.y, 6, 0, 1.5, metal), rod(f.x, f.y, 0.8, 1.5, h, metal)); add(f.icon.includes("torchiere") ? rod(f.x, f.y, 3, h - 2, h + 5, 0xffffff, 8) : rod(f.x, f.y, 8, h - 6, h + 8, 0xffffff, 5.5)); }
    this.lightUp(f, mergeGeometries(glow));
  }

  lightUp(f, geometry) {
    const { paper } = geometry.userData, glow = { value: new THREE.Color() }, around = { value: new THREE.Color() }, { opacity } = this.uniforms;
    const zones = this.modeled.get(f.room)?.layers.get(f.entity)?.zones, strung = !!geometry.attributes.which, bands = zones || strung ? Array.from({ length: 5 }, () => new THREE.Color(1, 1, 1)) : undefined;
    const globes = zones && f.bulbs && GLOBES(f.bulbs.map(([x, z, y], i) => new THREE.Vector4(x * FT, y * FT, z * FT, f.zones[i])));
    geometry.computeBoundingBox();
    const { min, max } = geometry.boundingBox, { y: low } = min, { y: high } = max;
    const mesh = new THREE.Mesh(geometry, paper ? new THREE.ShaderMaterial({ ...PAPER, transparent: true, side: THREE.DoubleSide, uniforms: { glow, around, opacity } }) : bands ? new THREE.ShaderMaterial({ ...(strung ? { ...STRING, premultipliedAlpha: true, depthWrite: false } : globes ?? BANDS), transparent: true, side: THREE.DoubleSide, uniforms: { ...globes?.uniforms, level: { value: 0 }, bands: { value: bands.map(() => new THREE.Color()) }, span: { value: new THREE.Vector2(low, high) }, opacity } }) : f.glass ? new THREE.ShaderMaterial({ ...MILK, transparent: true, uniforms: { glass: { value: new THREE.Color() }, lamp: { value: new THREE.Color() }, lit: { value: 0 }, opacity } }) : new THREE.MeshBasicMaterial({ transparent: true, side: f.down ? THREE.FrontSide : THREE.DoubleSide })); // a lens in a ceiling is no more seen from above than the ceiling is
    if (strung) mesh.renderOrder = 2; // after the tree
    this.group.add(mesh);
    // what hangs on a wall or ceiling goes with it: shown only in the open room, and not while its wall is lowered
    const room = this.modeled.get(f.room), x = (min.x + max.x) / 2 / FT, z = (min.z + max.z) / 2 / FT, picture = f.icon === "mdi:image-frame", [west, east, north, south] = room?.edges ?? [];
    if (f.icon === "mdi:coach-lamp") this.updates.push(() => {
      const u = this.uniforms;
      mesh.visible = u.cut.value >= high || u.focus.value * room.uniforms.inFocus.value * u.sides.value.z > 0.5;
    });
    const hung = room && (picture || low > 71 * FT) && { room, well: low > room.rise * FT, wall: picture ? 3 : [x - west, east - x, z - north, south - z].findIndex((gap) => gap < 10) };
    // a string's globes each bloom in their own color
    const blooms = f.glare ? (globes ? f.bulbs : [[f.x, f.y, f.high]]).map(([x, z, y], i) => ({ at: [x * FT, y * FT, z * FT], size: [f.glare, f.glare], glow: { value: new THREE.Color() }, zone: globes && f.zones[i] })) : paper && !hung ? [{ at: [f.x * FT, (low + high) / 2, f.y * FT], size: [(max.x - min.x) / 2 + 1.9, (high - low) / 2 + 1.65], glow }] : [];
    for (const { at, size, glow } of blooms) {
      const halo = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ ...HALO, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, premultipliedAlpha: true, uniforms: { glow, opacity, size: { value: new THREE.Vector2(...size) } } }));
      halo.position.set(...at);
      halo.renderOrder = 5;
      mesh.add(halo);
    }
    this.glows.push({ hung, fixture: f, mesh, paper: paper && { glow, around }, glare: f.glare && blooms, bands, strung, level: 0, color: new THREE.Color(1, 1, 1) });
  }

  /** Point on the floor plan, in world feet wherever the floor currently sits. */
  world(x, z, height = 0) {
    return new THREE.Vector3(x * FT, height * FT, z * FT).add(this.group.position);
  }

  /** A room's floor; `main` leaves out the halls and alcoves that hang off it. */
  roomBox(room, main) {
    const bounds = new THREE.Box3(), area = ({ rect: [, , w, d] }) => w * d, own = this.data.slabs.filter((s) => s.room === room), largest = Math.max(...own.map(area));
    for (const s of own) if (!main || (s.framed ?? area(s) > largest / 4)) {
      const [x, z, w, d] = s.rect;
      bounds.expandByPoint(new THREE.Vector3(x * FT, 0, z * FT)).expandByPoint(new THREE.Vector3((x + w) * FT, 0, (z + d) * FT));
    }
    return bounds;
  }

  /** Swaps a modeled room between its full version and the light one. */
  show(room, detail) {
    room.shown = detail;
    this.group.getObjectByName(room.id).geometry = detail.surface;
    room.panes.geometry = detail.panes;
    room.reflect?.(detail);
    for (const [name, value] of [["light", detail.light.texture], ["slots", detail.light.slots], ["shares", detail.shares.texture], ["zoneSlots", detail.shares.slots], ["bounce", detail.bounce.target.texture], ...(detail.bounce.open ? [["bounceOpen", detail.bounce.open.target.texture], ...(detail.probes ? [["spots", detail.probes]] : [])] : [])]) room.uniforms[name].value = value;
    for (const [name, { surface, panes }] of Object.entries(detail.moves)) { room.moves[name].geometry = surface; room.moves[name].children[0].geometry = panes; }
    for (const [name, geometry] of Object.entries(detail.loose)) this.group.getObjectByName(name).geometry = geometry;
    for (const g of this.glows) { const shade = detail.shade(g.fixture.entity); if (shade) g.mesh.geometry = shade; }
  }

  /** The front yard opens with the garage standing behind its door, since the door runs up under the garage's ceiling. */
  setFocus(open) {
    const room = open === "front_yard" ? "garage" : open;
    for (const m of this.modeled.values()) m.uniforms.inFocus.value = [open, room].includes(m.room) ? 1 : 0;
    this.raise(room, open !== room);
    for (const fan of this.fans) fan.open.value = room === fan.room ? 1 : 0;
    const rects = this.data.slabs.filter((s) => s.room === room).slice(0, 6);
    for (let i = 0; i < 6; i++) {
      if (!rects[i]) { this.uniforms.focusSize.value[i].set(-99, -99, 0); continue; }
      const [x, z, w, d] = rects[i].rect;
      this.uniforms.focusBox.value[i].set((x + w / 2) * FT, (z + d / 2) * FT, 0);
      this.uniforms.focusSize.value[i].set((w / 2 + 6) * FT, (d / 2 + 6) * FT, 0);
    }
  }

  /** Marks the walls round an open room with the side they stand on and how high its ceiling is there. Seen from `outside`, the walls nearest the viewer stay up, and all go down once the viewer is behind the house. */
  raise(id, outside) {
    const { roof, walls, position } = this.shell.attributes, rects = this.data.slabs.filter((s) => s.room === id && !s.open).map((s) => s.rect);
    const room = this.modeled.get(id) ?? { edges: [Math.min(...rects.map(([x]) => x)), Math.max(...rects.map(([x, , w]) => x + w)), Math.min(...rects.map(([, z]) => z)), Math.max(...rects.map(([, z, , d]) => z + d))], roof: [CUT, CUT, 0, 0] };
    if (this.raised === `${id} ${outside}`) return;
    this.raised = `${id} ${outside}`;
    this.uniforms.beside.value.set(...room.edges);
    const { wells = [] } = this.data, well = wells.find((w) => w.room === id), stops = [...(this.data.stops ?? []), ...wells.map(({ line, glass: { z } }) => [line.at(-1)[0] - 1, z[0][0], 10, z.at(-1)[1] - z[0][0], 12])], middle = (get, from, to) => { let low = Infinity, high = -Infinity; for (let i = from; i < to; i++) { low = Math.min(low, get(i)); high = Math.max(high, get(i)); } return (low + high) / 2 / FT; };
    roof.array.fill(0);
    for (const { rect, reach, only, from, to } of this.bounds) {
      if (only && only !== id) continue;
      const [x, z, w, d] = rect;
      const { edges, roof: height } = room, sides = [0, 0, 0, 0], close = (a, b) => Math.abs(a - b) < reach;
      for (const [a, b, c, e] of rects) {
        const along = Math.min(x + w, a + c) - Math.max(x, a) > -7, across = Math.min(z + d, b + e) - Math.max(z, b) > -7;
        if (across && close(x + w, a)) sides[0] = 1;
        if (across && close(x, a + c)) sides[1] = 1;
        if (along && close(z + d, b)) sides[2] = 1;
        if (along && close(z, b + e)) sides[3] = 1;
      }
      if (!sides.some(Boolean)) continue;
      const cx = x + w / 2, cz = z + d / 2;
      const past = [cx < edges[0], cx > edges[1], cz < edges[2], cz > edges[3]];
      if (!past.some(Boolean) && ((sides[0] && sides[1]) || (sides[2] && sides[3]))) sides.fill(0); // a wall with the room on both sides stays up, as the room's own model of it does
      past.forEach((is, i) => { if (is) sides[i] = 1; });
      if (outside) sides.splice(0, 4, 0, Math.max(sides[0], sides[1]), Math.max(sides[2], sides[3]), 0);
      const mx = middle((i) => position.getX(i), from, to), mz = middle((i) => position.getZ(i), from, to), step = height[2] > 99; // a ceiling this steep is a step, and a piece of wall is on one side of it
      const most = Math.min(...stops.filter(([a, b, c, e]) => mx > a && mx < a + c && mz > b && mz < b + e).map((s) => s[4]));
      // a wall that ends where the ceiling changes takes the height on its own side
      for (let i = from; i < to; i++) { const px = position.getX(i) / FT, pz = position.getZ(i) / FT; roof.setX(i, Math.min(most, well ? wellAt(well, px, mz) : step ? ceilingAt(height, mx, mz) : ceilingAt(height, px + (cx - px) * 1e-3, pz + (cz - pz) * 1e-3)) * FT); walls.setXYZW(i, ...sides); }
    }
    roof.needsUpdate = walls.needsUpdate = true;
  }

  /** What the rest of the room throws on a paper shade, from the same traced layers as the walls beside it. */
  surround({ fixture, paper: { around } }, count) {
    const room = this.modeled.get(fixture.room), u = room.uniforms, { layers } = room, near = (id) => layers.get(id).near[fixture.entity], sky = u.skyColor.value, sun = u.sunColor.value, [r, g, b] = room.shown.bounce.near[fixture.entity] ?? [0, 0, 0], ao = near("ao"), fill = u.fill.value, eye = u.indoors.value, open = eye * (0.16 * ao + 2.1 * near("sky"));
    const c = around.value.setRGB(fill * (0.034 * ao + sky.x * open) + sun.x * r * eye, fill * (0.038 * ao + sky.y * open) + sun.y * g * eye, fill * (0.045 * ao + sky.z * open) + sun.z * b * eye);
    for (const [id, { index, near }] of layers) if (id !== fixture.entity) for (let i = 0; i < count; i++) if (u.baked.value[i] === index) {
      const l = u.lightColor.value[i], k = near[fixture.entity] * BRIGHTNESS;
      c.r += l.x * k; c.g += l.y * k; c.b += l.z * k;
    }
    const focus = u.focus.value, k = (1 - focus + focus * (0.3 + 0.7 * u.inFocus.value)) * u.dim.value;
    c.multiplyScalar(0.8 * 1.35 * k);
  }

  /** Points a light slot at its path-traced layer in each modeled room its light reaches. An entity with several bulbs was traced as one. `bands` are a gradient light's colors, from the lowest zone up, and `scatter` which of them each globe on a string shows. */
  pour(slot, entity, used, bands, power, scatter) {
    const first = !used.has(entity);
    used.add(entity);
    for (const { layers, uniforms: u } of this.modeled.values()) {
      const l = first ? layers.get(entity) : undefined;
      u.baked.value[slot] = l ? l.index : -1;
      u.bakedScale.value[slot] = l ? l.scale * BRIGHTNESS : 0;
      u.zoned.value[slot] = l?.zones ? l.zones.layer : -1;
      if (scatter) u.scatter.value.set(scatter);
      for (let i = 0; i < l?.zones?.count; i++) { const c = bands[Math.round((i / (l.zones.count - 1)) * 4)]; u.zoneColor.value[l.zones.layer * 5 + i].set(c.r, c.g, c.b).multiplyScalar(power); }
    }
  }

  /** Split the screen or its independent backlight across the two traces of the mount. */
  mounted(slot, entity, used, bands, power = 1) {
    const u = this.uniforms, low = this.lowered;
    for (const v of [u.lightPos, u.lightColor, u.beam]) v.value[slot + 1].copy(v.value[slot]);
    u.layer.value[slot + 1] = u.layer.value[slot];
    this.pour(slot, entity, used, bands, power * low);
    this.pour(slot + 1, `${entity}:up`, used, bands, power * (1 - low));
    u.lightColor.value[slot].multiplyScalar(low);
    u.lightColor.value[slot + 1].multiplyScalar(1 - low);
  }

  /** Eases every lamp toward its reported state; returns whether anything is still moving. */
  step(states, dt, unlit, time) {
    let moving = false, live = false, recast = false, count = 0;
    const used = new Set(), homes = [];
    for (const m of this.modeled.values()) for (const c of m.uniforms.zoneColor.value) c.set(0, 0, 0);
    for (const m of this.modeled.values()) m.tend();
    this.time = time;
    for (const update of this.updates) {
      const r = update(states, time, dt);
      if (!r) continue;
      live ||= !!r.live;
      recast ||= !!r.recast;
      if (!r.on) continue;
      const gap = r.to - r.on[r.key], pace = (r.rate ?? 3) * dt;
      r.on[r.key] = Math.abs(gap) < 0.004 ? r.to : r.on[r.key] + Math.sign(gap) * Math.min(Math.abs(gap), pace * (0.25 + Math.abs(gap)));
      if (gap) moving = true;
    }
    for (const mesh of this.lamps) if (mesh.material.opacity !== this.uniforms.opacity.value && !mesh.userData.own) mesh.material.opacity = this.uniforms.opacity.value;
    const u = this.uniforms;
    for (const g of this.glows) {
      const s = states[g.fixture.entity];
      const target = s.state === "on" ? output(g.fixture.curve, s.brightness ?? 255) : 0, segments = s.segments ?? g.fixture.segments;
      const tint = (rgb) => { const c = new THREE.Color().setRGB(...rgb.map((v) => v / 255), THREE.SRGBColorSpace); return g.fixture.balance ? c.multiply({ r: g.fixture.balance[0], g: g.fixture.balance[1], b: g.fixture.balance[2] }) : c; }, color = tint(s.rgb || [255, 221, 176]);
      const k = 1 - Math.exp(-dt * 9);
      if (Math.abs(target - g.level) > 0.004 || (target && g.color.distanceTo?.(color) > 0.01)) moving = true;
      g.level += (target - g.level) * k;
      if (Math.abs(target - g.level) < 0.004) g.level = target;
      g.color.lerp(color, k);
      g.bands?.forEach((c, i) => {
        const goal = segments ? tint(segments[i]) : color;
        if (target && !s.scene && Math.hypot(c.r - goal.r, c.g - goal.g, c.b - goal.b) > 0.01) moving = true;
        c.lerp(goal, k);
      });
      const lamplit = (out, c) => out.copy(unlit).lerp(new THREE.Color(1, 1, 1).lerp(c, g.strung ? 0.95 : 0.55).convertLinearToSRGB(), lit), lit = Math.min(1, 1.4 * g.level ** 0.3);
      g.glare?.forEach(({ glow, zone }) => glow.value.copy(zone === undefined ? g.color : g.bands[zone]).multiplyScalar(g.level * 3));
      if (g.paper) {
        g.paper.glow.value.copy(g.color).multiplyScalar(g.level);
      } else if (g.bands) {
        g.mesh.material.uniforms.bands.value.forEach((c, i) => lamplit(c, g.bands[i]));
        g.mesh.material.uniforms.level.value = g.level;
      }
      else if (g.fixture.glass) {
        const { glass, lamp, lit: own } = g.mesh.material.uniforms, { room, entity, x, y } = g.fixture;
        // what the other lamps in the room throw on it
        const cast = this.glows.reduce((sum, o) => sum + (o.fixture.room === room && o.fixture.entity !== entity ? (22 * o.level) / (((o.fixture.x - x) * FT) ** 2 + ((o.fixture.y - y) * FT) ** 2 + 9) : 0), 0);
        lamplit(lamp.value, g.color);
        own.value = lit;
        glass.value.setRGB(...g.fixture.glass).multiplyScalar(Math.min(0.95, unlit.g + cast));
      }
      else {
        lamplit(g.mesh.material.color, g.color);
        g.mesh.material.opacity = u.opacity.value;
        // A solid shade writes depth. Only a fading one needs back faces drawn first.
        g.mesh.material.forceSinglePass = u.opacity.value === 1;
      }
      // The additive halos contribute nothing once the light has faded out.
      for (const halo of g.mesh.children) halo.visible = g.level > 0;
      if (g.hung) { const { room: { uniforms: r }, wall, well } = g.hung; g.mesh.visible = u.focus.value * r.inFocus.value * (wall < 0 ? 1 : u.sides.value.getComponent(wall)) > 0.5 || (well && r.well.value.y * r.well.value.z > 0.5); }
      if (g.level === 0) continue;
      u.lightPos.value[count].set(g.fixture.x * FT, g.fixture.height * FT, g.fixture.y * FT);
      const power = g.level * (g.fixture.icon === "mdi:light-recessed" ? 0.7 : g.paper ? 2.2 : 1);
      u.lightColor.value[count].set(g.color.r, g.color.g, g.color.b).multiplyScalar(power);
      const b = g.fixture.beam, a = b ? (b.angle * Math.PI) / 180 : 0;
      u.beam.value[count].set(Math.cos(a), Math.sin(a), b ? Math.max(0.02, Math.cos((b.spread * Math.PI) / 360)) : 0, 0);
      u.layer.value[count] = g.fixture.layer;
      if (g.bands) {
        const mean = u.lightColor.value[count].set(0, 0, 0);
        for (const c of g.bands) mean.addScaledVector(new THREE.Vector3(c.r, c.g, c.b), g.strung ? (0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b) ** -4 : power / g.bands.length);
        if (g.strung) mean.multiplyScalar(power / Math.max(...mean.toArray())); // a blue bulb as bright to the eye as a yellow one gives off far more light, so in the photo the room is blue
      }
      if (g.fixture.entity === TV_STRIP) {
        this.mounted(count, TV_STRIP, used, g.bands, power);
        homes[count++] = g.fixture.room;
      } else this.pour(count, g.fixture.entity, used, g.bands, power, g.fixture.zones);
      homes[count++] = g.fixture.room;
    }
    for (const f of this.data.fixtures) {
      if (!f.entity.startsWith("media_player.") || states[f.entity].state !== "playing") continue;
      const c = this.glow(f.entity, states, 0), tv = !states[f.entity].rgb, a = ((f.beam?.angle ?? 0) * Math.PI) / 180;
      u.lightPos.value[count].set(f.x * FT, 3.2, f.y * FT);
      u.lightColor.value[count].set(c.r, c.g, c.b).multiplyScalar(tv ? 0.42 : 0.5);
      u.beam.value[count].set(Math.cos(a), Math.sin(a), f.beam ? Math.cos((f.beam.spread * Math.PI) / 360) : 0, 0);
      u.layer.value[count] = f.layer;
      homes[count] = homes[count + 1] = f.room;
      if (f.entity === TV) {
        u.lightPos.value[count].set((MOUNT.wall + 11 + 10 * this.lowered) * FT, (88 - 26 * this.lowered) * FT, f.y * FT);
        this.mounted(count, TV, used);
        count += 2;
      } else this.pour(count++, f.entity, used);
      live ||= tv;
    }
    for (const extra of this.extras) count = extra(states, count, used);
    u.count.value = count;
    this.lightMatic?.(homes, count);
    // once a room is lit at night the eye settles on its lamps, and what little comes from outside no longer shows
    for (const { id, uniforms: r } of this.modeled.values()) {
      let lamplight = 0;
      for (let i = 0; i < count; i++) if (homes[i] === id && r.baked.value[i] >= 0) lamplight += Math.max(...u.lightColor.value[i].toArray()) * r.slots.value[r.baked.value[i]].y; // light that has not arrived yet dims nothing
      r.fill.value = THREE.MathUtils.lerp(1 / (1 + 5 * lamplight), 1, Math.min(1, (u.indoors.value - 1) / 2.2));
    }
    for (const g of this.glows) if (g.paper) this.surround(g, count);
    for (const m of this.modeled.values()) if (m.follow(count, dt)) moving = true;
    for (const relight of this.furred) relight();
    return { moving, live, recast };
  }
}
