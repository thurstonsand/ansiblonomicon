import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { PLANKS, SUNLIGHT, paint } from "./house.js";

const MAX = 24, ZONED = 3;
// How each modeled surface answers light: planks or plain, how sharp its highlight is, and how strong.
// 2 is the living room rug, whose arches were measured off the scan; 3 spalted maple; 4 the backlit canvas and 4.5 its frame; 5 a faded rug; 6 cowhide; 7 quilting; 8 where the ceiling is cut away, drawn like the tops of the walls; 14 the main closet's drilled shelf panels.
// 0.25 is a wall's single face, which is not drawn from behind: when its wall is lowered, the room shows through; 0.27 marks a pier that goes down with the wall on the low-x side.
const FINISH = { wall: [0.25, 1, 0], pier: [0.27, 1, 0], "pier trim": [0.27, 1, 0], rug: [2, 1, 0], canvas: [4, 1, 0], frame: [4.5, 30, 0.2], haze: [5, 1, 0], hide: [6, 14, 0.12], quilt: [7, 1, 0], cut: [8, 1, 0], drilled: [14, 24, 0.12], melamine: [0, 24, 0.12], bronze: [0, 50, 0.4], smoked: [0, 120, 0.7], chrome: [0, 70, 1.4], maple: [3, 40, 0.25], teak: [0, 30, 0.25], smoke: [0, 90, 0.4], leather: [0, 24, 0.3], walnut: [0, 34, 0.3], bench: [0, 34, 0.25], floor: [1, 46, 0.5], wood: [0, 34, 0.3], metal: [0, 60, 0.5], steel: [0, 60, 0.6], dark: [0, 90, 0.35] };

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
uniform sampler2DArray light; uniform sampler2D bounce; uniform float indoors, fill; uniform vec2 shadowEase; uniform float cut, opacity, dim, focus, inFocus, aoScale, skyScale;
uniform vec4 edges, roof, sides, canvas; uniform int canvasZone, count; uniform vec3 lightPos[${MAX}], lightColor[${MAX}]; uniform int baked[${MAX}]; uniform float bakedScale[${MAX}];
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
float smoothNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y); }
float cloudy(vec2 p) { return 0.5 * smoothNoise(p) + 0.26 * smoothNoise(p * 2.1 + 7.0) + 0.15 * smoothNoise(p * 4.3 + 3.0) + 0.09 * smoothNoise(p * 9.0); }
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
vec3 hide(vec3 c, vec3 p) { float a = cloudy(p.xz * 1.5 + p.y * 0.8 + 2.0); c *= 0.7 + 0.7 * cloudy(p.xz * vec2(9.0, 23.0)); return mix(c, vec3(0.70, 0.60, 0.46), smoothstep(0.59, 0.63, a + 0.06 * hash(floor(p.xz * 40.0)))); }
vec3 quilt(vec3 c, vec3 p) { vec2 q = vec2(p.x + p.z, p.x - p.z) * 1.7 + p.y * 1.2, e = abs(fract(q) - 0.5); float soft = fwidth(q.x) + 0.02; return c * (1.0 - 0.35 * smoothstep(0.5 - soft - 0.03, 0.5, max(e.x, e.y)) * clamp(1.0 - 2.0 * fwidth(q.x), 0.0, 1.0)); }
/** Two rows of pin holes, 1.26 inches apart, set in from the front and back edges of each run of shelves. */
vec3 drilled(vec3 c, vec3 p, vec3 n) {
  float gap = 99.0;
  if (abs(n.x) > 0.7) { float rows[6] = float[6](354.4, 363.9, 428.4, 437.9, 481.0, 490.5); for (int i = 0; i < 6; i++) gap = min(gap, abs(p.z - rows[i])); }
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
/** A gradient light throws a different color from each zone along it; the bake kept each zone's share of what lands here. */
vec3 blend(int z) {
  vec4 s = texture(shares, vec3(vUv, float(z)));
  return zoneColor[z * 5] * s.x + zoneColor[z * 5 + 1] * s.y + zoneColor[z * 5 + 2] * s.z + zoneColor[z * 5 + 3] * s.w + zoneColor[z * 5 + 4] * max(0.0, 1.0 - s.x - s.y - s.z - s.w);
}
/** The strip behind the canvas in its five colors, up the left, over the top, down the right and back: whichever part is nearest shows most. */
vec3 behind(vec2 q) {
  if (canvasZone < 0) return vec3(0.0);
  vec2 spots[5] = vec2[5](vec2(0.0, 0.36), vec2(0.18, 1.0), vec2(1.0, 0.82), vec2(1.0, 0.1), vec2(0.4, 0.0));
  vec3 sum = vec3(0.0); float all = 0.0;
  for (int i = 0; i < 5; i++) { vec2 d = q - spots[i]; float w = 1.0 / (0.03 + dot(d, d)); sum += zoneColor[canvasZone * 5 + i] * w; all += w; }
  return sum / all;
}
float layer(int i) { float v = texture(light, vec3(vUv, float(i))).r; return v * v; }
void main() {
  vec3 at = vPos * 12.0;
  bool hung = finish.x > 3.5 && finish.x < 4.75;
  float lip = at.y > 87.5 ? 5.6 : 0.0; // crown molding goes with its wall
  vec4 lowered = vec4(at.x < edges.x + lip, at.x > edges.y - lip, at.z < edges.z + lip, at.z > edges.w - lip || hung) * (1.0 - sides);
  float top = mix(min(roof.x, roof.y + roof.z * (at.z - roof.w)) / 12.0, 1.6, max(max(lowered.x, lowered.y), max(lowered.z, lowered.w)));
  if (vPos.y > mix(cut, top, focus * inFocus)) discard;
  vec3 n = normalize(vNormal), eye = normalize(vEye), base = albedo, shine = vec3(0.0);
  if (finish.x > 0.2 && finish.x < 0.3 && dot(n, eye) < 0.0) discard;
  if (finish.x > 0.26 && finish.x < 0.3 && vPos.y > mix(roof.x / 12.0, 1.6, (1.0 - sides.x) * focus * inFocus)) discard;
  if (finish.x > 13.5) base = drilled(albedo, at, n);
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
  else if (finish.x > 0.5) base = planks(albedo, vPos.xz);
  float ao = layer(0) * aoScale;
  vec3 lit = vec3(0.034, 0.038, 0.045) * ao * fill + skyColor * indoors * fill * (0.16 * ao + layer(1) * skyScale * 2.1), sheen = vec3(0.0);
  float sun = max(dot(n, sunDir), 0.0) * softly(roomShadow, (roomShadowMatrix * vec4(vWorld + n * shadowEase.x, 1.0)).xyz - vec3(0.0, 0.0, shadowEase.y));
  lit += sunColor * (sun + indoors * texture(bounce, vUv).rgb);
  for (int i = 0; i < ${MAX}; i++) {
    if (i >= count) break;
    if (baked[i] < 0) continue;
    vec3 e = (zoned[i] < 0 ? lightColor[i] : blend(zoned[i])) * layer(baked[i]) * bakedScale[i];
    lit += e;
    if (finish.z > 0.0) { vec3 h = normalize(normalize(lightPos[i] - vPos) + eye); sheen += e * pow(max(dot(n, h), 0.0), finish.y) * finish.z; }
  }
  if (finish.x > 7.5 && finish.x < 8.5) { lit = vec3(0.034, 0.038, 0.045) + skyColor * 0.6; sheen = vec3(0.0); }
  float k = mix(1.0, mix(0.3, 1.0, inFocus), focus) * dim;
  vec3 c = 1.0 - exp(-(base * lit + sheen + shine) * k * 1.35);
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
  return ({ style, blades, span, rod }) => {
    const root = 8.5 / 12, stretch = (span / 24 - root) / (30 / 12 - root), part = (name) => parts[`${style}_${name}`], blade = part("blade").clone(), p = blade.attributes.position;
    for (let i = 0; i < p.count; i++) p.setX(i, root + (p.getX(i) - root) * stretch);
    return mergeGeometries([part("motor"), part("rod").clone().scale(1, rod, 1), ...(parts[`${style}_lamp`] ? [part("lamp")] : []), ...Array.from({ length: blades }, (_, i) => [blade, part("iron")].map((g) => g.clone().rotateY((i / blades) * 2 * Math.PI))).flat()]);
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
  const [gltf, light, shares] = await Promise.all([new GLTFLoader().loadAsync(`${name}.glb`), stack(`${name}.light`, size, meta.layers.length, THREE.RedFormat), stack(`${name}.zones`, zonesSize, Math.max(1, meta.layers.filter((l) => l.zones).length), THREE.RGBAFormat)]);
  gltf.scene.updateMatrixWorld(true);
  const surfaces = [], shades = {}, loose = {};
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const geometry = o.geometry.applyMatrix4(o.matrixWorld).scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048), glow = [o, o.parent].find((p) => p.name.startsWith("glow")), own = [o.parent, o].find((p) => /^matic/.test(p.name))?.name.replace(/\d{3}$/, "");
    if (own) (loose[own] ??= []).push(paint(geometry, o.material.color));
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
  return { light, shares, bounce: new Bounce(meta.sun, suns, size), surface: mergeGeometries(surfaces), loose: Object.fromEntries(Object.entries(loose).map(([name, parts]) => [name, mergeGeometries(parts)])), shade: (entity) => shades[THREE.PropertyBinding.sanitizeNodeName(`glow:${entity}`)] };
}

/** A room modeled in Blender. Its lighting is path traced ahead of time, one layer per lamp, and mixed here by live color and brightness. Floor views draw the `far` version; the full one is fetched when the room is first opened. */
export async function loadRoom(json, id) {
  const meta = await json(`${id}/room.json`), far = await loadDetail(meta, `${id}/far`, meta.far, meta.far, `${id}/sun/far/`);
  const layers = new Map(meta.layers.map((l, i) => [l.id, { index: i, scale: l.scale, near: l.near, zones: l.zones }]));
  let full;
  return {
    id, layers, far, edges: meta.edges, roof: meta.roof, shown: far,
    full: () => (full ??= loadDetail(meta, `${id}/full`, meta.size, meta.size / 2, `${id}/sun/`).catch((error) => { full = undefined; throw error; })),
    build(floorUniforms, inFocus) {
      const slots = (value) => ({ value: Array(MAX).fill(value) }), hung = meta.canvas && layers.get(meta.canvas.light).zones.layer;
      const uniforms = this.uniforms = {
        ...floorUniforms, light: { value: far.light }, shares: { value: far.shares }, bounce: { value: far.bounce.target.texture }, edges: { value: new THREE.Vector4(...meta.edges) }, roof: { value: new THREE.Vector4(...meta.roof) }, canvas: { value: new THREE.Vector4(...(meta.canvas?.box ?? [0, 1, 0, 1])) }, canvasZone: { value: hung ?? -1 }, inFocus,
        roomShadow: { value: null }, roomShadowMatrix: { value: null }, shadowEase: { value: new THREE.Vector2() }, baked: slots(-1), bakedScale: slots(0), zoned: slots(-1), zoneColor: { value: Array.from({ length: ZONED * 5 }, () => new THREE.Vector3()) }, fill: { value: 1 },
        aoScale: { value: layers.get("ao").scale }, skyScale: { value: layers.get("sky").scale },
      };
      return new THREE.Mesh(far.surface, new THREE.ShaderMaterial({ uniforms, vertexShader, fragmentShader, transparent: true, side: THREE.DoubleSide }));
    },
  };
}
