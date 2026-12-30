import { svg } from "./icons.js";
import { appear } from "./motion.js";
import "./porch.css";

const TITLE = { person: "At the door", package: "Package outside", camera: "Front door" };
const time = (at) => new Date(at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** The doorbell's live video, shown in `video` until the returned function is called. `lost` is told if it ends by itself. */
function watch(video, lost, camera) {
  const peer = new RTCPeerConnection(), hangup = new AbortController();
  const stop = () => { hangup.abort(); peer.close(); video.srcObject = null; };
  const start = async () => {
    // Nest wants exactly these three, in this order
    peer.addTransceiver("audio", { direction: "recvonly" });
    peer.addTransceiver("video", { direction: "recvonly" });
    peer.createDataChannel("dataSendChannel");
    const stream = new MediaStream();
    peer.ontrack = ({ track }) => { if (track.kind === "video") { stream.addTrack(track); video.srcObject = stream; } };
    peer.onconnectionstatechange = () => { if (peer.connectionState === "failed") fail(new Error("the connection failed")); };
    await peer.setLocalDescription();
    if (window.atlasHost) {
      // The preview server keeps this same HA subscription open on the browser's behalf.
      if (hangup.signal.aborted) return;
      const unsubscribe = await window.atlasHost.hass.connection.subscribeMessage((message) => {
        if (hangup.signal.aborted) return;
        if (message.type === "answer") peer.setRemoteDescription({ type: "answer", sdp: message.answer }).catch(fail);
        if (message.type === "error") fail(new Error(message.message));
      }, { type: "camera/webrtc/offer", entity_id: camera, offer: peer.localDescription.sdp });
      if (hangup.signal.aborted) unsubscribe();
      else hangup.signal.addEventListener("abort", () => unsubscribe(), { once: true });
      return;
    }
    const r = await fetch("porch/live", { method: "POST", body: peer.localDescription.sdp, signal: hangup.signal });
    if (!r.ok) throw new Error(`porch/live: ${r.status}`);
    // the answer is the first line; the rest of the response stays open for as long as the video is wanted
    const lines = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let text = "";
    while (!text.includes("\n")) { const { done, value } = await lines.read(); if (done) throw new Error("no answer from the doorbell"); text += value; }
    await peer.setRemoteDescription({ type: "answer", sdp: JSON.parse(text.split("\n")[0]).answer });
    while (!(await lines.read()).done);
    throw new Error("the doorbell stopped");
  };
  const fail = (error) => { if (hangup.signal.aborted) return; console.warn("doorbell video:", error.message); stop(); lost(); };
  start().catch(fail);
  return stop;
}

const LIFE = 15 * 60 * 1000, DISMISSED = "house-atlas-dismissed";
const dismissed = () => JSON.parse(localStorage.getItem(DISMISSED) || "{}");

/** HA only exposes the latest event of each kind. Keep earlier ones until they expire. */
class History {
  events = new Map();
  seen = 0;
  constructor(porch) {
    this.porch = porch;
    porch.el.querySelector(".view").insertAdjacentHTML("afterbegin", svg("camera"));
    this.strip = document.createElement("div");
    this.strip.className = "door-events";
    porch.el.append(this.strip);
    this.dialog = document.createElement("dialog");
    this.dialog.className = "door-photo";
    this.dialog.innerHTML = `<header><strong id="door-caption"></strong><button aria-label="Close">${svg("close")}</button></header><div>${svg("camera")}<img alt=""></div><footer><button>${svg("camera")}Watch live</button><button>Dismiss</button></footer>`;
    this.dialog.setAttribute("aria-labelledby", "door-caption");
    document.body.append(this.dialog);
    this.dialog.onclick = (e) => { if (e.target === this.dialog) this.dialog.close(); };
    this.dialog.querySelector("header button").onclick = () => this.dialog.close();
    this.dialog.querySelector("footer button").onclick = () => { this.dialog.close(); porch.look(); };
    this.dialog.querySelector("footer button:last-child").onclick = () => this.dismiss(this.selected);
  }
  refresh() {
    const { config, hass } = window.atlasHost;
    this.bell = config.floors.flatMap((floor) => floor.rooms).find((room) => room.doorbell)?.doorbell;
    if (!this.bell || !hass) return { seen: 0, parcel: 0 };
    const ignored = dismissed();
    let changed = false;
    for (const kind of ["ring", "motion"]) {
      const event = hass.states[this.bell[kind]], id = event?.attributes?.nest_event_id, at = Date.parse(event?.state);
      const type = event?.attributes?.event_type;
      if ((kind === "ring" || type === "camera_person") && at > this.seen) this.seen = at;
      if (!id || !(Date.now() - at < LIFE) || this.events.has(id) || ignored[id]) continue;
      const label = kind === "ring" ? "Ring" : ({ camera_person: "Person", camera_sound: "Sound" }[type] || "Motion");
      const item = { id, kind, at, label };
      this.events.set(id, item);
      this.load(item);
      changed = true;
    }
    const contact = hass.states["binary_sensor.front_door_contact"], left = Date.parse(hass.states["input_button.front_door_package"]?.state);
    const parcel = contact?.state !== "on" && Date.parse(contact?.last_changed) < left ? left : 0;
    if (changed) { this.closed = false; this.render(); }
    return { seen: this.seen, parcel };
  }
  async load(item) {
    const second = Math.floor(item.at / 1000);
    const media = `${this.bell.snapshots}/${item.kind}-${second % 1000}.jpg`;
    let url;
    for (let attempt = 0; attempt < 10 && this.events.has(item.id); attempt++) {
      try {
        const { hass } = window.atlasHost;
        url ??= (await hass.callWS({ type: "media_source/resolve_media", media_content_id: media })).url;
        const response = await fetch(hass.hassUrl(url), { cache: "no-store" });
        // Each filename is reused every 1000 seconds. Never show an earlier visitor.
        if (response.ok && Date.parse(response.headers.get("last-modified")) >= second * 1000) {
          const blob = await response.blob();
          if (!this.events.has(item.id)) return;
          item.photo = URL.createObjectURL(blob);
          this.render();
          return;
        }
      } catch { url = undefined; }
      await sleep(1000);
    }
  }
  dismiss(item) {
    const saved = Object.fromEntries(Object.entries(dismissed()).filter(([, at]) => Date.now() - at < LIFE));
    localStorage.setItem(DISMISSED, JSON.stringify({ ...saved, [item.id]: item.at }));
    this.drop(item);
    this.render();
  }
  drop(item) {
    if (this.selected === item) { this.dialog.close(); this.selected = undefined; }
    if (item.photo) URL.revokeObjectURL(item.photo);
    this.events.delete(item.id);
  }
  render() {
    clearTimeout(this.expiry);
    for (const item of this.events.values()) if (Date.now() - item.at >= LIFE) this.drop(item);
    const items = [...this.events.values()].sort((a, b) => b.at - a.at);
    if (items.length) this.expiry = setTimeout(() => this.render(), items.at(-1).at + LIFE - Date.now());
    this.latest = items[0];
    this.strip.replaceChildren(...items.slice(0, 3).map((item) => {
      const button = document.createElement("button");
      button.innerHTML = `${svg("camera")}<img alt=""><span>${item.label}<br>${time(item.at)}</span>`;
      if (item.photo) button.querySelector("img").src = item.photo;
      button.style.animationDelay = `${item.at - Date.now()}ms`;
      button.style.animationDuration = `${LIFE}ms`;
      button.onclick = () => this.open(item);
      button.onpointerdown = (e) => {
        const start = e.clientX;
        button.setPointerCapture(e.pointerId);
        button.onpointermove = (move) => { button.style.translate = `${move.clientX - start}px`; };
        button.onlostpointercapture = () => { button.style.translate = ""; button.onpointermove = null; };
        button.onpointerup = (end) => { if (Math.abs(end.clientX - start) > 48) this.dismiss(item); };
      };
      return button;
    }));
    if (this.dialog.open && this.selected.photo) this.dialog.querySelector("img").src = this.selected.photo;
    this.porch.draw();
  }
  open(item) {
    this.selected = item;
    this.dialog.querySelector("strong").textContent = `${item.label} · ${time(item.at)}`;
    const img = this.dialog.querySelector("img");
    if (item.photo) img.src = item.photo;
    else img.removeAttribute("src");
    this.dialog.showModal();
  }
}

/**
 * A card with what the doorbell sees. A visitor brings it up with live video, a package with its photo, and it leaves when they do.
 * Closed by hand, it stays away until something new happens; `look` opens it on the live video at any time.
 * With `stills` a visitor brings up a photo too, for a device whose 3D view did not survive the video.
 */
export class Porch {
  constructor(el, stills) {
    Object.assign(this, { el, stills });
    el.innerHTML = `<header><span></span><h2></h2><time></time><button aria-label="Close">${svg("close")}</button></header><button class="view" aria-label="Enlarge"><img alt=""><video muted autoplay playsinline></video><i>Live</i></button><button class="go">${svg("camera")}Watch live</button>`;
    this.video = el.querySelector("video");
    this.image = el.querySelector("img");
    this.video.onplaying = () => el.classList.add("playing");
    if (window.atlasHost) this.history = new History(this);
    el.querySelector("header button").onclick = () => { if (this.history) this.history.closed = true; this.closed = this.event; this.asked = false; this.draw(); };
    el.querySelector(".view").onclick = () => {
      if (this.history?.latest && !this.stop) this.history.open(this.history.latest);
      else el.classList.toggle("large");
    };
    el.querySelector(".go").onclick = () => this.look();
    document.addEventListener("visibilitychange", () => this.draw());
    window.addEventListener("pagehide", () => { this.stop?.(); this.stop = undefined; });
  }
  refresh() { return this.history?.refresh(); }
  /** `kind` is "person", "package" or undefined, since `at` ms. */
  update(kind, at) {
    this.kind = kind;
    this.at = at;
    this.event = kind && `${kind} ${at}`;
    this.draw();
  }
  look() { if (this.history) this.history.closed = false; this.asked = true; this.draw(); }
  /** Ends the live video and keeps to photos. */
  still() { this.stills = true; this.asked = false; this.draw(); }
  draw() {
    const { el, kind, at, history } = this, latest = history?.latest;
    const open = this.asked || (history ? !!latest && !history.closed : !!kind && this.closed !== this.event);
    const automatic = kind === "person" && !this.stills && (!history || (latest?.at === at && this.failed !== at));
    const live = open && !document.hidden && (this.asked || automatic);
    if (open && el.hidden) { el.hidden = false; appear(el, { opacity: 0, translate: "0 18px" }, { duration: 420 }); }
    if (!open) { el.hidden = true; el.classList.remove("large"); }
    if (open) {
      el.querySelector("header span").innerHTML = svg({ person: "person", package: "parcel" }[kind] ?? "camera");
      el.querySelector("h2").textContent = history ? (live ? TITLE.camera : latest?.label ?? TITLE.camera) : TITLE[kind ?? "camera"];
      el.querySelector("time").textContent = history ? (!live && latest ? time(latest.at) : "") : kind ? time(at) : "";
      el.querySelector(".go").hidden = live;
      if (history) {
        if (!latest?.photo) this.image.removeAttribute("src");
        else if (this.image.src !== latest.photo) this.image.src = latest.photo;
      } else if (!kind) { this.pictured = undefined; this.image.removeAttribute("src"); }
      else if (this.pictured !== this.event) this.picture(kind, at);
    }
    if (live && !this.stop) this.stop = watch(this.video, () => {
      this.stop = undefined;
      if (history && this.asked && history.bell) window.atlasHost.more(history.bell.camera);
      this.asked = false;
      el.classList.remove("playing");
      el.querySelector(".go").hidden = false;
      if (history) { this.failed = this.at; this.draw(); }
    }, history?.bell?.camera);
    if (!live && this.stop) { this.stop(); this.stop = undefined; el.classList.remove("playing"); }
  }
  /** The photo is saved a few seconds after the event it shows. */
  async picture(kind, at) {
    const event = (this.pictured = this.event);
    this.image.removeAttribute("src");
    for (let i = 0; i < 8 && this.pictured === event; i++) {
      const r = await fetch(`porch/photo.jpg?kind=${kind}&at=${at}`);
      if (r.ok) { const blob = await r.blob(); if (this.pictured === event) this.image.src = URL.createObjectURL(blob); return; }
      await sleep(1500);
    }
  }
}
