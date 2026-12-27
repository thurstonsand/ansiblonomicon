import { svg } from "./icons.js";
import { appear } from "./motion.js";

const TITLE = { person: "At the door", package: "Package outside", camera: "Front door" };
const time = (at) => new Date(at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** The doorbell's live video, shown in `video` until the returned function is called. `lost` is told if it ends by itself. */
function watch(video, lost) {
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
    el.querySelector("header button").onclick = () => { this.closed = this.event; this.asked = false; this.draw(); };
    el.querySelector(".view").onclick = () => el.classList.toggle("large");
    el.querySelector(".go").onclick = () => this.look();
    document.addEventListener("visibilitychange", () => this.draw());
  }
  /** `kind` is "person", "package" or undefined, since `at` ms. */
  update(kind, at) {
    this.kind = kind;
    this.at = at;
    this.event = kind && `${kind} ${at}`;
    this.draw();
  }
  look() { this.asked = true; this.draw(); }
  /** Ends the live video and keeps to photos. */
  still() { this.stills = true; this.asked = false; this.draw(); }
  draw() {
    const { el, kind, at } = this, open = this.asked || (!!kind && this.closed !== this.event), live = open && !document.hidden && (this.asked || (kind === "person" && !this.stills));
    if (open && el.hidden) { el.hidden = false; appear(el, { opacity: 0, translate: "0 18px" }, { duration: 420 }); }
    if (!open) { el.hidden = true; el.classList.remove("large"); }
    if (open) {
      el.querySelector("header span").innerHTML = svg({ person: "person", package: "parcel" }[kind] ?? "camera");
      el.querySelector("h2").textContent = TITLE[kind ?? "camera"];
      el.querySelector("time").textContent = kind ? time(at) : "";
      el.querySelector(".go").hidden = live;
      if (kind && this.pictured !== this.event) this.picture(kind, at);
      if (!kind) { this.pictured = undefined; this.image.removeAttribute("src"); }
    }
    if (live && !this.stop) this.stop = watch(this.video, () => { this.stop = undefined; this.asked = false; el.classList.remove("playing"); el.querySelector(".go").hidden = false; });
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
