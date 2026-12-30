import { installGlass } from "./ha-glass.js";

const pathOf = name => "/media/local/atlas/" + name + (name.endsWith(".webp") ? "" : ".png");
const counters = () => ({ hits: 0, fetched: 0, cacheErrors: 0, totalInflateMs: 0, uploadMs: 0, shaderMs: 0, compileMs: 0, warmMs: 0, newPrograms: 0 });
class HouseAtlas3D extends HTMLElement {
  #hass;
  #classic;
  #cache;
  #started;
  #ownsKiosk = false;
  build = APP;
  stats = counters();
  constructor() {
    super();
    this.attachShadow({ mode: "open" }).innerHTML = `<style>
      :host { display:block; width:100%; height:100%; }
      /* HA pads the panel already. Let the scene bleed through and inset controls just once. */
      iframe { display:block; border:0; margin-left:calc(-1 * env(safe-area-inset-left)); width:calc(100% + env(safe-area-inset-left) + env(safe-area-inset-right)); height:calc(100% + env(safe-area-inset-bottom)); }
      :host([immersive]) iframe { position:fixed; inset:0; width:100%; height:100%; margin:0; z-index:10; }
    </style><iframe title="House Atlas"></iframe>`;
  }
  setConfig(config) {
    this.config = config;
    this.#start();
  }
  get hass() { return this.#hass; }
  set hass(value) {
    this.#hass = value;
    if (this.#classic) this.#classic.hass = value;
    else if (!this.shadowRoot.querySelector("iframe").hasAttribute("srcdoc")) this.#start();
    else this.update?.();
  }
  #start() {
    if (!this.config || !this.hass || !this.isConnected) return;
    if (this.#classic || new URLSearchParams(location.search).has("classic")) return this.classic();
    this.update = undefined;
    this.shadowRoot.querySelector("iframe").srcdoc = PAGE;
  }
  async classic() {
    this.#restore();
    await customElements.whenDefined("house-atlas-card");
    this.update = undefined;
    this.#classic ??= document.createElement("house-atlas-card");
    this.#classic.setConfig({ ...this.config, type: "custom:house-atlas-card" });
    this.#classic.hass = this.hass;
    this.shadowRoot.querySelector("iframe")?.replaceWith(this.#classic);
  }
  disconnectedCallback() {
    this.#restore();
    this.update = undefined;
    this.shadowRoot.querySelector("iframe")?.removeAttribute("srcdoc");
  }
  connectedCallback() { this.#start(); }
  get immersive() {
    return !this.preview && location.pathname === "/house-atlas/home" && !new URLSearchParams(location.search).has("toolbar");
  }
  #restore() {
    this.removeAttribute("immersive");
    if (this.#ownsKiosk) window.dispatchEvent(new CustomEvent("hass-kiosk-mode", { detail: { enable: false } }));
    this.#ownsKiosk = false;
  }
  menu() {
    this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true, detail: { open: true } }));
  }
  async loadApp() {
    this.#started = performance.now();
    this.firstFrame = undefined;
    this.stats = counters();
    const user = this.hass.user?.id;
    this.#cache = user && window.isSecureContext ? this.#open(user) : undefined;
    const [code, files] = await Promise.all([
      this.#code(),
      Promise.all(Object.keys(MANIFESTS).map(async name => [name, await (await this.media(name)).json()])),
    ]);
    this.manifests = Object.fromEntries(files);
    this.stats.bundleReadyMs = performance.now() - this.#started;
    return URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
  }
  async #open(user) {
    try { return await caches.open(`house-atlas:${user}`); }
    catch { this.stats.cacheErrors++; }
  }
  async #code() {
    // Only execute the exact build pinned by this resource, even if HA media is writable.
    const response = await this.hass.fetchWithAuth(`/media/local/atlas/${APP}`, { integrity: INTEGRITY, cache: "force-cache" });
    if (!response.ok) throw new Error(`Atlas: ${response.status}`);
    return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).blob();
  }
  drawn() {
    if (this.isConnected && this.immersive) {
      this.setAttribute("immersive", "");
      if (!this.hass.kioskMode) {
        this.#ownsKiosk = true;
        window.dispatchEvent(new CustomEvent("hass-kiosk-mode", { detail: { enable: true } }));
      }
    }
    const resources = performance.getEntriesByType("resource").filter(r => r.startTime >= this.#started && r.name.startsWith(location.origin + "/media/local/atlas/"));
    this.firstFrame = { ...this.stats, ms: performance.now() - this.#started, networkBytes: resources.reduce((n, r) => n + r.transferSize, 0), httpHits: resources.filter(r => !r.transferSize && r.encodedBodySize).length };
    performance.mark("atlas:first-frame", { detail: this.firstFrame });
    if (this.#cache) this.#prune().catch(() => this.stats.cacheErrors++);
  }
  async #prune() {
    const cache = await this.#cache;
    if (!cache) return;
    const names = JSON.stringify(this.manifests["rooms.json"]).match(/[a-f0-9]{12}\.(?:webp|mesh|light|glb)/g);
    const keep = new Set([...Object.values(MANIFESTS), ...names].map(pathOf));
    for (const key of await cache.keys()) if (!keep.has(new URL(key.url).pathname)) await cache.delete(key);
  }
  more(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
  }
  async media(name, init = {}) {
    if (!/^(?:(?:house|rooms|yard)\.json|[a-f0-9]{12}\.(?:webp|mesh|light|glb))$/.test(name)) throw new Error(`Invalid atlas asset: ${name}`);
    // HA's local media view accepts only media extensions. Other payloads are gzip bytes, not images.
    const file = MANIFESTS[name] ?? name, path = pathOf(file), cache = await this.#cache;
    const cached = await cache?.match(path).catch(() => { this.stats.cacheErrors++; });
    init.signal?.throwIfAborted();
    if (cached && init.priority === "low") return new Response();
    for (const mode of ["force-cache", "reload"]) {
      const hit = cached && mode === "force-cache";
      const response = hit ? cached : await this.hass.fetchWithAuth(path, { ...init, cache: mode });
      if (!response.ok) throw new Error(`${name}: ${response.status}`);
      const compressed = !file.endsWith(".webp") && !(hit && response.headers.has("X-Atlas-Decoded"));
      // Keep the first picture ready to read, but leave the much larger room library compressed.
      const expand = compressed && !this.firstFrame && init.priority !== "low";
      const source = hit || !cache || expand ? response : await response.blob();
      try {
        const bytes = await this.#decode(file, source, compressed);
        if (hit) this.stats.hits++;
        else this.stats.fetched++;
        if (cache && (!hit || expand)) {
          const entry = expand ? new Response(bytes, { headers: { "X-Atlas-Decoded": "1" } }) : new Response(source);
          cache.put(path, entry).catch(() => this.stats.cacheErrors++);
        }
        return new Response(bytes);
      } catch (error) {
        if (mode === "reload" || init.signal?.aborted) throw error;
        this.stats.cacheErrors++;
        if (hit) await cache.delete(path).catch(() => this.stats.cacheErrors++);
      }
    }
  }
  async #decode(file, source, compressed) {
    let decoded;
    if (!compressed) decoded = await source.arrayBuffer();
    else {
      const start = performance.now();
      const stream = source instanceof Blob ? source.stream() : source.body;
      decoded = await new Response(stream.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
      this.stats.totalInflateMs += performance.now() - start;
    }
    if (crypto.subtle) {
      // The name hashes the original bytes, before HA's gzip wrapper.
      const hash = await crypto.subtle.digest("SHA-256", decoded);
      const prefix = Array.from(new Uint8Array(hash, 0, 6), b => b.toString(16).padStart(2, "0")).join("");
      if (!file.startsWith(prefix)) throw new Error(`Invalid Atlas download: ${file}`);
    }
    return decoded;
  }
}

if (!customElements.get("house-atlas-3d")) {
  customElements.define("house-atlas-3d", HouseAtlas3D);
  installGlass();
}
