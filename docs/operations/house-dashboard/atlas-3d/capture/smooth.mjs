// Plays each interaction in real time and reports the gaps between frames the page managed. SLOW=4 divides the processor's speed, to stand in for a weaker device.
export default async ({ open, run, sleep, send, expect }) => {
  const J = (e) => run(`JSON.stringify(${e})`).then(JSON.parse);
  const mid = (q, fx = 0.5, fy = 0.5) => J(`(({ left, top, width, height }) => [left + width * ${fx}, top + height * ${fy}])(document.querySelector('${q}').getBoundingClientRect())`);
  const mouse = (type, [x, y]) => send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: 1, clickCount: 1 });
  const click = async (p) => { await mouse("mousePressed", p); await mouse("mouseReleased", p); };
  const measure = async (label, act, ms = 1200) => {
    await run(`(() => { const g = (window.gaps = []); let was = performance.now(); window.watching = true; requestAnimationFrame(function f(t) { g.push(t - was); was = t; if (window.watching) requestAnimationFrame(f); }); })()`);
    await act(); await sleep(ms);
    const g = (await J("(window.watching = false, window.gaps.slice(1))")).sort((a, b) => a - b), worst = g.at(-1), p95 = g[Math.floor(g.length * 0.95)];
    console.log(`${worst < 50 ? "ok  " : "SLOW"} ${label.padEnd(34)} typical ${g[g.length >> 1].toFixed(1)} ms, 95% under ${p95.toFixed(1)}, worst ${worst.toFixed(1)}, ${g.length} frames`);
  };
  const drag = async (from, to, steps = 40) => { await mouse("mousePressed", from); for (let i = 1; i <= steps; i++) { await mouse("mouseMoved", from.map((v, k) => v + ((to[k] - v) * i) / steps)); await sleep(12); } await mouse("mouseReleased", to); };
  await open("view=main&hour=20", ...(process.env.SLOW ? [402, 874, true] : [1280, 800])); await run("localStorage.clear()"); await sleep(2500);
  if (process.env.SLOW) await send("Emulation.setCPUThrottlingRate", { rate: +process.env.SLOW });
  await measure("open the living room, first time", () => run(`atlas.setView("main", "living_room")`), 3500);
  await measure("back to the floor", () => run(`document.querySelector("#back").click()`), 1500);
  await measure("open it again", () => run(`atlas.setView("main", "living_room")`), 1500);
  await measure("straight to the bedroom", () => run(`atlas.setView("main", "main_bedroom")`), 3500);
  await run(`atlas.setView("main", "living_room")`); await sleep(2500);
  await measure("turn a card off", async () => click(await mid(".power"))); await measure("turn it on", async () => click(await mid(".power")));
  await measure("drag a card's level", async () => drag(await mid(".card", 0.4), await mid(".card", 0.7)));
  await measure("change scene", async () => click(await mid(".scenes button:last-child")));
  await run(`atlas.setView("main", "foyer")`); await sleep(1500);
  await measure("turn the dial", async () => drag(await mid(".dial svg", 0.5, 0.08), await mid(".dial svg", 0.85, 0.35)));
  await measure("dial to Auto", async () => click(await mid("[data-mode=heat_cool]")));
};
