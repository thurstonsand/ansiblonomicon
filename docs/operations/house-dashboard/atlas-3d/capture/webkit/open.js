// How long each room takes to open, against how long the camera takes to get there. Run by page.swift inside the page.
const say = (m) => webkit.messageHandlers.out.postMessage(m);
addEventListener("unhandledrejection", (e) => say(`rejected: ${e.reason}`)); addEventListener("error", (e) => say(`error: ${e.message}`));
(async () => {
  const frame = () => new Promise(requestAnimationFrame), nap = async (ms) => { for (const end = performance.now() + ms; performance.now() < end;) await frame(); };
  while (!window.atlas) await new Promise((r) => setTimeout(r, 200));
  const a = atlas, L = a.lab; performance.setResourceTimingBufferSize(5000); await a.aimed(); await nap(9000);
  for (const hour of [21, 14.5]) for (const id of ["living_room", "kitchen", "garage", "main_bedroom", "main_bath", "foyer", "screened_porch"]) {
    await L.shine(hour); a.setView("main"); await nap(400); while (a.busy) await frame(); await nap(500);
    const t = performance.now(), n = performance.getEntriesByType("resource").length; a.setView("main", id); let worst = 0, last = t, landed;
    let done; L.dressed().then(() => { done = performance.now() - t; });
    while (!done || L.tween()) { await frame(); const now = performance.now(); worst = Math.max(worst, now - last); last = now; if (!landed && !L.tween()) landed = now - t; }
    landed ??= performance.now() - t;
    const rs = performance.getEntriesByType("resource").slice(n);
    const times = rs.length ? `, first asked ${Math.round(Math.min(...rs.map((r) => r.startTime)) - t)}, last in ${Math.round(Math.max(...rs.map((r) => r.responseEnd)) - t)}` : "";
    say(`${id.padEnd(15)} ${hour} dressed ${Math.round(done)} landed ${Math.round(landed)} longest gap ${Math.round(worst)} | ${rs.length} files ${Math.round(rs.reduce((s, r) => s + r.decodedBodySize, 0) / 1000)} kB${times}`);
  }
  say("END");
})();
