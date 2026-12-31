// node capture/porch-history.mjs — isolated Chromium, no server, dist or HA credentials.
import { build } from "esbuild";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

async function exercise() {
  const $ = (s) => document.querySelector(s), wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const check = (ok, message) => { if (!ok) throw new Error(message); };
  const el = $("#porch"), now = Date.now(), states = {};
  const event = (id, age, type) => ({ state: new Date(now - age).toISOString(), attributes: { nest_event_id: id, event_type: type } });
  const doorbell = { camera: "camera.test", snapshots: "media-source://test", ring: "event.chime", motion: "event.movement" };
  let offer, answer, stopped = 0, attempts = 0, fallback;
  const media = [];
  window.atlasHost = {
    config: { floors: [{ rooms: [{ doorbell }] }] }, more: (id) => { fallback = id; },
    hass: {
      states, hassUrl: (url) => url,
      async callWS(request) { media.push(request); return { url: request.media_content_id }; },
      connection: { async subscribeMessage(send, request) {
        offer = request;
        send({ type: "answer", answer: "camera answer" });
        return () => stopped++;
      } },
    },
  };
  window.RTCPeerConnection = class {
    addTransceiver() {} createDataChannel() {} close() {}
    async setLocalDescription() { this.localDescription = { sdp: "browser offer" }; }
    async setRemoteDescription(description) { answer = description; }
  };
  window.fetch = async (url) => {
    const stale = url.includes("ring-") && !attempts++;
    return new Response('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="640"/>', { headers: {
      "content-type": "image/svg+xml", "last-modified": new Date(now - (stale ? 1000000 : 0)).toUTCString(),
    } });
  };
  const porch = new Glass.Porch(el, true);
  states[doorbell.motion] = event("expired", 901000, "camera_person");
  porch.refresh();
  check(el.hidden && !media.length, "expired event opened the card");
  states[doorbell.motion] = event("first", 899000, "camera_sound");
  states[doorbell.ring] = event("second", 4000);
  const { seen } = porch.refresh();
  porch.update("person", seen);
  porch.refresh();
  await wait(100);
  check(seen === now - 4000 && !el.hidden && $("h2").textContent === "Ring", "visitor handoff");
  check(media.length === 2 && media[0].type === "media_source/resolve_media" && media[0].media_content_id.startsWith("media-source://test/ring-"), "media lookup or deduplication");
  check(!$(".view img").src && $(".door-events").textContent.includes("Sound"), "stale snapshot or missing motion");
  $(".view").click();
  await wait(1100);
  check($("dialog").open && $("dialog img").naturalWidth === 640 && getComputedStyle($("dialog img")).objectFit === "contain", "uncropped retry in open dialog");
  check(!$(".door-events").textContent.includes("Sound"), "expiry timer");
  $("dialog footer button:last-child").click();
  porch.refresh();
  check(el.hidden && JSON.parse(localStorage.getItem("house-atlas-dismissed")).second === seen, "dismissal did not persist");
  for (const [id, age, type] of [["a", 3000, "camera_person"], ["b", 2000, "camera_sound"], ["c", 1000, "camera_motion"], ["d", 0, "camera_person"]]) {
    states[doorbell.motion] = event(id, age, type);
    porch.refresh();
  }
  check([...document.querySelectorAll(".door-events span")].map((s) => s.firstChild.data).join() === "Person,Motion,Sound", "newest three");
  $(".door-events button").click();
  $("dialog footer button").click();
  await wait(10);
  check(offer.type === "camera/webrtc/offer" && offer.entity_id === "camera.test" && offer.offer === "browser offer" && answer.sdp === "camera answer", "HA video handshake");
  $("#porch header button").click();
  porch.refresh();
  check(stopped === 1 && el.hidden, "close did not release video or stay closed");
  window.atlasHost.hass.connection.subscribeMessage = async () => { throw new Error("offline"); };
  porch.look();
  await wait(10);
  check(fallback === "camera.test", "native camera fallback");
  delete window.atlasHost;
  const preview = document.createElement("aside");
  let path;
  window.fetch = async (url) => { path = url; return new Response("preview"); };
  const card = new Glass.Porch(preview, true);
  card.update("package", 123);
  check(preview.hidden && !path, "a package must wait for a tap");
  card.update("person", 456);
  check(!preview.hidden && path === "porch/photo.jpg?kind=person&at=456" && preview.querySelector("h2").textContent === "At the door", "standalone visitor preview");
}

const { outputFiles } = await build({ entryPoints: ["porch.js"], bundle: true, globalName: "Glass", outfile: "porch.js", write: false });
const style = readFileSync("index.html", "utf8").match(/<style>.*?<\/style>/s)[0];
const dir = mkdtempSync(join(tmpdir(), "atlas-porch-"));
try {
  const page = join(dir, "test.html");
  const srcdoc = `<!doctype html>${style}<style>${outputFiles.find((f) => f.path.endsWith(".css")).text}</style><body><aside id="porch" hidden></aside><script>
    ${outputFiles.find((f) => f.path.endsWith(".js")).text}
    (${exercise})().then(() => parent.document.body.textContent = 'PASS', (e) => parent.document.body.textContent = e.stack);
  </script>`;
  writeFileSync(page, `<!doctype html><body><iframe width="382" height="644" srcdoc="${srcdoc.replaceAll("&", "&amp;").replaceAll('"', "&quot;")}"></iframe>`);
  const dom = execFileSync("chromium", ["--headless", `--user-data-dir=${dir}/profile`, "--disable-background-networking", "--virtual-time-budget=4000", "--dump-dom", `file://${page}`], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], timeout: 20000 });
  if (!dom.includes("<body>PASS</body>")) throw new Error(dom.split("<body>").at(-1).slice(0, 500));
  console.log("PASS: event history, photo retry and enlargement, expiry, dismissal, HA video handshake and teardown, native fallback, standalone preview");
} finally { rmSync(dir, { recursive: true, force: true, maxRetries: 5 }); }
