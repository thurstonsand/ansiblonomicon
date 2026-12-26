import { MODES } from "../climate.js";

const C = [140, 124], SWEEP = 270, polar = (deg, r) => [C[0] + r * Math.sin((deg * Math.PI) / 180), C[1] - r * Math.cos((deg * Math.PI) / 180)].map((v) => v.toFixed(1));
let moves = "target_temp_low"; // in Auto, the target the buttons move: the last one touched

/** A ring of whole degrees. The arc is what the house still has to gain or lose; drag anywhere on the ring to turn the nearest target. */
export function dial(item, act) {
  const el = document.createElement("section"), { min, max } = item, at = (t) => ((t - min) / (max - min) - 0.5) * SWEEP;
  el.className = "dial";
  el.innerHTML = `<svg viewBox="0 0 280 214"></svg><div class="reading"><span class="doing"></span><div class="aims"></div><span>Now <strong>${item.now}°</strong> · ${item.humidity}% humidity</span></div><div class="steps"><button aria-label="Cooler">−</button><button aria-label="Warmer">+</button></div><div class="modes">${item.modes.map((m) => `<button data-mode="${m}" aria-pressed="${m === item.mode}">${MODES[m]}</button>`).join("")}</div>`;
  const ring = el.querySelector("svg"), steps = el.querySelectorAll(".steps button");
  let targets = item.targets;
  const chosen = () => targets.find((t) => t.key === moves) ?? targets[0];
  function show({ targets: next, action }) {
    targets = next;
    const [low, high] = targets.map((t) => t.value), working = targets.find((t) => action === `${t.kind}ing`);
    let ticks = "";
    for (let t = min; t <= max; t++) {
      const now = t === item.now, [x1, y1] = polar(at(t), now ? 92 : 100), [x2, y2] = polar(at(t), 112);
      ticks += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${now ? "now" : t >= low && t <= high ? "between" : ""}"/>`;
    }
    let arc = "";
    if (working) {
      const [a, b] = [item.now, working.value].sort((m, n) => m - n), [x1, y1] = polar(at(a), 106), [x2, y2] = polar(at(b), 106);
      arc = `<path class="${working.kind}" d="M${x1} ${y1}A106 106 0 ${at(b) - at(a) > 180 ? 1 : 0} 1 ${x2} ${y2}"/>`;
    }
    const held = ring.contains(document.activeElement) && document.activeElement.dataset.key;
    ring.innerHTML = ticks + arc + targets.map((t) => { const [x, y] = polar(at(t.value), 106); return `<circle class="${t.kind}" cx="${x}" cy="${y}" r="10" data-key="${t.key}" role="slider" tabindex="0" aria-label="${MODES[t.kind]} to" aria-valuemin="${min}" aria-valuemax="${max}" aria-valuenow="${t.value}"/>`; }).join("");
    if (held) ring.querySelector(`[data-key=${held}]`).focus();
    el.querySelector(".doing").textContent = working ? action[0].toUpperCase() + action.slice(1) : targets.length ? "Holding" : "";
    el.querySelector(".aims").innerHTML = targets.length ? targets.map((t) => `<button data-aim="${t.key}" aria-label="${MODES[t.kind]} to ${t.value}°" class="${t === chosen() ? "chosen" : ""}">${t.value}</button>`).join("<i></i>") : "<b>Off</b>";
    for (const b of el.querySelectorAll("[data-aim]")) b.onclick = () => { moves = b.dataset.aim; show({ targets, action }); };
    for (const b of steps) b.disabled = !targets.length;
  }
  const turn = (key, value) => { moves = key; show(act.aim(item.id, key, value)); };
  steps.forEach((b, i) => { b.onclick = () => { turn(chosen().key, chosen().value + (i ? 1 : -1)); act.commit(item.id); }; });
  for (const b of el.querySelectorAll("[data-mode]")) b.onclick = () => act.mode(item.id, b.dataset.mode);
  ring.onkeydown = (e) => {
    const step = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const { key } = e.target.dataset;
    turn(key, targets.find((t) => t.key === key).value + step);
    act.commit(item.id);
  };
  // a drag moves the target by how far the finger turns, so a stray tap on the ring changes nothing
  let grip = null;
  const angle = (e) => { const r = ring.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * 280 - C[0], y = ((e.clientY - r.top) / r.height) * 214 - C[1]; return { deg: (Math.atan2(x, -y) * 180) / Math.PI, r: Math.hypot(x, y) }; };
  ring.onpointerdown = (e) => {
    const { deg, r } = angle(e);
    if (r < 76 || !targets.length) return;
    const near = targets.toSorted((a, b) => Math.abs(at(a.value) - deg) - Math.abs(at(b.value) - deg))[0];
    grip = { key: near.key, value: near.value, from: near.value, deg };
    ring.setPointerCapture(e.pointerId);
  };
  ring.onpointermove = (e) => {
    if (!grip) return;
    const { deg } = angle(e), by = ((deg - grip.deg + 540) % 360) - 180;
    grip.deg = deg;
    grip.value = Math.min(max, Math.max(min, grip.value + (by / SWEEP) * (max - min)));
    if (Math.round(grip.value) !== targets.find((t) => t.key === grip.key).value) turn(grip.key, Math.round(grip.value));
  };
  ring.onpointerup = ring.onpointercancel = () => {
    const moved = grip && targets.find((t) => t.key === grip.key).value !== grip.from;
    grip = null;
    if (moved) act.commit(item.id);
  };
  show(item);
  return el;
}
