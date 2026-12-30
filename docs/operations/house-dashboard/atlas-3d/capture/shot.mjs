// node shot.mjs <out-dir>: renders each view and exercises the gestures through real pointer events.
import { spawn } from "node:child_process";
import fs from "node:fs";

const out = process.argv[2];
fs.mkdirSync(out, { recursive: true });
const profile = fs.mkdtempSync("/tmp/atlas3d-");
const chrome = spawn("/usr/bin/chromium", ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--use-angle=vulkan", "--ignore-gpu-blocklist", "--enable-gpu", "--no-first-run", "--disable-extensions", "--disable-component-update", "about:blank"], { stdio: "ignore", detached: true });
// agents run this under `timeout`, so clean up on signals too; Chromium's helpers outlive it and write the profile back unless the whole group goes
process.on("exit", () => {
  process.kill(-chrome.pid, "SIGKILL");
  fs.rmSync(profile, { recursive: true, force: true, maxRetries: 10 });
});
for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(signal, () => process.exit(1));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let page, port; // Chromium picks a free one and writes it down, so several checkouts can run this at once
for (let i = 0; i < 100 && !page; i++) {
  await sleep(200);
  port ??= fs.existsSync(`${profile}/DevToolsActivePort`) ? fs.readFileSync(`${profile}/DevToolsActivePort`, "utf8").split("\n")[0] : undefined;
  if (!port) continue;
  page = await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json()).then((l) => l.find((t) => t.type === "page")).catch(() => null);
}
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let id = 0;
const waiting = new Map(), heard = new Map(), logs = [], on = (method, then) => heard.set(method, then);
ws.onmessage = ({ data }) => {
  const m = JSON.parse(data);
  heard.get(m.method)?.(m.params);
  if (m.id) waiting.get(m.id)(m);
  else if (m.method === "Runtime.exceptionThrown") logs.push(m.params.exceptionDetails.exception?.description);
  else if (m.method === "Runtime.consoleAPICalled" && ["error", "warning"].includes(m.params.type)) logs.push(m.params.args.map((a) => a.value).join(" ").slice(0, 600));
};
const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const run = async (expression) => {
  const { result, error } = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (error || result.exceptionDetails) throw new Error(error?.message ?? result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
  return result.result.value;
};
await send("Runtime.enable");
await send("Page.enable");
const settle = async () => {
  for (let i = 0, prev = -1; i < 120; i++) {
    await sleep(250);
    const n = await run("window.atlas && !atlas.busy ? atlas.draws : -1");
    if (logs.some((l) => l?.includes("context"))) { console.log("no GL context, rerun"); process.exit(75); }
    if (n > 0 && (n === prev || (prev > 0 && (await run("atlas.drifting"))))) return; // a drifting scene never stops drawing
    prev = n;
  }
  throw Error(`never settled: ${logs.join("; ")}`);
};
const open = async (query, width, height, mobile = false) => {
  const metrics = await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: mobile ? 2 : 1, mobile });
  if (metrics.error) throw Error(metrics.error.message);
  const { error, result } = await send("Page.navigate", { url: `http://127.0.0.1:${process.env.PORT}/index.html?${query}` });
  if (error || result.errorText) throw Error(error?.message ?? result.errorText);
  await sleep(600);
  await settle();
  await run("atlas.aimed().then(() => 0)");
  await settle();
};
const shot = async (name) => fs.writeFileSync(`${out}/${name}.png`, Buffer.from((await send("Page.captureScreenshot")).result.data, "base64"));
const tap = async ([x, y], hold = 60) => {
  await send("Input.dispatchMouseEvent", { type: "mousePressed", x, y, button: "left", clickCount: 1 });
  await sleep(hold);
  await send("Input.dispatchMouseEvent", { type: "mouseReleased", x, y, button: "left", clickCount: 1 });
  await settle();
};
const expect = (label, got, want) => {
  if (got !== want) process.exitCode = 1;
  console.log(got === want ? "ok  " : "FAIL", label, got === want ? "" : `got ${got}, want ${want}`);
};

await import(process.argv[3]).then((m) => m.default({ open, shot, tap, run, settle, sleep, expect, send, on, logs }));
console.log("tab", await run("document.visibilityState"), "triangles", await run("window.atlas?.info.render.triangles"), "draw calls", await run("window.atlas?.info.render.calls"), "problems", [...new Set(logs)]);
if (await run("window.atlas?.lab.renderer.getContext().getError()")) throw new Error("The graphics card refused something");
process.exit();
