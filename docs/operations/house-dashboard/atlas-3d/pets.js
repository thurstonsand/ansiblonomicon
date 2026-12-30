import * as THREE from "three";
import { dropPicture, loadMesh, loadPicture, weigh } from "./stream.js";

const AWAY = "away", DOOR = "door", MINUTE = 60000;

/** Random numbers that come out the same on every device for the same words. */
function seeded(words) {
  let h = 2166136261;
  for (const c of words) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Where a pet is at `ms`: one of its `spots`, or "away". A day is a string of naps drawn from its date, so every screen in the house agrees.
 * Each move takes it somewhere new. It settles in a spot for one to three hours, and is out of sight for 20 to 50 minutes.
 * A pet with a spot at the door goes there only while there is a `caller` outside.
 */
export function whereabouts(pet, spots, ms, caller) {
  if (caller && spots.includes(DOOR)) return DOOR;
  const day = new Date(ms), random = seeded(`${pet} ${day.toDateString()}`), places = spots.filter((s) => s !== DOOR).sort().concat(AWAY);
  let from = day.setHours(0, 0, 0, 0), at;
  for (;;) {
    const open = places.filter((p) => p !== at);
    at = open[Math.floor(random() * open.length)];
    from += (at === AWAY ? 20 + 30 * random() : 60 + 120 * random()) * MINUTE;
    if (from > ms) return at;
  }
}

/** Fur, lit by the room it is in. `sh` is the light that reaches the pet from every side, `lean` where most of it comes from. A vertex carries which way the hair lies there; without hair it is wet or polished by its `_flow.w`. A tuft is one triangle cut into strands here, marked by an alpha of 0, with how far across and how far up it in green and blue. */
export const FUR = {
  vertexShader: `
attribute vec4 color, _flow; uniform vec3 place; uniform float storey; uniform sampler2D bounce; uniform vec3 taps[6];
uniform vec3 face; varying float vFace;
varying vec3 vShade, vPos, vNormal, vWorld, vEye, vFlow, vBounce, vTuft; varying vec2 vCoat; varying float vGloss;
void main() {
  vec4 p = modelMatrix * vec4(position, 1.0);
  vFace = 1.0 - smoothstep(0.16, 0.48, distance(position, face));
  vNormal = mat3(modelMatrix) * normal; vFlow = mat3(modelMatrix) * _flow.xyz; vGloss = _flow.w; vCoat = uv;
  vPos = p.xyz - place; vWorld = vPos + vec3(0.0, storey, 0.0); vEye = cameraPosition - p.xyz;
  float tuft = 1.0 - step(0.5, color.a);
  vShade = mix(color.rgb, color.rrr, tuft); vTuft = vec3(tuft, color.gb);
  vec3 n = normalize(vNormal), sum = vec3(0.0); float all = 1e-4;
  for (int i = 0; i < 6; i++) {
    float side = i % 2 == 0 ? 1.0 : -1.0, w = taps[i].z * pow(max(0.0, side * n[i / 2]) + 0.05, 2.0);
    sum += w * textureLod(bounce, taps[i].xy, 0.0).rgb; all += w;
  }
  vBounce = sum / all;
  gl_Position = projectionMatrix * viewMatrix * p;
}`,
  fragmentShader: `
precision highp float; precision highp sampler2DShadow;
SUNLIGHT
uniform sampler2DShadow roomShadow; uniform mat4 roomShadowMatrix; uniform vec2 shadowEase;
uniform sampler2D coat, relief; uniform vec3 sh[4], lean; uniform float opacity, dim, focus, inFocus, indoors;
uniform vec3 localLight[4]; varying float vFace;
varying vec3 vShade, vPos, vNormal, vWorld, vEye, vFlow, vBounce, vTuft; varying vec2 vCoat; varying float vGloss;
vec3 arriving(vec3 n) { return max(vec3(0.0), sh[0] + sh[1] * n.x + sh[2] * n.y + sh[3] * n.z); }
/** Light glancing off strands that run along t: a band across the hair, not a spot. */
vec3 glance(vec3 t, vec3 n, vec3 eye, vec3 to, vec3 c, vec3 dyed) {
  float along = dot(t, normalize(to + eye)), across = 1.0 - along * along;
  return c * smoothstep(-0.1, 0.6, dot(n, to)) * (0.030 * pow(across, 40.0) + (0.005 + 0.45 * dyed) * pow(across, 9.0));
}
void main() {
  float cover = 1.0;
  if (vTuft.x > 0.5) {
    float up = vTuft.z, lane = (vTuft.y - 0.5 * up) / max(1.0 - up, 0.02) * 4.0, id = floor(lane), soft = fwidth(lane);
    float reach = 0.55 + 0.45 * fract(sin(dot(vec2(id, floor(vCoat.x * 97.0) + 31.0 * floor(vCoat.y * 97.0)), vec2(12.9898, 78.233))) * 43758.5453);
    float strand = smoothstep(soft, -soft, abs(fract(lane) - 0.5) - 0.42 * sqrt(max(0.0, 1.0 - up / reach)));
    cover = mix(strand, 0.7 * smoothstep(1.0, 0.6, up), smoothstep(0.5, 1.2, soft));
    if (cover < 0.15) discard;
  }
  vec3 round = normalize(vNormal), eye = normalize(vEye), n = round;
  float furry = clamp(1.6 * length(vFlow) - 0.3, 0.0, 1.0);
  vec2 dx = dFdx(vCoat), dy = dFdy(vCoat);
  float h = texture(relief, vCoat).r;
  if (vTuft.x < 0.5) { // the clumps of the full groom, or the grain of a leather collar, as a bumpy surface
    float hx = texture(relief, vCoat + dx).r - h, hy = texture(relief, vCoat + dy).r - h;
    vec3 px = dFdx(vPos), py = dFdy(vPos), a = cross(py, round), b = cross(round, px); float size = dot(px, a);
    n = normalize(abs(size) * round - sign(size) * RELIEF * max(furry, 0.2 * step(0.01, vGloss)) * (hx * a + hy * b));
  }
  vec3 albedo = vShade * pow(texture(coat, vCoat).rgb, vec3(2.2)) * mix(1.0, 0.74 + 0.52 * h, furry * (1.0 - vTuft.x));
  float shadow = sunColor.r < 0.002 ? 0.0 : softly(roomShadow, (roomShadowMatrix * vec4(vWorld + round * shadowEase.x, 1.0)).xyz - vec3(0.0, 0.0, shadowEase.y)) * screened(vWorld);
  vec3 most = arriving(lean), sun = sunColor * shadow;
  vec3 head = max(vec3(0.0), localLight[0] + localLight[1] * n.x + localLight[2] * n.y + localLight[3] * n.z);
  vec3 lit = mix(arriving(n), head, vFace) + sun * max(0.0, (dot(n, sunDir) + 0.15 * furry) / (1.0 + 0.15 * furry)) + sunColor * indoors * vBounce;
  vec3 t = normalize(vFlow + round * (0.9 * (h - 0.5)) + 1e-4), shine = vec3(0.0);
  if (furry > 0.0) {
    shine = glance(t, n, eye, lean, most, albedo) + glance(t, n, eye, sunDir, sun, albedo);
    shine += arriving(round) * (0.005 + 0.3 * albedo) * pow(1.0 - max(0.0, dot(n, eye)), 3.0); // the fuzz that catches light round his outline
    shine *= furry * vShade.r * (0.35 + 1.3 * h * h);
  }
  if (vGloss > 0.0) {
    vec3 off = reflect(-eye, n); float bare = (1.0 - furry) * vGloss, tight = mix(18.0, 260.0, vGloss * vGloss);
    vec3 spot = most * pow(max(0.0, dot(off, lean)), tight) + sun * pow(max(0.0, dot(off, sunDir)), tight);
    if (vGloss > 0.99) {
      // A cornea reflects the bright half of the room as well as the sharp light source.
      shine += arriving(off) * smoothstep(0.28, 0.7, off.y) * (0.006 + 0.08 * pow(max(0.0, dot(off, lean)), 32.0));
      bare *= 0.5;
    }
    shine += bare * (spot * mix(0.25, 2.0, vGloss) + arriving(off) * (0.012 + 0.25 * pow(1.0 - max(0.0, dot(round, eye)), 5.0)));
  }
  float k = mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim;
  vec3 c = 1.0 - exp(-(albedo * lit + shine) * k * 1.35);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity * cover);
}`.replace("RELIEF", "0.005"),
};

/** Keeps a pet lit as its room is: call it once the lamps have their new colors. */
export function kindle(room, near) {
  const sh = Array.from({ length: 4 }, () => new THREE.Vector3()), lean = new THREE.Vector3(0, 1, 0), c = new THREE.Vector3();
  const uniforms = { sh: { value: sh }, lean: { value: lean }, taps: { value: Array.from({ length: 6 }, () => new THREE.Vector3()) } };
  const localLight = sh.map(() => new THREE.Vector3());
  uniforms.localLight = { value: localLight };
  uniforms.face = { value: new THREE.Vector3() };
  let shown, probe;
  const add = (color, layer, k) => probe.layers[layer].forEach((v, i) => {
    sh[i].addScaledVector(color, v * k);
    localLight[i].addScaledVector(color, (probe.face?.layers[layer][i] ?? v) * k);
  });
  return {
    uniforms,
    relight() {
      const u = room.uniforms;
      if (shown !== room.shown) { probe = near[(shown = room.shown).version]; uniforms.taps.value = probe.taps.map((t) => new THREE.Vector3(t.x, t.y, t.z)); }
      if (probe.face) uniforms.face.value.copy(probe.face.center);
      for (const v of sh) v.set(0, 0, 0);
      for (const v of localLight) v.set(0, 0, 0);
      const fill = u.fill.value, open = u.indoors.value * fill;
      add(c.set(0.034, 0.038, 0.045), 0, fill * u.aoScale.value);
      add(u.skyColor.value, 0, 0.16 * open * u.aoScale.value);
      add(u.skyColor.value, 1, 2.1 * open * u.skyScale.value);
      for (let i = 0; i < u.count.value; i++) {
        const layer = u.baked.value[i], z = u.zoned.value[i];
        if (layer < 0) continue;
        if (z < 0) c.copy(u.lightColor.value[i]);
        else { c.set(0, 0, 0); probe.split[z].forEach((share, k) => c.addScaledVector(u.zoneColor.value[z * 5 + k], share)); }
        add(c, layer, u.bakedScale.value[i] * u.slots.value[layer].y);
      }
      const bright = (v) => 0.3 * v.x + 0.6 * v.y + 0.1 * v.z;
      lean.set(bright(sh[1]), bright(sh[2]), bright(sh[3]));
      if (lean.lengthSq() < 1e-10) lean.set(0, 1, 0);
      lean.normalize();
    },
  };
}

const coats = {};
/** The pictures an animal wears in every pose: its colors, and how high the hair stands. Each pose that wears a coat says when it has taken it off, and the last one lets it go. */
export async function petCoat(who, kind, names) {
  const key = `${who} ${kind}`, own = (coats[key] ??= { worn: 0, coming: Promise.all(names.map((name) => loadPicture(name))) });
  own.worn++;
  const [coat, relief] = await own.coming;
  return { coat, relief, leave: () => { if (--own.worn) return; delete coats[key]; for (const t of [coat, relief]) dropPicture(t); } };
}

/** A posed pet and the shadow under it, already in their place in the house. */
export async function loadPet(file) {
  const { body, shade } = await loadMesh(file);
  return { body, shade, bytes: weigh(body) + weigh(shade) };
}
