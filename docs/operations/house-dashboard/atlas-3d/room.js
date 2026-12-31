import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { Bounce, Layers, dropMesh, expected, loadAsset, loadMesh, weigh } from "./stream.js";
import { TREE } from "./tree.js";
import { MAX_LIGHTS, OUTLINE, PLANKS, SCREENED, SUNLIGHT, paint } from "./house.js";
import { AIR, GROUND } from "./yard.js";
import { COATING } from "./finishes.js";
import { REFLECTION, roomProbe } from "./room-probe.js";

const MAX = MAX_LIGHTS, ZONED = 5, MIRRORS = 4; // two Signes, a washer and both positions of the TV strip
// Packed rooms have boxes measured before position quantization. Allow a little slack
// and use the current detail and transform, including for a moving door or car.
const bounds = new THREE.Box3();
function inView(view) {
  const box = this.geometry.boundingBox;
  return !!box && view.intersectsBox(bounds.copy(box).expandByScalar(0.01).applyMatrix4(this.matrixWorld));
}

const vertexShader = `
attribute vec3 tint, gloss; uniform vec3 place; uniform float storey; varying vec3 vPos, vNormal, vWorld, vEye, albedo; flat varying vec3 finish; varying vec2 vUv;
void main() {
  albedo = tint; finish = gloss;
  vec4 p = modelMatrix * vec4(position, 1.0);
  vUv = uv; vNormal = mat3(modelMatrix) * normal; vPos = p.xyz - place; vWorld = vPos + vec3(0.0, storey, 0.0); vEye = cameraPosition - p.xyz;
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
/** How many layers a room's light map may have when things in it move. */
const LAYERS = 32;
/** Everything above this height at a spot is cut away, in feet. A wall the viewer looks over takes what hangs on it along. */
const CUTAWAY = `
uniform vec4 edges, roof, sides, well, beside; uniform float ridge, ridgeFrom, crown, cut, focus, inFocus; // well is for a room open to the storey above: that storey's floor, how much of it shows, how far the room beside the well is open, and how bright; a ridge above 0 is where along x the ceiling peaks, past z = ridgeFrom; without one it climbs with z
float topAt(vec3 at, bool hung) {
#ifdef WALKOUT
  if (cut > 8.0) return roof.x / 12.0;
#endif
  float lip = at.y > 87.5 ? crown : 0.0; // crown molding goes with its wall
  vec4 lowered = vec4(at.x < edges.x + lip, at.x > edges.y - lip, at.z < edges.z + lip, at.z > edges.w - lip || hung) * (1.0 - sides);
  float down = max(max(lowered.x, lowered.y), max(lowered.z, lowered.w)), full = (well.x > 0.0 || at.z < ridgeFrom ? roof.x : min(roof.x, max(roof.y - 1.0, roof.y + roof.z * (ridge > 0.0 ? roof.w - abs(at.x - ridge) : at.z - roof.w)))) / 12.0;
  float top = mix(cut, mix(full, ${OUTLINE}, down), focus * inFocus);
  return mix(top, mix(well.x + 4.17, mix(full, well.x + 1.6, down), well.z), well.y);
}
#ifdef GROUNDS
// the yard and the rooms are drawn by separate programs: one that can do both is too large for a graphics card to run quickly
/** Whether what hangs on the outside of the house is behind a wall that the open room, its faces given by beside, has lowered. */
bool sunken(vec3 at, int hungOn) {
  if (hungOn < 0 || focus * (1.0 - inFocus) < 0.5 || vPos.y < ${OUTLINE}) return false;
  int wall = hungOn ^ 1; vec2 off = wall < 2 ? at.xz : at.zx, run = wall < 2 ? beside.zw : beside.xy;
  return sides[wall] < 0.5 && abs(off.x - beside[wall]) < 22.0 && off.y > run.x - 10.0 && off.y < run.y + 10.0;
}
#endif`;
/** Reads the room's traced light at a place in its light map: the sky with what the sun bounces, and each lamp. */
const TRACED = `
uniform sampler2DArray light, shares; uniform sampler2D bounce; uniform float outside, indoors, fill, aoScale, skyScale; uniform int lamps, on[${MAX}], baked[${MAX}], zoned[${MAX}]; uniform float bakedScale[${MAX}]; uniform vec3 lightColor[${MAX}], zoneColor[${ZONED * 5}]; uniform vec2 slots[${LAYERS}], zoneSlots[${ZONED}]; // where in the arrays each layer is, and how far it has faded in since it arrived
float stored(vec2 uv, int i) { vec2 s = slots[i]; if (s.y <= 0.0) return 0.0; float v = texture(light, vec3(uv, s.x)).r; return v * v * s.y; }
#ifdef MOVES
// a layer traced again with the door open is its \`twin\`; \`left\` has the two layers that say what each parked car leaves of it
uniform float ajar, aired, twinScale[${LAYERS}]; uniform vec2 parked; uniform int twin[${LAYERS}]; uniform ivec2 left[${LAYERS}]; uniform sampler2D bounceOpen;
float kept(vec2 uv, int i) { return mix(1.0, stored(uv, i) * 1.5 / max(slots[i].y, 0.001), slots[i].y); }
#ifdef CARS
float past(vec2 uv, int i) { return mix(1.0, kept(uv, left[i].x), parked.x) * mix(1.0, kept(uv, left[i].y), parked.y); }
#else
float past(vec2 uv, int i) { return 1.0; }
#endif
float layer(vec2 uv, int i) { float shut = stored(uv, i), wide = ajar * aired; return wide > 0.0 && twin[i] >= 0 ? mix(shut, stored(uv, twin[i]) * twinScale[i], wide) : shut; } // aired is 0 until the light of the open door is here
#else
float layer(vec2 uv, int i) { return stored(uv, i); }
#endif
/** A gradient light throws a different color from each zone along it; the bake kept each zone's share of what lands here. */
vec3 blend(vec2 uv, int z) {
  vec4 s = texture(shares, vec3(uv, zoneSlots[z].x));
  return zoneSlots[z].y * (zoneColor[z * 5] * s.x + zoneColor[z * 5 + 1] * s.y + zoneColor[z * 5 + 2] * s.z + zoneColor[z * 5 + 3] * s.w + zoneColor[z * 5 + 4] * max(0.0, 1.0 - s.x - s.y - s.z - s.w));
}
vec3 daylight(vec2 uv) {
#ifdef MOVES
#ifdef GROUNDS
  { float ao = layer(uv, 0) * aoScale, wide = ajar * aired; return skyColor * (0.3 * ao + 0.7 * layer(uv, 1) * skyScale) + sunColor * mix(texture(bounce, uv).rgb, texture(bounceOpen, uv).rgb, wide); } // open ground is as bright as the yard it runs on into
#else
  float wide = ajar * aired, under = past(uv, 0), open = stored(uv, twin[1]) * twinScale[1] * wide, shut = stored(uv, 1) * (1.0 - wide), l1 = past(uv, 1), l2 = past(uv, twin[1]), all = layer(uv, 0) * aoScale * under;
  return vec3(0.034, 0.038, 0.045) * all * fill + skyColor * indoors * fill * (0.16 * all + (shut * l1 + open * l2) * skyScale * 2.1) + sunColor * indoors * (texture(bounce, uv).rgb * l1 * (1.0 - wide) + texture(bounceOpen, uv).rgb * l2 * wide);
#endif
#endif
  float ao = layer(uv, 0) * aoScale;
  return vec3(0.034, 0.038, 0.045) * ao * fill + skyColor * indoors * fill * ((0.16 + 0.24 * outside) * ao + layer(uv, 1) * skyScale * (2.1 - 1.25 * outside)) + sunColor * indoors * texture(bounce, uv).rgb;
}
vec3 lamplight(vec2 uv, int i) { return (zoned[i] < 0 ? lightColor[i] : blend(uv, zoned[i])) * layer(uv, baked[i]) * bakedScale[i]
#ifdef MOVES
  * (twin[baked[i]] >= 0 ? past(uv, baked[i]) : 1.0)
#endif
  ; }`;
/** What a polished surface sees: the box of the room round it, each side as bright as it is lit now, with its windows, the open door, the opener's lamps and the bare bulbs. */
const POLISH = `
#ifdef CARS
uniform vec3 boxLow, boxHigh, openerColor, bulbsColor; uniform sampler2D probes;
vec3 probed(int side) { return texelFetch(probes, ivec2(side, 0), 0).rgb; }
// Integrate a separable GGX footprint over each rectangle, so a wider reflection also gets dimmer.
vec2 cumulative(vec2 d, float width) { return 0.5 + 0.5 * d * inversesqrt(d * d + width * width); }
float within(vec2 p, vec4 r, float width) {
  vec2 mass = cumulative(p - r.xy, width) - cumulative(p - r.zw, width);
  return max(mass.x, 0.0) * max(mass.y, 0.0);
}
vec3 mirrored(vec3 at, vec3 way, float rough) {
  vec3 far = max((boxLow - at) / way, (boxHigh - at) / way); float t = min(far.x, min(far.y, far.z)); vec3 hit = at + way * t;
  float spread = 2.0 * rough * rough * t;
  vec3 day = skyColor * indoors * fill * 2.1;
  if (t == far.y) {
    if (way.y < 0.0) return probed(0) * 0.40;
    float lamp = within(hit.xz, vec4(462.0, 612.0, 478.0, 621.0), max(spread, 0.75)) + within(hit.xz, vec4(462.0, 631.0, 478.0, 640.0), max(spread, 0.75));
    float bulb = within(hit.xz, vec4(451.5, 584.5, 452.5, 585.5), max(spread, 1.0)) + within(hit.xz, vec4(451.5, 667.5, 452.5, 668.5), max(spread, 1.0));
    return probed(1) * 0.74 + (openerColor * lamp + bulbsColor * bulb) * 9.0;
  }
  if (t == far.x && way.x < 0.0) {
    vec3 door = probed(2) * 0.72; float foot = boxLow.y + ajar * 83.0, z = hit.z, panes = 0.0;
    vec4 a = vec4(537.0, 582.0, 634.0, 681.0), b = vec4(572.0, 618.0, 670.0, 715.0);
    for (int i = 0; i < 4; i++) panes += within(vec2(z, hit.y - ajar * 83.0), vec4(a[i], 61.0, b[i], 71.6), max(spread, 0.25));
    door = mix(door, day, panes * 0.8);
    vec3 yard = mix(day * 0.32 + sunColor * indoors * 0.12, day, smoothstep(14.0, 60.0, hit.y));
    return mix(door, yard, within(vec2(z, hit.y), vec4(531.0, boxLow.y - 9.0, 722.0, min(foot, 76.6)), max(spread, 0.3)));
  }
  if (t == far.x) return probed(3) * 0.72;
  if (way.z < 0.0) return probed(4) * 0.72;
  float panes = within(hit.xy, vec4(372.0, 12.0, 410.0, 79.0), max(spread, 2.5)) + within(hit.xy, vec4(552.6, 12.0, 591.0, 79.0), max(spread, 2.5)); // their shutters as one soft light: slats mirrored in a curved panel look like hatching
  return mix(probed(5) * 0.72, day * 0.29, panes);
}
float fresnel(float facing, float square) { return square + (1.0 - square) * pow(1.0 - facing, 5.0); }
#endif`;
/** How brightly each side of a room where things move is lit, a pixel for each, for what is polished to show. */
const PROBE = {
  vertexShader: "void main() { gl_Position = vec4(position.xy, 0.0, 1.0); }",
  fragmentShader: `precision highp float; precision highp sampler2DArray; uniform vec3 skyColor, sunColor; uniform vec2 spots[6];
${TRACED}
void main() { vec2 at = spots[int(gl_FragCoord.x)]; vec3 sum = daylight(at); for (int i = 0; i < ${MAX}; i++) { if (i >= lamps) break; sum += lamplight(at, on[i]); } gl_FragColor = vec4(sum, 1.0); }`,
};
const HIGHLIGHTS = `
#include <tonemapping_pars_fragment>
float peak(vec3 c) { return max(c.r, max(c.g, c.b)); }
vec3 expose(vec3 light) {
  vec3 c = 1.0 - exp(-light * 1.35);
  // Follow the AgX shoulder without bleaching the amber out of a pool of lamplight.
  vec3 film = AgXToneMapping(light * 1.008), scaled = c * peak(film) / max(0.0001, peak(c));
  return mix(c, mix(scaled, film, 0.32), smoothstep(0.42, 2.0, peak(light)));
}`;
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
${HIGHLIGHTS}
uniform sampler2D oakGrain;
${SUNLIGHT}
uniform sampler2DShadow roomShadow; uniform mat4 roomShadowMatrix;
uniform vec2 shadowEase; uniform float opacity, dim;
uniform vec4 canvas; uniform sampler2D stain; uniform vec4 stainBox; uniform vec2 stainPlane; uniform int canvasZone; uniform vec3 lightPos[${MAX}];
varying vec3 vPos, vNormal, vWorld, vEye, albedo; flat varying vec3 finish; varying vec2 vUv;
${TRACED}
${CUTAWAY}
${PLANKS}
#ifdef GROUNDS
${GROUND}${AIR}
#endif
${POLISH}
${REFLECTION}
vec3 rug(vec2 p) {
  float field = length(vec2(max(p.x - 693.0, 0.0), p.y - 282.0)), other = length(vec2(max(786.0 - p.x, 0.0), p.y - 282.0)), r = min(field, other), s = max(fwidth(r), 0.3);
  vec3 c = vec3(0.022, 0.095, 0.15);
  c = mix(c, vec3(0.075, 0.20, 0.29), smoothstep(s, -s, r - 41.0)); c = mix(c, vec3(0.24, 0.38, 0.47), smoothstep(s, -s, r - 33.0));
  c = mix(c, vec3(0.45, 0.33, 0.38), smoothstep(s, -s, r - 24.0)); c = mix(c, vec3(0.58, 0.25, 0.26), smoothstep(s, -s, r - 18.0));
  c = mix(c, vec3(0.42, 0.13, 0.15), smoothstep(s, -s, r - 11.0)); c = mix(c, vec3(0.17, 0.05, 0.075), smoothstep(s, -s, r - 4.8));
  return c * mix(1.0, 0.86 + 0.28 * hash(floor(p * 1.6)), 1.0 - smoothstep(0.12, 0.4, fwidth(p.x) + fwidth(p.y)));
}
#ifdef GROUNDS
float smoothNoise(vec2 p) { return drift(p); }
#else
float smoothNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y); }
#endif
float cloudy(vec2 p) { return 0.5 * smoothNoise(p) + 0.26 * smoothNoise(p * 2.1 + 7.0) + 0.15 * smoothNoise(p * 4.3 + 3.0) + 0.09 * smoothNoise(p * 9.0); }
#ifdef CARS
/** Grey epoxy strewn with black, white and blue flakes. */
vec3 epoxy(vec3 c, vec2 p) {
  float s = fwidth(p.x) + fwidth(p.y); vec3 flat_ = c * 0.93; c *= 0.94 + 0.1 * cloudy(p * 0.21);
  for (int i = 0; i < 3; i++) {
    vec2 q = p * (i == 0 ? 1.7 : i == 1 ? 2.5 : 3.9) + float(i) * 17.3, id = floor(q); float h = hash(id + 0.5), k = hash(id + 9.1); vec2 o = fract(q) - 0.5 - 0.5 * (vec2(hash(id + 3.0), hash(id + 5.0)) - 0.5); o.x += 0.5 * o.y * (k - 0.5);
    float flake = (1.0 - smoothstep(0.17, 0.26, max(abs(o.x), abs(o.y) * (1.0 + k)))) * step(0.64, h);
    vec3 of = k < 0.40 ? vec3(0.03) : k < 0.70 ? vec3(0.74, 0.72, 0.66) : k < 0.88 ? vec3(0.04, 0.09, 0.25) : vec3(0.25, 0.21, 0.16);
    c = mix(c, of, flake * 0.85);
  }
  return mix(c, flat_, smoothstep(0.35, 1.1, s));
}
#endif
/** His cloud painting, loosely: cream and grey-blue cumulus, deep blue at the top right, a strip of sea. q runs right and up. */
vec3 clouds(vec2 q) {
  float puff = smoothstep(0.34, 0.62, cloudy(q * vec2(4.0, 6.0) + vec2(1.7, 4.0))), dab = cloudy(q * vec2(17.0, 21.0));
  vec3 c = mix(vec3(0.30, 0.44, 0.52), vec3(0.74, 0.72, 0.64), puff);
  c = mix(c, vec3(0.58, 0.50, 0.38), 0.5 * smoothstep(0.55, 0.7, cloudy(q * 5.0 + 11.0)));
  c = mix(c, vec3(0.05, 0.17, 0.30), smoothstep(0.55, 1.1, q.x * 0.55 + q.y * 0.62 + 0.35 * (dab - 0.5)) * (1.0 - 0.75 * puff));
  vec3 sea = mix(vec3(0.16, 0.32, 0.42), vec3(0.62, 0.60, 0.53), smoothstep(0.45, 0.6, cloudy(q * vec2(5.0, 40.0))));
  return mix(sea, c, smoothstep(0.17, 0.2, q.y + 0.02 * (dab - 0.5))) * (0.72 + 0.56 * dab);
}
vec3 haze(vec3 c, vec2 p) { float a = cloudy(p * 1.7), b = cloudy(p * vec2(9.0, 5.0) + 5.0); return mix(mix(c, vec3(0.50, 0.38, 0.29), 0.55 * smoothstep(0.5, 0.75, a)), vec3(0.33, 0.33, 0.35), 0.6 * smoothstep(0.42, 0.7, b) * smoothstep(0.65, 0.35, a)); }
vec3 fur(vec3 c, vec3 p) { vec2 q = p.xz + p.y * vec2(0.7, 0.4); float tuft = mix(cloudy(q * vec2(19.0, 23.0)), 0.5, clamp(6.0 * (fwidth(p.x) + fwidth(p.z)), 0.0, 1.0)); return c * (0.45 + 0.55 * cloudy(q * 1.6 + 4.0) + 0.55 * tuft); }
vec3 hide(vec3 c, vec3 p) { float a = cloudy(p.xz * 1.5 + p.y * 0.8 + 2.0); c *= 0.7 + 0.7 * cloudy(p.xz * vec2(9.0, 23.0)); return mix(c, vec3(0.70, 0.60, 0.46), smoothstep(0.59, 0.63, a + 0.06 * hash(floor(p.xz * 40.0)))); }
vec3 quilt(vec3 c, vec3 p) { vec2 q = vec2(p.x + p.z, p.x - p.z) * 1.7 + p.y * 1.2, e = abs(fract(q) - 0.5); float soft = fwidth(q.x) + 0.02; return c * (1.0 - 0.35 * smoothstep(0.5 - soft - 0.03, 0.5, max(e.x, e.y)) * clamp(1.0 - 2.0 * fwidth(q.x), 0.0, 1.0)); }
/** Two rows of pin holes, 1.26 inches apart, set in from the front and back edges of each run of shelves. */
vec3 drilled(vec3 c, vec3 p, vec3 n) {
  float gap = 99.0;
  if (finish.x > 14.15) gap = abs(n.x) > 0.7 ? min(abs(p.z - 407.2), abs(p.z - 413.8)) : min(abs(p.x - 618.9), abs(p.x - 628.5));
  else if (abs(n.x) > 0.7) { float rows[6] = float[6](354.4, 363.9, 428.4, 437.9, 481.0, 490.5); for (int i = 0; i < 6; i++) gap = min(gap, abs(p.z - rows[i])); }
  else if (abs(n.z) > 0.7) { float rows[4] = float[4](557.0, 566.5, 624.0, 633.5); for (int i = 0; i < 4; i++) gap = min(gap, abs(p.x - rows[i])); }
  float r = length(vec2(gap, (fract(p.y / 1.26) - 0.5) * 1.26)), soft = fwidth(p.y) + 0.02;
  return c * (1.0 - 0.8 * smoothstep(0.12 + soft, 0.12 - soft, r) * clamp(1.6 - 2.0 * soft, 0.0, 1.0));
}
vec3 slab(vec3 c, vec2 p) {
  float w = p.x + 1.6 * sin(p.y * 0.055 + 1.0) + 0.7 * sin(p.y * 0.17), g = sin(w * 2.1) * 0.5 + 0.5;
  c *= 0.93 + 0.1 * g * g;
  float line = w * 0.42 + 0.9 * sin(p.y * 0.09), vein = abs(sin(line)), soft = fwidth(line);
  return mix(c * vec3(0.5, 0.42, 0.36), c, mix(smoothstep(0.0, 0.05 + soft, vein), 1.0, min(0.92, soft * 7.0)));
}
/** 12 by 24 inch tiles in a running bond, each cut from its own slab: warm white with grey and tan veins. */
vec3 marble(vec3 c, vec2 p) {
  vec2 q = vec2(p.x - 423.0, p.y - 421.5) / vec2(24.0, 12.0); float row = floor(q.y); q.x += 0.5 * mod(row, 2.0);
  vec2 id = vec2(floor(q.x), row), f = (fract(q) - 0.5) * vec2(24.0, 12.0), e = vec2(12.0, 6.0) - abs(f); float s = max(fwidth(p.x) + fwidth(p.y), 0.02), h = hash(id);
  vec2 w = (f * (h > 0.5 ? 1.0 : -1.0) + 60.0 * vec2(h, hash(id + 9.0))) * 0.05; float bend = 1.5 * smoothNoise(w * 1.1) + 0.35 * smoothNoise(w * 4.0) + 0.12 * smoothNoise(w * 11.0);
  float run = w.x * 0.75 + w.y * 1.5 + bend, v = abs(fract(run * 0.55) - 0.5) / 0.55, fine = abs(fract(run * 0.9 + 1.7 * w.x + 0.3) - 0.5), here = smoothstep(0.35, 0.65, smoothNoise(w * 1.7 + 5.0));
  c *= 0.97 + 0.05 * h; c = mix(c, c * vec3(0.86, 0.84, 0.815), here * smoothstep(0.30, 0.0, v)); c = mix(c, c * vec3(0.76, 0.735, 0.70), here * smoothstep(0.035, 0.0, v)); c = mix(c, c * vec3(0.88, 0.865, 0.84), 0.7 * (1.0 - here) * smoothstep(0.03, 0.0, fine));
  float line = 1.0 - smoothstep(0.09, 0.09 + s, min(e.x, e.y)); return c * (1.0 - 0.4 * line * min(1.0, 0.18 / s + 0.25));
}
vec3 vanity(vec3 c, vec3 p, bool solidSurface) {
  vec2 q = p.xz + p.y * vec2(0.73, 0.91);
  float detail = 1.0 - smoothstep(0.06, 0.32, length(fwidth(q)));
  float grit = smoothNoise(q * 6.0) - 0.5;
  if (solidSurface) return c * (1.0 + detail * (0.12 * grit - 0.28 * smoothstep(0.3, 0.48, grit)));
  float vein = abs(cloudy(q * vec2(0.06, 0.15)) - 0.5);
  return c * (0.9 + 0.16 * cloudy(q * 0.28) + 0.25 * detail * grit + 0.09 * smoothstep(0.0, 0.064, vein));
}
/** The kitchen's stone: cream clouded with grey, with drifts of broken brown streaks that run with the counter. Drawn through the slab, so its edges carry on from its top. */
vec3 brownstone(vec3 c, vec3 p) {
  vec2 q = p.x < 830.0 ? vec2(p.z, p.x) : p.xz; q.y += p.y * 0.8; float s = fwidth(q.x) + fwidth(q.y), near = clamp(1.3 - 0.9 * s, 0.0, 1.0);
  float w = q.y + 11.0 * smoothNoise(q * vec2(0.03, 0.05) + 3.0) + 4.0 * smoothNoise(q * vec2(0.09, 0.16) + 8.0) + 1.3 * smoothNoise(q * vec2(0.32, 0.5));
  float broad = smoothNoise(vec2(q.x * 0.03, w * 0.16) + 5.0), mid = cloudy(vec2(q.x * 0.10, w * 0.45) + 17.0), fine = mix(0.5, cloudy(vec2(q.x * 0.35, w * 1.5) + 31.0), near), grain = mix(0.5, cloudy(q * vec2(1.6, 2.4) + 50.0), near);
  vec3 stone = mix(c * vec3(0.60, 0.61, 0.62), c, smoothstep(0.3, 0.62, 0.55 * broad + 0.45 * mid));
  float drift = smoothstep(0.38, 0.66, 0.5 * smoothNoise(vec2(q.x * 0.035, w * 0.2) + 70.0) + 0.5 * mid);
  stone = mix(stone, vec3(0.33, 0.235, 0.15), 0.8 * drift * smoothstep(0.28, 0.62, fine));
  stone = mix(stone, vec3(0.085, 0.066, 0.052), 0.8 * smoothstep(0.60, 0.78, 0.45 * drift + 0.55 * fine + 0.25 * (grain - 0.5)) * smoothstep(0.1, 0.6, drift));
  return stone * (0.8 + 0.4 * grain);
}
/** Handmade tile 9.8 by 2.5 inches in a running bond, each glazed a little lighter or darker and none of them quite flat. */
vec3 zellige(vec3 c, vec2 p) {
  vec2 q = vec2(p.x, p.y - 36.0) / vec2(9.8, 2.5); float row = floor(q.y); q.x += 0.5 * mod(row, 2.0) + 0.06 * hash(vec2(row, 4.0));
  vec2 id = vec2(floor(q.x), row), f = (fract(q) - 0.5) * vec2(9.8, 2.5), e = vec2(4.9, 1.25) - abs(f); float s = max(fwidth(p.x) + fwidth(p.y), 0.02), near = clamp(1.4 - 1.2 * s, 0.0, 1.0);
  c *= 0.9 + 0.2 * hash(id + 2.0); c *= 1.0 + near * 0.36 * (smoothNoise(p * vec2(0.7, 1.5) + 40.0 * hash(id)) - 0.5) + near * 0.16 * (smoothNoise(p * vec2(2.0, 4.0) + 9.0) - 0.5);
  float line = 1.0 - smoothstep(0.05, 0.05 + s, min(e.x, e.y)); return mix(c, c * vec3(0.74, 0.72, 0.70), line * min(1.0, 0.14 / s + 0.2));
}
/** Upright oak grain, its color drifting from board to board. */
vec3 oak(vec3 c, vec2 p) {
  float clear = clamp(1.4 - 0.95 * fwidth(p.x), 0.0, 1.0), grain = mix(0.5, cloudy(vec2(p.x * 3.1, p.y * 0.16 + 5.0 * smoothNoise(vec2(p.x * 0.6, 7.0)))), clear);
  return c * (0.8 + 0.4 * smoothNoise(vec2(p.x * 0.5, 3.0))) * (0.72 + 0.56 * grain);
}
/** A Christmas tartan: red crossed by broad green bands edged in cream, with thin yellow lines. Where two bands cross, both show. */
vec3 plaid(vec3 c, vec3 p) {
  vec2 q = vec2(p.x, p.z + p.y) / 3.3; float s = 3.3 * fwidth(q.x) + 3.3 * fwidth(q.y); vec3 sum = vec3(0.0);
  for (int i = 0; i < 2; i++) {
    float t = abs(fract(i == 0 ? q.x : q.y) - 0.5) * 3.3, soft = 0.03 + 0.5 * s; vec3 yarn = c;
    yarn = mix(yarn, vec3(0.012, 0.075, 0.045), smoothstep(0.62 + soft, 0.62 - soft, t)); yarn = mix(yarn, vec3(0.66, 0.62, 0.52), smoothstep(0.1 + soft, 0.1 - soft, abs(t - 0.30)));
    yarn = mix(yarn, vec3(0.62, 0.42, 0.05), smoothstep(0.05 + soft, 0.05 - soft, abs(t - 1.05))); sum += yarn * 0.5;
  }
  return sum;
}
/** 18 inch tiles in a square grid, cloudy grey with rusty shadows and pale veins that turn from tile to tile. */
vec3 slate(vec3 c, vec2 p) {
  vec2 q = vec2(p.x - 758.2, p.y - 429.3) / 18.2, id = floor(q), f = (fract(q) - 0.5) * 18.2, e = 9.1 - abs(f); float s = max(fwidth(p.x) + fwidth(p.y), 0.02), h = hash(id + 3.0);
  vec2 w = (h > 0.5 ? f : f.yx * vec2(1.0, -1.0)) + 40.0 * vec2(h, hash(id + 9.0)); w += 2.2 * vec2(smoothNoise(w * 0.3), smoothNoise(w * 0.3 + 20.0));
  float cloud = cloudy(w * vec2(0.16, 0.34)), grain = mix(cloudy(w * 1.5 + 11.0), 0.5, clamp(s * 0.8, 0.0, 1.0)), vein = abs(fract(w.y * 0.13 + 1.3 * smoothNoise(w * 0.22 + 7.0)) - 0.5);
  c *= mix(0.5, 1.6, smoothstep(0.28, 0.72, 0.6 * cloud + 0.4 * grain)); c = mix(c, c * vec3(1.05, 0.93, 0.84), smoothstep(0.45, 0.65, smoothNoise(w * 0.2 + 30.0)));
  c = mix(c, vec3(0.44, 0.43, 0.41), 0.16 * smoothstep(0.09, 0.0, vein)) * (0.96 + 0.08 * h);
  float line = 1.0 - smoothstep(0.06, 0.06 + s, min(e.x, e.y)); return c * (1.0 - 0.55 * line * min(1.0, 0.12 / s + 0.2));
}
/** Lap siding: boards six inches to the weather, each with rough sawn grain and a shadow under the foot of the one above. */
vec3 siding(vec3 c, vec2 p) {
  float r = (p.y - 4.0) / 6.05, s = fwidth(r), id = floor(r), f = fract(r), near = clamp(1.4 - 1.6 * fwidth(p.y), 0.0, 1.0), clear = clamp(1.3 - 1.3 * s, 0.0, 1.0);
  float grain = cloudy(vec2(p.x * 0.09 + 40.0 * hash(vec2(id, 2.0)), p.y * 1.3)), rough = smoothNoise(p * vec2(1.1, 9.0));
  c *= (0.95 + 0.1 * hash(vec2(id, 6.0))) * mix(1.0, 0.80 + 0.28 * grain + 0.12 * rough, near);
  return c * (1.0 - mix(0.05, 0.55 * smoothstep(0.90 - s, 0.98, f) + 0.10 * smoothstep(0.55, 1.0, f), clear));
}
/** Stained boards five inches wide with a groove between, laid along x in lengths, each its own shade. */
vec3 stained_boards(vec3 c, vec2 p) {
  float r = p.y / 5.1, s = fwidth(r), row = floor(r), f = abs(fract(r) - 0.5) * 2.0, u = p.x / 118.0 + hash(vec2(row, 3.0)), n = floor(u), near = clamp(1.4 - 1.4 * fwidth(p.y), 0.0, 1.0), own = hash(vec2(row, n));
  float w = p.y * 1.9 + 2.2 * smoothNoise(vec2(p.x * 0.05 + 30.0 * own, p.y * 0.35)), grain = mix(0.5, 0.6 * smoothNoise(vec2(p.x * 0.07 + 50.0 * own, w * 1.7)) + 0.4 * smoothNoise(vec2(p.x * 0.25, w * 4.0)), near);
  c *= mix(vec3(0.62, 0.55, 0.50), vec3(1.30, 1.36, 1.42), grain) * (0.82 + 0.36 * own);
  float butt = (0.5 - abs(fract(u) - 0.5)) * 118.0;
  return c * (1.0 - 0.72 * smoothstep(0.90 - s, 0.97, f) * clamp(1.2 - s, 0.0, 1.0)) * (1.0 - 0.5 * near * smoothstep(0.12, 0.04, butt));
}
/** Woven outdoor carpet: thick loops in rows, sand, grey and brown at random. */
vec3 carpet(vec3 c, vec2 p) {
  vec2 q = p / vec2(0.42, 0.30); q.x += 0.5 * mod(floor(q.y), 2.0); vec2 id = floor(q), f = fract(q) - 0.5; float s = max(fwidth(q.x), fwidth(q.y)), near = clamp(1.5 - 1.1 * s, 0.0, 1.0), h = hash(id);
  vec3 loops = c * (h < 0.4 ? vec3(1.22, 1.20, 1.16) : h < 0.72 ? vec3(0.86, 0.90, 0.97) : vec3(0.80, 0.72, 0.62)) * (1.12 - 1.3 * dot(f, f));
  return mix(c, loops, near) * (0.93 + 0.14 * cloudy(p * 0.06)) * (0.96 + 0.08 * smoothNoise(p * 0.45));
}
/** How open to the weather a spot on the deck is: nothing falls under the eaves, whose edge the wind blurs. */
#ifdef WALKOUT
float exposed(vec3 p) { return 0.0; }
#else
float exposed(vec3 p) { return 1.0 - smoothstep(158.0, 166.0, p.z + 5.0 * (smoothNoise(p.xz * 0.4) - 0.5)) * smoothstep(950.0, 942.0, p.x + 5.0 * (smoothNoise(p.xz * 0.4) - 0.5)); }
#endif
#ifdef PUDDLES
uniform sampler2D reflectedDeck;
uniform vec2 screenSize;
#endif
/** Painted deck boards worn by weather, 5.72 inches from one to the next, nailed to a joist every 16. They run along x beside the living room and along z beside the kitchen. */
vec3 decking(vec3 c, vec2 p, out vec4 film) {
  bool turned = p.x > 927.7; vec2 q = turned ? vec2(p.y, p.x - 927.7) : vec2(p.x, p.y - 179.8), w = fwidth(p); float across = (turned ? w.x : w.y) + 0.001, along = (turned ? w.y : w.x) + 0.001;
  float r = q.y / 5.72, row = floor(r), off = (0.5 - abs(fract(r) - 0.5)) * 5.72, u = q.x / 144.0 + floor(hash(vec2(row, 8.0)) * 9.0) / 9.0, n = floor(u), own = hash(vec2(row, n + (turned ? 40.0 : 0.0))), near = clamp(1.4 - 1.2 * across, 0.0, 1.0);
  float grain = mix(0.5, 0.55 * smoothNoise(vec2(q.x * 0.07 + 60.0 * own, q.y * 2.4 + 1.6 * smoothNoise(vec2(q.x * 0.04, row)))) + 0.45 * smoothNoise(vec2(q.x * 0.3, q.y * 7.0)), near), worn = smoothstep(0.50, 0.78, cloudy(p * 0.075 + 12.0));
  c *= (0.90 + 0.20 * own) * (0.84 + 0.32 * grain) * mix(vec3(1.0), vec3(1.13, 1.11, 1.08), worn);
  float butt = (0.5 - abs(fract(u) - 0.5)) * 144.0; vec2 nail = vec2((fract(q.x / 16.0) - 0.5) * 16.0 + 0.7 * (hash(vec2(row, floor(q.x / 16.0))) - 0.5), off - 1.2);
  c *= 1.0 - 0.6 * near * smoothstep(0.17 + along, 0.11, length(nail)) * step(0.12, hash(vec2(floor(q.x / 16.0), row + 5.0)));
  float gap = max(1.0 - smoothstep(0.10, 0.10 + across, off), max(near * (1.0 - smoothstep(0.05, 0.05 + along, butt)), 1.0 - smoothstep(0.08, 0.08 + w.x, abs(p.x - 927.7))));
#ifdef PUDDLES
  // Water gathers in worn hollows along the grain and drains through the sides and ends.
  float hollow = cloudy(q * vec2(0.046, 0.135) + vec2(own * 8.0, row)) + 0.13 * worn;
  float depth = hollow - 0.56 - 0.25 * pow(1.0 - off / 2.86, 2.0);
  float edge = 0.035 + min(0.14, 0.022 * along + 0.06 * across);
  float pool = smoothstep(-edge, edge, depth) * smoothstep(0.22, 0.88 + across, off) * smoothstep(0.3, 1.6 + along, butt);
  film = vec4((1.0 - gap) * (0.65 + 0.35 * own), worn, grain - 0.5, pool);
#endif
  return c * (1.0 - 0.84 * gap * min(1.0, 0.22 / across + 0.12));
}
/** Painted or bare wood left out in the weather, checked along its grain: up its balusters, posts and legs, and along its rails, wherever each stretch of the deck's runs, and its slats. */
vec3 weathered(vec3 c, vec3 p, float kind) {
  vec2 run = p.x > 973.5 || p.x > 774.5 && p.z < 60.0 ? vec2(0.0, 1.0) : p.x > 774.5 && p.x < 853.0 ? vec2(0.7071) : vec2(1.0, 0.0);
  bool upright = kind > 2.5 || kind < 1.5 && p.y < 33.8 && abs(p.y - 3.4) > 1.9; if (kind > 1.5) run = vec2(0.0, 1.0);
  float side = dot(p.xz, vec2(-run.y, run.x)), along = upright ? p.y : dot(p.xz, run), near = clamp(1.5 - 1.6 * (fwidth(side) + fwidth(p.y)), 0.0, 1.0);
  vec2 q = vec2(along * 0.11, (upright ? p.x + p.z : side + p.y) * 2.3 + 0.4 * smoothNoise(vec2(along * 0.06, side * 0.4)));
  float grain = mix(0.5, 0.6 * smoothNoise(q) + 0.4 * smoothNoise(q * vec2(2.6, 3.1) + 9.0), near);
  return c * (0.90 + 0.20 * cloudy(p.xz * 0.07 + p.y * 0.05)) * (kind > 1.5 ? mix(0.74, 1.26, grain) : mix(0.82, 1.18, grain));
}
/** Two rows of slots punched through a soffit's vent. */
vec3 vented(vec3 c, vec3 p) { bool turned = p.x - 927.7 > 179.8 - p.z; float u = (turned ? p.z : p.x) / 0.62, v = (turned ? p.x - 927.7 : 179.8 - p.z) - 5.0, s = fwidth(u) + 0.001; return c * (1.0 - 0.85 * smoothstep(0.30, 0.22, abs(abs(v - 1.0) - 0.45)) * mix(0.55, smoothstep(0.30 + s, 0.30, abs(fract(u) - 0.5)), clamp(1.4 - s, 0.0, 1.0))); }
/** The Spun chair's grooves, rings round the axis it leans on. */
vec3 grooved(vec3 c, vec3 p) {
  const vec3 foot = vec3(538.0, 0.3, 103.2), axis = vec3(-0.0373, 0.9272, -0.3727); float up = dot(p - foot, axis), t = (length(p - foot - axis * up) + 0.7 * abs(up - 15.5)) / 0.62;
  return c * (1.0 - 0.5 * pow(0.5 + 0.5 * cos(6.2832 * t), 2.0) * clamp(1.4 - 1.3 * fwidth(t), 0.0, 1.0));
}
/** Fluted porcelain made to look like oak: ribs an inch wide with grain down their length, in tiles high inches tall with a seam at from. */
vec3 fluted(vec3 c, vec2 q, float wide, float high, float from) {
  float r = q.x / wide, s = fwidth(r), id = floor(r), groove = smoothstep(0.7, 0.98, abs(fract(r) - 0.5) * 2.0), clear = clamp(1.3 - 1.6 * s, 0.0, 1.0), level = (q.y - from) / high;
  float grain = cloudy(vec2(q.x * 2.4, q.y * 0.13 + 31.0 * hash(vec2(id, floor(level)))));
  c *= mix(vec3(0.86, 0.83, 0.79), vec3(1.10, 1.09, 1.08), smoothstep(0.3, 0.7, mix(0.5, grain, clamp(1.4 - s, 0.0, 1.0)))) * mix(1.0, 0.93 + 0.14 * hash(vec2(id, 5.0)), clear);
  c *= 1.0 - mix(0.09, 0.42 * groove, clear);
  float seam = (0.5 - abs(fract(level) - 0.5)) * high, t = fwidth(q.y); return c * (1.0 - 0.3 * (1.0 - smoothstep(0.07, 0.07 + t, seam)) * min(1.0, 0.2 / t + 0.2));
}
/** One-inch round mosaic in staggered rows. */
vec3 penny(vec3 c, vec2 p) {
  const vec2 step2 = vec2(1.0, 1.732); vec2 a = mod(p, step2) - step2 * 0.5, b = mod(p + step2 * 0.5, step2) - step2 * 0.5, g = dot(a, a) < dot(b, b) ? a : b;
  float s = fwidth(p.x) + fwidth(p.y), dot2 = 1.0 - smoothstep(0.42 - s * 0.5, 0.42 + s * 0.5, length(g)); vec3 tile = c * (0.88 + 0.24 * hash(floor((p - g) * 2.0 + 0.5)));
  return mix(mix(c * 0.62, tile, dot2), c * 0.88, smoothstep(0.35, 0.9, s));
}
/** Cane woven over and under, an inch to the pair. Between strands there is nothing. */
vec4 cane(vec3 c, vec2 p) {
  vec2 q = p / 0.85, f = abs(fract(q) - 0.5) * 2.0; float s = fwidth(q.x) + fwidth(q.y), over = mod(floor(q.x) + floor(q.y), 2.0), open = step(0.56, min(f.x, f.y)) * step(s, 0.9);
  float shade = over > 0.5 ? 1.0 - 0.5 * f.x * f.x : 1.0 - 0.5 * f.y * f.y; return vec4(c * mix(shade, 0.8, clamp(s, 0.0, 1.0)), open);
}
#ifdef GROUNDS
/** Weathered concrete: pebbles washed bare for 1, or the fine lines a broom leaves for 2, with stains and a paler rim where it meets the leaves. */
vec3 concrete(vec3 c, vec2 p, float kind) {
  float s = fwidth(p.x) + fwidth(p.y), near = clamp(1.5 - (kind < 1.5 ? 2.6 : 6.0) * s, 0.0, 1.0), stain = cloudy(p * 0.021 + 5.0), blot = cloudy(p * 0.083 + 31.0);
  c *= mix(vec3(0.78, 0.74, 0.69), vec3(1.14, 1.15, 1.16), smoothstep(0.3, 0.7, 0.6 * stain + 0.4 * blot));
  if (kind < 1.5) {
    vec2 q = p * 2.4, id = floor(q); float h = hash(id), pebble = smoothstep(0.55, 0.2, length(fract(q) - 0.5 - 0.3 * (vec2(hash(id + 3.0), hash(id + 7.0)) - 0.5)));
    c *= 1.0 + near * (pebble * (0.75 * h - 0.30) - 0.06) + 0.16 * (smoothNoise(p * 0.9) - 0.5) * clamp(1.6 - 0.4 * s, 0.0, 1.0);
  } else c *= 1.0 + near * 0.10 * (smoothNoise(p * vec2(0.4, 3.1) + 0.7 * smoothNoise(p * 0.8)) - 0.5) + 0.07 * (smoothNoise(p * 0.6) - 0.5);
  return c;
}
/** Painted boards out in the weather, or for 1 raw pine still green from its treatment, with knots: grain runs up what stands and along what lies. */
vec3 timber(vec3 c, vec3 p, vec3 n, float raw) {
  float slope = p.x * 0.8 + p.z * 0.6, near = clamp(1.4 - 1.5 * fwidth(p.y) - 0.8 * fwidth(p.x), 0.0, 1.0); bool lies = abs(n.y) > 0.6;
  vec2 q = lies ? vec2(p.x * 0.09, p.z * 2.1) : vec2(slope * 0.11 + 3.0, p.y * 1.9);
  float grain = mix(0.5, 0.6 * smoothNoise(q + vec2(0.0, 1.5 * smoothNoise(q * vec2(0.6, 0.12)))) + 0.4 * smoothNoise(q * vec2(2.7, 3.3) + 9.0), near), worn = smoothstep(0.48, 0.75, cloudy(p.xz * 0.08 + p.y * 0.06 + 12.0));
  c *= mix(mix(0.93, 1.06, grain), mix(0.80, 1.18, grain), raw) * mix(vec3(1.0), vec3(1.10, 1.09, 1.07), worn);
  if (raw > 0.5) { c = mix(c, c * vec3(0.80, 1.0, 0.72), 0.4 * smoothstep(0.45, 0.7, smoothNoise(vec2(slope, p.y) * 0.055 + 4.0))); vec2 k = vec2(slope * 0.055, p.y * 0.17), id = floor(k); vec2 o = fract(k) - 0.5 - 0.5 * (vec2(hash(id), hash(id + 5.0)) - 0.5); c = mix(c, c * vec3(0.42, 0.30, 0.22), near * step(0.6, hash(id + 2.0)) * smoothstep(0.13, 0.05, length(o * vec2(1.6, 0.9)))); }
  return c;
}
/** The house's upright siding: rough sawn boards a little over seven inches from one to the next, with a channel an inch wide sunk between each two. */
vec3 cladding(vec3 c, vec2 p) {
  float r = p.x / 7.3, s = fwidth(r), id = floor(r), f = fract(r), clear = clamp(1.4 - 3.0 * s, 0.0, 1.0), near = clamp(1.4 - 1.3 * fwidth(p.x), 0.0, 1.0), sunk = smoothstep(0.85 - s, 0.85 + s, f);
  float gap = 1.0 - smoothstep(0.02, 0.05 + s, abs(f - 0.865)), own = hash(vec2(id, 2.0));
  float grain = mix(0.5, 0.55 * smoothNoise(vec2(p.x * 2.6 + 1.6 * smoothNoise(vec2(p.x * 0.4, p.y * 0.03)), p.y * 0.06 + 20.0 * own)) + 0.45 * smoothNoise(vec2(p.x * 7.0, p.y * 0.22)), near);
  c *= mix(1.0, 0.91 + 0.18 * own, clear) * mix(0.80, 1.20, grain) * (0.90 + 0.20 * cloudy(p * vec2(0.02, 0.012) + 3.0));
  return c * (1.0 - mix(0.07, min(0.8, 0.45 * gap + 0.32 * sunk), clear));
}
/** Cement shingles round the door: courses seven inches high of pieces that are none of them the same width, their feet at two heights, each with a sawn grain. */
vec3 shingled(vec3 c, vec2 p) {
  float near = clamp(1.4 - 1.3 * fwidth(p.x) - 0.6 * fwidth(p.y), 0.0, 1.0), clear = clamp(1.5 - 1.2 * fwidth(p.y) - 0.6 * fwidth(p.x), 0.0, 1.0), shade = 0.0, own = 0.5, soft = 0.12 + fwidth(p.x) + fwidth(p.y);
  float course = floor(p.y / 7.0);
  for (int k = 0; k < 2; k++) { // the course a spot is in, unless a long piece of the one above hangs over it
    float row = course + 1.0 - float(k), u = p.x + 37.0 * hash(vec2(row, 1.0)), pair = floor(u / 15.0), cut = 7.6 + 4.4 * (hash(vec2(row, pair)) - 0.5), v = u - pair * 15.0; bool second = v > cut; float piece = pair * 2.0 + float(second);
    float foot = row * 7.0 - 1.3 * step(0.5, hash(vec2(piece, row + 4.0))), side = second ? min(v - cut, 15.0 - v) : min(v, cut - v), rise = p.y - foot;
    if (rise < 0.0) { shade = max(shade, 0.62 * smoothstep(-0.8 - soft, 0.0, rise)); continue; }
    own = hash(vec2(piece, row + 9.0)); shade = max(shade, 0.62 * (1.0 - smoothstep(0.06, 0.12 + soft, side))); break;
  }
  float grain = mix(0.5, 0.6 * smoothNoise(vec2(p.x * 3.4 + 2.0 * smoothNoise(p * vec2(0.5, 0.1) + 30.0 * own), p.y * 0.16 + 9.0 * own)) + 0.4 * smoothNoise(vec2(p.x * 8.0, p.y * 0.5)), near);
  return c * mix(1.0, 0.93 + 0.14 * own, clear) * mix(0.86, 1.13, grain) * (1.0 - mix(0.10, shade, clear));
}
#endif
/** What colors sunlight that came through the room's stained glass. The glass is rippled, so its picture lands blurred. */
vec3 stained(vec3 at) {
  if (stainBox.x == stainBox.y) return vec3(1.0);
  bool x = stainPlane.x < 0.5; float t = x ? (stainPlane.y - at.x) / sunDir.x : (stainPlane.y - at.z) / sunDir.z;
  vec3 hit = at + sunDir * t; vec2 q = vec2((x ? hit.z : hit.x) - stainBox.x, hit.y - stainBox.z) / vec2(stainBox.y - stainBox.x, stainBox.w - stainBox.z);
  if (t <= 0.0 || any(lessThan(q, vec2(0.0))) || any(greaterThan(q, vec2(1.0)))) return vec3(1.0);
  return pow(textureLod(stain, vec2(q.x, 1.0 - q.y), 4.0).rgb, vec3(2.2)) * 0.9;
}
/** The strip behind the canvas in its five colors, up the left, over the top, down the right and back: whichever part is nearest shows most. */
vec3 behind(vec2 q) {
  if (canvasZone < 0) return vec3(0.0);
  vec2 spots[5] = vec2[5](vec2(0.0, 0.36), vec2(0.18, 1.0), vec2(1.0, 0.82), vec2(1.0, 0.1), vec2(0.4, 0.0));
  vec3 sum = vec3(0.0); float all = 0.0;
  for (int i = 0; i < 5; i++) { vec2 d = q - spots[i]; float w = 1.0 / (0.03 + dot(d, d)); sum += zoneColor[canvasZone * 5 + i] * w; all += w; }
  return sum / all;
}
void main() {
  vec3 at = vPos * 12.0;
  bool hung = finish.x > 3.5 && finish.x < 4.75;
#ifdef GROUNDS
  bool lies = finish.x > 39.5 && finish.x < 41.5 || finish.x > 43.5 && finish.x < 45.5; // the ground and what stands far out on it stay whichever room is open
  lies = lies || (vWorld.y < vPos.y && finish.x > 42.5 && finish.x < 43.5); // the stairs meet a landing one storey up
#else
  const bool lies = false;
#endif
  // From inside, look up through the ceiling into the shaft without raising the room's walls to the glass.
  bool shaft = abs(finish.x - 0.255) < 0.004 && at.y > roof.x && (vPos.y + vEye.y) * 12.0 < roof.x && focus * inFocus > 0.99;
  if (!lies && !shaft && vPos.y > topAt(at, hung) + (finish.x > 24.35 && finish.x < 24.45 ? 0.9 : 0.0)) discard;
  vec3 n = normalize(vNormal), eye = normalize(vEye), base = albedo, shine = vec3(0.0);
  if (finish.x > 0.2 && finish.x < 0.275 && dot(n, eye) < 0.0) discard;
  int hungOn = finish.x > 0.26 && finish.x < 0.3 ? int((finish.x - 0.2665) / 0.007) : finish.x > 8.05 && finish.x < 8.45 ? int((finish.x - 8.05) / 0.1) : finish.x > 19.5 ? int(fract(finish.x) * 10.0 + 0.5) - 1 : -1;
#ifdef GROUNDS
  if (sunken(at, hungOn)) discard;
#endif
  if (hungOn >= 0 && vPos.y > mix(roof.x / 12.0, ${OUTLINE}, (1.0 - sides[hungOn]) * focus * inFocus)) discard;
  if (finish.x > 0.235 && finish.x < 0.245 && min(sides.y, sides.w) < 0.99 && max(focus * inFocus, well.y * well.z) > 0.0) discard;
  // the eaves over an open deck fade out as the viewer comes to look straight down
  if (finish.x > 28.5 && finish.x < 30.5 && smoothstep(0.76, 0.86, viewMatrix[1][2]) > 0.98 * hash(floor(gl_FragCoord.xy)) + 0.01) discard;
  if ((abs(finish.x - 0.255) < 0.004 || finish.x > 23.5 && finish.x < 24.5 && abs(finish.x - 24.2) > 0.15) && eye.y > 0.0 || finish.x > 20.5 && finish.x < 21.5 && dot(n, eye) < 0.0) discard;
  vec2 face = abs(n.x) > 0.5 ? at.zy : at.xy;
#ifdef CARS
  if (finish.x > 32.5 && finish.x < 39.5) base = finish.x > 33.6 ? epoxy(albedo, at.xz) : albedo;
  else
#endif
#ifdef GROUNDS
  float film = 0.0;
  if (finish.x > 22.5 && finish.x < 23.5) base = siding(albedo, face);
  else if (finish.x > 39.5) {
    base = finish.x < 40.5 ? ground(vWorld.xz) : finish.x < 41.5 ? concrete(albedo, at.xz, finish.y) : finish.x < 43.5 ? timber(albedo, at, n, 0.0) : finish.x < 44.5 ? timber(albedo, at, n, 1.0) : finish.x < 45.5 ? albedo * (0.86 + 0.28 * cloudy(at.xz * 0.3 + at.y * 0.2)) : finish.x < 46.5 ? cladding(albedo, face) : shingled(albedo, face);
    float open = 1.0 - step(614.0, at.x) * step(at.x, 744.0) * step(600.0, at.z) * (1.0 - smoothstep(716.0, 734.0, at.z + 9.0 * (smoothNoise(at.xz * 0.3) - 0.5))); // the eaves keep the doorstep dry
    float lying = snow * open * smoothstep(0.35, 0.75, n.y); base = mix(base * (1.0 - 0.38 * wet * open * step(0.5, n.y)), vec3(0.86, 0.9, 0.95), lying);
    if (finish.x > 40.5) {
      film = wet * open * step(0.5, n.y) * (1.0 - snow);
      if (film > 0.0 && finish.x == 42.0) {
        vec2 q = at.xz - vec2(652.6, 789.0);
        vec2 grain = at.y < -7.0 ? vec2(dot(q, vec2(0.776, 0.63)), dot(q, vec2(-0.63, 0.776)) - 1.3) : at.xz - vec2(614.6, 709.0);
        float board = floor(grain.y / (at.y < -7.0 ? 5.7 : 5.75));
        float pools = 0.6 * smoothNoise(grain * vec2(0.069, 0.31)) + 0.25 * smoothNoise(grain * vec2(0.18, 1.05)) + 0.15 * hash(vec2(board, 17.0));
        film *= mix(0.22, 1.0, smoothstep(0.31, 0.7, pools));
      }
      shine = 0.5 * skyColor * film * pow(1.0 - abs(dot(n, eye)), 3.0);
    }
    float damp = drying * open * smoothstep(0.4, 0.85, n.y);
    base *= 1.0 - damp * (finish.x < 40.5 ? 0.23 : 0.44);
    if (damp > 0.0 && finish.x > 40.5 && finish.x < 43.5) {
      float patchiness = smoothstep(0.49, 0.61, cloudy(at.xz * 0.035));
      float gloss = pow(max(0.0, dot(n, normalize(eye + sunDir))), 70.0);
      base *= 1.0 - 0.27 * damp * patchiness;
      shine += damp * (0.08 + 0.92 * patchiness) * (0.42 * skyColor * pow(max(0.0, 1.0 - abs(dot(n, eye))), 2.0) + 0.64 * gloss * sunColor * sunlight(vWorld, n));
    }
    if (pollen > 0.0 && finish.x > 40.5 && finish.x < 42.5 && n.y > 0.9) {
      float dust = 0.65 * drift(at.xz * 0.045) + 0.35 * drift(at.xz * 0.35);
      float edge = 1.0 - smoothstep(2.0, 15.0, abs(abs(at.z - 617.0) - 101.0));
      float deposit = 0.04 + 0.27 * smoothstep(0.34, 0.76, dust) + 0.20 * edge;
      base = mix(base, vec3(0.78, 0.62, 0.115), pollen * open * deposit);
    }
  }
#else
  if (finish.x > 30.5) base = albedo;
  else if (finish.x > 29.5) base = vented(albedo, at);
  else if (finish.x > 28.5) base = albedo;
  else if (finish.x > 26.5) { // out in the weather
    vec4 film;
    base = finish.x > 27.5 ? weathered(albedo, at, finish.y) : decking(albedo, at.xz, film);
    float open = exposed(at);
    base = mix(base * (1.0 - 0.38 * wet * open * step(0.5, n.y)), vec3(0.86, 0.9, 0.95), snow * open * smoothstep(0.35, 0.75, n.y));
    shine = 0.5 * skyColor * wet * open * step(0.5, n.y) * (1.0 - snow) * pow(1.0 - abs(dot(n, eye)), 3.0);
#ifdef PUDDLES
    if (finish.x < 27.5 && n.y > 0.99 && screenSize.x > 0.0 && wet * open > 0.0) {
      vec2 uv = gl_FragCoord.xy / screenSize;
      vec3 image = textureLod(reflectedDeck, vec2(1.0 - uv.x, uv.y + film.z * mix(0.026, 0.006, film.w)), mix(2.0 + film.y * 1.4, 1.15, film.w)).rgb;
      float strength = (0.12 + 0.27 * pow(1.0 - abs(eye.y), 3.0)) * mix(0.55, 4.5, film.w);
      shine += (skyColor * 0.022 * film.w + pow(image, vec3(2.2)) * strength) * wet * open * (1.0 - snow) * film.x;
    }
#endif
  } else if (finish.x > 25.5) base = grooved(albedo, at);
  else if (finish.x > 24.5) base = carpet(albedo, at.xz);
  else if (finish.x > 24.35) base = albedo * (0.86 + 0.28 * cloudy(at.xz * 0.12 + at.y * 0.5));
  else if (finish.x > 23.5) base = stained_boards(albedo, finish.x > 24.05 ? face : at.xz);
  else if (finish.x > 22.5) base = siding(albedo, face);
  else if (finish.x > 21.5) base = oak(albedo, face);
  else if (finish.x > 20.5) base = zellige(albedo, face);
  else if (finish.x > 19.5) base = brownstone(albedo, at);
  else if (finish.x > 18.5) shine = albedo * (0.12 + 0.5 * abs(dot(n, eye)));
  else if (finish.x > 17.5) base = plaid(albedo, at);
  else if (finish.x > 16.5) base = vanity(albedo, at, finish.z > 0.5);
  else if (finish.x > 15.5) base = fur(albedo, vPos);
  else if (finish.x > 14.5) base = slate(albedo, at.xz);
  else if (finish.x > 13.5) base = drilled(albedo, at, n);
  else if (finish.x > 12.5) { vec4 c = cane(albedo, abs(n.y) > 0.6 ? at.xz : face); if (c.a > 0.5) discard; base = c.rgb; }
  else if (finish.x > 11.5) base = penny(albedo, abs(n.y) > 0.6 ? at.xz : face);
  else if (finish.x > 10.5) base = fluted(albedo, face, 0.88, 5.85, 0.3);
  else if (finish.x > 9.5) base = fluted(albedo, face, 1.0, 48.0, 47.5);
  else if (finish.x > 8.5) base = marble(albedo, at.xz);
  else if (finish.x > 7.5) base = albedo;
  else if (finish.x > 6.5) base = quilt(albedo, vPos);
  else if (finish.x > 5.5) base = hide(albedo, vPos);
  else if (finish.x > 4.75) base = haze(albedo, vPos.xz);
  else if (finish.x > 4.25) base = albedo;
  else if (finish.x > 3.5) {
    vec2 q = vec2(canvas.y - at.x, at.y - canvas.z) / vec2(canvas.y - canvas.x, canvas.w - canvas.z);
    base = clouds(q);
    shine = base * base * behind(q) * 9.0;
  } else if (finish.x > 2.5) base = n.y > 0.7 ? slab(albedo, at.xz) : albedo;
  else if (finish.x > 1.5) base = rug(at.xz);
  else if (finish.x > 0.5) {
    vec2 board = laid(vPos.xz), uv = board.yx / 1.64042;
    base = planks(albedo, board);
    if (n.y > 0.9) {
      float row = floor(board.y / 0.27);
      vec2 start = vec2(hash(vec2(row, 1.0)), hash(vec2(row, 2.0)));
      base *= 1.0 + 4.8 * (textureGrad(oakGrain, uv + start, dFdx(uv), dFdy(uv)).r - 0.474);
    }
  }
#endif
  vec3 sheen = vec3(0.0);
  float sun = dot(n, sunDir) <= 0.0 || sunColor.r < 0.002 ? 0.0 : dot(n, sunDir) * softly(roomShadow, (roomShadowMatrix * vec4(vWorld + n * shadowEase.x, 1.0)).xyz - vec3(0.0, 0.0, shadowEase.y));
#ifdef GROUNDS
  vec3 direct = yardSun(vWorld);
#else
  vec3 direct = sunColor;
#endif
  vec3 lit = direct * sun * (sun > 0.0 ? stained(at) * screened(vWorld) : vec3(1.0));
  lit += daylight(vUv);
  ${COATING}
  for (int one = 0; one < ${MAX}; one++) {
    if (one >= lamps) break;
    int i = on[one];
    vec3 e = lamplight(vUv, i);
    lit += e;
#ifdef GROUNDS
    if (film > 0.0) {
      vec3 h = normalize(normalize(lightPos[i] - vPos) + eye);
      float nh = max(dot(n, h), 0.0), d = 1.0 - 0.97915 * nh * nh;
      sheen += e * film * 0.000104 / (d * d);
    }
#endif
#ifdef SATIN
    if (coated) {
      vec3 l = normalize(lightPos[i] - vPos), h = normalize(l + eye);
      float nh = clamp(dot(surface, h), 0.0, 1.0), a = rough * rough, d = 1.0 + nh * nh * (a * a - 1.0);
      float highlight = 0.25 * a * a / (d * d);
      if (chrome) sheen += e * f * min(6.0, highlight);
      else if (metal || hardware) sheen += e * f * min(4.0, 0.48 * highlight);
      else {
        float nl = max(dot(surface, l), 0.0), g = 0.5 * a;
        float spec = 0.04 + 0.96 * pow(1.0 - clamp(dot(eye, h), 0.0, 1.0), 5.0);
        if (nl > 0.0) sheen += e * spec * highlight / (mix(max(nv, 0.001), 1.0, g) * mix(nl, 1.0, g));
        sheen += e * 0.01;
      }
    } else
#endif
    if (finish.z > 0.0) { vec3 h = normalize(normalize(lightPos[i] - vPos) + eye); sheen += e * pow(max(dot(n, h), 0.0), finish.y) * finish.z; }
  }
  if (finish.x > 7.5 && finish.x < 8.5 || finish.x > 28.5 && finish.x < 29.5 && finish.y > 1.5) { lit = vec3(0.034, 0.038, 0.045) + skyColor * 0.6; sheen = vec3(0.0); }
#ifdef CARS
  if (finish.x > 32.5) {
    vec3 front = faceforward(n, -eye, n);
    float nv = clamp(dot(front, eye), 0.0, 1.0);
    bool epoxyFloor = finish.x > 33.6, metal = !epoxyFloor && finish.y > 20.0;
    float rough = epoxyFloor ? 0.35 : metal ? (finish.y < 30.0 ? 0.31 : 0.16) : (albedo.r < 0.08 ? 0.28 : 0.14);
    // Karis's split-sum environment BRDF. The alloy reflects its own tint; the clear coat reflects white.
    vec4 r = rough * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
    float a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y;
    vec2 ab = vec2(-1.04, 1.04) * a + r.zw;
    vec3 f = clamp((metal ? albedo : vec3(0.04)) * ab.x + ab.y, 0.0, 1.0);
    base *= metal ? vec3(0.0) : 1.0 - f;
    sheen = mirrored(at, reflect(-eye, front), rough) * f;
  }
#endif
#ifdef ROOM_CAPTURE
  gl_FragColor = vec4(base * lit + sheen + shine, 1.0);
  return;
#endif
#ifdef ROOM_REFLECTION
  if (finish.x > 34.5 && finish.x < 36.5) polished(at, n, eye, base, sheen);
#endif
  float k = mix(mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim, well.w, well.y * smoothstep(0.2, 1.0, vPos.y / max(well.x, 0.1)));
#ifdef GROUNDS
  k = dim;
#endif
  vec3 c = expose((base * lit + sheen + shine) * k);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity);
#ifdef GROUNDS
  gl_FragColor.rgb = throughAir(gl_FragColor.rgb, vEye);
#endif
}`;

/** Glass is left out of the light map and drawn over the room: clear panes and globes that show mostly at their rims, and stained glass lit by the sky behind it. */
const glassFragment = `
precision highp float;
${HIGHLIGHTS}
#ifdef GROUNDS
uniform samplerCube yardMap; uniform bool reflectFront; uniform vec3 yardSky[3];
#endif
uniform float fill, indoors, opacity, dim; uniform vec3 skyColor, sunColor, sunDir; uniform sampler2D stain; uniform vec4 stainBox; uniform vec2 stainPlane;
uniform int lamps, on[${MAX}], baked[${MAX}], zoned[${MAX}]; uniform vec3 lightPos[${MAX}], lightColor[${MAX}], zoneColor[${ZONED * 5}]; uniform int scatter[8];
varying vec3 vPos, vNormal, vEye, albedo; flat varying vec3 finish;
${CUTAWAY}${SCREENED}
#ifdef CARS
uniform float ajar;
#endif
${POLISH}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float ripple(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y); }
/** Cut crystal: what each facet bends toward the eye, a little further for blue than for red, which is where its fire comes from. It turns with the viewer, so no bake could hold it. */
vec3 crystal(vec3 n, vec3 eye) {
  vec3 sum = vec3(0.0), id = floor(vPos * vec3(26.0, 9.0, 26.0));
  for (int f = 0; f < 3; f++) { // the front facet and two seen through it
    vec3 tilt = vec3(hash(id.xz + float(f) * 7.0), hash(id.xy + float(f) * 3.0), hash(id.zy + float(f) * 5.0)) - 0.5, m = normalize(n + tilt * float(f) * 0.9);
    for (int k = 0; k < 3; k++) {
      vec3 way = f == 0 ? reflect(-eye, m) : refract(-eye, m, 1.0 / (1.47 + 0.05 * float(k)));
      float seen = 0.9 * skyColor[k] * indoors * fill * smoothstep(0.55, 0.95, abs(sin(dot(way, vec3(5.0, 3.0, 7.0))))) + 0.25 * sunColor[k] * pow(max(dot(way, sunDir), 0.0), 12.0);
      for (int one = 0; one < ${MAX}; one++) {
        if (one >= lamps) break;
        int i = on[one];
        vec3 d = lightPos[i] - vPos; float r2 = dot(d, d), aim = max(dot(way, d / sqrt(r2)), 0.0);
        seen += lightColor[i][k] * (5.5 * pow(abs(sin(dot(way, vec3(5.0, 3.0, 7.0)))), 9.0) + 3.0 * pow(aim, 6.0) + 40.0 * pow(aim, 60.0)) / (0.9 + r2);
      }
      sum[k] += seen * (f == 0 ? 0.6 : 0.5);
    }
  }
  return sum;
}
void main() {
  vec3 at = vPos * 12.0;
#ifdef GROUNDS
  bool wire = finish.z > 2.5 && finish.z < 3.5; // on the fence, which stays whichever room is open
#else
  const bool wire = false;
#endif
  if (!wire && vPos.y > topAt(at, false)) discard;
#ifdef GROUNDS
  if (sunken(at, int(-finish.y + 0.5) - 1)) discard;
#endif
  if (finish.y < -0.5 && vPos.y > mix(roof.x / 12.0, ${OUTLINE}, (1.0 - sides[int(-finish.y - 0.5)]) * focus * inFocus)) discard;
  vec3 n = normalize(vNormal), eye = normalize(vEye), lamp = vec3(0.0), spark = vec3(0.0), within = vec3(0.0);
  if (dot(n, eye) < 0.0) n = -n;
  float feather = 1.0;
  if (finish.z > 0.5) { // a lantern is a ball pressed in ten lobes, with fine ribs slanting up one and down the next, and a bright seam between them
    float lobe = abs(fract(atan(n.x, n.z) * 5.0 / 6.28318) - 0.5) * 2.0, line = acos(clamp(n.y, -1.0, 1.0)) / 0.062 + 3.4 * lobe, seam = smoothstep(0.07, 0.02, min(lobe, 1.0 - lobe));
    feather = 1.0 + (0.42 * cos(6.28318 * line) * (1.0 - seam) + 0.4 * seam) * clamp(1.5 - 2.2 * fwidth(acos(clamp(n.y, -1.0, 1.0)) / 0.062), 0.0, 1.0);
  }
  float rim = pow(1.0 - dot(n, eye), 3.0);
  for (int one = 0; one < ${MAX}; one++) {
    if (one >= lamps) break;
    int i = on[one];
    vec3 d = lightPos[i] - vPos; lamp += lightColor[i] * 5.0 / (dot(d, d) + 5.0); within += (zoned[i] < 0 ? lightColor[i] : zoneColor[zoned[i] * 5 + scatter[int(clamp(0.5 - d.x / 5.9, 0.0, 1.0) * 7.0 + 0.5)]]) * step(dot(d.xz, d.xz), 10.5); // the eight globes on a string about six feet long each show the color scattered to them
    spark += lightColor[i] * pow(max(dot(n, normalize(normalize(d) + eye)), 0.0), 60.0) * 4.0 / (dot(d, d) + 5.0);
  }
  vec3 air = vec3(0.034, 0.038, 0.045) * fill + skyColor * indoors * fill * 0.4, c; float a;
  if (finish.x > 1.5) {
    vec2 q = vec2((stainPlane.x < 0.5 ? at.z : at.x) - stainBox.x, at.y - stainBox.z) / vec2(stainBox.y - stainBox.x, stainBox.w - stainBox.z);
    vec4 t = texture2D(stain, vec2(q.x, 1.0 - q.y)); t.rgb = pow(t.rgb, vec3(2.2));
    vec2 run = stainPlane.x < 0.5 ? at.zy : at.xy; float across = stainPlane.x < 0.5 ? at.x : at.z;
    float near = clamp(1.5 - 1.2 * fwidth(at.y), 0.0, 1.0), wave = mix(0.5, 0.6 * ripple(run * vec2(3.2, 4.4) + across) + 0.4 * ripple(run * 8.1), near), trees = ripple(q * vec2(7.0, 5.0) + 3.0) * 0.7 + ripple(q * 17.0) * 0.3;
    vec3 behind = skyColor * indoors * fill * mix(vec3(0.19, 0.215, 0.205) * (0.6 + trees), vec3(1.25, 1.36, 1.5), smoothstep(0.52, 0.9, q.y + 0.22 * (trees - 0.5)));
    behind += sunColor * 0.10 * smoothstep(-0.2, 0.8, abs(stainPlane.x < 0.5 ? sunDir.x : sunDir.z)); // sun caught in the ripples
    c = t.rgb * (behind * mix(0.55 + 0.9 * wave, 0.9, t.a) + (air * 0.35 + lamp * 0.9) * mix(0.015, 0.7, t.a)) + spark * 0.25 + 0.02 * air;
    a = 1.0;
  } else if (finish.y > 0.5) {
    c = crystal(n, eye);
    a = clamp(0.12 + 0.35 * rim + 0.9 * max(c.r, max(c.g, c.b)), 0.0, 0.97);
#ifdef CARS
  } else if (finish.z < -0.5) { // a car's window: what it lets through darkened, with the room over it
    float f = fresnel(dot(n, eye), 0.05); a = 1.0 - (1.0 - finish.x) * (1.0 - f);
    c = (albedo * probed(1) * 0.35 * finish.x + mirrored(at, reflect(-eye, n), 0.0) * f) / a;
#endif
#ifdef GROUNDS
  } else if (finish.z > 3.5) { // a window seen from the yard: shutters behind it for 4, the dark of the room for 5 and leaded panes for 6. It mirrors the sky over a ragged line of trees, and shows the glow of whatever burns behind it
    vec3 way = reflect(-eye, n), out_ = normalize(vNormal), glow = vec3(0.0), seen;
    if (reflectFront) {
      vec4 trees = textureLod(yardMap, way, 0.25);
      vec3 horizon = mix(mix(yardSky[0], yardSky[1], smoothstep(0.0, 0.4, way.y)), yardSky[2], smoothstep(0.4, 1.0, way.y));
      vec3 captured = pow(trees.rgb + (1.0 - trees.a) * horizon, vec3(2.2));
      seen = -log(max(vec3(0.02), 1.0 - captured)) / 1.35;
    } else {
      float turn = atan(way.z, way.x), wood = 0.6 * ripple(vec2(turn * 14.0, 1.0)) + 0.4 * ripple(vec2(turn * 47.0, way.y * 9.0));
      vec2 up2 = vec2(turn * 34.0, way.y * 15.0) + 1.6 * vec2(ripple(vec2(turn * 15.0, way.y * 12.0)), ripple(vec2(turn * 17.0 + 9.0, way.y * 11.0))); float limbs = max(smoothstep(0.07, 0.0, abs(ripple(up2) - 0.5)), 0.7 * smoothstep(0.12, 0.02, abs(ripple(up2 * 2.3 + 5.0) - 0.5))) * smoothstep(0.95, 0.45, way.y); // bare limbs over the tree line
      seen = skyColor * mix(vec3(0.26, 0.21, 0.15), vec3(1.0, 1.2, 1.45) * (1.0 - 0.38 * limbs), smoothstep(-0.05, 0.10, way.y - 0.34 * wood * wood)) + sunColor * 0.05;
    }
    for (int one = 0; one < ${MAX}; one++) { if (one >= lamps) break; vec3 d = lightPos[on[one]] - vPos; glow += lightColor[on[one]] * smoothstep(0.2, -0.4, dot(d, out_)) * 7.0 / (dot(d, d) + 9.0); }
    float up = at.y / 2.1, soft = clamp(fwidth(up) * 1.5, 0.0, 1.0), slat = mix(0.62 + 0.38 * smoothstep(0.0, 0.75, fract(up)) - 0.45 * smoothstep(0.80, 0.94, fract(up)), 0.72, soft);
    if (finish.z < 4.5) c = vec3(0.80, 0.78, 0.72) * slat * (skyColor * 0.42 + glow * vec3(1.0, 0.86, 0.66) * 1.3) + seen * (0.12 + 0.2 * rim);
    else if (finish.z < 5.5) c = seen * (0.42 + 0.58 * rim) + glow * vec3(0.55, 0.45, 0.34);
    else { vec2 q = vec2((abs(out_.x) > 0.5 ? at.z : at.x) / 6.1, at.y / 9.0), f = abs(fract(q + 0.5 * floor(mod(q.yx, 2.0))) - 0.5); float lead = 1.0 - smoothstep(0.03, 0.05 + fwidth(q.x) + fwidth(q.y), min(abs(f.x + f.y - 0.5), min(f.x, 0.5 - f.y))); c = mix(vec3(0.62, 0.66, 0.64) * (skyColor * 0.34 + glow * 1.4) + seen * 0.25, skyColor * 0.10, 0.75 * lead); }
    a = 1.0;
#endif
  } else if (finish.z > 1.5) { // a window screen: its threads cover more of the view the more it is seen along, and up close they can be told apart
    vec2 q = (abs(n.x) > 0.5 ? at.zy : at.xy) / (wire ? vec2(2.0, 4.0) : vec2(0.5)), w = fwidth(q), gap = abs(fract(q) - 0.5) * 2.0, thread = smoothstep(vec2(0.5) - w, vec2(0.8) + w, gap);
    a = 1.0 - pow(1.0 - finish.x, 1.0 / max(0.3, dot(n, eye)));
    a *= mix(1.0, 0.8 + 0.5 * max(thread.x, thread.y), clamp(1.5 - 6.0 * max(w.x, w.y), 0.0, 1.0));
    c = albedo * (air * 2.2 + lamp + sunColor * 0.25 * screened(vPos));
  } else {
    a = mix(finish.x, 0.85, rim);
    c = albedo * (air * mix(0.75, 1.5, rim) + lamp * (0.35 + 2.0 * finish.x)) + spark * 1.5;
    a = clamp(a + 0.5 * max(spark.r, spark.g) , 0.0, 0.95);
    if (finish.z > 0.5) { float core = pow(dot(n, eye), 7.0); c += within * mix(albedo * vec3(1.7, 1.2, 0.95), vec3(1.5), core); a = max(a, min(1.0, within.r) * mix(0.55, 0.05, core)); a = min(0.95, a * feather); c *= feather; } // a globe glows with the bulb inside it, in its own color toward the rim
  }
#ifdef GROUNDS
  c = expose(c * dim);
#else
  c = expose(c * mix(mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim, well.w, well.y));
#endif
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), a * opacity);
}`;

const SOLID = { vertexShader, fragmentShader, transparent: true, side: THREE.DoubleSide }, CLEAR = { vertexShader, fragmentShader: glassFragment, transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true };
/** Keeps what the line from the eye to a reflection meets through a mirror, and presses it flat against the glass in depth so faucets and towels in front still cover it. */
const throughMirror = (shader) => shader.replace("void main() {", `uniform vec4 mirror; uniform vec3 place; uniform float corner; uniform mat4 projectionMatrix; uniform vec4 panes[${MIRRORS}]; varying vec3 vSeen;
void main() {
  vec3 from = cameraPosition - place, way = vSeen - from; float along = dot(mirror.xyz, way), t = (mirror.w - dot(mirror.xyz, from)) / along;
  if (along >= 0.0 || t <= 0.0 || t >= 1.0) discard;
  vec3 hit = (from + way * t) * 12.0; hit.y /= length(mirror.xz); bool shows = false; // up the glass, which may lean
  for (int i = 0; i < ${MIRRORS}; i++) { float side = abs((abs(mirror.x) > 0.5 ? hit.z : hit.x) - panes[i].x), r = panes[i].y; if (corner > 0.0) { vec2 d = max(vec2(side - r, abs(hit.y - (panes[i].z + panes[i].w) * 0.5) - (panes[i].w - panes[i].z) * 0.5) + corner, 0.0); if (length(d) < corner) shows = true; } else if (side < r && hit.y > panes[i].z && hit.y < panes[i].w - r + sqrt(r * r - side * side)) shows = true; }
  if (!shows) discard;
  float ahead = -dot(vec3(viewMatrix[0][2], viewMatrix[1][2], viewMatrix[2][2]), way) * mix(t, 1.0, 0.004); gl_FragDepth = 0.5 - 0.5 * projectionMatrix[2][2] + 0.5 * projectionMatrix[3][2] / ahead; // from the eye itself, since sums of plan coordinates round too coarsely to keep a tabletop over its own underside`);
/** The room again, as its mirrors show it: drawn where its reflection stands. */
const reflectedVertex = vertexShader.replace("void main() {", "uniform vec4 mirror; varying vec3 vSeen; void main() {").replace("gl_Position = projectionMatrix * viewMatrix * p;", `vec3 q = p.xyz - place;
  q -= 2.0 * (dot(mirror.xyz, q) - mirror.w) * mirror.xyz;
  vSeen = q; vEye = cameraPosition - place - q; vEye -= 2.0 * dot(mirror.xyz, vEye) * mirror.xyz;
  gl_Position = projectionMatrix * viewMatrix * vec4(q + place, 1.0);`);
const REFLECTED = {
  solid: { ...SOLID, vertexShader: reflectedVertex, fragmentShader: throughMirror(fragmentShader).replace("expose((base", "expose(0.88 * (base") },
  clear: { ...CLEAR, vertexShader: reflectedVertex, fragmentShader: throughMirror(glassFragment) },
};

/** Ceiling fans differ in blade count, span and downrod, so each is put together from the same modeled parts. Lengths are in inches. */
export async function loadFans(file) {
  const parts = {}, inch = 1 / 0.0254 / 12;
  (await loadAsset(new GLTFLoader(), file)).scene.traverse((o) => { if (o.isMesh) { o.updateWorldMatrix(true, false); parts[o.name] = paint(o.geometry.applyMatrix4(o.matrixWorld).scale(inch, inch, inch), o.material.color); } });
  return ({ style, blades, span, rod }) => {
    const root = 8.5 / 12, stretch = (span / 24 - root) / (30 / 12 - root), part = (name) => parts[`${style}_${name}`], blade = part("blade").clone(), p = blade.attributes.position;
    for (let i = 0; i < p.count; i++) p.setX(i, root + (p.getX(i) - root) * stretch);
    return mergeGeometries([part("motor"), part("rod").clone().scale(1, rod, 1), ...["lamp", "rim", "chain"].filter((name) => parts[`${style}_${name}`]).map(part), ...Array.from({ length: blades }, (_, i) => [blade, part("iron")].map((g) => g.clone().rotateY((i / blades) * 2 * Math.PI))).flat()]);
  };
}

const LEFT = ["beetle", "tesla"], opened = (id) => `${id}:open`;
/** One version of a modeled room: its mesh, its traced light and the sun's bounce, each taking graphics memory only once it is asked for. */
class Detail {
  constructor(meta, version) {
    const { size, zoned, layers, zones, probes } = meta[version];
    this.light = new Layers(layers, size, 1, LAYERS);
    this.shares = new Layers(zones, zoned, 4, ZONED);
    this.bounce = new Bounce(meta.sun, version, size);
    if (meta.sunOpen) this.bounce.open = new Bounce(meta.sunOpen, version, size);
    Object.assign(this, { meta, version, aired: 0, probes: probes?.map(([x, y]) => new THREE.Vector2(x, y)) });
  }
  async load(tree, options) {
    const mesh = loadMesh(this.meta[this.version].mesh, options);
    const [made, standing] = await Promise.all([mesh, tree]).catch(async (error) => {
      // The tree can fail after the room's buffers have reached the GPU.
      const parts = await mesh.catch(() => null);
      if (parts) Object.values(parts).forEach(dropMesh);
      throw error;
    });
    const of = (kind) => Object.fromEntries(Object.entries(made).filter(([name]) => name.startsWith(`${kind} `)).map(([name, g]) => [name.slice(kind.length + 1), g]));
    const { surface, panes } = made, glass = of("glass"), shades = of("shade");
    if (standing) shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${TREE}`)] = standing.bulbs;
    this.made = Object.values(made);
    this.weight = this.made.reduce((sum, g) => sum + weigh(g), 0);
    return Object.assign(this, { surface, panes, moves: Object.fromEntries(Object.entries(of("move")).map(([name, surface]) => [name, { surface, panes: glass[name] }])), loose: { ...of("loose"), ...(standing && { tree: standing.body }) }, shade: (entity) => shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${entity}`)] });
  }
  /** Asks for the layers of the lights in `ids`, with what the parked cars leave of each and, while the garage door is open, the same traced again with it open. */
  reach(ids, open, options) { return Promise.all(this.asked(ids, open).flatMap(({ i, zones }) => [this.light.need(i, options), ...(zones ? [this.shares.need(zones.layer, options)] : [])])); }
  asked(ids, open) { return this.meta.layers.flatMap(({ id, zones }, i) => (ids.some((of) => [of, ...LEFT.map((car) => `${car}:${of}`)].some((name) => id === name || (open && id === opened(name)))) ? [{ i, zones }] : [])); }
  /** Takes the graphics memory for what is about to be asked for, all in one go. */
  make(ids, open, sun) {
    const asked = this.asked(ids, open);
    this.light.make(asked.length);
    this.shares.make(new Set(asked.flatMap(({ zones }) => (zones ? [zones.layer] : []))).size);
    if (sun) for (const grid of this.grids(open)) grid.make(sun);
  }
  grids(open) { return open && this.bounce.open ? [this.bounce, this.bounce.open] : [this.bounce]; }
  aim(sun, open, options) { return Promise.all(this.grids(open).map((grid) => grid.aim(sun, options))); }
  /** Whether what the open door lets in is all here. */
  airy() { return !!this.bounce.open.shows && ["ao", "sky"].every((id) => this.light.layers[this.meta.layers.findIndex((l) => l.id === opened(id))].here); }
  get bytes() { return this.weight + this.light.bytes + this.shares.bytes + this.bounce.bytes + (this.bounce.open?.bytes ?? 0); }
  dispose() { for (const g of this.made ?? []) dropMesh(g); for (const l of [this.light, this.shares, this.bounce, this.bounce.open]) l?.dispose(); }
}

/** A room modeled in Blender. Its lighting is path traced ahead of time, one layer per lamp, and mixed here by live color and brightness. Floor views draw the `far` version; the full one is fetched when `room`, the one it opens with, is opened, and can be let go again. `tree` fetches the Christmas tree for a room that has it up. */
export async function loadRoom(meta, id, room, tree) {
  const far = new Detail(meta, "far"), [, , stain] = await Promise.all([far.load(tree?.("far")), far.reach(["ao", "sky"]), meta.stain && loadAsset(new THREE.TextureLoader(), meta.stain.image).then((t) => Object.assign(t, { flipY: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8, needsUpdate: true }))]);
  const layers = new Map(meta.layers.map((l, i) => [l.id, { index: i, scale: l.scale, near: l.near, zones: l.zones }]));
  far.light.tend(1);
  let full, coming;
  return {
    id, room, layers, far, edges: meta.edges, roof: meta.roof, rise: meta.rise, motion: meta.motion, grounds: meta.grounds, near: meta.near, shown: far, lit: ["ao", "sky"], left: [],
    get open() { return !!this.uniforms.ajar?.value; },
    /** What the open door lets in counts only while it is open. */
    aim(sun, detail = this.shown, options) { return detail.aim((this.sun = sun), this.open, options); },
    /** The full version, with the light of every lamp that is on. */
    full() {
      if (full) return full;
      const stop = (coming = new AbortController()), options = { signal: stop.signal, priority: "high" }, detail = new Detail(meta, "full");
      detail.make(this.lit, this.open, this.sun);
      const loading = detail.load(tree?.("full", options), options);
      return (full = expected(Promise.all([loading, detail.reach(this.lit, this.open, options), this.sun && this.aim(this.sun, detail, options)]).then(() => {
        stop.signal.throwIfAborted();
        coming = undefined;
        return (this.whole = detail);
      }).catch(async (error) => {
        // A quick return can already have started another load. Only retire this one.
        if (coming === stop) coming = full = undefined;
        stop.abort();
        await loading.catch(() => {}); // the mesh may still be waiting for the tree
        detail.dispose();
        throw error;
      })));
    },
    /** Files needed to open the room in the current light, or to light the lamps not already here. */
    ahead(lamps) {
      const { mesh, layers, zones } = meta.full, files = new Set(lamps ? [] : [mesh]);
      // A lamp mounted on the TV has a second trace above the mantel.
      const ids = lamps?.flatMap((id) => [id, `${id}:up`]) ?? this.lit;
      for (const { i, zones: z } of far.asked(ids, this.open)) {
        if (!this.whole?.light.layers[i].coming) files.add(layers[i]);
        if (z && !this.whole?.shares.layers[z.layer].coming) files.add(zones[z.layer]);
      }
      if (!lamps && this.sun?.sun.some((v) => v > 0)) for (const grid of far.grids(this.open)) for (const { cell } of grid.around(this.sun)) files.add(cell.full);
      return files;
    },
    /** Gives back what the full version holds, or stops fetching it. */
    release() {
      if (this.shown !== far) throw new Error(`${id} is in use`);
      coming?.abort(new DOMException("closed", "AbortError"));
      coming = full = undefined;
      this.whole?.dispose();
      this.whole = undefined;
      for (const leave of this.left.splice(0)) leave();
    },
    /** Keeps the light that is here to what is lit: `count` lights are on. Returns whether any is still fading in. */
    follow(count, dt) {
      const { lamps, on, baked, lightColor, aired } = this.uniforms, { shown, open } = this;
      this.lit = ["ao", "sky"];
      lamps.value = 0;
      for (let i = 0; i < count; i++) { const l = meta.layers[baked.value[i]], { x, y, z } = lightColor.value[i]; if (l && Math.max(x, y, z) > 0.001) { this.lit.push(l.id); on.value[lamps.value++] = i; } }
      shown.reach(this.lit, open);
      if (aired) {
        if (open && !shown.aired && this.sun) shown.bounce.open.aim(this.sun);
        shown.aired = !open || !shown.airy() ? 0 : Math.min(1, dt >= 1 ? 1 : shown.aired + dt * 3);
        aired.value = shown.aired;
      }
      const moving = [shown.light, shown.shares].map((l) => l.tend(dt)).some(Boolean);
      return moving || (!!aired && open && shown.aired < 1);
    },
    build(floorUniforms, inFocus) {
      const slots = (value) => ({ value: Array(MAX).fill(value) }), hung = meta.canvas && layers.get(meta.canvas.light).zones.layer;
      const uniforms = this.uniforms = {
        ...floorUniforms, light: { value: far.light.texture }, slots: { value: far.light.slots }, shares: { value: far.shares.texture }, zoneSlots: { value: far.shares.slots }, bounce: { value: far.bounce.target.texture }, edges: { value: new THREE.Vector4(...meta.edges) }, roof: { value: new THREE.Vector4(...meta.roof) }, ridge: { value: meta.roof[4] ?? 0 }, ridgeFrom: { value: meta.roof[5] ?? -1e6 }, crown: { value: meta.crown ?? 5.6 }, canvas: { value: new THREE.Vector4(...(meta.canvas?.box ?? [0, 1, 0, 1])) }, canvasZone: { value: hung ?? -1 }, inFocus, well: { value: new THREE.Vector4((meta.rise ?? 0) / 12, 0, 0, 1) },
        roomShadow: { value: null }, roomShadowMatrix: { value: null }, shadowEase: { value: new THREE.Vector2() }, lamps: { value: 0 }, on: { value: new Int32Array(MAX) }, baked: slots(-1), bakedScale: slots(0), zoned: slots(-1), scatter: { value: new Int32Array(8) }, zoneColor: { value: Array.from({ length: ZONED * 5 }, () => new THREE.Vector3()) }, fill: { value: 1 },
        stain: { value: stain ?? null }, stainBox: { value: new THREE.Vector4(...(meta.stain?.box ?? [0, 0, 0, 0])) }, stainPlane: { value: new THREE.Vector2(...(meta.stain?.plane ?? [0, 0])) },
        aoScale: { value: layers.get("ao").scale }, skyScale: { value: layers.get("sky").scale }, outside: { value: +!!meta.outdoors },
        ...(meta.outdoors && { indoors: { value: 1 } }), // seen by the same eye as the yard round it, not one used to a room
        ...(meta.grounds && { opacity: { value: 1 }, yardMap: { value: null }, reflectFront: { value: false }, yardSky: { value: Array.from({ length: 3 }, () => new THREE.Vector3()) } }),
      };
      const defines = { ...(meta.motion && { MOVES: 1 }), ...(meta.motion?.box && { CARS: 1 }), ...(meta.grounds && { GROUNDS: 1 }), ...(meta.satin && { SATIN: 1 }) }, solid = (uniforms) => new THREE.ShaderMaterial({ ...SOLID, defines, uniforms }), clear = (uniforms) => new THREE.ShaderMaterial({ ...CLEAR, defines, uniforms });
      const index = (id) => layers.get(id)?.index ?? -1;
      if (meta.motion) {
        const pads = (make) => Array.from({ length: LAYERS }, (_, i) => make(meta.layers[i]?.id));
        Object.assign(uniforms, {
          ajar: { value: 0 }, aired: { value: 0 }, bounceOpen: { value: far.bounce.open.target.texture },
          twin: { value: pads((id) => index(`${id}:open`)) }, twinScale: { value: pads((id) => (layers.has(`${id}:open`) ? layers.get(`${id}:open`).scale / layers.get(id).scale : 0)) },
        });
      }
      if (meta.motion?.box) {
        const { box: [low, high] } = meta.motion;
        const target = new THREE.WebGLRenderTarget(6, 1, { type: THREE.HalfFloatType, depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), sides = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ ...PROBE, defines, uniforms, depthTest: false, depthWrite: false })), eye = new THREE.Camera();
        sides.frustumCulled = false;
        this.probePasses = [{ o: sides, room: this }];
        this.probe = (renderer) => { renderer.setRenderTarget(target); renderer.render(sides, eye); renderer.setRenderTarget(null); };
        Object.assign(uniforms, {
          sides: { value: new THREE.Vector4(1, 1, 1, 1) }, indoors: { value: 1 }, // its own, since the front yard shows it from outside
          parked: { value: new THREE.Vector2() }, spots: { value: far.probes }, probes: { value: target.texture }, boxLow: { value: new THREE.Vector3(...low) }, boxHigh: { value: new THREE.Vector3(...high) }, openerColor: { value: new THREE.Vector3() }, bulbsColor: { value: new THREE.Vector3() },
          left: { value: meta.layers.flatMap(({ id }) => LEFT.map((car) => index(`${car}:${id}`))) },
        });
      }
      if (id === "covered_deck") defines.WALKOUT = 1;
      if (id === "back_yard") uniforms.cut = { value: 0 };
      const mesh = new THREE.Mesh(far.surface, solid(uniforms));
      if (id === "laundry") roomProbe(this, mesh, [782, 30, 423]);
      if (meta.grounds) mesh.renderOrder = 0.5; // after what stands in front of it, which hides most of it
      this.panes = new THREE.Mesh(far.panes, clear(uniforms));
      // Let the floor shell start fading in before WebKit has to shade every room behind it.
      mesh.intersectsFrustum = (view) => uniforms.opacity.value >= 0.08 && inView.call(mesh, view);
      this.panes.intersectsFrustum = inView;
      this.panes.renderOrder = 4;
      mesh.add(this.panes);
      // each moving thing is lit from the same map, and may fade by itself
      this.moves = Object.fromEntries(Object.entries(far.moves).map(([name, { surface, panes }]) => {
        const own = { ...uniforms, opacity: { value: 1 } }, body = new THREE.Mesh(surface, solid(own)), glass = new THREE.Mesh(panes, clear(own));
        body.intersectsFrustum = glass.intersectsFrustum = inView;
        body.matrixAutoUpdate = glass.matrixAutoUpdate = false;
        glass.renderOrder = 4;
        body.name = `move-${name}`;
        mesh.add(body.add(glass));
        return [name, body];
      }));
      this.tend = () => {};
      if (id === "living_room") {
        // Twelve ribbons per window share one draw. Screen blending keeps the unlit floor lamp from blowing out.
        const strips = mergeGeometries(Array.from({ length: 36 }, (_, i) => new THREE.PlaneGeometry().translate(i % 3, Math.floor(i / 3), 0)));
        const beams = new THREE.Mesh(strips, new THREE.ShaderMaterial({
          uniforms, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneMinusDstColorFactor, blendDst: THREE.OneFactor, side: THREE.DoubleSide, forceSinglePass: true,
          vertexShader: `uniform vec3 sunDir; varying vec3 point; varying vec2 q;
void main() {
  vec2 cell = position.xy - uv + 0.5;
  vec3 origin = vec3(752.5 + (cell.x + 0.5) * (95.5 / 3.0) + (uv.x - 0.5) * 25.5, 9.0 + (cell.y + 0.5) * (70.0 / 12.0), 182.4);
  float reach = min((origin.y - 0.5) / max(sunDir.y, 0.0001), 166.0 / max(-sunDir.z, 0.0001));
  point = (origin - sunDir * reach * uv.y) / 12.0;
  q = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(point, 1.0);
}`,
          fragmentShader: `precision highp sampler2DShadow;
uniform vec3 sunDir, sunColor; uniform sampler2DShadow roomShadow; uniform mat4 roomShadowMatrix;
uniform vec4 edges; uniform float focus, inFocus, opacity; varying vec3 point; varying vec2 q;
${SCREENED}
void main() {
  if (point.x * 12.0 < edges.x || point.x * 12.0 > edges.y || point.z * 12.0 < edges.z) discard;
  float light = texture(roomShadow, (roomShadowMatrix * vec4(point, 1.0)).xyz) * screened(point);
  float fade = smoothstep(0.06, 0.42, min(q.x, 1.0 - q.x)) * (1.0 - smoothstep(0.42, 1.0, q.y));
  gl_FragColor = vec4(sunColor * light * fade * opacity * focus * inFocus * 0.105, 0.0);
}`,
        }));
        beams.frustumCulled = false;
        beams.renderOrder = 5;
        mesh.add(beams);
        this.tend = () => {
          const { x, y, z } = uniforms.sunDir.value;
          // Across the 6.5-inch jamb the ray must still fit through the 95.5 by 70 inch opening.
          const enters = y > 0 && -z > 6.5 * Math.max(Math.abs(x) / 95.5, y / 70);
          beams.visible = enters && uniforms.sunColor.value.x > 0.002 && uniforms.focus.value * inFocus.value > 0;
        };
      }
      if (meta.mirrors) {
        const { normal: [x, z], at, panes, lean = 0, corner = 0 } = meta.mirrors, wall = x > 0 ? 0 : x < 0 ? 1 : z > 0 ? 2 : 3, tip = (lean * Math.PI) / 180, flat = Math.cos(tip), opacity = { value: 0 };
        const reflected = { ...uniforms, opacity, light: { value: far.light.texture }, slots: { value: far.light.slots }, shares: { value: far.shares.texture }, zoneSlots: { value: far.shares.slots }, bounce: { value: far.bounce.target.texture }, sides: { value: new THREE.Vector4(1, 1, 1, 1) }, mirror: { value: new THREE.Vector4(x * flat, Math.sin(tip), z * flat, (at * (x + z) * flat) / 12) }, corner: { value: corner }, panes: { value: Array.from({ length: MIRRORS }, (_, i) => new THREE.Vector4(...(panes[i] ?? [0, 0, 0, 0]))) } };
        const reflection = new THREE.Mesh(far.surface, new THREE.ShaderMaterial({ ...REFLECTED.solid, defines, uniforms: reflected }));
        const glass = new THREE.Mesh(far.panes, new THREE.ShaderMaterial({ ...REFLECTED.clear, uniforms: reflected }));
        reflection.renderOrder = 2;
        glass.renderOrder = 3;
        reflection.frustumCulled = glass.frustumCulled = false; // they are drawn far from where their corners are
        mesh.add(reflection.add(glass));
        this.reflect = (detail) => { reflection.geometry = detail.surface; glass.geometry = detail.panes; reflected.light.value = detail.light.texture; reflected.slots.value = detail.light.slots; reflected.shares.value = detail.shares.texture; reflected.zoneSlots.value = detail.shares.slots; reflected.bounce.value = detail.bounce.target.texture; };
        const { tend } = this;
        this.tend = () => { tend(); opacity.value = uniforms.opacity.value * uniforms.focus.value * inFocus.value * (lean || uniforms.sides.value.getComponent(wall) > 0.99 ? 1 : 0); reflection.visible = opacity.value > 0.01; };
      }
      return mesh;
    },
  };
}
