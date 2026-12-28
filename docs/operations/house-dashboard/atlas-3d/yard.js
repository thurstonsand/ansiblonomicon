import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { SUNLIGHT } from "./house.js";

const vertexShader = `
attribute vec3 color; varying vec3 vColor, vWorld, vN; varying float vPainted;
void main() {
  vec4 p = vec4(position, 1.0); vec3 n = normal;
  #ifdef USE_INSTANCING
    p = instanceMatrix * p; n = mat3(instanceMatrix) * n;
  #endif
  vColor = color; vN = n; vPainted = step(color.r, -0.5);
  p = modelMatrix * p; vWorld = p.xyz; gl_Position = projectionMatrix * viewMatrix * p;
}`;
const fragmentShader = `
precision highp float; precision highp sampler2DArray; precision highp sampler2DShadow;
${SUNLIGHT}
uniform sampler2D paint; uniform sampler2DArray maps; uniform vec4 grid; uniform float dayLayer, opacity, dim, reach; uniform vec2 center; uniform vec4 extent;
varying vec3 vColor, vWorld, vN; varying float vPainted;
void main() {
  vec3 n = normalize(vN), albedo = vColor; float ao = 1.0;
  if (vPainted > 0.5) {
    vec2 uv = (vWorld.xz - grid.xy) / grid.zw;
    if (uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0) {
      if (texture(maps, vec3(uv, dayLayer)).r < 0.9) discard;
      ao = mix(0.45, 1.0, texture(maps, vec3(uv, 0.0)).r);
    }
    albedo = pow(texture(paint, (vWorld.xz - extent.xy) / extent.zw).rgb, vec3(2.2));
  }
  float lying = snow * smoothstep(0.35, 0.75, n.y);
  albedo = mix(albedo * (1.0 - 0.38 * wet * step(0.5, n.y)), vec3(0.86, 0.9, 0.95), lying);
  vec3 lit = skyColor * (0.7 + 0.3 * n.y) * ao + sunColor * max(dot(n, sunDir), 0.0) * sunlight(vWorld, n);
  vec3 c = 1.0 - exp(-albedo * lit * dim * 1.35);
  float d = length(vWorld.xz - center);
  float a = opacity * (1.0 - smoothstep(reach * 0.62, reach, d)); gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)) * a, a);
}`;

/** How far from the house the yard shows, in feet, and the point it is measured from. */
export const REACH = 205;
const CENTER = new THREE.Vector2(55, 42);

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
  constructor(data, month) {
    this.data = data;
    this.group = new THREE.Group();
    this.uniforms = {
      paint: { value: null }, opacity: { value: 1 }, dim: { value: 1 }, reach: { value: REACH }, center: { value: CENTER }, extent: { value: new THREE.Vector4(data.x, data.z, data.size, data.size) },
    };
    const material = new THREE.ShaderMaterial({ uniforms: this.uniforms, vertexShader, fragmentShader, transparent: true, premultipliedAlpha: true });
    const trees = this.scatter();
    this.uniforms.paint.value = this.paint(trees);

    const land = new THREE.PlaneGeometry(data.size, data.size, data.n - 1, data.n - 1).rotateX(-Math.PI / 2).translate(data.x + data.size / 2, 0, data.z + data.size / 2);
    for (let i = 0; i < data.heights.length; i++) land.attributes.position.setY(i, data.heights[i]);
    land.computeVertexNormals();
    // the yard has faded out by REACH, so the ground's corners past it would never show
    const seen = (i) => Math.hypot(land.attributes.position.getX(i) - CENTER.x, land.attributes.position.getZ(i) - CENTER.y) < REACH, corners = land.index.array;
    land.setIndex(Array.from({ length: corners.length / 3 }, (_, i) => [...corners.slice(i * 3, i * 3 + 3)]).filter((t) => t.some(seen)).flat());
    const parts = [tint(land, null)];
    for (const b of data.buildings) parts.push(...this.neighbor(b));
    const porch = new THREE.Shape(data.porch.map(([x, z]) => new THREE.Vector2(x, -z)));
    parts.push(tint(new THREE.ExtrudeGeometry(porch, { depth: 1.6, bevelEnabled: false }).rotateX(-Math.PI / 2).translate(0, -1.9, 0), 0x8f7355));
    this.group.add(new THREE.Mesh(mergeGeometries(parts), material));

    const winter = month < 2 || month > 10, leaf = month === 9 || month === 10 ? 0x8a5a2c : 0x3f5c35;
    const pine = mergeGeometries([tint(new THREE.CylinderGeometry(0.02, 0.03, 0.5, 5, 1, true).translate(0, 0.25, 0), 0x4b3a2e), ...[[0.2, 0.3, 0.42], [0.16, 0.5, 0.36], [0.1, 0.72, 0.3]].map(([r, y, h]) => tint(new THREE.ConeGeometry(r, h, 7, 1, true).translate(0, y + h / 2 - 0.1, 0), 0x2f4a38))]);
    const limbs = [tint(new THREE.CylinderGeometry(0.012, 0.028, 0.6, 5, 1, true).translate(0, 0.3, 0), 0x5b5049)];
    if (winter) for (let i = 0; i < 11; i++) limbs.push(tint(new THREE.ConeGeometry(0.009, 0.42, 3, 1, true).translate(0, 0.21, 0).rotateZ(0.35 + (i % 3) * 0.22).rotateY(i * 2.4).translate(0, 0.34 + i * 0.035, 0), 0x6a5e55));
    else limbs.push(tint(new THREE.IcosahedronGeometry(0.27, 1).translate(0, 0.66, 0), leaf), tint(new THREE.IcosahedronGeometry(0.2, 1).translate(0.16, 0.52, 0.06), leaf));
    for (const [kind, geometry] of [["pine", pine], ["hardwood", mergeGeometries(limbs)]]) {
      const some = trees.filter((t) => t.kind === kind), mesh = new THREE.InstancedMesh(geometry, material, some.length);
      some.forEach((t, i) => mesh.setMatrixAt(i, new THREE.Matrix4().compose(new THREE.Vector3(t.x, this.heightAt(t.x, t.z) - 0.3, t.z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), t.turn), new THREE.Vector3(t.h * t.wide, t.h, t.h * t.wide))));
      mesh.frustumCulled = false;
      this.group.add(mesh);
    }
  }

  /** Gives it the sky and the main floor, whose map says where the house stands. */
  join({ uniforms: { maps, grid, dayLayer } }, shared) { Object.assign(this.uniforms, shared, { maps, grid, dayLayer }); }

  heightAt(x, z) {
    const { data: d } = this, a = Math.min(d.n - 1.001, Math.max(0, (x - d.x) / d.step)), b = Math.min(d.n - 1.001, Math.max(0, (z - d.z) / d.step));
    const i = Math.floor(a), j = Math.floor(b), p = a - i, q = b - j, h = (u, v) => d.heights[v * d.n + u];
    return (h(i, j) * (1 - p) + h(i + 1, j) * p) * (1 - q) + (h(i, j + 1) * (1 - p) + h(i + 1, j + 1) * p) * q;
  }

  /** The canopy hides individual trunks from the air, so these are illustrative; they cast no sun shadow. */
  scatter() {
    let s = 41;
    const random = () => (s = (s * 16807) % 2147483647) / 2147483647, { lot, roads, buildings, paved } = this.data, trees = [];
    for (let tries = 0; trees.length < 250 && tries < 6000; tries++) {
      const x = 55 + (random() - 0.5) * 390, z = 42 + (random() - 0.5) * 390, own = contains(lot, x, z);
      const away = Math.hypot(Math.max(29 - x, 0, x - 82), Math.max(2 - z, 0, z - 66));
      if (away < 22 || (own && random() > 0.16) || (z > 60 && x > 0 && x < 110 && away < 34)) continue;
      if (roads.some((r) => fromLine(r.line, x, z) < r.width / 2 + 5) || buildings.some((b) => contains(b.points, x, z)) || paved.some((p) => contains(p, x, z) || fromLine(p, x, z) < 4)) continue;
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
    c.fillStyle = "#a9aaa4";
    for (const p of this.data.paved) { path(p, true); c.fill(); }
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
