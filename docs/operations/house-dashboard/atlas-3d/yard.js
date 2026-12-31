import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { SUNLIGHT } from "./house.js";
import { Planting, wood } from "./planting.js";

const vertexShader = `
attribute vec3 color; varying vec3 vColor, vWorld, vN; varying float vPainted;
#ifdef TREE
attribute vec4 stem; uniform vec3 target; varying float vAbove, vHides; // stem: where the tree this belongs to stands, and how tall it is
#endif
void main() {
  vec4 p = vec4(position, 1.0); vec3 n = normal;
  #ifdef USE_INSTANCING
    p = instanceMatrix * p; n = mat3(instanceMatrix) * n;
  #endif
  vColor = color; vN = n;
  #ifdef USE_INSTANCING_COLOR
    vColor *= instanceColor;
  #endif
  vPainted = step(color.r, -0.5);
  p = modelMatrix * p; vWorld = p.xyz; gl_Position = projectionMatrix * viewMatrix * p;
  #ifdef TREE // how much of what the viewer looks at the whole tree hides, so that it goes as one
    vec3 way = target - cameraPosition; float far = length(way); way /= far; vAbove = p.y - stem.y; vHides = 0.0;
    for (float k = 0.0; k < 1.01; k += 0.2) {
      vec3 to = stem.xyz + vec3(0.0, stem.w * k, 0.0) - cameraPosition; float t = dot(to, way), off = max(0.0, length(to - way * t) - 0.2 * k * stem.w);
      vHides = max(vHides, (1.0 - smoothstep(far - 6.0, far - 4.0, t)) * (1.0 - smoothstep(0.98, 1.02, off / max(t, 1.0) / min(0.8, 40.0 / far))));
    }
    float high = (cameraPosition.y - stem.y) / stem.w; // up among a tree's limbs, some cross the view though its trunk is beside or behind the viewer
    // Finish fading before the camera reaches the first woodland fork, about a quarter of the way up.
    vHides = max(vHides, (1.0 - smoothstep(0.55, 0.6, distance(cameraPosition.xz, stem.xz) / stem.w)) * smoothstep(0.2, 0.25, high) * (1.0 - smoothstep(1.3, 1.4, high)));
  #endif
}`;
/** Random numbers in a picture: reading one, or a smooth blend of four, takes a card far less time than working them out, and the ground needs dozens at every spot. */
const NOISE = `
uniform sampler2D noise;
float toss(vec2 p) { return texelFetch(noise, ivec2(floor(p)) & 255, 0).r; }
float drift(vec2 p) { vec2 i = floor(p), f = fract(p); return textureLod(noise, (i + f * f * (3.0 - 2.0 * f) + 0.5) / 256.0, 0.0).r; }`;
function noise() {
  let s = 90001;
  const texture = new THREE.DataTexture(Uint8Array.from({ length: 65536 }, () => (s = (s * 16807) % 2147483647) >> 23), 256, 256, THREE.RedFormat);
  Object.assign(texture, { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, needsUpdate: true });
  return texture;
}
/** What the land is covered with at a place, in feet: leaves, bark mulch and grass where the lot is his, each drawn from what lies on it, and the painted picture everywhere else. The front yard's modeled ground uses it too. */
export const GROUND = `
uniform sampler2D paint, coverAll, coverNear; uniform vec4 extent, nearBox; uniform vec2 season; uniform float fineness; // season: how freshly the leaves have fallen, and how green the grass is; fineness: pixels drawn to each on the screen, a side
${NOISE}
/** One layer of fallen oak leaves, at most one to a square of size inches: its color, and how much of it covers what is under. */
vec4 fallen(vec2 p, float size, float share, float layer) {
  vec4 top = vec4(0.0); vec2 q = p / size + layer * 13.7, id = floor(q); float h = toss(id + layer), k = toss(id + layer + 9.1);
  if (h > share) return top;
  vec2 o = (fract(q) - 0.5 - 0.42 * (vec2(toss(id + 3.0), toss(id + 5.0)) - 0.5)) * size; float a = 6.283 * k; o = mat2(cos(a), sin(a), -sin(a), cos(a)) * o;
  float along = o.x / (0.50 * size), wide = 0.30 * size * (1.0 - along * along) * (0.66 + 0.34 * cos(o.x * 21.0 / size + 0.5)) * (1.0 + 0.35 * along), soft = 0.06 * size + fwidth(p.x) * 0.5, cover = smoothstep(soft, -soft, abs(o.y) - wide) * step(abs(along), 1.0);
  float m = toss(id + layer + 21.0); vec3 c = m < 0.3 ? vec3(0.195, 0.095, 0.050) : m < 0.55 ? vec3(0.265, 0.150, 0.083) : m < 0.78 ? vec3(0.115, 0.063, 0.040) : m < 0.93 ? vec3(0.36, 0.245, 0.155) : vec3(0.225, 0.080, 0.042);
  return vec4(c * (0.72 + 0.5 * smoothstep(-wide, wide, o.y) * step(0.3, k) + 0.25 * k), cover);
}
vec3 ground(vec2 p) {
  vec2 q = p * 12.0; float s = fwidth(q.x) + fwidth(q.y), near = clamp(1.4 - 0.45 * s * fineness, 0.0, 1.0), wander = drift(p * 0.7) - 0.5;
  vec3 painted = pow(texture(paint, (p - extent.xy) / extent.zw).rgb, vec3(2.2)); vec2 ragged = p + 0.55 * vec2(wander, drift(p * 0.7 + 40.0) - 0.5) + 0.25 * vec2(drift(p * 3.1) - 0.5, drift(p * 3.1 + 9.0) - 0.5), at = (ragged - nearBox.xy) / nearBox.zw;
  bool near_ = all(greaterThan(at, vec2(0.0))) && all(lessThan(at, vec2(1.0))); vec3 share = near_ ? texture(coverNear, at).rgb : texture(coverAll, (ragged - extent.xy) / extent.zw).rgb;
  float all_ = min(1.0, share.r + share.g + share.b), grassy = smoothstep(0.004, 0.02, painted.g - painted.b); painted = mix(painted, vec3(0.178, 0.101, 0.059) * (0.6 + 0.9 * drift(p * 0.35)), 0.55 * season.x * grassy * smoothstep(0.25, 0.75, drift(p * 0.06) * 0.6 + drift(p * 0.21 + 8.0) * 0.4 + 0.12)); // the neighbors' land lies in leaves too, in patches
  { vec2 rim = min(at, 1.0 - at) * nearBox.zw; float within = smoothstep(0.0, 14.0, min(rim.x, rim.y)); vec3 soft = textureLod(coverAll, (p - extent.xy) / extent.zw, 3.4).rgb; all_ *= max(within, smoothstep(0.45, 0.95, soft.r + soft.g + soft.b + 0.5 * (drift(p * 0.33) - 0.5))); }
  if (all_ < 0.01) return painted; share /= max(share.r + share.g + share.b, 0.01);
  float patchy = drift(p * 0.23 + 3.0), tufts = drift(q * vec2(0.55, 0.5)), blades = drift(q * vec2(3.1, 1.2) + 4.0 * drift(q * 0.3)) * 0.6 + drift(q * vec2(1.3, 3.4) + 20.0) * 0.4;
  vec3 straw = mix(vec3(0.40, 0.325, 0.150), vec3(0.245, 0.225, 0.078), smoothstep(0.3, 0.75, patchy * 0.6 + tufts * 0.5)), lush = mix(vec3(0.115, 0.185, 0.045), vec3(0.075, 0.14, 0.034), patchy);
  vec3 lawn = mix(straw, lush, season.y) * (0.80 + 0.25 * tufts + near * 0.75 * (blades - 0.5));
  vec3 mulch = vec3(0.042, 0.033, 0.026) * (0.75 + 0.5 * patchy + near * 1.3 * (drift(q * vec2(0.9, 2.6) + 5.0 * drift(q * 0.2)) - 0.45));
  vec3 rotted = vec3(0.092, 0.058, 0.036) * (0.7 + 0.6 * drift(q * 0.8)), leaves = rotted * mix(1.0, 0.55, near), mean = mix(vec3(0.122, 0.080, 0.050), vec3(0.178, 0.101, 0.059), season.x) * (0.72 + 0.56 * drift(p * 1.1 + 6.0));
  float thick = mix(0.45, 0.94, season.x);
  if (near > 0.0) { for (int i = 0; i < 3; i++) { vec4 leaf = fallen(q, 4.9 - 0.7 * float(i), thick, float(i)); leaves = mix(leaves, mix(leaf.rgb, leaf.rgb * vec3(0.62, 0.68, 0.80), 1.0 - season.x), leaf.a); } }
  leaves = mix(mean, leaves * (0.78 + 0.5 * drift(p * 0.9 + 6.0)), near);
  leaves = mix(leaves, vec3(0.05, 0.085, 0.030) * (0.6 + 0.8 * blades), (1.0 - season.x) * 0.55 * smoothstep(0.5, 0.75, drift(p * 0.45 + 17.0))); // ivy and seedlings come up through them in summer
  vec4 stray = fallen(q + 5.0, 6.0, 0.16 * season.x, 7.0) * near; float strays = 0.12 * season.x * (1.0 - near);
  lawn = mix(mix(lawn, stray.rgb, stray.a * 0.9), mean, strays * 0.6); vec4 more = fallen(q + 11.0, 6.0, 0.62 * season.x, 5.0) * near; mulch = mix(mix(mulch, more.rgb, more.a), mean, 0.42 * season.x * (1.0 - near));
  return mix(painted, leaves * share.r + mulch * share.g + lawn * share.b, all_);
}`;
export const AIR = `
uniform float backlight, cloudBreaks, cloudCover, drying, pollen, focusDistance;
vec3 yardSun(vec3 p) {
  vec3 direct = sunColor * mix(vec3(1.0), vec3(1.32, 1.08, 0.86), drying);
  if (cloudBreaks <= 0.0) return direct;
  vec2 q = (p.xz - p.y * sunDir.xz / max(0.1, sunDir.y)) * 0.016;
  float bank = 0.72 * drift(q + 6.0) + 0.28 * drift(q * 2.4 + 3.0);
  float light = smoothstep(0.14 + 0.46 * cloudCover, 0.38 + 0.46 * cloudCover, bank);
  return mix(direct, mix(vec3(0.04, 0.055, 0.09), vec3(1.8, 1.59, 1.29), light), cloudBreaks);
}
vec3 throughAir(vec3 color, vec3 toEye) {
  if (backlight <= 0.0) return color;
  float backlit = max(0.0, dot(-normalize(toEye.xz), normalize(sunDir.xz)));
  float far = smoothstep(focusDistance + 6.0, focusDistance + 95.0, length(toEye));
  return mix(color, vec3(1.0, 0.9, 0.73), 0.09 * backlit * backlit * far * backlight);
}`;
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
${SUNLIGHT}
#ifdef LAND
${GROUND}
#else
${NOISE}
#endif
${AIR}
uniform sampler2DArray maps; uniform vec4 grid; uniform float dayLayer, opacity, dim, reach; uniform vec2 center;
varying vec3 vColor, vWorld, vN; varying float vPainted;
#ifdef TREE
varying float vAbove, vHides;
#endif
void main() {
  vec3 n = normalize(vN), albedo = vColor; float ao = 1.0;
  #ifdef TREE // a tree between the viewer and what they look at is cut off low, like a wall
    if (vAbove > 2.6 && vHides > 0.98 * toss(floor(gl_FragCoord.xy)) + 0.01) discard;
  #endif
  #ifdef BARK
    if (!gl_FrontFacing) { n = vec3(0.0, 1.0, 0.0); albedo = vec3(0.30, 0.21, 0.13); } // the cut end
    else { float turn = atan(n.z, n.x) * 5.0; albedo *= 0.62 + 0.75 * drift(vec2(turn * 1.7, vWorld.y * 0.9) + 0.8 * drift(vec2(turn, vWorld.y * 2.0))) * mix(1.0, 0.6 + 0.8 * drift(vec2(turn * 5.0, vWorld.y * 5.0)), clamp(1.5 - 9.0 * fwidth(vWorld.y), 0.0, 1.0)); }
  #endif
#ifdef LAND
  if (vPainted > 0.5) {
    vec2 uv = (vWorld.xz - grid.xy) / grid.zw;
    if (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) {
      if (texture(maps, vec3(uv, dayLayer)).r < 0.9) discard;
      ao = mix(0.45, 1.0, texture(maps, vec3(uv, 0.0)).r);
    }
    albedo = ground(vWorld.xz);
  }
#endif
  float lying = snow * smoothstep(0.35, 0.75, n.y);
  albedo = mix(albedo * (1.0 - 0.38 * wet * step(0.5, n.y)), vec3(0.86, 0.9, 0.95), lying);
  albedo *= 1.0 - 0.23 * drying * smoothstep(0.4, 0.85, n.y);
  float exposure = max(dot(n, sunDir), 0.0);
  #ifdef LEAF
    float through = max(0.0, dot(normalize(vWorld - cameraPosition), sunDir));
    exposure = 0.22 + 0.78 * exposure + 0.85 * through * max(0.0, -dot(n, sunDir)) * backlight;
  #endif
  vec3 lit = skyColor * (0.7 + 0.3 * n.y) * ao + yardSun(vWorld) * exposure * sunlight(vWorld, n);
  vec3 c = 1.0 - exp(-albedo * lit * dim * 1.35);
  float d = length(vWorld.xz - center);
  float a = opacity * (1.0 - smoothstep(reach * 0.62, reach, d)); gl_FragColor = vec4(throughAir(pow(c, vec3(1.0 / 2.2)), cameraPosition - vWorld) * a, a);
}`;

/** How far from the house the yard shows, in feet, and the point it is measured from. */
export const REACH = 205;
const CENTER = new THREE.Vector2(55, 42);

const FT = 1 / 12;
const tint = (g, color) => {
  if (g.index) g = g.toNonIndexed();
  g.deleteAttribute("uv");
  const n = g.attributes.position.count, c = new THREE.Color(color), out = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) out.set(color === null ? [-1, 0, 0] : [c.r, c.g, c.b], i * 3);
  g.setAttribute("color", new THREE.BufferAttribute(out, 3));
  return g;
};
/** Whether an outline of (x, z) points has a spot inside it. */
export const contains = (poly, x, z) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++)
    if (poly[i][1] > z !== poly[j][1] > z && x < ((poly[j][0] - poly[i][0]) * (z - poly[i][1])) / (poly[j][1] - poly[i][1]) + poly[i][0]) inside = !inside;
  return inside;
};
const fromLine = (line, x, z) => Math.min(...line.slice(1).map(([bx, bz], i) => {
  const [ax, az] = line[i], dx = bx - ax, dz = bz - az, t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
  return Math.hypot(x - ax - t * dx, z - az - t * dz);
}));

export class Yard {
  /** `front` is what rooms/front_yard.mjs says stands in front of the house. */
  constructor(data, month, front) {
    Object.assign(this, { data, front });
    this.group = new THREE.Scene();
    this.uniforms = {
      paint: { value: null }, opacity: { value: 1 }, dim: { value: 1 }, reach: { value: REACH }, center: { value: CENTER }, extent: { value: new THREE.Vector4(data.x, data.z, data.size, data.size) },
    };
    /** What the front yard's own ground needs to be drawn like the rest. */
    const { near } = data, summer = [0, 0, 0.15, 0.6, 0.9, 1, 1, 1, 0.85, 0.5, 0.15, 0][month], leaves = [0.9, 0.8, 0.6, 0.3, 0.1, 0, 0, 0, 0.1, 0.55, 1, 1][month];
    this.cover = { noise: { value: noise() }, paint: this.uniforms.paint, extent: this.uniforms.extent, coverAll: { value: null }, coverNear: { value: null }, nearBox: { value: new THREE.Vector4(near.x, near.z, near.w - 1, near.d - 1) }, season: { value: new THREE.Vector2(leaves, summer) }, fineness: { value: 1 } };
    Object.assign(this.uniforms, this.cover, { target: { value: new THREE.Vector3() } });
    const surface = (defines = {}) => new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader, fragmentShader, defines, transparent: true, premultipliedAlpha: true, side: defines.LEAF || defines.TREE ? THREE.DoubleSide : THREE.FrontSide, forceSinglePass: true }), material = surface({ LAND: 1 });
    const trees = this.scatter();
    this.uniforms.paint.value = this.paint(trees);
    this.cover.coverAll.value = this.covered(data.x, data.z, data.size, data.size, 512);
    this.cover.coverNear.value = this.covered(near.x, near.z, near.w - 1, near.d - 1, 2048);

    const land = new THREE.PlaneGeometry(data.size, data.size, data.n - 1, data.n - 1).rotateX(-Math.PI / 2).translate(data.x + data.size / 2, 0, data.z + data.size / 2);
    for (let i = 0; i < data.heights.length; i++) land.attributes.position.setY(i, data.heights[i]);
    for (const i of near.interior) land.attributes.position.setY(i, data.heights[i] - 2);
    land.computeVertexNormals();
    // the yard has faded out by REACH, so the ground's corners past it would never show
    const seen = (i) => Math.hypot(land.attributes.position.getX(i) - CENTER.x, land.attributes.position.getZ(i) - CENTER.y) < REACH, corners = land.index.array;
    land.setIndex(Array.from({ length: corners.length / 3 }, (_, i) => [...corners.slice(i * 3, i * 3 + 3)]).filter((t) => t.some(seen)).flat());
    const parts = [tint(land, null)];
    for (const b of data.buildings) parts.push(...this.neighbor(b));
    const ground = this.ground = new THREE.Mesh(mergeGeometries(parts), material);
    this.group.add(ground);

    this.stands = [];
    for (const t of trees) {
      const y = this.heightAt(t.x, t.z);
      t.stem = [t.x, y, t.z, t.h];
      t.matrix = new THREE.Matrix4().compose(new THREE.Vector3(t.x, y - 0.3, t.z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), t.turn), new THREE.Vector3(t.h * t.wide, t.h, t.h * t.wide));
    }
    const kinds = { leaves: surface({ LEAF: 1 }), wood: surface(), tree: surface({ TREE: 1, BARK: 1 }), canopy: surface({ TREE: 1, LEAF: 1 }) };
    this.roofMaterial = kinds.wood;
    for (const [kind, { bark, leaves }] of Object.entries(wood(month))) {
      const some = trees.filter((t) => t.kind === kind);
      for (const [geometry, drawn] of [[bark, kinds.tree], [leaves, kinds.canopy]]) if (geometry) {
        const mesh = new THREE.InstancedMesh(geometry, drawn, some.length);
        geometry.setAttribute("stem", new THREE.InstancedBufferAttribute(new Float32Array(4 * some.length), 4));
        mesh.frustumCulled = false; // `look` does it tree by tree
        geometry.computeBoundingBox();
        this.stands.push({ mesh, some: some.map(({ matrix, stem }) => ({ matrix, stem, box: geometry.boundingBox.clone().applyMatrix4(matrix) })) });
        this.group.add(mesh);
      }
    }
    this.planting = new Planting(front, month, (x, z) => this.heightAt(x, z), (kind) => kinds[kind], (x, z) => this.open(x, z));
    for (const mesh of this.planting.group.children) {
      if (mesh.material === kinds.tree && mesh.count > 1) {
        // A stand of oaks spans the lot. Keep its original sort center while `look` packs
        // only the trees in view into the draw. The shadow casters are separate geometry.
        mesh.computeBoundingSphere();
        mesh.frustumCulled = false;
        // A single box would fill the space below the branches. Bound consecutive runs
        // of triangles instead: the oak grows one limb at a time, trunk first.
        const { index, attributes: { position } } = mesh.geometry, point = new THREE.Vector3(), limbs = [];
        for (let start = 0; start < index.count; start += 3 * 512) {
          const box = new THREE.Box3();
          for (let i = start; i < Math.min(index.count, start + 3 * 512); i++) box.expandByPoint(point.fromBufferAttribute(position, index.getX(i)));
          limbs.push(box);
        }
        const some = Array.from({ length: mesh.count }, (_, i) => {
          const matrix = new THREE.Matrix4(), color = new THREE.Color();
          mesh.getMatrixAt(i, matrix);
          mesh.getColorAt(i, color);
          const stem = new THREE.Vector4().fromBufferAttribute(mesh.geometry.attributes.stem, i).toArray();
          return { matrix, color, stem, limbs: limbs.map((box) => box.clone().applyMatrix4(matrix)) };
        });
        this.stands.push({ mesh, some });
      } else if (mesh.isInstancedMesh) {
        // A hedge or crown is stationary. Its box is tighter than a sphere around a long row.
        mesh.computeBoundingBox();
        mesh.intersectsFrustum = (view) => view.intersectsBox(mesh.boundingBox);
      }
    }
    this.group.add(this.planting.group);
    // Only a direct render of this scene runs the callback. Each cube face needs its own trees.
    const cube = () => new THREE.WebGLCubeRenderTarget(128, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const target = cube();
    this.reflection = cube();
    this.eye = new THREE.CubeCamera(0.1, 600, target);
    this.eye.position.set(680 / 12, 7, 796 / 12);
    this.eye.coordinateSystem = THREE.WebGLCoordinateSystem;
    this.eye.updateCoordinateSystem();
    this.eye.updateMatrixWorld();
    const outside = this.eye.position.clone();
    outside.z += 1;
    this.group.onBeforeRender = (_, scene, face) => this.look(face, outside);
    this.probePass = { o: this.group, target, face: this.eye.children[0] };
  }

  /** The height of the ground a leaf can come to rest on, or nothing where the house or the porch stands. */
  open(x, z) {
    const inside = ([a, b, c, d]) => x > a / 12 && z > b / 12 && x < c / 12 && z < d / 12;
    return [[345, 0, 1200, 712], [345, 700, 612, 764], [604, 700, 752, 862], [740, 700, 1200, 792], [296, 30, 360, 214]].some(inside) ? undefined : this.heightAt(x, z) + (contains(this.front.drive, x * 12, z * 12) ? 0.06 : 0.02);
  }

  /** Draw only the trees in the camera's view. */
  look(camera, target) {
    this.uniforms.target.value.copy(target);
    camera.updateMatrixWorld();
    const view = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    for (const stand of this.stands) {
      const { mesh, some } = stand, { stem } = mesh.geometry.attributes, seen = some.filter((t) => t.limbs ? t.limbs.some((box) => view.intersectsBox(box)) : view.intersectsBox(t.box));
      if (seen.length === stand.seen?.length && seen.every((t, i) => t === stand.seen[i])) continue;
      stand.seen = seen;
      mesh.visible = seen.length > 0;
      mesh.count = seen.length;
      seen.forEach((t, i) => { mesh.setMatrixAt(i, t.matrix); stem.setXYZW(i, ...t.stem); if (t.color) mesh.setColorAt(i, t.color); });
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      mesh.instanceMatrix.needsUpdate = stem.needsUpdate = true;
    }
  }

  footprint({ uniforms: { maps, grid, dayLayer } }, fading) {
    Object.assign(this.uniforms, { maps, grid, dayLayer });
    // Fading surfaces still write depth. Give them solid ground to blend over.
    this.ground.renderOrder = fading ? -1 : 0.6;
  }

  /** Spread the six tree views across draws. Only publish a complete sky, with its mipmaps. */
  reflect(renderer, sky) {
    if (this.sky !== sky) { this.sky = sky; this.face = 0; }
    const { renderTarget, children } = this.eye;
    renderTarget.texture.mipmapsAutoUpdate = this.face === 5;
    renderer.setRenderTarget(renderTarget, this.face);
    renderer.render(this.group, children[this.face]);
    renderer.setRenderTarget(null);
    if (++this.face !== 6) return false;
    this.eye.renderTarget = this.reflection;
    this.reflection = renderTarget;
    return true;
  }

  heightAt(x, z) {
    const { data: d } = this, { near } = d;
    if (near.rects.some(([a, b, w, e]) => x >= a && z >= b && x <= a + w && z <= b + e)) { // foot by foot in front of the house
      const a = Math.min(near.w - 1.001, x - near.x), b = Math.min(near.d - 1.001, z - near.z), i = Math.floor(a), j = Math.floor(b), p = a - i, q = b - j, h = (u, v) => near.heights[v * near.w + u];
      return (h(i, j) * (1 - p) + h(i + 1, j) * p) * (1 - q) + (h(i, j + 1) * (1 - p) + h(i + 1, j + 1) * p) * q;
    }
    const a = Math.min(d.n - 1.001, Math.max(0, (x - d.x) / d.step)), b = Math.min(d.n - 1.001, Math.max(0, (z - d.z) / d.step));
    const i = Math.floor(a), j = Math.floor(b), p = a - i, q = b - j, h = (u, v) => d.heights[v * d.n + u];
    return (h(i, j) * (1 - p) + h(i + 1, j) * p) * (1 - q) + (h(i, j + 1) * (1 - p) + h(i + 1, j + 1) * p) * q;
  }

  /** The canopy hides individual trunks from the air, so these are illustrative; they cast no sun shadow. */
  scatter() {
    let s = 41;
    const random = () => (s = (s * 16807) % 2147483647) / 2147483647, { lot, roads, buildings, near } = this.data, trees = [];
    for (let tries = 0; trees.length < 250 && tries < 6000; tries++) {
      const x = 55 + (random() - 0.5) * 390, z = 42 + (random() - 0.5) * 390, own = contains(lot, x, z);
      const away = Math.hypot(Math.max(29 - x, 0, x - 82), Math.max(2 - z, 0, z - 66));
      if (away < 22 || (own && random() > 0.16) || (z > 60 && x > 0 && x < 110 && away < 34)) continue;
      if (roads.some((r) => fromLine(r.line, x, z) < r.width / 2 + 5) || buildings.some((b) => contains(b.points, x, z)) || near.rects.some(([a, b, w, d]) => x > a - 3 && z > b - 3 && x < a + w + 3 && z < b + d + 3) || this.front.trees.some((t) => Math.hypot(t.x / 12 - x, t.z / 12 - z) < 16)) continue;
      if (trees.some((t) => Math.hypot(t.x - x, t.z - z) < 9)) continue;
      trees.push({ x, z, kind: random() < 0.42 ? "pine" : "hardwood", h: (own ? 15 : 21) + random() * (own ? 7 : 15), wide: 0.85 + random() * 0.4, turn: random() * 6.28 });
    }
    return trees;
  }

  paint(trees) {
    const SIZE = 2048, canvas = Object.assign(document.createElement("canvas"), { width: SIZE, height: SIZE }), c = canvas.getContext("2d"), k = SIZE / this.data.size;
    c.fillStyle = "#59634a";
    c.fillRect(0, 0, SIZE, SIZE);
    c.setTransform(k, 0, 0, k, -this.data.x * k, -this.data.z * k);
    const path = (pts, close) => { c.beginPath(); pts.forEach(([x, z], i) => (i ? c.lineTo(x, z) : c.moveTo(x, z))); if (close) c.closePath(); };
    let s = 9;
    const random = () => (s = (s * 16807) % 2147483647) / 2147483647;
    path(this.data.lot, true);
    c.fillStyle = "#67784f";
    c.fill();
    for (let i = 0; i < 1600; i++) {
      const x = this.data.x + random() * this.data.size, z = this.data.z + random() * this.data.size, r = 4 + random() * 12, g = c.createRadialGradient(x, z, 0, x, z, r), tone = random() > 0.5 ? "34,42,24" : "172,164,112";
      g.addColorStop(0, `rgba(${tone},.10)`);
      g.addColorStop(1, `rgba(${tone},0)`);
      c.fillStyle = g;
      c.fillRect(x - r, z - r, r * 2, r * 2);
    }
    for (let i = 0; i < 60000; i++) {
      c.fillStyle = random() > 0.5 ? "rgba(30,38,20,.13)" : "rgba(186,182,128,.10)";
      c.fillRect(this.data.x + random() * this.data.size, this.data.z + random() * this.data.size, 0.35, 0.7);
    }
    for (const t of trees) {
      const g = c.createRadialGradient(t.x, t.z, 0, t.x, t.z, t.h * 0.3);
      g.addColorStop(0, "rgba(24,22,14,.5)");
      g.addColorStop(1, "rgba(24,22,14,0)");
      c.fillStyle = g;
      c.fillRect(t.x - 14, t.z - 14, 28, 28);
    }
    c.lineJoin = c.lineCap = "round";
    for (const [extra, color] of [[1.6, "#a5a7a3"], [0, "#5d6163"]]) for (const r of this.data.roads) {
      path(r.line);
      c.lineWidth = r.width + extra;
      c.strokeStyle = r.width < 12 ? "#94958f" : color;
      c.stroke();
    }
    path(this.data.lot, true);
    c.setLineDash([3, 2.5]);
    c.lineWidth = 0.35;
    c.strokeStyle = "rgba(235,240,235,.4)";
    c.stroke();
    const texture = new THREE.CanvasTexture(canvas);
    texture.flipY = false;
    texture.anisotropy = 4;
    return texture;
  }

  /** A picture of what covers the ground from x, z: red for leaves, green for mulch, blue for grass, and black where the painted land shows. */
  covered(x, z, wide, deep, size) {
    const canvas = Object.assign(document.createElement("canvas"), { width: size, height: Math.round((size * deep) / wide) }), c = canvas.getContext("2d"), k = size / wide, path = (pts, scale = 1) => { c.beginPath(); pts.forEach(([a, b], i) => (i ? c.lineTo(a * scale, b * scale) : c.moveTo(a * scale, b * scale))); };
    c.fillRect(0, 0, canvas.width, canvas.height);
    c.setTransform(k, 0, 0, k, -x * k, -z * k);
    c.fillStyle = "#f00";
    path(this.data.lot); c.closePath(); c.fill();
    for (const [a, b, w, d] of this.data.near.rects) c.fillRect(a - 0.01, b - 0.01, w + 0.02, d + 0.02);
    for (const [list, color] of [[this.front.lawn, "#00f"], [this.front.mulch, "#6a0"]]) for (const p of list) { path(p, FT); c.closePath(); c.fillStyle = color; c.fill(); }
    c.strokeStyle = "#000"; c.lineJoin = c.lineCap = "round";
    for (const r of this.data.roads) if (r.width > 12) { path(r.line); c.lineWidth = r.width + 1.6; c.stroke(); }
    const texture = new THREE.CanvasTexture(canvas);
    texture.flipY = false;
    texture.anisotropy = 4;
    return texture;
  }

  neighbor({ points, base, top }) {
    const eave = top + 17, ring = points.map(([x, z]) => new THREE.Vector2(x, -z));
    const cx = points.reduce((a, p) => a + p[0], 0) / points.length, cz = points.reduce((a, p) => a + p[1], 0) / points.length;
    const body = new THREE.ExtrudeGeometry(new THREE.Shape(ring), { depth: eave - base + 2, bevelEnabled: false }).rotateX(-Math.PI / 2).translate(0, base - 2, 0);
    const position = [], ridge = eave + 8, inner = points.map(([x, z]) => [cx + (x - cx) * 0.35, cz + (z - cz) * 0.35]), up = THREE.ShapeUtils.isClockWise(ring);
    points.forEach(([ax, az], i) => {
      const j = (i + 1) % points.length, [bx, bz] = points[j], [px, pz] = inner[i], [qx, qz] = inner[j];
      const quad = [[ax, eave, az], [bx, eave, bz], [qx, ridge, qz], [ax, eave, az], [qx, ridge, qz], [px, ridge, pz]];
      position.push(...(up ? quad.reverse() : quad).flat());
    });
    const roof = new THREE.BufferGeometry();
    roof.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    roof.computeVertexNormals();
    const cap = new THREE.ShapeGeometry(new THREE.Shape(inner.map(([x, z]) => new THREE.Vector2(x, -z)))).rotateX(-Math.PI / 2).translate(0, ridge, 0);
    return [tint(body, 0x8f948f), tint(roof, 0x565b5e), tint(cap, 0x565b5e)];
  }
}
