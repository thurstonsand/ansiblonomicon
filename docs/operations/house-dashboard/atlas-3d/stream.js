// How the house reaches the graphics card: files are fetched as they are wanted, unpacked beside the page, and handed over a slice per frame so nothing on screen waits for them.
import * as THREE from "three";
import { note, timed } from "./meter.js";

const FOLDER = "packed/";
/* global UNPACK: build.sh puts in the name of the worker's script */
let renderer, gl, told, awaited = 0;

/** Whether anything the current view asked for is still on its way. */
export const streaming = () => awaited > 0 || jobs.length > 0;
/** Counts a promise as something the view is waiting for. */
export const expected = (promise) => { awaited++; const done = () => { awaited--; told(); }; promise.then(done, done); return promise; };

const pause = (ms) => new Promise((done) => setTimeout(done, ms));
/** A phone drops its connection whenever it wakes or changes networks, so a file that did not come through is asked for again, for about 15 seconds. */
export const fetched = async (name, as, { signal, priority = "auto" } = {}, tries = 15) => {
  try {
    const r = window.atlasHost ? await window.atlasHost.media(name, { signal, priority }) : await fetch(FOLDER + name, { signal, priority });
    if (r.ok) return await r[as]();
    throw new Error(`${name}: ${r.status}`);
  } catch (error) { if (error?.name !== "TypeError" || tries === 1) throw error; note("retry", { name, left: tries }); }
  if (tries < 15) await pause(1000); // a connection that had just closed is no reason to wait
  return fetched(name, as, { signal, priority }, tries - 1);
};
/** Leaves a file in the browser's cache for when it is wanted. */
export const stash = (name, signal) => fetched(name, "arrayBuffer", { signal, priority: "low" }, 1);

/** URL loaders can't send HA's authorization header or cancel a superseded request. */
export async function loadAsset(loader, name, options) {
  if (!window.atlasHost && !options) return loader.loadAsync(FOLDER + name);
  const blob = await fetched(name, "blob", options);
  options?.signal.throwIfAborted();
  const url = URL.createObjectURL(blob);
  try { return await loader.loadAsync(url); } finally { URL.revokeObjectURL(url); }
}

// ---- unpacking
const answers = new Map();
let helpers, asked = 0;
/** Says where to put it all, and what to call whenever something has arrived. Call it before anything here is loaded. */
export function attach(to, arrived) {
  told = arrived; renderer = to; gl = to.getContext();
  helpers = Array.from({ length: 3 }, () => {
    const worker = new Worker(UNPACK, { type: "module" }), helper = { worker, busy: 0 };
    worker.onmessage = ({ data: { id, result, error } }) => { helper.busy--; const [resolve, reject] = answers.get(id); answers.delete(id); if (error) reject(error); else resolve(result); };
    worker.onerror = (e) => { throw new Error(`${UNPACK}: ${e.message}`); };
    return helper;
  });
}
async function unpacked(kind, name, options) {
  const buffer = await fetched(name, "arrayBuffer", options);
  options?.signal?.throwIfAborted();
  const result = await offload(kind, buffer, [buffer]);
  options?.signal?.throwIfAborted();
  return result;
}
export function offload(kind, input, transfer) {
  const id = ++asked, helper = helpers.reduce((a, b) => (b.busy < a.busy ? b : a));
  helper.busy++;
  return new Promise((resolve, reject) => { answers.set(id, [resolve, reject]); helper.worker.postMessage({ id, kind, input }, transfer); });
}

/** What a mesh takes on the graphics card, in bytes. */
export const weigh = (g) => [g.index, ...Object.values(g.attributes)].reduce((sum, a) => sum + (a ? (a.array?.byteLength ?? a.count * a.itemSize * a.elementSize) : 0), 0);
/** Lets a mesh go, also one that was never drawn, which three knows nothing of. */
export function dropMesh(g) { g.dispose(); for (const a of [g.index, ...Object.values(g.attributes)]) if (a?.buffer) gl.deleteBuffer(a.buffer); }
const typeOf = (data) => ({ Float32Array: gl.FLOAT, Float16Array: gl.HALF_FLOAT, Uint32Array: gl.UNSIGNED_INT, Uint16Array: gl.UNSIGNED_SHORT, Int16Array: gl.SHORT, Uint8Array: gl.UNSIGNED_BYTE })[data.constructor.name];
/** Hands over meshes one list of numbers at a time, instead of all of them in the frame that first draws them. */
function* seat(meshes) {
  const put = (a, target) => {
    const buffer = gl.createBuffer();
    gl.bindVertexArray(null); // or whatever was drawn last would take this for its own
    gl.bindBuffer(target, buffer);
    gl.bufferData(target, a.array, gl.STATIC_DRAW);
    return new THREE.GLBufferAttribute(buffer, typeOf(a.array), a.itemSize, a.array.BYTES_PER_ELEMENT, a.count, a.normalized);
  };
  for (const g of meshes) {
    if (!g.index) continue;
    g.setIndex(put(g.index, gl.ELEMENT_ARRAY_BUFFER));
    for (const [name, a] of Object.entries(g.attributes)) { g.setAttribute(name, put(a, gl.ARRAY_BUFFER)); yield a.array.byteLength; }
  }
}
/** A packed mesh file's geometries by name. All but the kinds the page itself still reads go straight to the graphics card and leave the page's memory. */
export async function loadMesh(name, options) {
  const parts = await unpacked("mesh", name, options), made = {}, sent = [];
  for (const { name, paper, sphere, box, index, attributes } of parts) {
    const g = (made[name] = new THREE.BufferGeometry());
    if (!/^(loose|shade) /.test(name)) sent.push(g);
    if (!index) continue;
    g.setIndex(new THREE.BufferAttribute(index, 1));
    for (const { name, type, data, size } of attributes) g.setAttribute(name, new THREE.BufferAttribute(data, size, type !== "f32" && type !== "f16" && name !== "walls"));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(...sphere), sphere[3]);
    g.boundingBox = new THREE.Box3(...box.map((v) => new THREE.Vector3(...v)));
    g.userData = { paper };
  }
  await inSteps(seat(sent), options?.signal).catch((error) => { sent.forEach(dropMesh); throw error; });
  return made;
}

// ---- handing over, in slices
const jobs = [], SLICE = 1 << 21;
/** Milliseconds and bytes a frame may spend on it. Until the first picture is up nothing can stutter. `flying` says the camera is on its way somewhere, when nothing may be handed over that takes longer than a frame. */
export const pace = { ms: Infinity, bytes: Infinity, flying: () => false };
let pumping = false;
const pump = () => timed("upload", hand);
function hand() {
  pumping = false;
  const start = performance.now(), { ms, bytes } = pace; let sent = 0;
  while (performance.now() - start < ms && sent < bytes) {
    const i = jobs.findIndex((j) => !j.heavy || j.signal?.aborted || !pace.flying()), job = jobs[i], over = () => jobs.splice(i, 1);
    if (!job) break;
    if (job.signal?.aborted) { over(); job.steps.return(); job.reject(job.signal.reason); continue; }
    const { value, done } = job.steps.next();
    if (done) { over(); job.resolve(value); } else sent += value;
  }
  renderer.resetState();
  wake();
}
function wake() { if (jobs.length && !pumping) { pumping = true; if (pace.ms === Infinity) queueMicrotask(pump); else requestAnimationFrame(pump); } }
/** Runs a generator that yields how many bytes each step sent, a few steps a frame. A `heavy` one waits for the camera to land. */
const inSteps = (steps, signal, heavy) => new Promise((resolve, reject) => { jobs.push({ steps, signal, heavy, resolve, reject }); wake(); });

const plain = (target, min) => { for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(target, k, v); };
const tidy = (align) => { gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.pixelStorei(gl.UNPACK_ALIGNMENT, align); gl.pixelStorei(gl.UNPACK_ROW_LENGTH, 0); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.pixelStorei(gl.UNPACK_SKIP_PIXELS, 0); };

/** Light map layers that share one array on the graphics card, which holds only those asked for. `slots` tells the shader where each layer is and how far it has faded in; a layer that is not there gives no light. */
export class Layers {
  constructor(files, size, channels, places) {
    Object.assign(this, { files, size, channels, texture: new THREE.ExternalTexture(), slots: Array.from({ length: places }, () => new THREE.Vector2(-1, 0)), layers: files.map(() => ({})), room: 0, holder: [] });
    this.texture.isArrayTexture = true;
  }
  get bytes() { return this.room * this.size ** 2 * this.channels; }
  /** Fetches a layer unless it is here or coming. Resolves once it can be drawn. */
  need(i, options) {
    const l = this.layers[i];
    l.wanted = performance.now();
    if (l.coming) return l.coming;
    const asked = l.wanted, late = pace.ms !== Infinity;
    return (l.coming = expected(this.bring(i, options).then(() => { l.here = true; const ms = performance.now() - asked; if (late && ms > 250) note("light", { file: this.files[i], ms: Math.round(ms) }); })));
  }
  async bring(i, options) {
    const { size, channels } = this, data = new Uint8Array(await fetched(this.files[i], "arrayBuffer", options));
    const at = await inSteps(this.send(i, data), options?.signal);
    this.slots[i].set(at, 0);
  }
  /** Its rows are stored as their difference from the row above. Undoing that takes a millisecond or two, while Safari can let a worker with nothing to do sleep through a message for a second. */
  *send(i, data) {
    const { size, channels } = this, row = size * channels, at = this.place(i), rows = Math.max(1, Math.floor(SLICE / row)), format = channels === 1 ? gl.RED : gl.RGBA;
    const stride = row / 4, words = Number.isInteger(stride) && new Uint32Array(data.buffer);
    for (let y = 0; y < size; y += rows) {
      const n = Math.min(rows, size - y);
      // Add four bytes at once. Holding back each high bit prevents carries between bytes; XOR puts those bits back modulo 256.
      if (words) for (let k = Math.max(y, 1) * stride; k < (y + n) * stride; k++) {
        const a = words[k], b = words[k - stride];
        words[k] = ((a & 0x7f7f7f7f) + (b & 0x7f7f7f7f)) ^ ((a ^ b) & 0x80808080);
      }
      else for (let k = Math.max(y, 1) * row; k < (y + n) * row; k++) data[k] += data[k - row];
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.texture.sourceTexture);
      tidy(1);
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, y, at, size, n, 1, format, gl.UNSIGNED_BYTE, data, y * row);
      yield n * row;
    }
    return at;
  }
  /** A free place in the array: an empty one, else that of the layer unlit the longest, else one in a larger array. */
  place(i) {
    let at = Array.from({ length: this.room }, (_, k) => k).find((k) => this.holder[k] === undefined);
    if (at === undefined) {
      const idle = this.holder.filter((k) => this.layers[k].here && !this.slots[k].y && performance.now() - this.layers[k].wanted > 3000).sort((a, b) => this.layers[a].wanted - this.layers[b].wanted)[0];
      if (idle === undefined) {
        // Growing copies every resident layer. Reserve the whole incoming batch in one copy.
        at = this.room;
        this.grow(Math.max(this.room + 2, this.layers.filter((l) => l.coming).length));
      }
      else { at = this.slots[idle].x; this.slots[idle].set(-1, 0); this.layers[idle] = {}; }
    }
    this.holder[at] = i;
    return at;
  }
  /** WebKit stalls on the first partial write while it clears every layer. Fill the entire array from a zeroed unpack buffer instead, without a copy on the JS heap. */
  make(count) {
    if (!count) return;
    this.grow(count);
    tidy(1);
    const zeros = gl.createBuffer();
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, zeros);
    gl.bufferData(gl.PIXEL_UNPACK_BUFFER, this.bytes, gl.STREAM_DRAW);
    gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, 0, this.size, this.size, this.room, this.channels === 1 ? gl.RED : gl.RGBA, gl.UNSIGNED_BYTE, 0);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
    gl.deleteBuffer(zeros);
    renderer.resetState();
  }
  grow(room) {
    const { size, channels, texture } = this, old = texture.sourceTexture, made = gl.createTexture(), more = Math.min(room, this.files.length);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, made);
    gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 1, channels === 1 ? gl.R8 : gl.RGBA8, size, size, more);
    plain(gl.TEXTURE_2D_ARRAY, gl.LINEAR);
    if (old) {
      const from = gl.createFramebuffer();
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, from);
      for (let k = 0; k < this.room; k++) { gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, old, 0, k); gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, k, 0, 0, size, size); }
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
      gl.deleteFramebuffer(from);
      gl.deleteTexture(old);
    }
    texture.sourceTexture = made;
    this.room = more;
  }
  /** Fades in what has arrived. Returns whether anything is still changing. */
  tend(dt) {
    let moving = false;
    this.layers.forEach((l, i) => { const s = this.slots[i]; if (l.here && s.y < 1) { s.y = dt >= 1 ? 1 : Math.min(1, s.y + dt * 5); moving = true; } });
    return moving;
  }
  dispose() { if (this.texture.sourceTexture) gl.deleteTexture(this.texture.sourceTexture); this.texture.sourceTexture = null; this.texture.dispose(); }
}

/** A picture with its smaller sizes, for something seen from any distance. */
export async function loadPicture(name, options) {
  const { width, height, data } = await unpacked("picture", name, options), texture = new THREE.ExternalTexture(gl.createTexture()), rows = Math.max(1, Math.floor(SLICE / 4 / width)) & ~3 || 4, sharp = gl.getExtension("EXT_texture_filter_anisotropic");
  texture.bytes = (width * height * 16) / 3;
  await inSteps((function* () {
    for (let y = 0; y < height; y += rows) {
      gl.bindTexture(gl.TEXTURE_2D, texture.sourceTexture);
      if (!y) { gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(width, height))) + 1, gl.RGBA8, width, height); plain(gl.TEXTURE_2D, gl.LINEAR_MIPMAP_LINEAR); for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE); if (sharp) gl.texParameterf(gl.TEXTURE_2D, sharp.TEXTURE_MAX_ANISOTROPY_EXT, 4); }
      tidy(4);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, width, Math.min(rows, height - y), gl.RGBA, gl.UNSIGNED_BYTE, data, y * width * 4);
      yield Math.min(rows, height - y) * width * 4;
    }
    gl.bindTexture(gl.TEXTURE_2D, texture.sourceTexture);
    gl.generateMipmap(gl.TEXTURE_2D);
  })(), options?.signal, true).catch((error) => { gl.deleteTexture(texture.sourceTexture); throw error; });
  return texture;
}
export const dropPicture = (texture) => { gl.deleteTexture(texture.sourceTexture); texture.dispose(); };

/** Sunlight after its first hit, traced for a grid of sun positions through the year. The live position blends the four around it into one texture a band at a time, so no more than a band of the four is ever on the graphics card; cloud then just scales it with the direct sun. At night it holds nothing. */
export class Bounce {
  constructor({ decs, hours, at }, version, size) {
    Object.assign(this, { version, size, decs, hours, cells: new Map(at.map((c) => [`${c.row}-${c.column}`, c])), near: {} });
    this.target = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.maps = [0, 1, 2, 3].map(() => new THREE.ExternalTexture());
    this.uniforms = { maps: { value: this.maps }, share: { value: [0, 0, 0, 0] } };
    this.scene = new THREE.Scene().add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms: this.uniforms, depthTest: false, depthWrite: false,
      vertexShader: "varying vec2 q; void main() { q = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
      fragmentShader: `uniform sampler2D maps[4]; uniform float share[4]; varying vec2 q; void main() { vec3 a = texture2D(maps[0], q).rgb, b = texture2D(maps[1], q).rgb, c = texture2D(maps[2], q).rgb, d = texture2D(maps[3], q).rgb; gl_FragColor = vec4(a * a * share[0] + b * b * share[1] + c * c * share[2] + d * d * share[3], 1.0); }`,
    })));
    this.scene.children[0].frustumCulled = false;
  }
  get bytes() { return this.target.width ** 2 * 8; }
  around({ declination, hour }) {
    const place = (list, v) => Math.min(list.length - 2, Math.max(0, list.findLastIndex((d) => d <= v))), clamp = (v) => Math.min(1, Math.max(0, v));
    const r = place(this.decs, declination), c = place(this.hours, hour);
    const u = clamp((declination - this.decs[r]) / (this.decs[r + 1] - this.decs[r])), v = clamp((hour - this.hours[c]) / (this.hours[c + 1] - this.hours[c]));
    const cells = [[r, c, (1 - u) * (1 - v)], [r, c + 1, (1 - u) * v], [r + 1, c, u * (1 - v)], [r + 1, c + 1, u * v]].map(([a, b, w]) => ({ cell: this.cells.get(`${a}-${b}`), w })).filter(({ cell, w }) => cell && w > 0.001);
    const all = cells.reduce((sum, { w }) => sum + w, 0);
    return cells.map(({ cell, w }) => ({ cell, w: w / all })); // positions below the horizon were never traced
  }
  /** Resolves true once the texture shows this sun, false when a later call overtook it. The sun has to move a degree and a half to be worth another blend. */
  aim(sun, options) {
    const dark = !sun.sun.some((v) => v > 0), like = (a) => (dark ? a === "night" : a && a !== "night" && Math.abs(a.hour - sun.hour) < 0.1 && Math.abs(a.declination - sun.declination) < 0.2);
    if (this.going && like(this.going.to)) return this.going.done;
    if (!this.going && like(this.shows)) return Promise.resolve(true);
    const going = (this.going = { to: dark ? "night" : { hour: sun.hour, declination: sun.declination } });
    return (going.done = this.turnTo(sun, dark, options).finally(() => { if (this.going === going) this.going = undefined; }));
  }
  /** Makes the texture ahead of the sun it will show, for a moment when nothing moves. */
  make(sun) {
    if (!sun.sun.some((v) => v > 0)) return;
    this.target.setSize(this.size, this.size);
    renderer.setRenderTarget(this.target); renderer.clear(); renderer.setRenderTarget(null);
  }
  async turnTo(sun, dark, options) {
    const turn = (this.turn = (this.turn ?? 0) + 1);
    if (dark) { this.target.setSize(1, 1); this.shows = "night"; return true; }
    const cells = this.around(sun), images = await Promise.all(cells.map(({ cell }) => unpacked("picture", cell[this.version], options)));
    if (turn !== this.turn) return false;
    const share = cells.map(({ cell, w }) => w * cell.scale);
    this.target.setSize(this.size, this.size);
    await inSteps(this.blend(images, share), options?.signal);
    if (turn !== this.turn) return false;
    for (const e of Object.keys(cells[0]?.cell.near ?? {})) this.near[e] = [0, 1, 2].map((k) => cells.reduce((sum, { cell, w }) => sum + w * cell.near[e][k], 0));
    this.shows = { hour: sun.hour, declination: sun.declination };
    return true;
  }
  *blend(images, share) {
    const { size, target } = this, rows = Math.min(size, Math.max(16, Math.floor(SLICE / 4 / size / images.length))), bands = images.map(() => gl.createTexture());
    const viewport = target.viewport.clone();
    try {
      bands.forEach((t) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, size, rows); plain(gl.TEXTURE_2D, gl.NEAREST); });
      for (let y = 0; y < size; y += rows) {
        const n = Math.min(rows, size - y), from = Math.min(y, size - rows);
        images.forEach((image, i) => { gl.bindTexture(gl.TEXTURE_2D, bands[i]); tidy(4); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, size, rows, gl.RGBA, gl.UNSIGNED_BYTE, image.data, from * size * 4); });
        this.maps.forEach((m, i) => { m.sourceTexture = bands[i] ?? null; });
        this.uniforms.share.value = [0, 1, 2, 3].map((i) => share[i] ?? 0);
        renderer.resetState();
        target.viewport.set(0, from, size, rows);
        renderer.setRenderTarget(target);
        const clears = renderer.autoClear;
        renderer.autoClear = false;
        renderer.render(this.scene, new THREE.Camera());
        renderer.autoClear = clears;
        renderer.setRenderTarget(null);
        yield n * size * 4 * images.length;
      }
    } finally {
      target.viewport.copy(viewport);
      for (const m of this.maps) m.sourceTexture = null;
      for (const t of bands) gl.deleteTexture(t);
    }
  }
  dispose() { this.turn = (this.turn ?? 0) + 1; this.target.dispose(); }
}
