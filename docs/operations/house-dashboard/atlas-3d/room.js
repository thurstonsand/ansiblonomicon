import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { PLANKS, SUNLIGHT, paint } from "./house.js";

const MAX = 24, ZONED = 3;
// How each modeled surface answers light: planks or plain, how sharp its highlight is, and how strong.
// 2 is the rug, whose arches were measured off the scan.
const FINISH = { rug: [2, 1, 0], maple: [3, 40, 0.25], teak: [0, 30, 0.25], smoke: [0, 90, 0.4], leather: [0, 24, 0.3], walnut: [0, 34, 0.3], bench: [0, 34, 0.25], floor: [1, 46, 0.5], wood: [0, 34, 0.3], metal: [0, 60, 0.5], steel: [0, 60, 0.6], dark: [0, 90, 0.35] };

const vertexShader = `
attribute vec3 tint, gloss; uniform vec3 place; uniform float storey; varying vec3 vPos, vNormal, vWorld, vEye, albedo, finish; varying vec2 vUv;
void main() {
  albedo = tint; finish = gloss;
  vec4 p = modelMatrix * vec4(position, 1.0);
  vUv = uv; vNormal = mat3(modelMatrix) * normal; vPos = p.xyz - place; vWorld = vPos + vec3(0.0, storey, 0.0); vEye = cameraPosition - p.xyz;
  gl_Position = projectionMatrix * viewMatrix * p;
}`;
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
${SUNLIGHT}
uniform sampler2DShadow roomShadow; uniform mat4 roomShadowMatrix;
uniform sampler2DArray light; uniform sampler2D bounce; uniform float indoors, fill; uniform float cut, opacity, dim, focus, inFocus, aoScale, skyScale;
uniform float tall; uniform vec2 open; uniform int count; uniform vec3 lightPos[${MAX}], lightColor[${MAX}]; uniform int baked[${MAX}]; uniform float bakedScale[${MAX}];
uniform sampler2DArray shares; uniform int zoned[${MAX}]; uniform vec3 zoneColor[${ZONED * 5}];
varying vec3 vPos, vNormal, vWorld, vEye, albedo, finish; varying vec2 vUv;
${PLANKS}
vec3 rug(vec2 p) {
  float field = length(vec2(max(p.x - 693.0, 0.0), p.y - 282.0)), other = length(vec2(max(786.0 - p.x, 0.0), p.y - 282.0)), r = min(field, other), s = max(fwidth(r), 0.3);
  vec3 c = vec3(0.022, 0.095, 0.15);
  c = mix(c, vec3(0.075, 0.20, 0.29), smoothstep(s, -s, r - 41.0)); c = mix(c, vec3(0.24, 0.38, 0.47), smoothstep(s, -s, r - 33.0));
  c = mix(c, vec3(0.45, 0.33, 0.38), smoothstep(s, -s, r - 24.0)); c = mix(c, vec3(0.58, 0.25, 0.26), smoothstep(s, -s, r - 18.0));
  c = mix(c, vec3(0.42, 0.13, 0.15), smoothstep(s, -s, r - 11.0)); c = mix(c, vec3(0.17, 0.05, 0.075), smoothstep(s, -s, r - 4.8));
  return c * mix(1.0, 0.86 + 0.28 * hash(floor(p * 1.6)), 1.0 - smoothstep(0.12, 0.4, fwidth(p.x) + fwidth(p.y)));
}
vec3 slab(vec3 c, vec2 p) {
  float w = p.x + 1.6 * sin(p.y * 0.055 + 1.0) + 0.7 * sin(p.y * 0.17), g = sin(w * 2.1) * 0.5 + 0.5;
  c *= 0.93 + 0.1 * g * g;
  float line = w * 0.42 + 0.9 * sin(p.y * 0.09), vein = abs(sin(line)), soft = fwidth(line);
  return mix(c * vec3(0.5, 0.42, 0.36), c, mix(smoothstep(0.0, 0.05 + soft, vein), 1.0, min(0.92, soft * 7.0)));
}
/** A gradient light throws a different color from each zone along it; the bake kept each zone's share of what lands here. */
vec3 blend(int z) {
  vec4 s = texture(shares, vec3(vUv, float(z)));
  return zoneColor[z * 5] * s.x + zoneColor[z * 5 + 1] * s.y + zoneColor[z * 5 + 2] * s.z + zoneColor[z * 5 + 3] * s.w + zoneColor[z * 5 + 4] * max(0.0, 1.0 - s.x - s.y - s.z - s.w);
}
float layer(int i) { float v = texture(light, vec3(vUv, float(i))).r; return v * v; }
void main() {
  bool near = vPos.x * 12.0 > open.x || vPos.z * 12.0 > open.y;
  if (vPos.y > (near ? mix(cut, 1.6, focus * inFocus) : mix(cut, min(tall, 96.0 + 0.83 * (vPos.z * 12.0 - 190.0)) / 12.0, focus * inFocus))) discard;
  vec3 n = normalize(vNormal), eye = normalize(vEye), base = finish.x > 2.5 ? (n.y > 0.7 ? slab(albedo, vPos.xz * 12.0) : albedo) : finish.x > 1.5 ? rug(vPos.xz * 12.0) : finish.x > 0.5 ? planks(albedo, vPos.xz) : albedo;
  float ao = layer(0) * aoScale;
  vec3 lit = vec3(0.034, 0.038, 0.045) * ao * fill + skyColor * indoors * fill * (0.16 * ao + layer(1) * skyScale * 2.1), sheen = vec3(0.0);
  float sun = max(dot(n, sunDir), 0.0) * softly(roomShadow, (roomShadowMatrix * vec4(vWorld + n * 0.05, 1.0)).xyz - vec3(0.0, 0.0, 0.0001));
  lit += sunColor * (sun + indoors * texture(bounce, vUv).rgb);
  for (int i = 0; i < ${MAX}; i++) {
    if (i >= count) break;
    if (baked[i] < 0) continue;
    vec3 e = (zoned[i] < 0 ? lightColor[i] : blend(zoned[i])) * layer(baked[i]) * bakedScale[i];
    lit += e;
    if (finish.z > 0.0) { vec3 h = normalize(normalize(lightPos[i] - vPos) + eye); sheen += e * pow(max(dot(n, h), 0.0), finish.y) * finish.z; }
  }
  float k = mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim;
  vec3 c = 1.0 - exp(-(base * lit + sheen) * k * 1.35);
  gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), opacity);
}`;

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
  return ({ blades, span, rod }) => {
    const root = 8.5 / 12, stretch = (span / 24 - root) / (30 / 12 - root), blade = parts.blade.clone(), p = blade.attributes.position;
    for (let i = 0; i < p.count; i++) p.setX(i, root + (p.getX(i) - root) * stretch);
    return mergeGeometries([parts.motor, parts.rod.clone().scale(1, rod, 1), ...Array.from({ length: blades }, (_, i) => [blade, parts.iron].map((g) => g.clone().rotateY((i / blades) * 2 * Math.PI))).flat()]);
  };
}

/** One version of a modeled room: its mesh, its traced light and the sun's bounce. */
async function loadDetail(meta, name, size, zonesSize, suns) {
  const stack = async (file, size, depth, format) => {
    const r = await fetch(file);
    if (!r.ok) throw new Error(`${file}: ${r.status}`);
    const t = new THREE.DataArrayTexture(new Uint8Array(await r.arrayBuffer()), size, size, depth);
    return Object.assign(t, { format, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, unpackAlignment: 1, needsUpdate: true });
  };
  const [gltf, light, shares] = await Promise.all([new GLTFLoader().loadAsync(`${name}.glb`), stack(`${name}.light`, size, meta.layers.length, THREE.RedFormat), stack(`${name}.zones`, zonesSize, meta.layers.filter((l) => l.zones).length, THREE.RGBAFormat)]);
  gltf.scene.updateMatrixWorld(true);
  const surfaces = [], shades = {}, robot = [];
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const geometry = o.geometry.applyMatrix4(o.matrixWorld).scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048), glow = [o, o.parent].find((p) => p.name.startsWith("glow"));
    if ([o, o.parent].some((p) => p.name.startsWith("matic"))) robot.push(paint(geometry, o.material.color));
    else if (glow) (shades[glow.name.replace(/\d{3}$/, "")] ??= []).push(geometry);
    else {
      const n = geometry.attributes.position.count, { r, g, b } = o.material.color;
      for (const [name, v] of [["tint", [r, g, b]], ["gloss", FINISH[o.material.name] ?? [0, 1, 0]]]) geometry.setAttribute(name, new THREE.BufferAttribute(Float32Array.from({ length: n * 3 }, (_, i) => v[i % 3]), 3));
      surfaces.push(geometry);
    }
  });
  for (const [key, parts] of Object.entries(shades)) {
    const paper = parts.every((g) => g.attributes.color);
    for (const g of parts) for (const name of Object.keys(g.attributes)) if (!["position", "normal", ...(paper ? ["color"] : [])].includes(name)) g.deleteAttribute(name);
    shades[key] = Object.assign(mergeGeometries(parts), { userData: { paper } });
  }
  return { light, shares, bounce: new Bounce(meta.sun, suns, size), surface: mergeGeometries(surfaces), robot: mergeGeometries(robot), shade: (entity) => shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${entity}`)] };
}

/** A room modeled in Blender. Its lighting is path traced ahead of time, one layer per lamp, and mixed here by live color and brightness. Floor views draw the `far` version; the full one is fetched when the room is first opened. */
export async function loadRoom(json) {
  const meta = await json("room.json"), far = await loadDetail(meta, "room.far", meta.far, meta.far, "sun/far/");
  const layers = new Map(meta.layers.map((l, i) => [l.id, { index: i, scale: l.scale, near: l.near, zones: l.zones }]));
  let full;
  return {
    id: meta.room, layers, far, shown: far,
    full: () => (full ??= loadDetail(meta, "room", meta.size, meta.size / 2, "sun/").catch((error) => { full = undefined; throw error; })),
    build(floorUniforms, inFocus) {
      const uniforms = { ...floorUniforms, light: { value: far.light }, shares: { value: far.shares }, bounce: { value: far.bounce.target.texture }, open: { value: new THREE.Vector2(...meta.open) }, tall: { value: meta.tall }, inFocus, aoScale: { value: layers.get("ao").scale }, skyScale: { value: layers.get("sky").scale } };
      return new THREE.Mesh(far.surface, new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader, transparent: true, side: THREE.DoubleSide }));
    },
  };
}
