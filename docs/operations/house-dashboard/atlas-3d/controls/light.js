import { paint } from "../motion.js";

const SOURCES = 96, PANES = 24;
// Light is worked out in tiles, each counting only what can reach it: past REACH a source has faded to nothing, except inside its own pane.
const TILE = 128, REACH = 160, ELSEWHERE = 63;
/** How high a source floats above the frosted panel, in pixels. It sets how far light reaches before inverse-square falloff takes over. */
export const LIFT = 16;

const vertex = `#version 300 es
in vec2 at; void main() { gl_Position = vec4(at, 0.0, 1.0); }`;
const fragment = `#version 300 es
precision highp float;
uniform vec2 size; uniform float dpr, day; uniform int sources, panes;
uniform vec4 box[${SOURCES}], glow[${SOURCES}], pane[${PANES}]; uniform float corner[${PANES}];
out vec4 color;
float edge(vec2 p, vec4 b, float r) { vec2 q = abs(p - b.xy) - b.zw + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
vec2 facing(vec2 p, vec4 b, float r) { vec2 q = abs(p - b.xy) - b.zw + r, s = sign(p - b.xy); return q.x > 0.0 && q.y > 0.0 ? s * normalize(q) : q.x > q.y ? vec2(s.x, 0.0) : vec2(0.0, s.y); }
float line(float d, float at, float width) { d = (d - at) / width; return exp(-d * d); }
void main() {
  vec2 p = vec2(gl_FragCoord.x, size.y - gl_FragCoord.y) / dpr;
  int mine = 0; float d = 1e4;
  for (int i = 1; i < panes; i++) { float e = edge(p, pane[i], corner[i]); if (e < d) { d = e; mine = i; } }
  float outer = edge(p, pane[0], corner[0]);
  vec2 n = facing(p, pane[mine], corner[mine]), rim = facing(p, pane[0], corner[0]);
  vec3 floor_ = vec3(0.0), arriving = vec3(0.0), leaving = vec3(0.0), escaping = vec3(0.0);
  for (int i = 0; i < sources; i++) {
    // each source is a strip of light: these are exact integrals along its width, so strips laid end to end glow as one
    vec2 c_ = box[i].xy - p; float half_ = max(box[i].z, 0.5), u0 = c_.x - half_, u1 = c_.x + half_, wide = 2.0 * half_;
    float dy = sign(c_.y) * max(abs(c_.y) - box[i].w, 0.0), gone = max(abs(c_.x) - half_, 0.0);
    bool trapped = int(glow[i].w) == mine && d < 0.0;
    float distance2 = dy * dy + gone * gone;
    if (!trapped && distance2 >= ${(REACH ** 2).toFixed(1)}) continue;
    float lift = fract(glow[i].w) * 64.0, D = sqrt(dy * dy + lift * lift);
    float s0 = max(length(vec2(u0, dy)), 0.001), s1 = max(length(vec2(u1, dy)), 0.001), a0 = lift * u0 / (D * s0), a1 = lift * u1 / (D * s1);
    float open = lift * lift / D * atan(D * wide, D * D + u0 * u1) / wide;
    vec2 flow = lift / wide * vec2(atan(lift * (s1 - s0), lift * lift + s0 * s1), dy / D * atan(a1 - a0, 1.0 + a0 * a1));
    float onto = lift * lift * lift / (D * D) * (u1 / length(vec2(u1, D)) - u0 / length(vec2(u0, D))) / wide;
    float fade = max(0.0, 1.0 - distance2 / ${(REACH ** 2).toFixed(1)});
    fade *= fade;
    escaping += glow[i].rgb * max(-dot(rim, flow), 0.0) * fade;
    if (trapped) {
      // a source inside this pane lights it sideways: glass traps the light, so it thins with distance and not its square
      float reach = lift + abs(dy), away = length(vec2(gone, dy));
      float e = max(open, 0.55 * lift * (sign(u1) * log(1.0 + abs(u1) / reach) - sign(u0) * log(1.0 + abs(u0) / reach)) / wide * exp(-away / 150.0));
      flow *= e / open; onto = e;
    } else { flow *= fade; onto *= fade; }
    floor_ += glow[i].rgb * onto;
    arriving += glow[i].rgb * max(dot(n, flow), 0.0);
    leaving += glow[i].rgb * max(-dot(n, flow), 0.0);
  }
  bool in_ = d < 0.0;
  // frosted panel scatters what lands on it; a clear pane scatters less and keeps the rest for its edges
  vec3 c = floor_ * (in_ ? 0.34 : 0.42);
  // near edge: the polished bevel mirrors the source. far edge: light carried through the pane comes out, then pools just past it
  float bevel = clamp(1.0 + d / 4.0, 0.0, 1.0);
  float fresnel = 0.04 + 0.96 * pow(1.0 - sqrt(1.0 - bevel * bevel), 5.0);
  c += (arriving + leaving) * fresnel * 0.76 * line(d, 0.0, 0.61);
  c += arriving * (2.6 * line(d, -0.92, 0.77) + 0.25 * line(d, -3.5, 2.5));
  c += leaving * (1.8 * line(d, -1.0, 0.86) + 0.58 * line(d, -3.5, 3.2) + (in_ ? 0.0 : 0.50 * exp(-d / 5.5)));
  c += escaping * (1.7 * line(outer, -1.0, 0.9) + 0.4 * line(outer, -4.0, 3.5));
  c = pow(1.0 - exp(-c * mix(1.0, 1.8, day)), vec3(1.0 / 1.9));
  float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5, a = max(c.r, max(c.g, c.b));
  color = clamp(vec4(c, a) + grain / 255.0 * step(0.004, a), 0.0, 1.0);
}`;

const canvas = document.createElement("canvas");
let gl, at;
function prepare() {
  gl = canvas.getContext("webgl2", { alpha: true, antialias: false, depth: false });
  if (!gl) return;
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) { const s = gl.createShader(type); gl.shaderSource(s, source); gl.compileShader(s); gl.attachShader(program, s); }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(program) + gl.getAttachedShaders(program).map((s) => gl.getShaderInfoLog(s)).join());
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(gl.getAttribLocation(program, "at"), 2, gl.FLOAT, false, 0, 0);
  at = Object.fromEntries(["size", "dpr", "day", "sources", "panes", "box", "glow", "pane", "corner"].map((n) => [n, gl.getUniformLocation(program, n)]));
}
/** Lights one tile of the panel, from `x, y` to `x2, y2`. */
function tile(x, y, x2, y2, all, glass, dpr, H) {
  const gap = (l, t, r, b) => Math.hypot(Math.max(0, l - x2, x - r), Math.max(0, t - y2, y - b)), close = glass.map((g, i) => (i && gap(g.x, g.y, g.x + g.w, g.y + g.h) < 16 ? i : 0)).filter(Boolean), panes = [glass[0], ...close.map((i) => glass[i])];
  let lit = all.map((s) => ({ s, home: close.indexOf(s.home) + 1, away: gap(s.x - (s.w ?? 0), s.y - (s.h ?? 0), s.x + (s.w ?? 0), s.y + (s.h ?? 0)) })).filter(({ home, away }) => home || away < REACH);
  if (!lit.length) return;
  if (panes.length > PANES) throw new Error(`${panes.length} panes in one place`);
  if (lit.length > SOURCES) lit = lit.sort((a, b) => a.away - b.away).slice(0, SOURCES);
  const left = Math.round(x * dpr), top = Math.round(y * dpr), right = Math.round(x2 * dpr), bottom = Math.round(y2 * dpr);
  gl.scissor(left, H - bottom, right - left, bottom - top);
  gl.uniform1i(at.sources, lit.length);
  gl.uniform1i(at.panes, panes.length);
  gl.uniform4fv(at.pane, panes.flatMap((g) => [g.x + g.w / 2, g.y + g.h / 2, g.w / 2, g.h / 2]));
  gl.uniform1fv(at.corner, panes.map((g) => g.r));
  gl.uniform4fv(at.box, lit.flatMap(({ s }) => [s.x, s.y, s.w ?? 0, s.h ?? 0]));
  gl.uniform4fv(at.glow, lit.flatMap(({ s, home }) => [...s.rgb.map((v) => (v / 255) ** 2.2 * s.power), (home || ELSEWHERE) + (s.lift ?? LIFT) / 64]));
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
let current, previous;
export function indicator(home, x, y, w, h, rgb, intensity) {
  return { home, x: x + w / 2, y: y + h / 2, w: w / 2, h: h / 2, rgb, power: 1.5 * intensity, lift: 22 };
}
/** The filled glass and the hotter line at its leading edge. */
export function litBar(home, { x, y, w, h }, at, press, pieces, color) {
  const length = at * w, piece = length / pieces, on = Math.min(1, at * 100 / 3);
  if (on < 0.01) return [];
  const body = Array.from({ length: pieces }, (_, i) => ({ x: x + (i + 0.5) * piece, y: y + h / 2, w: piece / 2, h: h / 2, rgb: color(at * (i + 0.5) / pieces), power: on * (0.22 + 0.8 * at) * (1 + 0.35 * press) * share(piece), home }));
  return [...body, { x: x + Math.max(2, length - 7), y: y + h / 2, w: 1.5, h: h * 0.3, rgb: color(at).map((v) => v * 0.8 + 51), power: on * (0.12 + 1.6 * press), lift: LIFT * 1.4, home }];
}
export const redraw = () => current?.draw();
function watchDensity() {
  matchMedia(`(resolution: ${devicePixelRatio}dppx)`).addEventListener("change", () => {
    watchDensity();
    redraw();
  }, { once: true });
}
watchDensity();
canvas.className = "light";
canvas.addEventListener("webglcontextlost", (e) => e.preventDefault());
canvas.addEventListener("webglcontextrestored", () => { previous = undefined; prepare(); paint(redraw); });
new MutationObserver(() => paint(redraw)).observe(document.documentElement, { attributeFilter: ["data-theme"] });

/** The light inside one open panel. */
export function lighting(host, dayMode = () => document.documentElement.dataset.theme === "light") {
  if (!gl) prepare();
  if (!gl) return;
  const panel = host.parentElement, panes = [], sources = [], boxes = new Map();
  /** Where an element rests in the panel, ignoring any animation it is part of. */
  const place = (el) => {
    let b = boxes.get(el);
    if (!b) {
      let x = 0, y = 0;
      for (let e = el; e !== panel; e = e.offsetParent) { x += e.offsetLeft; y += e.offsetTop; }
      boxes.set(el, (b = { x, y, w: el.offsetWidth, h: el.offsetHeight, r: Math.min(el.offsetHeight / 2, parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0) }));
    }
    return b;
  };
  const self = {
    place,
    reset() { panes.length = sources.length = 0; boxes.clear(); self.shine(); },
    /** Adds an element, a measured rectangle or a moving disc. A source names its pane by the returned number. */
    glass: (it) => panes.push(it),
    /** Adds a function listing sources: `x, y` and half sizes `w, h` in panel pixels, `rgb` as shown, `power`, and `home`. */
    source: (list) => sources.push(list),
    shine: () => paint(redraw),
    draw() {
      if (current !== self) return;
      if (!host.isConnected) return void (current = undefined); // the panel moved on to another room or style
      if (!panel.clientWidth || !panel.clientHeight) return;
      const { x, y } = place(host), w = panel.clientWidth, h = Math.max(panel.clientHeight, y + place(host).h + parseFloat(getComputedStyle(panel).paddingBottom)), dpr = Math.min(2, devicePixelRatio), W = Math.round(w * dpr), H = Math.round(h * dpr);
      if (!w || gl.isContextLost()) return;
      if (canvas.width !== W || canvas.height !== H) {
        previous = undefined;
        Object.assign(canvas, { width: W, height: H });
        canvas.style.cssText = `left:${-x}px;top:${-y}px;width:${w}px;height:${h}px`;
      }
      if (canvas.style.left !== `${-x}px`) canvas.style.left = `${-x}px`;
      if (canvas.style.top !== `${-y}px`) canvas.style.top = `${-y}px`;
      const all = sources.flatMap((s) => s()).filter((s) => s.power > 0.004), glass = [{ x: 0, y: 0, w, h, r: parseFloat(getComputedStyle(panel).borderTopLeftRadius) }, ...panes.map((g) => { if (typeof g !== "function") return place(g); const box = g(), { x, y, r } = box; return "w" in box ? box : { x: x - r, y: y - r, w: 2 * r, h: 2 * r, r }; })];
      const day = dayMode(), signature = JSON.stringify([day, dpr, all, glass]);
      if (signature === previous) return;
      gl.viewport(0, 0, W, H);
      gl.uniform2f(at.size, W, H);
      gl.uniform1f(at.dpr, dpr);
      gl.uniform1f(at.day, day ? 1 : 0);
      gl.disable(gl.SCISSOR_TEST);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.SCISSOR_TEST);
      for (let y = 0; y < h; y += TILE) for (let x = 0; x < w; x += TILE) tile(x, y, Math.min(w, x + TILE), Math.min(h, y + TILE), all, glass, dpr, H);
      previous = signature;
    },
    /** Takes the light back from another panel that was open over this one. */
    claim() { current = self; canvas.width = 0; host.append(canvas); self.shine(); },
    release() { resize.disconnect(); if (current === self) { current = undefined; canvas.width = 0; canvas.remove(); } },
  };
  const resize = new ResizeObserver(() => { boxes.clear(); self.draw(); });
  resize.observe(host);
  canvas.style.cssText = "height:0";
  self.claim();
  return self;
}
/** Shares one long source among pieces `spacing` apart so that, together, they are as bright as a single one. */
export const share = (spacing, lift = LIFT) => 1 / Math.max(1, (Math.PI * lift) / spacing);
