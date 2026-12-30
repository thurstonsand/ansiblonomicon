// Times a frame with one thing at a time taken away, to find what a frame is spent on. Run by page.swift inside the page.
const LEVERS = (L) => {
  const gone = (pick) => () => { const ms = new Set(); L.scene.traverse((o) => { if (o.isMesh && o.material.visible && pick(o)) ms.add(o.material); }); for (const m of ms) m.visible = false; return () => { for (const m of ms) m.visible = true; }; };
  const dark = () => { const olds = Object.values(L.floors).map((f) => { const s = f.step; f.step = function (...a) { const r = s.apply(this, a); f.uniforms.count.value = 0; for (const m of f.modeled.values()) m.uniforms.lamps.value = 0; return r; }; return () => { f.step = s; }; }); return () => olds.forEach((u) => u()); };
  const inYard = (o) => { for (; o; o = o.parent) if (o === L.yard.group) return true; return false; };
  const roomy = (o) => L.modeled.some((m) => o.material.uniforms?.light && o.material.uniforms.edges === m.uniforms.edges);
  const nosun = () => { const v = L.shared.sunColor.value.clone(); L.shared.sunColor.value.set(0, 0, 0); return () => L.shared.sunColor.value.copy(v); };
  return { base: () => () => {}, dark, nosun, darkboth: () => { const a = dark(), b = nosun(); return () => { a(); b(); }; }, norooms: gone(roomy), noyard: gone(inYard), nostanding: gone((o) => Object.values(L.floors).some((f) => f.standing === o)), nothing: gone(() => true), half: () => { L.ratio(1); return () => L.ratio(L.SHARP); } };
};
const say = (m) => webkit.messageHandlers.out.postMessage(m);
addEventListener("unhandledrejection", (e) => say(`rejected: ${e.reason}`)); addEventListener("error", (e) => say(`error: ${e.message}`));
(async () => {
  const frame = () => new Promise(requestAnimationFrame), nap = async (ms) => { for (const end = performance.now() + ms; performance.now() < end;) await frame(); };
  while (!window.atlas) await new Promise((r) => setTimeout(r, 200));
  const a = atlas, L = a.lab, { renderer } = L, gl = renderer.getContext(), px = new Uint8Array(4);
  await a.aimed(); await nap(9000);
  const levers = LEVERS(L);
  for (const hour of [14.5, 21]) for (const id of [null, "living_room", "kitchen", "garage", "main_bedroom"]) {
    await L.shine(hour); a.setView("main", id); await nap(400); await L.dressed(); while (a.busy) await frame(); await nap(600);
    const sum = {}; for (const k in levers) sum[k] = [];
    for (let round = 0; round < 4; round++) for (const k in levers) {
      const undo = levers[k](); const one = () => { L.draw(performance.now() / 1000, 0.016); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
      one(); one(); const t = performance.now(); for (let i = 0; i < 10; i++) one(); sum[k].push((performance.now() - t) / 10); undo(); await frame();
    }
    say(`${(id ?? "floor").padEnd(14)} ${hour > 18 ? "night" : "day  "} ` + Object.entries(sum).map(([k, v]) => `${k} ${v.sort((x, y) => x - y).slice(0, 2).reduce((x, y) => x + y) .toFixed(1) / 2}`.replace(/(\d+\.\d{1,2})\d*/, "$1")).join("  "));
  }
  say("END");
})();
