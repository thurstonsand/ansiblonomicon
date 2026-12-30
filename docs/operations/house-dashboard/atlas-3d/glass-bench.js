import { illuminate } from "./controls/glass.js";
import "./controls/glass.css";

const main = document.querySelector("main"), slider = document.querySelector("input"), status = document.querySelector("small"), button = document.querySelector("button"), output = document.querySelector("output");
const items = [{ el: slider, level: () => ({ fraction: slider.valueAsNumber / 100, rgb: [255, 176, 81] }) }];
for (const [i, title] of ["Devices & services", "Automations & scenes", "Areas, labels & zones", "Apps", "Marketplace", "Dashboards", "Connectivity", "Voice assistants", "People", "System", "Tools", "About", "Lights", "Climate", "Doors", "Energy"].entries()) {
  const el = document.createElement("article"), icon = document.createElement("i");
  el.className = "atlas-row";
  icon.style.background = ["#235fcd", "#458a36", "#dc7532", "#db9a20", "#8044ec", "#bd355a"][i % 6];
  icon.textContent = title[0]; el.append(icon, title); main.append(el); items.push({ el, icon });
}
let glass = illuminate(main, items, false);
function dim() {
  output.textContent = `${slider.value}%`;
  slider.style.setProperty("--level", output.textContent);
  glass?.redraw();
}
slider.oninput = dim;
if (!glass) { status.textContent = "WebGL2 unavailable. Try Safari."; button.disabled = true; }
const frame = () => new Promise(requestAnimationFrame);
button.onclick = async () => {
  button.disabled = true;
  const screen = [innerWidth, innerHeight, devicePixelRatio], data = [];
  let interrupted = false;
  const stop = () => { interrupted = true; };
  document.addEventListener("visibilitychange", stop);
  const lock = await navigator.wakeLock?.request("screen").catch(() => null);
  try {
    for (const enabled of [false, true]) {
      for (const phase of ["Scroll", "Dimmer"]) {
        glass?.remove();
        const list = phase === "Scroll";
        main.className = list ? "in-list" : "in-dimmer";
        main.scrollTop = 0;
        glass = enabled ? illuminate(main, list ? items.slice(1) : [items[0]], false) : null;
        await frame(); await frame();
        const layer = main.querySelector("canvas");
        status.textContent = `${enabled ? "2/2 · Glass" : "1/2 · Baseline"} · ${phase}${lock ? "" : " · Keep awake"}`;
        const gaps = [], start = await frame();
        let last = start, drift = 0, widthSpread = 0;
        while (last - start < 5000) {
          const t = await frame();
          if (interrupted || innerWidth !== screen[0]) { status.textContent = "Interrupted. Keep the same orientation and retry."; return; }
          gaps.push(t - last); last = t;
          const wave = (1 - Math.cos(4 * Math.PI * Math.min(1, (t - start) / 5000))) / 2;
          if (list) {
            main.scrollTop = (main.scrollHeight - main.clientHeight) * wave;
            const origin = layer?.getBoundingClientRect(), widths = [];
            for (const { el } of items.slice(1)) {
              const rect = el.getBoundingClientRect();
              widths.push(rect.width);
              if (!enabled) continue;
              const pane = glass.panes.get(el);
              drift = Math.max(drift, Math.abs(rect.x - origin.x - pane.x), Math.abs(rect.y - origin.y - pane.y), Math.abs(rect.width - pane.w), Math.abs(rect.height - pane.h));
            }
            widthSpread = Math.max(widthSpread, Math.max(...widths) - Math.min(...widths));
          } else { slider.value = 15 + 80 * wave; dim(); }
        }
        gaps.sort((a, b) => a - b);
        data.push({ enabled, phase, frames: gaps.length, p95: gaps[Math.ceil(gaps.length * .95) - 1], worst: gaps.at(-1), late: gaps.filter(gap => gap > 50).length, ...(list && { widthSpread }), ...(list && enabled && { drift }) });
      }
    }
  } finally {
    document.removeEventListener("visibilitychange", stop);
    await lock?.release();
    glass?.remove(); main.className = ""; main.scrollTop = 0;
    glass = illuminate(main, items, false);
    button.disabled = data.length === 4;
    button.textContent = "Again";
  }
  const summary = `Scroll ${Math.round(data[2].p95)} ms, dimmer ${Math.round(data[3].p95)} ms (p95). Drift ${data[2].drift.toFixed(1)} px.`;
  status.textContent = `${summary} Checking row edges…`;
  await frame(); await frame();
  const edges = items.slice(1).map(({ el }) => el.getBoundingClientRect().right);
  const rightSpread = Math.max(...edges) - Math.min(...edges);
  const body = JSON.stringify({ session: crypto.randomUUID(), device: { screen }, sent: Date.now(), build: "glass-7", log: [{ kind: "glass", data, edges, rightSpread }] });
  const saved = await fetch("metrics", { method: "POST", body }).then(r => r.ok, () => false);
  status.textContent = `${saved ? "Sent" : "Upload failed"} · ${summary} Right edge spread ${rightSpread.toFixed(1)} px.`;
  button.disabled = false;
};
