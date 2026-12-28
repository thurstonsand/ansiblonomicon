// Counts how often labels jump, appear or vanish while the view turns. Run by page.swift inside the page.
const say = (m) => webkit.messageHandlers.out.postMessage(m);
(async () => {
  const frame = () => new Promise(requestAnimationFrame), nap = async (ms) => { for (const end = performance.now() + ms; performance.now() < end;) await frame(); };
  while (!window.atlas) await new Promise((r) => setTimeout(r, 200));
  const a = atlas, L = a.lab, { THREE, camera, controls, anchors, floors } = L; await a.aimed(); await nap(7000); await L.shine(21); for (const n of ["Front door", "Garage", "TV", "Music", "Heating"]) if (!a.sims[n].on()) a.sims[n].go(); a.refresh();
  const names = document.querySelector("#bar .names:not([data-topic])"); names?.click();
  a.setView("main"); await nap(300); while (a.busy) await frame(); await nap(800); dispatchEvent(new Event("pointerdown"));
  const w = innerWidth, h = innerHeight, v = new THREE.Vector3(), theta = controls.getAzimuthalAngle(); let hops = 0, flips = 0, far = 0, was = new Map(), start = performance.now(), gaps = [], last = start; const rest = [...document.querySelectorAll(".tag.show")].length;
  while (performance.now() - start < 6000) {
    const t = performance.now() - start, s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)); s.theta = theta + 0.6 * Math.sin(t / 700); camera.position.setFromSpherical(s).add(controls.target); camera.lookAt(controls.target); controls.dispatchEvent({ type: "change" }); await frame(); await 0;
    const n = performance.now(); gaps.push(n - last); last = n; const now = new Map();
    for (const p of anchors) { if (!p.el.classList.contains("show") || getComputedStyle(p.el).visibility === "hidden") continue; const g = floors[p.floor].group.position; v.set(p.x / 12 + g.x, p.h / 12 + g.y, p.z / 12 + g.z).project(camera); const m = new DOMMatrix(p.el.style.transform); now.set(p, [m.e - (v.x + 1) / 2 * w, m.f - (1 - v.y) / 2 * h]); }
    if (was.size || now.size) { for (const [p, at] of now) { const b = was.get(p); if (!b) flips++; else { const d = Math.hypot(at[0] - b[0], at[1] - b[1]); if (d > 8) { hops++; far = Math.max(far, d); } } } for (const p of was.keys()) if (!now.has(p)) flips++; } was = now;
  }
  gaps.sort((x, y) => x - y);
  say(`${(new URLSearchParams(location.search).get("ui") || "now").padEnd(7)} at rest ${rest} tags; in 6 s of turning: ${hops} hops (up to ${Math.round(far)} px), ${flips} appear or vanish; late frames ${(100 * gaps.filter((x) => x > 21).length / gaps.length).toFixed(1)}%`); say("END");
})();
