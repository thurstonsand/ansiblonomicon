// node shot.mjs <out-dir>: renders each view and exercises the gestures through real pointer events.
import { spawn } from "node:child_process";
import fs from "node:fs";

const out = process.argv[2];
fs.mkdirSync(out, { recursive: true });
const profile = fs.mkdtempSync("/tmp/atlas3d-");
const chrome = spawn("/usr/bin/chromium", ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--use-angle=vulkan", "--ignore-gpu-blocklist", "--enable-gpu", "--no-first-run", "about:blank"], { stdio: "ignore" });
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
const run = async (expression) => (await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true })).result.result?.value;
await send("Runtime.enable");
await send("Page.enable");
// managed extensions open welcome tabs in front of a new profile, and a covered tab gets at most one frame a second
const tidy = setInterval(async () => {
  const others = (await fetch(`http://127.0.0.1:${port}/json`).then((r) => r.json())).filter((t) => t.type === "page" && t.id !== page.id);
  for (const t of others) await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`);
  if (others.length) await send("Page.bringToFront");
}, 300);
const settle = async () => {
  for (let i = 0, prev = -1; i < 120; i++) {
    await sleep(250);
    const n = await run("window.atlas && !atlas.busy ? atlas.draws : -1");
    if (logs.some((l) => l?.includes("context"))) { chrome.kill(); console.log("no GL context, rerun"); process.exit(75); }
    if (n > 0 && (n === prev || (prev > 0 && (await run("atlas.drifting"))))) return; // a drifting scene never stops drawing
    prev = n;
  }
  console.log("never settled", logs);
};
const open = async (query, width, height, mobile = false) => {
  await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: mobile ? 2 : 1, mobile });
  await send("Page.navigate", { url: `http://127.0.0.1:${process.env.PORT}/index.html?${query}` });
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
const expect = (label, got, want) => console.log(got === want ? "ok  " : "FAIL", label, got === want ? "" : `got ${got}, want ${want}`);

await import(process.argv[3]).then((m) => m.default({ open, shot, tap, run, settle, sleep, expect, send, on, logs }));
console.log("tab", await run("document.visibilityState"), "triangles", await run("atlas.info.render.triangles"), "draw calls", await run("atlas.info.render.calls"), "problems", [...new Set(logs)]);
clearInterval(tidy);
ws.close();
chrome.kill();
await sleep(800);
fs.rmSync(profile, { recursive: true, force: true });
