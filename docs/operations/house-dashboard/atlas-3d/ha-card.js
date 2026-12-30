class HouseAtlas3D extends HTMLElement {
  #hass;
  #classic;
  constructor() {
    super();
    this.attachShadow({ mode: "open" }).innerHTML = `<style>
      :host, iframe { display:block; width:100%; height:100%; border:0; }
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
    await customElements.whenDefined("house-atlas-card");
    this.update = undefined;
    this.#classic ??= document.createElement("house-atlas-card");
    this.#classic.setConfig({ ...this.config, type: "custom:house-atlas-card" });
    this.#classic.hass = this.hass;
    this.shadowRoot.querySelector("iframe")?.replaceWith(this.#classic);
  }
  disconnectedCallback() {
    this.update = undefined;
    this.shadowRoot.querySelector("iframe")?.removeAttribute("srcdoc");
  }
  connectedCallback() { this.#start(); }
  async loadApp() {
    // Only execute the exact build pinned by this resource, even if HA media is writable.
    const response = await this.hass.fetchWithAuth(`/media/local/atlas/${APP}`, { integrity: INTEGRITY, cache: "force-cache" });
    if (!response.ok) throw new Error(`Atlas: ${response.status}`);
    const code = await new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).blob();
    return URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
  }
  more(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId } }));
  }
  async media(name, init = {}) {
    if (!/^(?:(?:house|rooms|yard)\.json|[a-f0-9]{12}\.(?:webp|mesh|light|glb))$/.test(name)) throw new Error(`Invalid atlas asset: ${name}`);
    const image = name.endsWith(".webp");
    // HA's local media view accepts only media extensions. Other payloads are gzip bytes, not images.
    const path = "/media/local/atlas/" + name + (image ? "" : ".png");
    const response = await this.hass.fetchWithAuth(path, { cache: name.endsWith(".json") ? "no-cache" : "force-cache", ...init });
    if (!response.ok) throw new Error(`${name}: ${response.status}`);
    return image ? response : new Response(response.body.pipeThrough(new DecompressionStream("gzip")));
  }
}

if (!customElements.get("house-atlas-3d")) customElements.define("house-atlas-3d", HouseAtlas3D);
