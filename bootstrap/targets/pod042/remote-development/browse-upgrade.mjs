// Bring the running Browse relay and extension up to the installed versions.
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";

const EXTENSION = "mfnicocicmmlkpjnaffgihfjhdgjkdjg";
const PROFILE = `${process.env.HOME}/.config/chromium-desktop/Default`;
const DEVTOOLS = "http://127.0.0.1:9222";

const browse = (...args) => execFileSync("browse", args, { encoding: "utf8" }).trim();
const newer = (a, b) => {
  const [x, y] = [a, b].map((v) => v.split(".").map(Number));
  for (let i = 0; i < Math.max(x.length, y.length); i++) {
    if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) > (y[i] ?? 0);
  }
  return false;
};

// An agent's first browse call starts the relay, which then serves that binary until it stops.
const cli = browse("version");
const relay = JSON.parse(browse("status", "--json")).relay;
if (relay.version && relay.version !== cli) {
  console.log(`Browse relay runs ${relay.version}, not ${cli}; restarting it.`);
  browse("restart");
}

// Chromium stages extension updates until the extension goes idle, and the relay's socket
// keeps it busy for as long as both run. Reloading it installs the staged version.
const running = () =>
  JSON.parse(readFileSync(`${PROFILE}/Preferences`, "utf8")).extensions.settings[EXTENSION]
    .manifest.version;
const staged = readdirSync(`${PROFILE}/Extensions/${EXTENSION}`)
  .map((dir) => dir.replace(/_\d+$/, ""))
  .reduce((a, b) => (newer(b, a) ? b : a));
const before = running();
if (newer(staged, before)) {
  console.log(`Browse extension runs ${before} with ${staged} staged; reloading it.`);
  const page = await (
    await fetch(`${DEVTOOLS}/json/new?chrome-extension://${EXTENSION}/settings.html`, { method: "PUT" })
  ).json();
  const socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = reject;
  });
  // The reload closes this page, so it waits for the reply before it runs.
  const reply = new Promise((resolve) => {
    socket.onmessage = (message) => JSON.parse(message.data).id === 1 && resolve();
  });
  socket.send(
    JSON.stringify({
      id: 1,
      method: "Runtime.evaluate",
      params: { expression: "setTimeout(() => chrome.runtime.reload(), 100)" },
    }),
  );
  await reply;
  socket.close();
  for (let waited = 0; running() !== staged; waited += 1) {
    if (waited === 30) throw new Error(`Browse extension still runs ${running()} after reloading`);
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
}
