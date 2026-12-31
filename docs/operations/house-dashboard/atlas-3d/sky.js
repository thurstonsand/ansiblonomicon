import * as THREE from "three";

const RAD = Math.PI / 180;
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const step = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** Sun elevation and azimuth in degrees, azimuth clockwise from true north. */
export function sunAt(ms, lat, lon) {
  const d = ms / 86400000 + 2440587.5 - 2451545;
  const g = (357.529 + 0.98560028 * d) * RAD, q = 280.459 + 0.98564736 * d;
  const l = (q + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * RAD, e = (23.439 - 0.00000036 * d) * RAD;
  const ra = Math.atan2(Math.cos(e) * Math.sin(l), Math.cos(l)), dec = Math.asin(Math.sin(e) * Math.sin(l));
  const hour = (((18.697374558 + 24.06570982441908 * d) % 24) * 15 + lon) * RAD - ra, p = lat * RAD;
  return {
    declination: dec / RAD, hour: ((hour / RAD + 540) % 360) - 180,
    elevation: Math.asin(Math.sin(p) * Math.sin(dec) + Math.cos(p) * Math.cos(dec) * Math.cos(hour)) / RAD,
    azimuth: (Math.atan2(-Math.sin(hour), Math.tan(dec) * Math.cos(p) - Math.sin(p) * Math.cos(hour)) / RAD + 360) % 360,
  };
}
/** Compass bearing to a unit vector in the house frame: +x points 3.6° west of north. */
export const bearing = (deg) => [Math.cos((deg + 3.6) * RAD), Math.sin((deg + 3.6) * RAD)];
/** Lit share of the moon, 0 to 1. */
export const moonAt = (ms) => (1 - Math.cos((((ms - 947182440000) / 86400000 / 29.530588) % 1) * 2 * Math.PI)) / 2;

export const CONDITIONS = {
  rainy: { rain: 0.55 }, pouring: { rain: 1 }, "lightning-rainy": { rain: 0.9, flash: 1 }, lightning: { flash: 1 }, hail: { rain: 0.6 },
  snowy: { snow: 1 }, "snowy-rainy": { snow: 0.5, rain: 0.35 }, fog: { fog: 1 },
};

// Clear sky at 52°, 9° and 3° above the horizon. Single scattering sampled
// offline with Three Geospatial's Earth parameters, 37° off the solar bearing.
const CLEAR = [
  [0, [68, 63, 72], [142, 121, 101], [179, 132, 63]],
  [3, [85, 93, 107], [171, 170, 153], [209, 189, 122]],
  [8, [96, 117, 142], [186, 201, 201], [222, 222, 193]],
  [16, [105, 134, 168], [192, 215, 225], [226, 234, 225]],
  [32, [118, 151, 189], [191, 219, 234], [224, 236, 236]],
  [62, [134, 165, 203], [176, 210, 229], [210, 228, 232]],
];

/** Everything the scene needs to know about the sky, from where the sun is and what the weather reports. */
export function sky(ms, { lat, lon }, { condition, cloud, temperature, dewPoint, humidity }, lastRain) {
  const { elevation, azimuth, declination, hour } = sunAt(ms, lat, lon), { rain = 0, snow = 0, fog = 0, flash = 0 } = CONDITIONS[condition] || {};
  const c = Math.max(cloud / 100, rain ? 0.85 : 0, snow ? 0.8 : 0, fog ? 0.9 : 0);
  const day = step(-7, 14, elevation), dusk = step(-9, -1, elevation) * (1 - step(3, 14, elevation)) * (1 - 0.75 * c);
  const night = [0.035, 0.05, 0.085].map((v) => v * (0.8 + 0.7 * moonAt(ms) * (1 - c)));
  let ambient = mix(night, mix([0.44, 0.54, 0.7], [0.5, 0.53, 0.57], c), day * (1 - 0.35 * rain));
  ambient = mix(ambient, [0.36, 0.25, 0.33], dusk * 0.5);
  const direct = step(-0.8, 9, elevation) * (1 - 0.95 * c ** 1.6) * 1.75;
  const warm = mix([1, 0.5, 0.2], [1, 0.93, 0.8], step(0, 28, elevation));
  let high = mix([10, 14, 22], mix([176, 205, 226], [186, 194, 200], c), day), low = mix([17, 22, 32], mix([226, 236, 241], [212, 217, 220], c), day);
  high = mix(high, [92, 84, 122], dusk * 0.6);
  low = mix(low, [214, 142, 112], dusk * 0.6);
  const clear = step(-5, 1, elevation) * (1 - c);
  let middle = mix(high, low, 0.32);
  if (clear > 0) {
    const angle = Math.min(62, Math.max(0, elevation));
    const i = CLEAR.findIndex(([e], j) => j > 0 && e >= angle), a = CLEAR[i - 1], b = CLEAR[i];
    const t = (angle - a[0]) / (b[0] - a[0]);
    high = mix(high, mix(a[1], b[1], t), clear);
    middle = mix(middle, mix(a[2], b[2], t), clear);
    low = mix(low, mix(a[3], b[3], t), clear);
  }
  const [x, z] = bearing(azimuth), h = Math.cos(elevation * RAD);
  const light = rain || snow || fog || flash ? 0 : step(0, 12, elevation);
  const minutes = lastRain == null ? Infinity : (ms - lastRain) / 60000;
  const drying = minutes >= 0 ? light * (1 - step(0, 60, minutes)) : 0;
  const cloudBreaks = condition === "partlycloudy" ? step(0, 0.3, c) * (1 - step(0.7, 1, c)) * light * (1 - drying) : 0;
  const backlight = dewPoint > 60 ? light * step(60, 70, dewPoint) * (1 - step(0.2, 0.8, c)) * (1 - drying) : 0;
  // A seasonal cue, not a pollen count. Spring rain washes it off the paving.
  const month = new Date(ms).getMonth();
  const pollen = (month === 2 || month === 3) && minutes >= 360 && humidity != null && humidity < 60 && temperature > 65 ? light * step(65, 75, temperature) : 0;
  return { elevation, azimuth, declination, hour, day, dusk, cloud: c, rain, snow, fog, flash, backlight, cloudBreaks, drying, pollen, ambient, sun: warm.map((v) => v * direct), direction: new THREE.Vector3(x * h, Math.sin(elevation * RAD), z * h), high, middle, low, clear };
}

/** Rain and snow over the yard. Drops that would land on the house are never made, so cut-open rooms stay dry. */
export class Weather {
  constructor(heightAt, covered) {
    const COUNT = 1500, TOP = 48;
    const land = new Float32Array(COUNT * 6), seed = new Float32Array(COUNT * 4), dots = new Float32Array(COUNT * 3), dotSeed = new Float32Array(COUNT * 2);
    let s = 7;
    const random = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < COUNT; i++) {
      let x, z;
      do { x = 55 + (random() - 0.5) * 210; z = 42 + (random() - 0.5) * 190; } while (covered(x, z));
      const y = heightAt(x, z), phase = random();
      land.set([x, y, z, x, y, z], i * 6);
      seed.set([phase, 0, phase, 1], i * 4);
      dots.set([x, y + 0.15, z], i * 3);
      dotSeed.set([phase, i / COUNT], i * 2);
    }
    this.uniforms = { time: { value: 0 }, wind: { value: new THREE.Vector2() }, amount: { value: 0 }, light: { value: new THREE.Vector3(1, 1, 1) }, scale: { value: 1 } };
    const drops = new THREE.BufferGeometry();
    drops.setAttribute("position", new THREE.BufferAttribute(land, 3));
    drops.setAttribute("seed", new THREE.BufferAttribute(seed, 2));
    this.rain = new THREE.LineSegments(drops, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: this.uniforms,
      vertexShader: `uniform float time, amount; uniform vec2 wind; attribute vec2 seed; varying float a;
        void main() { float n = fract(seed.x * 57.31); float t = fract(time * 0.95 + seed.x); float up = (1.0 - t) * ${TOP}.0 + seed.y * 2.6;
          vec3 p = position + vec3(-wind.x / 50.0 * up, up, -wind.y / 50.0 * up); a = n < amount ? 0.5 - 0.38 * seed.y : 0.0;
          gl_Position = a > 0.0 ? projectionMatrix * viewMatrix * vec4(p, 1.0) : vec4(2.0, 2.0, 2.0, 1.0); }`,
      fragmentShader: "uniform vec3 light; varying float a; void main() { gl_FragColor = vec4(light, a); }",
    }));
    const points = new THREE.BufferGeometry();
    points.setAttribute("position", new THREE.BufferAttribute(dots, 3));
    points.setAttribute("seed", new THREE.BufferAttribute(dotSeed, 2));
    const round = "vec2 q = gl_PointCoord - 0.5; float r = length(q) * 2.0; if (r > 1.0) discard;";
    this.splash = new THREE.Points(points, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: this.uniforms,
      vertexShader: `uniform float time, amount, scale; attribute vec2 seed; varying float a;
        void main() { float n = fract(seed.x * 57.31); float t = fract(time * 0.95 + seed.x) * 5.0; a = n < amount && t < 1.0 ? 1.0 - t : 0.0;
          vec4 v = viewMatrix * vec4(position, 1.0); gl_Position = a > 0.0 ? projectionMatrix * v : vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = max(2.0, (0.16 + t * 0.6) * scale / -v.z); }`,
      fragmentShader: `uniform vec3 light; varying float a; void main() {
        vec2 q = gl_PointCoord - 0.5;
        q.y /= max(0.22, abs(viewMatrix[1].z));
        float r = length(q) * 2.0;
        if (r > 1.0) discard;
        gl_FragColor = vec4(light, a * 0.55 * smoothstep(0.35, 0.85, r)); }`,
    }));
    this.flakes = { ...this.uniforms, amount: { value: 0 } };
    this.snow = new THREE.Points(points, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, uniforms: this.flakes,
      vertexShader: `uniform float time, amount, scale; uniform vec2 wind; attribute vec2 seed; varying float a;
        void main() { float t = fract(time * 0.085 + seed.x); float up = (1.0 - t) * ${TOP}.0; vec3 p = position + vec3(-wind.x / 14.0 * up, up, -wind.y / 14.0 * up);
          p.xz += sin(time * vec2(1.1, 0.8) + seed.x * 90.0) * 0.9 * min(1.0, up * 0.2); a = seed.y < amount ? min(1.0, (1.0 - t) * 12.0) : 0.0;
          vec4 v = viewMatrix * vec4(p, 1.0); gl_Position = projectionMatrix * v; gl_PointSize = max(2.0, (0.35 + 0.3 * fract(seed.x * 31.0)) * scale / -v.z); }`,
      fragmentShader: `uniform vec3 light; varying float a; void main() { ${round} gl_FragColor = vec4(light, a * 0.9 * (1.0 - r * r)); }`,
    }));
    this.group = new THREE.Group();
    this.group.add(this.rain, this.splash, this.snow);
    for (const m of this.group.children) { m.frustumCulled = false; m.renderOrder = 5; }
  }
}
