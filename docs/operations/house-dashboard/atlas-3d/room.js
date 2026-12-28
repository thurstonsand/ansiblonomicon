import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { TREE } from "./tree.js";
import { MAX_LIGHTS, OUTLINE, PLAN, PLANKS, SCREENED, SUNLIGHT, hinged, paint } from "./house.js";

const MAX = MAX_LIGHTS, ZONED = 4, MIRRORS = 4;
// How each modeled surface answers light: planks or plain, how sharp its highlight is, and how strong.
// 2 is the living room rug, whose arches were measured off the scan; 3 spalted maple; 4 the backlit canvas and 4.5 its frame; 5 a faded rug; 6 cowhide; 7 quilting; 8 where the ceiling is cut away, drawn like the tops of the walls; 9 marble-look floor tile; 10 fluted wood-look wall tile in tall panels and 11 in short courses; 12 penny tile; 13 woven cane, open between its strands; 14 the main closet's drilled shelf panels and 14.3 the litter closet's; 15 the laundry's slate-look floor tile; 16 long fur, light and dark in patches; 17 the powder room's granite; 18 a plaid towel; 19 what glows on its own; 20 the kitchen's veined stone, 21 its glazed wall tile and 22 the oak under its bar, its grain upright; 23 the porch's lap siding, 24 the stained boards over it, which show only from below, as does 24.4, what lines its skylights, 25 its woven outdoor carpet and 26 the grooves turned into its spinning chair.
// 33 is polished: paint, chrome and lamp glass that show the room in them, its second number how much of it, in hundredths, seen square on; 34 the garage's flecked epoxy; 35 plastic thin enough to glow with a light inside it.
// 0.25 is a wall's single face, which is not drawn from behind: when its wall is lowered, the room shows through, and a vault modeled the same way shows only from under it, as does the plate of the bath's chandelier, so its crystals can be seen from above; 0.27 marks a pier, or anything standing off a wall, that goes down with the wall on the low-x side, as 4.5 does with the one on the high-z side; 0.24 is a ceiling that goes with the walls on the high sides, which it springs from. A material named after another and a wall, like "trim, north", looks like that one and goes down with that wall wherever it stands: 0.27, 0.277, 0.284 and 0.291 for south, north, west and east, or 8.1 to 8.4 for what is cut away; tile adds 0.1 to 0.4 instead, and tile, like a wall, is not drawn from behind. 0.255 is a face up in a ceiling, which nothing above it sees.
const FINISH = { pearl: [33, 5, 0], candy: [33, 5, 0], jet: [33, 5, 0], brightwork: [33, 60, 0], "car bowl": [33, 45, 0], "lamp housing": [33, 6, 0], "car beam": [33, 55, 0], alloy: [33, 26, 0], turbine: [33, 5, 0], ruby: [33, 6, 0], "amber lens": [33, 5, 0], "charger silver": [33, 12, 0], "dahon green": [33, 5, 0], epoxy: [34, 40, 0.3], "tan bin": [35, 1, 0], "green lid": [35, 1, 0], "brown lid": [0, 24, 0.12], "dark bin": [0, 24, 0.12], oled: [19, 1, 0], stainless: [0, 26, 0.5], aluminum: [0, 40, 0.5], galvanized: [0, 30, 0.4], kenmore: [0, 40, 0.25], ubbi: [0, 40, 0.25], "liftmaster red": [0, 40, 0.3], "door steel": [0, 24, 0.12], "helmet mint": [0, 60, 0.35], resin: [0, 20, 0.12], tire: [0, 12, 0.08], siding: [23, 1, 0], stained: [24, 30, 0.15], batten: [24.4, 24, 0.1], whitewash: [24.4, 24, 0.1], carpet: [25, 1, 0], plum: [26, 14, 0.55], taupe: [0, 24, 0.06], acacia: [0, 34, 0.2], "acacia light": [0, 34, 0.2], "acacia dark": [0, 34, 0.2], wall: [0.25, 1, 0], vault: [0.25, 1, 0], canopy: [0.25, 45, 0.9], barrel: [0.24, 1, 0], tread: [0, 40, 0.35], cap: [0, 40, 0.35], iron: [0, 40, 0.3], gilt: [0, 45, 0.6], cobalt: [0, 40, 0.35], lime: [0, 40, 0.35], azure: [0, 40, 0.3], forest: [0, 40, 0.3], rim: [0, 90, 0.7], bamboo: [0, 34, 0.25], screen: [0, 120, 0.7], puffer: [0, 30, 0.2], oyster: [0, 40, 0.3], pier: [0.27, 1, 0], "pier trim": [0.27, 1, 0], rug: [2, 1, 0], canvas: [4, 1, 0], frame: [4.5, 30, 0.2], haze: [5, 1, 0], hide: [6, 14, 0.12], quilt: [7, 1, 0], cut: [8, 1, 0], marble: [9, 60, 0.45], ribs: [10, 18, 0.12], courses: [11, 24, 0.18], penny: [12, 40, 0.2], cane: [13, 20, 0.15], drilled: [14, 24, 0.12], pinned: [14.3, 24, 0.12], "blue glow": [19, 1, 0], brownstone: [20, 60, 0.4], zellige: [21, 60, 0.4], "oak slat": [22, 24, 0.12], aloft: [0.255, 1, 0], canted: [0.255, 1, 0], joinery: [0, 30, 0.12], jade: [0, 90, 0.5], enamel: [0, 80, 0.4], honey: [0, 45, 0.8], "blue litter": [19, 1, 0], slate: [15, 40, 0.15], fur: [16, 1, 0], sack: [16, 1, 0], granite: [17, 70, 0.4], plaid: [18, 1, 0], holder: [0.27, 50, 0.4], roll: [0.27, 1, 0], sconce: [4.5, 50, 0.4], beaded: [4.5, 50, 0.4], frost: [4.5, 40, 0.3], glazing: [4.5, 1, 0], melamine: [0, 24, 0.12], bronze: [0, 50, 0.4], porcelain: [0, 90, 0.5], gold: [0, 45, 0.9], smoked: [0, 120, 0.7], chrome: [0, 70, 1.4], maple: [3, 40, 0.25], teak: [0, 30, 0.25], smoke: [0, 90, 0.4], leather: [0, 24, 0.3], walnut: [0, 34, 0.3], bench: [0, 34, 0.25], floor: [1, 46, 0.5], wood: [0, 34, 0.3], metal: [0, 60, 0.5], steel: [0, 60, 0.6], dark: [0, 90, 0.35] };
const HUNG = ["south", "north", "west", "east"];
const finishOf = (name) => { const [like, wall] = name.split(", "), [kind, sharp, strong] = FINISH[like] ?? [0, 1, 0]; return [wall ? (kind > 19.5 ? kind + 0.1 * (HUNG.indexOf(wall) + 1) : kind === 8 ? 8.1 + 0.1 * HUNG.indexOf(wall) : 0.27 + 0.007 * HUNG.indexOf(wall)) : kind, sharp, strong]; };

const CAR = ["tint", "car dusk", "car lens"];
// How each kind of glass looks: how much of it shows when seen square on. 2 marks a stained-glass window, which is drawn from its picture. Netting is a window screen's. Glass goes down with a wall it is named after, like any other piece.
const GLASS = { tint: 0.32, "car dusk": 0.86, "car lens": 0.1, netting: 0.34, pane: 0.1, globe: 0.18, lantern: 0.18, crystal: 0.42, stain: 2 };

const plainVertex = `
attribute vec3 tint, gloss; uniform vec3 place; uniform float storey; varying vec3 vPos, vNormal, vWorld, vEye, albedo, finish; varying vec2 vUv;
MOVING
void main() {
  LIT
  albedo = tint; finish = gloss;
  vec4 p = modelMatrix * vec4(position, 1.0);
  vUv = uv; vNormal = mat3(modelMatrix) * normal; vPos = p.xyz - place; vWorld = vPos + vec3(0.0, storey, 0.0); vEye = cameraPosition - p.xyz;
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
/** How many layers a room's light map may have when things in it move. */
const LAYERS = 32;
/** Everything above this height at a spot is cut away, in feet. A wall the viewer looks over takes what hangs on it along. */
const CUTAWAY = `
uniform vec4 edges, roof, sides, well; uniform float sunk, ridge, ridgeFrom, crown, cut, focus, inFocus; // well is for a room open to the storey above: that storey's floor, how much of it shows, how far the room beside the well is open, and how bright; a ridge above 0 is where along x the ceiling peaks, past z = ridgeFrom; without one it climbs with z
float topAt(vec3 at, bool hung) {
  float lip = at.y > 87.5 ? crown : 0.0; // crown molding goes with its wall
  vec4 lowered = vec4(at.x < edges.x + lip, at.x > edges.y - lip, at.z < edges.z + lip, at.z > edges.w - lip || hung) * (1.0 - sides);
  float down = max(max(lowered.x, lowered.y), max(lowered.z, lowered.w)), full = (well.x > 0.0 || at.z < ridgeFrom ? roof.x : min(roof.x, roof.y + roof.z * (ridge > 0.0 ? roof.w - abs(at.x - ridge) : at.z - roof.w))) / 12.0;
  float top = mix(mix(cut, ${PLAN} - sunk, focus), mix(full, ${OUTLINE}, down), focus * inFocus);
  return mix(top, mix(well.x + 4.17, mix(full, well.x + 1.6, down), well.z), well.y);
}`;
/** Reads the room's traced light at a place in its light map: the sky with what the sun bounces, and each lamp. */
const TRACED = `
uniform sampler2DArray light, shares; uniform sampler2D bounce; uniform float indoors, fill, aoScale, skyScale; uniform int count, baked[${MAX}], zoned[${MAX}]; uniform float bakedScale[${MAX}]; uniform vec3 lightColor[${MAX}], zoneColor[${ZONED * 5}];
float stored(vec2 uv, int i) { float v = texture(light, vec3(uv, float(i))).r; return v * v; }
#ifdef MOVES
// a layer traced again with the door open is its \`twin\`; \`shade\` lists the layers that say what each parked car leaves of the ambient, the sky, the sky with the door open, and the lamps
uniform float ajar, twinScale[${LAYERS}]; uniform vec2 parked; uniform int twin[${LAYERS}]; uniform ivec4 shade[2]; uniform sampler2D bounceOpen;
float left(vec2 uv, int kind) { return mix(1.0, stored(uv, shade[0][kind]) * 1.5, parked.x) * mix(1.0, stored(uv, shade[1][kind]) * 1.5, parked.y); }
float layer(vec2 uv, int i) { float shut = stored(uv, i); return ajar > 0.0 && twin[i] >= 0 ? mix(shut, stored(uv, twin[i]) * twinScale[i], ajar) : shut; }
#else
float layer(vec2 uv, int i) { return stored(uv, i); }
#endif
/** A gradient light throws a different color from each zone along it; the bake kept each zone's share of what lands here. */
vec3 blend(vec2 uv, int z) {
  vec4 s = texture(shares, vec3(uv, float(z)));
  return zoneColor[z * 5] * s.x + zoneColor[z * 5 + 1] * s.y + zoneColor[z * 5 + 2] * s.z + zoneColor[z * 5 + 3] * s.w + zoneColor[z * 5 + 4] * max(0.0, 1.0 - s.x - s.y - s.z - s.w);
}
vec3 daylight(vec2 uv) {
#ifdef MOVES
  float under = left(uv, 0), open = stored(uv, twin[1]) * twinScale[1] * ajar, shut = stored(uv, 1) * (1.0 - ajar), l1 = left(uv, 1), l2 = left(uv, 2), all = layer(uv, 0) * aoScale * under;
  return vec3(0.034, 0.038, 0.045) * all * fill + skyColor * indoors * fill * (0.16 * all + (shut * l1 + open * l2) * skyScale * 2.1) + sunColor * indoors * (texture(bounce, uv).rgb * l1 * (1.0 - ajar) + texture(bounceOpen, uv).rgb * l2 * ajar);
#endif
  float ao = layer(uv, 0) * aoScale;
  return vec3(0.034, 0.038, 0.045) * ao * fill + skyColor * indoors * fill * (0.16 * ao + layer(uv, 1) * skyScale * 2.1) + sunColor * indoors * texture(bounce, uv).rgb;
}
vec3 lamplight(vec2 uv, int i) { return baked[i] < 0 ? vec3(0.0) : (zoned[i] < 0 ? lightColor[i] : blend(uv, zoned[i])) * layer(uv, baked[i]) * bakedScale[i]
#ifdef MOVES
  * (twin[baked[i]] >= 0 ? left(uv, 3) : 1.0)
#endif
  ; }`;
/** What a polished surface sees: the box of the room round it, each side as bright as it is lit now, with its windows, the open door and the opener's lamps. */
const POLISH = `
#if defined(MOVES) && !defined(BARE)
uniform vec3 boxLow, boxHigh, lampColor; flat varying vec3 probed[6];
float within(vec2 p, vec4 r, float soft) { vec2 d = max(r.xy - p, p - r.zw); return 1.0 - smoothstep(-soft, soft, max(d.x, d.y)); }
vec3 mirrored(vec3 at, vec3 way) {
  vec3 far = max((boxLow - at) / way, (boxHigh - at) / way); float t = min(far.x, min(far.y, far.z)); vec3 hit = at + way * t; float grain = fwidth(hit.y);
  vec3 day = skyColor * indoors * fill * 2.1;
  if (t == far.y) {
    if (way.y < 0.0) return probed[0] * 0.40;
    float lamp = max(within(hit.xz, vec4(462.0, 612.0, 478.0, 621.0), 1.5), within(hit.xz, vec4(462.0, 631.0, 478.0, 640.0), 1.5));
    return probed[1] * 0.74 + lampColor * lamp * 9.0;
  }
  if (t == far.x && way.x < 0.0) {
    vec3 door = probed[2] * 0.72; float foot = boxLow.y + ajar * 83.0, z = hit.z, panes = 0.0;
    vec4 a = vec4(537.0, 582.0, 634.0, 681.0), b = vec4(572.0, 618.0, 670.0, 715.0);
    for (int i = 0; i < 4; i++) panes = max(panes, within(vec2(z, hit.y - ajar * 83.0), vec4(a[i], 61.0, b[i], 71.6), 0.5));
    door = mix(door, day, panes * 0.8);
    vec3 yard = mix(day * 0.32 + sunColor * indoors * 0.12, day, smoothstep(14.0, 60.0, hit.y));
    return mix(door, yard, within(vec2(z, hit.y), vec4(531.0, boxLow.y - 9.0, 722.0, min(foot, 76.6)), 0.6));
  }
  if (t == far.x) return probed[3] * 0.72;
  if (way.z < 0.0) return probed[4] * 0.72;
  float panes = max(within(hit.xy, vec4(372.0, 12.0, 410.0, 79.0), 0.6), within(hit.xy, vec4(552.6, 12.0, 591.0, 79.0), 0.6)), slat = 0.35 + 0.65 * smoothstep(0.5, 0.7, abs(fract(hit.y / 2.55) - 0.5) * 2.0);
  return mix(probed[5] * 0.72, day * 0.45 * mix(slat, 0.65, clamp(max(t / 160.0, grain * 1.2), 0.0, 1.0)), panes);
}
float fresnel(float facing, float square) { return square + (1.0 - square) * pow(1.0 - facing, 5.0); }
#endif`;
/** Rooms where things move read how brightly each side of them is lit once a corner, for what is polished to show. */
const moving = (shader) => shader.replace("MOVING", `
#if defined(MOVES) && !defined(BARE)
uniform vec3 skyColor, sunColor; uniform vec2 probes[6]; flat varying vec3 probed[6];
${TRACED}
#endif`).replace("LIT", `
#if defined(MOVES) && !defined(BARE)
  for (int p = 0; p < 6; p++) { probed[p] = daylight(probes[p]); for (int i = 0; i < ${MAX}; i++) { if (i >= count) break; probed[p] += lamplight(probes[p], i); } }
#endif`);
const vertexShader = moving(plainVertex);
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
${SUNLIGHT}
uniform sampler2DShadow roomShadow; uniform mat4 roomShadowMatrix;
uniform vec2 shadowEase; uniform float opacity, dim;
uniform vec4 canvas; uniform sampler2D stain; uniform vec4 stainBox; uniform vec2 stainPlane; uniform int canvasZone; uniform vec3 lightPos[${MAX}];
varying vec3 vPos, vNormal, vWorld, vEye, albedo, finish; varying vec2 vUv;
#ifdef BARE
varying vec3 vTraced;
#endif
${TRACED}
${CUTAWAY}
${PLANKS}
${POLISH}
vec3 rug(vec2 p) {
  float field = length(vec2(max(p.x - 693.0, 0.0), p.y - 282.0)), other = length(vec2(max(786.0 - p.x, 0.0), p.y - 282.0)), r = min(field, other), s = max(fwidth(r), 0.3);
  vec3 c = vec3(0.022, 0.095, 0.15);
  c = mix(c, vec3(0.075, 0.20, 0.29), smoothstep(s, -s, r - 41.0)); c = mix(c, vec3(0.24, 0.38, 0.47), smoothstep(s, -s, r - 33.0));
  c = mix(c, vec3(0.45, 0.33, 0.38), smoothstep(s, -s, r - 24.0)); c = mix(c, vec3(0.58, 0.25, 0.26), smoothstep(s, -s, r - 18.0));
  c = mix(c, vec3(0.42, 0.13, 0.15), smoothstep(s, -s, r - 11.0)); c = mix(c, vec3(0.17, 0.05, 0.075), smoothstep(s, -s, r - 4.8));
  return c * mix(1.0, 0.86 + 0.28 * hash(floor(p * 1.6)), 1.0 - smoothstep(0.12, 0.4, fwidth(p.x) + fwidth(p.y)));
}
float smoothNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y); }
float cloudy(vec2 p) { return 0.5 * smoothNoise(p) + 0.26 * smoothNoise(p * 2.1 + 7.0) + 0.15 * smoothNoise(p * 4.3 + 3.0) + 0.09 * smoothNoise(p * 9.0); }
#ifdef MOVES
uniform vec4 bins[2]; uniform vec3 binLight[2]; // where each cart's inside light hangs and half its length, and how brightly it burns
/** What thin plastic lets through of a light behind it: more the nearer the light and the more squarely it falls. */
vec3 through(vec3 c, vec3 at, vec3 n) {
  vec3 sum = vec3(0.0);
  for (int i = 0; i < 2; i++) { vec3 from = vec3(bins[i].x, clamp(at.y, bins[i].y - bins[i].w, bins[i].y + bins[i].w), bins[i].z), d = at - from; float r2 = dot(d, d); if (r2 < 700.0) sum += binLight[i] * (0.25 + 0.75 * max(dot(n, d) / sqrt(r2), 0.0)) * 170.0 / (r2 + 30.0); }
  return sum * pow(c, vec3(0.75));
}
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
/** Cream granite, drawn through the slab so its edges and splashes match its top: fine wavering lines, grey and wine clouds, and black flecks gathered in drifts. */
vec3 granite(vec3 c, vec3 p) {
  vec2 q = p.xz + p.y * vec2(0.73, 0.91); float s = fwidth(q.x) + fwidth(q.y), near = clamp(1.4 - 1.6 * s, 0.0, 1.0);
  float drift = smoothNoise(q * 0.21 + 3.0) * 0.65 + smoothNoise(q * 0.5 + 9.0) * 0.35, line = abs(fract(q.y * 1.1 + 0.5 * q.x + 1.9 * smoothNoise(q * vec2(0.6, 1.0)) + 0.5 * smoothNoise(q * 2.3)) - 0.5);
  c *= 0.88 + 0.22 * smoothNoise(q * 0.8 + 21.0); c = mix(c, c * vec3(0.66, 0.60, 0.53), 0.9 * near * smoothstep(0.13, 0.0, line) * smoothstep(0.25, 0.55, smoothNoise(q * 1.3 + 40.0)));
  c = mix(c, vec3(0.20, 0.135, 0.13), 0.75 * smoothstep(0.56, 0.72, drift) * smoothstep(0.42, 0.66, cloudy(q * 0.9 + 14.0)));
  float fleck = cloudy(q * vec2(2.1, 1.5) + 60.0); return mix(c, vec3(0.03, 0.028, 0.03), smoothstep(0.655, 0.70 + 0.1 * s, fleck + 0.42 * (drift - 0.5)) * 0.92);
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
#ifndef BARE
  if (vPos.y > topAt(at, hung) + (finish.x > 24.35 && finish.x < 24.45 ? 0.9 : 0.0)) discard; // a skylight's sides stand above the ceiling
#endif
  vec3 n = normalize(vNormal), eye = normalize(vEye), base = albedo, shine = vec3(0.0);
  if (finish.x > 0.2 && finish.x < 0.275 && dot(n, eye) < 0.0) discard;
  int hungOn = finish.x > 0.26 && finish.x < 0.3 ? int((finish.x - 0.2665) / 0.007) : finish.x > 8.05 && finish.x < 8.45 ? int((finish.x - 8.05) / 0.1) : finish.x > 19.5 ? int(fract(finish.x) * 10.0 + 0.5) - 1 : -1;
  if (hungOn >= 0 && vPos.y > mix(roof.x / 12.0, ${OUTLINE}, (1.0 - sides[hungOn]) * focus * inFocus)) discard;
  if (finish.x > 0.235 && finish.x < 0.245 && min(sides.y, sides.w) < 0.99 && max(focus * inFocus, well.y * well.z) > 0.0) discard;
  if ((abs(finish.x - 0.255) < 0.004 || finish.x > 23.5 && finish.x < 24.5 && abs(finish.x - 24.2) > 0.15) && eye.y > 0.0 || finish.x > 20.5 && finish.x < 21.5 && dot(n, eye) < 0.0) discard;
  vec2 face = abs(n.x) > 0.5 ? at.zy : at.xy;
#ifdef MOVES
  if (finish.x > 34.5) { base = albedo; shine = through(albedo, at, n); }
  else if (finish.x > 33.6) base = epoxy(albedo, at.xz);
  else if (finish.x > 32.5) base = albedo;
  else
#endif
  if (finish.x > 25.5) base = grooved(albedo, at);
  else if (finish.x > 24.5) base = carpet(albedo, at.xz);
  else if (finish.x > 24.35) base = albedo * (0.86 + 0.28 * cloudy(at.xz * 0.12 + at.y * 0.5));
  else if (finish.x > 23.5) base = stained_boards(albedo, finish.x > 24.05 ? face : at.xz);
  else if (finish.x > 22.5) base = siding(albedo, face);
  else if (finish.x > 21.5) base = oak(albedo, face);
  else if (finish.x > 20.5) base = zellige(albedo, face);
  else if (finish.x > 19.5) base = brownstone(albedo, at);
  else if (finish.x > 18.5) shine = albedo * (0.12 + 0.5 * abs(dot(n, eye)));
  else if (finish.x > 17.5) base = plaid(albedo, at);
  else if (finish.x > 16.5) base = granite(albedo, at);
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
  else if (finish.x > 0.5) base = planks(albedo, laid(vPos.xz));
  vec3 sheen = vec3(0.0);
  float sun = max(dot(n, sunDir), 0.0) * softly(roomShadow, (roomShadowMatrix * vec4(vWorld + n * shadowEase.x, 1.0)).xyz - vec3(0.0, 0.0, shadowEase.y));
  vec3 lit = sunColor * sun * (sun > 0.0 ? stained(at) * screened(vWorld) : vec3(1.0));
#ifdef BARE
  lit += vTraced;
#else
  lit += daylight(vUv);
  for (int i = 0; i < ${MAX}; i++) {
    if (i >= count) break;
    if (baked[i] < 0) continue;
    vec3 e = lamplight(vUv, i);
    lit += e;
    if (finish.z > 0.0) { vec3 h = normalize(normalize(lightPos[i] - vPos) + eye); sheen += e * pow(max(dot(n, h), 0.0), finish.y) * finish.z; }
  }
#endif
  if (finish.x > 7.5 && finish.x < 8.5) { lit = vec3(0.034, 0.038, 0.045) + skyColor * 0.6; sheen = vec3(0.0); }
#if defined(MOVES) && !defined(BARE)
  if (finish.x > 32.5 && finish.x < 34.5) {
    vec3 front = dot(n, eye) < 0.0 ? -n : n; float f = finish.x > 33.6 ? 0.35 * fresnel(dot(front, eye), 0.03) : fresnel(dot(front, eye), finish.y / 100.0);
    base *= 1.0 - f; sheen += mirrored(at, reflect(-eye, front)) * f * (finish.y > 20.0 ? albedo * 1.5 : vec3(1.0));
  }
#endif
  float k = mix(mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim, well.w, well.y * smoothstep(0.2, 1.0, vPos.y / max(well.x, 0.1)));
  vec3 c = 1.0 - exp(-(base * lit + sheen + shine) * k * 1.35);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity);
}`;

/** A closed room's floor with nothing on it. Its traced light is dark wherever furniture stood, so each corner takes the light of the open floor around it instead. */
const BARE = {
  defines: { BARE: 1 },
  vertexShader: vertexShader.replace("void main() {", `attribute vec4 near, far, share; uniform vec3 skyColor, sunColor; varying vec3 vTraced;
${TRACED}
vec3 traced(vec2 uv) { vec3 sum = daylight(uv); for (int i = 0; i < ${MAX}; i++) { if (i >= count) break; sum += lamplight(uv, i); } return sum; }
void main() {
  vTraced = traced(near.xy) * share.x + traced(near.zw) * share.y + traced(far.xy) * share.z + traced(far.zw) * share.w;`).replace("vUv = uv;", "vUv = vec2(0.0);"),
  fragmentShader,
};
const FLOORS = ["floor", "marble", "slate", "carpet", "epoxy"].map((name) => FINISH[name][0]);
/** The floor a room's slabs cover, in six-inch squares. Each corner lists the nearest open floor on four sides of it, by place in the light map and weight. */
const bareFloor = ({ surface, light }, slabs, layers, sunk) => {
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
  const parts = slabs.map(([left, top, w, d]) => {
    const [x0, z0, wide, deep] = [left - 3.5, top - 3.5, w + 7, d + 7].map((v) => v / 12), g = new THREE.PlaneGeometry(wide, deep, Math.ceil(wide * 2), Math.ceil(deep * 2)).rotateX(-Math.PI / 2).translate(x0 + wide / 2, -sunk, z0 + deep / 2), n = g.attributes.position.count;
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

/** Glass is left out of the light map and drawn over the room: clear panes and globes that show mostly at their rims, and stained glass lit by the sky behind it. */
const glassFragment = `
precision highp float;
uniform float fill, indoors, opacity, dim; uniform vec3 skyColor, sunColor, sunDir; uniform sampler2D stain; uniform vec4 stainBox; uniform vec2 stainPlane;
uniform int count, baked[${MAX}], zoned[${MAX}]; uniform vec3 lightPos[${MAX}], lightColor[${MAX}], zoneColor[${ZONED * 5}];
varying vec3 vPos, vNormal, vEye, albedo, finish;
${CUTAWAY}${SCREENED}
#ifdef MOVES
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
      for (int i = 0; i < ${MAX}; i++) {
        if (i >= count) break;
        if (baked[i] < 0) continue;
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
  if (vPos.y > topAt(at, false)) discard;
  if (finish.y < -0.5 && vPos.y > mix(roof.x / 12.0, ${OUTLINE}, (1.0 - sides[int(-finish.y - 0.5)]) * focus * inFocus)) discard;
  vec3 n = normalize(vNormal), eye = normalize(vEye), lamp = vec3(0.0), spark = vec3(0.0), within = vec3(0.0);
  if (dot(n, eye) < 0.0) n = -n;
  float feather = 1.0;
  if (finish.z > 0.5) { // a lantern is a ball pressed in ten lobes, with fine ribs slanting up one and down the next, and a bright seam between them
    float lobe = abs(fract(atan(n.x, n.z) * 5.0 / 6.28318) - 0.5) * 2.0, line = acos(clamp(n.y, -1.0, 1.0)) / 0.062 + 3.4 * lobe, seam = smoothstep(0.07, 0.02, min(lobe, 1.0 - lobe));
    feather = 1.0 + (0.42 * cos(6.28318 * line) * (1.0 - seam) + 0.4 * seam) * clamp(1.5 - 2.2 * fwidth(acos(clamp(n.y, -1.0, 1.0)) / 0.062), 0.0, 1.0);
  }
  float rim = pow(1.0 - dot(n, eye), 3.0);
  for (int i = 0; i < ${MAX}; i++) {
    if (i >= count) break;
    if (baked[i] < 0) continue;
    vec3 d = lightPos[i] - vPos; lamp += lightColor[i] * 5.0 / (dot(d, d) + 5.0); within += (zoned[i] < 0 ? lightColor[i] : zoneColor[zoned[i] * 5 + int(clamp(0.5 - d.x / 5.9, 0.0, 1.0) * 4.0 + 0.5)]) * step(dot(d.xz, d.xz), 10.5); // each globe on a string about six feet long has its own zone's color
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
#ifdef MOVES
  } else if (finish.z < -0.5) { // a car's window: what it lets through darkened, with the room over it
    float f = fresnel(dot(n, eye), 0.05); a = 1.0 - (1.0 - finish.x) * (1.0 - f);
    c = (albedo * probed[1] * 0.35 * finish.x + mirrored(at, reflect(-eye, n)) * f) / a;
#endif
  } else if (finish.z > 1.5) { // a window screen: its threads cover more of the view the more it is seen along, and up close they can be told apart
    vec2 q = (abs(n.x) > 0.5 ? at.zy : at.xy) / 0.5, w = fwidth(q), gap = abs(fract(q) - 0.5) * 2.0, thread = smoothstep(vec2(0.5) - w, vec2(0.8) + w, gap);
    a = 1.0 - pow(1.0 - finish.x, 1.0 / max(0.3, dot(n, eye)));
    a *= mix(1.0, 0.8 + 0.5 * max(thread.x, thread.y), clamp(1.5 - 6.0 * max(w.x, w.y), 0.0, 1.0));
    c = albedo * (air * 2.2 + lamp + sunColor * 0.25 * screened(vPos));
  } else {
    a = mix(finish.x, 0.85, rim);
    c = albedo * (air * mix(0.75, 1.5, rim) + lamp * (0.35 + 2.0 * finish.x)) + spark * 1.5;
    a = clamp(a + 0.5 * max(spark.r, spark.g) , 0.0, 0.95);
    if (finish.z > 0.5) { float core = pow(dot(n, eye), 7.0); c += within * mix(albedo * vec3(1.7, 1.2, 0.95), vec3(1.5), core); a = max(a, min(1.0, within.r) * mix(0.55, 0.05, core)); a = min(0.95, a * feather); c *= feather; } // a globe glows with the bulb inside it, in its own color toward the rim
  }
  c = 1.0 - exp(-c * mix(mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim, well.w, well.y) * 1.35);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), a * opacity);
}`;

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
const REFLECTED = {
  vertexShader: vertexShader.replace("void main() {", "uniform vec4 mirror; varying vec3 vSeen; void main() {").replace("gl_Position = projectionMatrix * viewMatrix * p;", `vec3 q = p.xyz - place;
  q -= 2.0 * (dot(mirror.xyz, q) - mirror.w) * mirror.xyz;
  vSeen = q; vEye = cameraPosition - place - q; vEye -= 2.0 * dot(mirror.xyz, vEye) * mirror.xyz;
  gl_Position = projectionMatrix * viewMatrix * vec4(q + place, 1.0);`),
  fragmentShader: throughMirror(fragmentShader).replace(/vec3 c = 1\.0 - exp\(-\(base/, "vec3 c = 1.0 - exp(-0.88 * (base"),
  glassFragment: throughMirror(glassFragment),
};

/** Sunlight after its first hit, traced for a grid of sun positions through the year. The live position blends the four around it into one texture, redone only when the sun moves; cloud then just scales it with the direct sun. */
class Bounce {
  constructor({ decs, hours, at }, folder, size) {
    Object.assign(this, { folder, decs, hours, cells: new Map(at.map((c) => [`${c.row}-${c.column}`, c])), loaded: new Map() });
    this.target = new THREE.WebGLRenderTarget(size, size, { type: THREE.HalfFloatType, depthBuffer: false });
    const blank = new THREE.Texture();
    this.uniforms = { maps: { value: [blank, blank, blank, blank] }, share: { value: [0, 0, 0, 0] } };
    this.scene = new THREE.Scene().add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: this.uniforms, depthTest: false, depthWrite: false,
      vertexShader: "varying vec2 q; void main() { q = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
      fragmentShader: `uniform sampler2D maps[4]; uniform float share[4]; varying vec2 q; void main() { vec3 a = texture2D(maps[0], q).rgb, b = texture2D(maps[1], q).rgb, c = texture2D(maps[2], q).rgb, d = texture2D(maps[3], q).rgb; gl_FragColor = vec4(a * a * share[0] + b * b * share[1] + c * c * share[2] + d * d * share[3], 1.0); }`,
    })));
    this.scene.children[0].frustumCulled = false;
    this.near = {};
  }
  around({ declination, hour }) {
    const place = (list, v) => Math.min(list.length - 2, Math.max(0, list.findLastIndex((d) => d <= v))), clamp = (v) => Math.min(1, Math.max(0, v));
    const r = place(this.decs, declination), c = place(this.hours, hour);
    const u = clamp((declination - this.decs[r]) / (this.decs[r + 1] - this.decs[r])), v = clamp((hour - this.hours[c]) / (this.hours[c + 1] - this.hours[c]));
    const cells = [[r, c, (1 - u) * (1 - v)], [r, c + 1, (1 - u) * v], [r + 1, c, u * (1 - v)], [r + 1, c + 1, u * v]].map(([a, b, w]) => ({ cell: this.cells.get(`${a}-${b}`), w })).filter(({ cell, w }) => cell && w > 0.001);
    const all = cells.reduce((sum, { w }) => sum + w, 0);
    return cells.map(({ cell, w }) => ({ cell, w: w / all })); // positions below the horizon were never traced
  }
  fetch({ file }) {
    let t = this.loaded.get(file);
    if (t) this.loaded.delete(file);
    else t = new THREE.TextureLoader().loadAsync(this.folder + file).then((map) => Object.assign(map, { flipY: false, generateMipmaps: false, minFilter: THREE.LinearFilter, needsUpdate: true }));
    this.loaded.set(file, t);
    return t;
  }
  /** Resolves true once the texture shows this sun, false when a later call overtook it. */
  async aim(renderer, sun) {
    const cells = this.around(sun), turn = (this.turn = (this.turn ?? 0) + 1), maps = await Promise.all(cells.map(({ cell }) => this.fetch(cell)));
    if (turn !== this.turn) return false;
    cells.forEach(({ cell, w }, i) => { this.uniforms.maps.value[i] = maps[i]; this.uniforms.share.value[i] = w * cell.scale; });
    for (let i = cells.length; i < 4; i++) this.uniforms.share.value[i] = 0;
    for (const e of Object.keys(cells[0]?.cell.near ?? {})) this.near[e] = [0, 1, 2].map((k) => cells.reduce((sum, { cell, w }) => sum + w * cell.near[e][k], 0));
    renderer.setRenderTarget(this.target);
    renderer.render(this.scene, new THREE.Camera());
    renderer.setRenderTarget(null);
    for (const [file, map] of this.loaded) { if (this.loaded.size <= 8) break; this.loaded.delete(file); map.then((t) => t.dispose()); }
    return true;
  }
}

/** Ceiling fans differ in blade count, span and downrod, so each is put together from the same modeled parts. Lengths are in inches. */
export async function loadFans() {
  const parts = {}, inch = 1 / 0.0254 / 12;
  (await new GLTFLoader().loadAsync("fan.glb")).scene.traverse((o) => { if (o.isMesh) { o.updateWorldMatrix(true, false); parts[o.name] = paint(o.geometry.applyMatrix4(o.matrixWorld).scale(inch, inch, inch), o.material.color); } });
  return ({ style, blades, span, rod }) => {
    const root = 8.5 / 12, stretch = (span / 24 - root) / (30 / 12 - root), part = (name) => parts[`${style}_${name}`], blade = part("blade").clone(), p = blade.attributes.position;
    for (let i = 0; i < p.count; i++) p.setX(i, root + (p.getX(i) - root) * stretch);
    return mergeGeometries([part("motor"), part("rod").clone().scale(1, rod, 1), ...["lamp", "rim", "chain"].filter((name) => parts[`${style}_${name}`]).map(part), ...Array.from({ length: blades }, (_, i) => [blade, part("iron")].map((g) => g.clone().rotateY((i / blades) * 2 * Math.PI))).flat()]);
  };
}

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

/** One version of a modeled room: its mesh, its traced light and the sun's bounce. */
async function loadDetail(meta, name, size, zonesSize, suns, tree, moving) {
  const stack = async (file, size, depth, format) => {
    const r = await fetch(file);
    if (!r.ok) throw new Error(`${file}: ${r.status}`);
    const data = new Uint8Array(await r.arrayBuffer()), row = data.length / size / depth;
    for (let i = row; i < data.length; i++) data[i] += data[i - row]; // stored as the difference from the row above, which packs a fifth smaller
    const t = new THREE.DataArrayTexture(data, size, size, depth);
    return Object.assign(t, { format, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, unpackAlignment: 1, needsUpdate: true });
  };
  const [gltf, light, shares, standing] = await Promise.all([new GLTFLoader().loadAsync(`${name}.glb`), stack(`${name}.light`, size, meta.layers.length, THREE.RedFormat), stack(`${name}.zones`, zonesSize, Math.max(1, meta.layers.filter((l) => l.zones).length), THREE.RGBAFormat), tree]);
  gltf.scene.updateMatrixWorld(true);
  const surfaces = [], panes = [], shades = {}, loose = {}, moves = {};
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const geometry = o.geometry.applyMatrix4(o.matrixWorld).scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048), glow = [o, o.parent].find((p) => p.name.startsWith("glow")), own = [o.parent, o].find((p) => /^(matic|leaf)/.test(p.name))?.name.replace(/\d{3}$/, "");
    if (own) (loose[own] ??= []).push(own.startsWith("leaf") ? hinged(paint(geometry, o.material.color, "wall")) : paint(geometry, o.material.color));
    else if (glow) (shades[glow.name.replace(/\d{3}$/, "")] ??= []).push(geometry);
    else {
      const n = geometry.attributes.position.count, { r, g, b } = o.material.color, [like, wall] = o.material.name.split(", "), glass = GLASS[like];
      for (const [name, v] of [["tint", [r, g, b]], ["gloss", glass ? [glass, wall ? -1 - HUNG.indexOf(wall) : +(like === "crystal"), CAR.includes(like) ? -1 : like === "netting" ? 2 : +(like === "lantern")] : finishOf(o.material.name)]]) geometry.setAttribute(name, new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => v[i % 3]), 3));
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
  if (standing) shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${TREE}`)] = standing.bulbs;
  const clear = (panes) => (panes.length ? mergeGeometries(panes.map((g) => { for (const name of Object.keys(g.attributes)) if (!["position", "normal", "tint", "gloss"].includes(name)) g.deleteAttribute(name); return g; })) : new THREE.BufferGeometry()), bounce = new Bounce(meta.sun, suns, size);
  if (meta.sunOpen) { const shut = bounce.aim.bind(bounce), open = (bounce.open = new Bounce(meta.sunOpen, suns, size)); bounce.aim = (...to) => Promise.all([shut(...to), open.aim(...to)]).then((shown) => shown.some(Boolean)); }
  for (const [key, of] of Object.entries(moves)) moves[key] = { surface: mergeGeometries(of.surface), panes: clear(of.panes) };
  const surface = mergeGeometries(surfaces);
  return { light, shares, bounce, surface, moves, probes: meta.motion?.probes.map((p) => probe([surface, ...Object.values(moves).map((m) => m.surface)], p)), panes: clear(panes), loose: { ...Object.fromEntries(Object.entries(loose).map(([name, parts]) => [name, mergeGeometries(parts)])), ...(standing && { tree: standing.body }) }, shade: (entity) => shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${entity}`)] };
}

/** A room modeled in Blender. Its lighting is path traced ahead of time, one layer per lamp, and mixed here by live color and brightness. Floor views draw the `far` version; the full one is fetched when `room`, the one it opens with, is first opened. `tree` fetches the Christmas tree for a room that has it up. */
export async function loadRoom(json, id, room, tree) {
  const meta = await json(`${id}/room.json`), far = await loadDetail(meta, `${id}/far`, meta.far, meta.far, `${id}/sun/far/`, tree?.("far"));
  const stain = meta.stain && Object.assign(await new THREE.TextureLoader().loadAsync(`${id}/${meta.stain.image}`), { flipY: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, anisotropy: 8, needsUpdate: true });
  const layers = new Map(meta.layers.map((l, i) => [l.id, { index: i, scale: l.scale, near: l.near, zones: l.zones }]));
  let full;
  return {
    id, room, layers, far, edges: meta.edges, roof: meta.roof, rise: meta.rise, motion: meta.motion, shown: far,
    full: () => (full ??= loadDetail(meta, `${id}/full`, meta.size, meta.size / 2, `${id}/sun/`, tree?.("full")).catch((error) => { full = undefined; throw error; })),
    build(floorUniforms, inFocus, slabs) {
      const slots = (value) => ({ value: Array(MAX).fill(value) }), hung = meta.canvas && layers.get(meta.canvas.light).zones.layer;
      const uniforms = this.uniforms = {
        ...floorUniforms, light: { value: far.light }, shares: { value: far.shares }, bounce: { value: far.bounce.target.texture }, edges: { value: new THREE.Vector4(...meta.edges) }, roof: { value: new THREE.Vector4(...meta.roof) }, sunk: { value: (meta.sunk ?? 0) / 12 }, ridge: { value: meta.roof[4] ?? 0 }, ridgeFrom: { value: meta.roof[5] ?? -1e6 }, crown: { value: meta.crown ?? 5.6 }, canvas: { value: new THREE.Vector4(...(meta.canvas?.box ?? [0, 1, 0, 1])) }, canvasZone: { value: hung ?? -1 }, inFocus, well: { value: new THREE.Vector4((meta.rise ?? 0) / 12, 0, 0, 1) },
        roomShadow: { value: null }, roomShadowMatrix: { value: null }, shadowEase: { value: new THREE.Vector2() }, baked: slots(-1), bakedScale: slots(0), zoned: slots(-1), zoneColor: { value: Array.from({ length: ZONED * 5 }, () => new THREE.Vector3()) }, fill: { value: 1 },
        stain: { value: stain ?? null }, stainBox: { value: new THREE.Vector4(...(meta.stain?.box ?? [0, 0, 0, 0])) }, stainPlane: { value: new THREE.Vector2(...(meta.stain?.plane ?? [0, 0])) },
        aoScale: { value: layers.get("ao").scale }, skyScale: { value: layers.get("sky").scale },
      };
      const defines = meta.motion ? { MOVES: 1 } : {}, solid = (uniforms) => new THREE.ShaderMaterial({ defines, uniforms, vertexShader, fragmentShader, transparent: true, side: THREE.DoubleSide }), clear = (uniforms) => new THREE.ShaderMaterial({ defines, uniforms, vertexShader, fragmentShader: glassFragment, transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true });
      if (meta.motion) {
        const { box: [low, high], carts } = meta.motion, pads = (make) => Array.from({ length: LAYERS }, (_, i) => make(meta.layers[i]?.id)), index = (id) => layers.get(id)?.index ?? -1, lamp = meta.layers.map((l) => l.id).find((id) => id.startsWith("light.") && !id.includes(":"));
        Object.assign(uniforms, {
          ajar: { value: 0 }, parked: { value: new THREE.Vector2() }, bounceOpen: { value: far.bounce.open.target.texture }, probes: { value: far.probes }, boxLow: { value: new THREE.Vector3(...low) }, boxHigh: { value: new THREE.Vector3(...high) }, lampColor: { value: new THREE.Vector3() },
          twin: { value: pads((id) => index(`${id}:open`)) }, twinScale: { value: pads((id) => (layers.has(`${id}:open`) ? layers.get(`${id}:open`).scale / layers.get(id).scale : 0)) },
          shade: { value: ["beetle", "tesla"].flatMap((car) => ["ao", "sky", "sky:open", lamp].map((id) => index(`${car}:${id}`))) },
          bins: { value: Object.values(carts).map(([x, z, , , rim]) => new THREE.Vector4(x, (rim - 9.4) / 2, z, 8)) }, binLight: { value: Object.values(carts).map(() => new THREE.Vector3()) },
        });
      }
      const mesh = new THREE.Mesh(far.surface, solid(uniforms));
      this.panes = new THREE.Mesh(far.panes, clear(uniforms));
      this.panes.renderOrder = 4;
      mesh.add(this.panes);
      // each moving thing is lit from the same map, and may fade by itself
      this.moves = Object.fromEntries(Object.entries(far.moves).map(([name, { surface, panes }]) => {
        const own = { ...uniforms, opacity: { value: 1 } }, body = new THREE.Mesh(surface, solid(own)), glass = new THREE.Mesh(panes, clear(own));
        body.matrixAutoUpdate = glass.matrixAutoUpdate = false;
        glass.renderOrder = 4;
        body.name = `move-${name}`;
        mesh.add(body.add(glass));
        return [name, body];
      }));
      // once a closed room is down to its bare floor there is nothing left of it to draw
      this.tend = () => { const gone = uniforms.focus.value * (1 - inFocus.value) > 0.999; for (const o of [mesh, this.panes, ...Object.values(this.moves).flatMap((m) => [m, ...m.children])]) { if (gone) o.layers.disable(0); else o.layers.enable(0); } };
      if (id === room) { // a closet's floor is cleared with its room's
        const { tend } = this, cleared = { value: 0 }, bare = new THREE.Mesh(bareFloor(far, slabs, layers, (meta.sunk ?? 0) / 12), new THREE.ShaderMaterial({ ...BARE, defines: { ...BARE.defines, ...defines }, transparent: true, uniforms: { ...uniforms, opacity: cleared, ...(meta.motion && { parked: { value: new THREE.Vector2() }, bounceOpen: { value: far.bounce.open.target.texture } }), light: { value: far.light }, shares: { value: far.shares }, bounce: { value: far.bounce.target.texture } } }));
        bare.position.y = 0.01;
        bare.renderOrder = 1;
        mesh.add(bare);
        this.tend = () => { tend(); cleared.value = uniforms.opacity.value * uniforms.focus.value * (1 - inFocus.value); bare.visible = cleared.value > 0.01; };
      }
      if (meta.mirrors) {
        const { normal: [x, z], at, panes, lean = 0, corner = 0 } = meta.mirrors, wall = x > 0 ? 0 : x < 0 ? 1 : z > 0 ? 2 : 3, tip = (lean * Math.PI) / 180, flat = Math.cos(tip), opacity = { value: 0 };
        const { vertexShader, fragmentShader, glassFragment } = REFLECTED, reflected = { ...uniforms, opacity, light: { value: far.light }, shares: { value: far.shares }, bounce: { value: far.bounce.target.texture }, sides: { value: new THREE.Vector4(1, 1, 1, 1) }, mirror: { value: new THREE.Vector4(x * flat, Math.sin(tip), z * flat, (at * (x + z) * flat) / 12) }, corner: { value: corner }, panes: { value: Array.from({ length: MIRRORS }, (_, i) => new THREE.Vector4(...(panes[i] ?? [0, 0, 0, 0]))) } };
        const reflection = new THREE.Mesh(far.surface, new THREE.ShaderMaterial({ uniforms: reflected, vertexShader, fragmentShader, transparent: true, side: THREE.DoubleSide }));
        const glass = new THREE.Mesh(far.panes, new THREE.ShaderMaterial({ uniforms: reflected, vertexShader, fragmentShader: glassFragment, transparent: true, depthWrite: false, side: THREE.DoubleSide, forceSinglePass: true }));
        reflection.renderOrder = 2;
        glass.renderOrder = 3;
        reflection.frustumCulled = glass.frustumCulled = false; // they are drawn far from where their corners are
        mesh.add(reflection.add(glass));
        this.reflect = (detail) => { reflection.geometry = detail.surface; glass.geometry = detail.panes; reflected.light.value = detail.light; reflected.shares.value = detail.shares; reflected.bounce.value = detail.bounce.target.texture; };
        const { tend } = this;
        this.tend = () => { tend(); opacity.value = uniforms.opacity.value * uniforms.focus.value * inFocus.value * (lean || uniforms.sides.value.getComponent(wall) > 0.99 ? 1 : 0); reflection.visible = opacity.value > 0.01; };
      }
      return mesh;
    },
  };
}
