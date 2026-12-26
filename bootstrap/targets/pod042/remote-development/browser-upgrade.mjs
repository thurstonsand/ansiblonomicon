// Bring the running Browse relay and the desktop Chromium's extensions up to their installed versions.
import { execFileSync } from "node:child_process";
import { readdirSync } from "node:fs";

const EXTENSIONS = `${process.env.HOME}/.config/chromium-desktop/Default/Extensions`;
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

// Chromium stages an extension update until the extension goes idle, which an open native
// messaging port or relay socket never lets happen. Reloading it installs the staged version.
// chrome://extensions exposes the reload, and the versions running, to any page CDP opens there.
// The package watcher may have just restarted Chromium, so DevTools can take a few seconds.
const open = async (waited = 0) => {
  try {
    return await (await fetch(`${DEVTOOLS}/json/new`, { method: "PUT" })).json();
  } catch (error) {
    if (waited === 30) throw error;
    await new Promise((resolve) => setTimeout(resolve, 1000));
    return open(waited + 1);
  }
};
const page = await open();
try {
  const socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = reject;
  });
  let id = 0;
  const pending = new Map();
  socket.onmessage = (message) => {
    const reply = JSON.parse(message.data);
    pending.get(reply.id)?.(reply);
  };
  const send = (method, params) => {
    id += 1;
    const reply = new Promise((resolve) => pending.set(id, resolve));
    socket.send(JSON.stringify({ id, method, params }));
    return reply;
  };
  const evaluate = async (expression) => {
    const { result } = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception.description);
    return result.result.value;
  };
  // /json/new?<url> can return while the tab still shows a blank page that counts as loaded.
  // Page.navigate replies once the new document is in place, so the load wait below sees that one.
  await send("Page.navigate", { url: "chrome://extensions" });
  await evaluate("new Promise((resolve) => document.readyState === 'complete' ? resolve() : addEventListener('load', resolve))");
  const running = async () =>
    Object.fromEntries(
      (await evaluate("chrome.developerPrivate.getExtensionsInfo({})")).map((e) => [e.id, e]),
    );
  // Store and policy installs are the ones that update; component and unpacked extensions don't.
  const updating = Object.values(await running()).filter((e) => e.location === "THIRD_PARTY");
  for (const extension of updating) {
    const latest = readdirSync(`${EXTENSIONS}/${extension.id}`)
      .map((dir) => dir.replace(/_\d+$/, ""))
      .reduce((a, b) => (newer(b, a) ? b : a));
    if (!newer(latest, extension.version)) continue;
    console.log(`${extension.name} runs ${extension.version} with ${latest} staged; reloading it.`);
    await evaluate(`chrome.developerPrivate.reload(${JSON.stringify(extension.id)}, { failQuietly: true })`);
    const now = (await running())[extension.id].version;
    if (now !== latest) throw new Error(`${extension.name} still runs ${now} after reloading`);
  }
  socket.close();
} finally {
  await fetch(`${DEVTOOLS}/json/close/${page.id}`);
}
