import { MODES } from "../climate.js";
import { FINGER, appear, bounces, passed, springs, swell } from "../motion.js";

const C = [140, 124], SWEEP = 270, polar = (deg, r) => [C[0] + r * Math.sin((deg * Math.PI) / 180), C[1] - r * Math.cos((deg * Math.PI) / 180)].map((v) => v.toFixed(2));
const KINDS = ["heat", "cool"];
let moves = "target_temp_low"; // in Auto, the target the buttons move: the last one touched

/** A ring of whole degrees. The arc is what the house still has to gain or lose; drag anywhere on the ring to turn the nearest target. */
export function dial(item, act) {
  const el = document.createElement("section"), { id, min, max } = item, at = (t) => ((t - min) / (max - min) - 0.5) * SWEEP;
  el.className = "dial";
  let ticks = "";
  for (let t = min; t <= max; t++) { const [x1, y1] = polar(at(t), 100), [x2, y2] = polar(at(t), 112); ticks += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" data-t="${t}"/>`; }
  el.innerHTML = `<svg viewBox="0 0 280 214">${KINDS.map((k) => `<path class="${k}"/>`).join("")}${ticks}<line class="now" x1="140" x2="140" y1="${C[1] - 112}" y2="${C[1] - 92}"/>${KINDS.map((k) => `<circle class="${k}" cx="140" cy="${C[1] - 106}" r="10" role="slider" aria-label="${MODES[k]} to" aria-valuemin="${min}" aria-valuemax="${max}"/>`).join("")}</svg><div class="reading"><span class="doing"></span><div class="aims"></div><span class="room"></span></div><div class="steps"><button aria-label="Cooler">−</button><button aria-label="Warmer">+</button></div><div class="modes"><i style="width:calc((100% - 6px) / ${item.modes.length})"></i>${item.modes.map((m) => `<button data-mode="${m}">${MODES[m]}</button>`).join("")}</div>`;
  const $ = (q) => el.querySelector(q), ring = $("svg"), lines = [...ring.querySelectorAll("[data-t]")], steps = el.querySelectorAll(".steps button"), knob = { heat: $("circle.heat"), cool: $("circle.cool") }, arc = { heat: $("path.heat"), cool: $("path.cool") };
  const target = (kind) => item.targets.find((t) => t.kind === kind), chosen = () => item.targets.find((t) => t.key === moves) ?? item.targets[0], working = (kind) => (item.action === `${kind}ing` ? 1 : 0);
  let grip = null, mode;
  const nowMark = $(".now"), place = (hop) => { nowMark.style.transform = `rotate(${at(item.now).toFixed(2)}deg) translateY(${(-10 * hop).toFixed(2)}px)`; };
  const hop = bounces(lines.length, (i, v) => {
    const t = min + i, deg = (at(t) * Math.PI) / 180;
    lines[i].style.transform = v ? `translate(${(10 * v * Math.sin(deg)).toFixed(2)}px, ${(-10 * v * Math.cos(deg)).toFixed(2)}px)` : "";
    lines[i].style.setProperty("--hop", v.toFixed(3));
    if (t === item.now) place(v);
  });
  // ticks stand out around a held marker, and hop when one goes by on its own
  const crowd = () => lines.forEach((_, i) => hop.to(i, grip ? swell(min + i - grip.value, 3.4) : 0));
  const was = {};

  const goals = () => Object.fromEntries([["now", item.now], ...KINDS.flatMap((k) => [...(target(k) ? [[k, target(k).value]] : []), [`${k}Shown`, target(k) ? 1 : 0], [`${k}Works`, working(k)]])]);
  const hand = springs({ heat: item.now, cool: item.now, ...goals() }, (v) => {
    for (const k of KINDS) {
      if (v[`${k}Shown`] > 0.3 && k in was && grip?.kind !== k) passed(was[k], v[k], 1, (t) => hop.kick(t - min));
      was[k] = v[k];
      knob[k].style.transform = `rotate(${at(v[k]).toFixed(2)}deg)`;
      knob[k].style.opacity = v[`${k}Shown`];
      const [a, b] = [at(v.now), at(v[k])], span = k === "heat" ? b - a : a - b, alpha = v[`${k}Works`] * v[`${k}Shown`];
      if (span > 0.3 && alpha > 0.01) { const [x1, y1] = polar(Math.min(a, b), 106), [x2, y2] = polar(Math.max(a, b), 106); arc[k].setAttribute("d", `M${x1} ${y1}A106 106 0 ${span > 180 ? 1 : 0} 1 ${x2} ${y2}`); }
      arc[k].style.opacity = span > 0.3 ? alpha * 0.8 * Math.min(1, span / 4) : 0;
    }
    const band = v.heatShown * v.coolShown > 0.5;
    for (const l of lines) { const t = +l.dataset.t, inside = t >= v.heat - 0.5 && t <= v.cool + 0.5; l.classList.toggle("between", band && inside); }
    for (const b of el.querySelectorAll("[data-kind]")) { const text = `${Math.round(v[b.dataset.kind])}`; if (b.textContent !== text) b.textContent = text; }
  });

  function update(next, how) {
    const before = item;
    item = next;
    if (before === next || before.now !== next.now) place(0);
    // a target that was not showing sets out from the one that was
    for (const k of KINDS) if (target(k) && hand.at[`${k}Shown`] < 0.05) { const other = KINDS.find((o) => o !== k); hand.put({ [k]: hand.at[`${other}Shown`] > 0.5 ? hand.at[other] : item.now }); }
    if (mode !== item.mode) {
      const first = mode === undefined;
      mode = item.mode;
      $(".aims").innerHTML = item.targets.length ? item.targets.map((t) => `<button data-aim="${t.key}" data-kind="${t.kind}">${Math.round(hand.at[t.kind])}</button>`).join("<i></i>") : "<b>Off</b>";
      for (const b of el.querySelectorAll("[data-aim]")) b.onclick = () => { moves = b.dataset.aim; update(item); };
      if (!first) appear($(".aims"), { opacity: 0, scale: 0.9 });
      $(".modes i").style.translate = `${item.modes.indexOf(mode) * 100}%`;
      for (const b of el.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === mode);
    }
    const doing = working("heat") || working("cool") ? item.action[0].toUpperCase() + item.action.slice(1) : item.targets.length ? "Holding" : "";
    if ($(".doing").textContent !== doing) { $(".doing").textContent = doing; if (before !== next) appear($(".doing"), { opacity: 0, translate: "0 5px" }); }
    $(".room").innerHTML = `Now <strong>${item.now}°</strong> · ${item.humidity}% humidity`;
    for (const k of KINDS) { const t = target(k); knob[k].toggleAttribute("data-key", !!t); if (t) { knob[k].dataset.key = t.key; knob[k].setAttribute("aria-valuenow", t.value); } knob[k].setAttribute("tabindex", t ? 0 : -1); knob[k].setAttribute("aria-hidden", !t); }
    for (const b of el.querySelectorAll("[data-aim]")) { const t = item.targets.find((t) => t.key === b.dataset.aim); b.classList.toggle("chosen", t === chosen()); b.setAttribute("aria-label", `${MODES[t.kind]} to ${t.value}°`); }
    for (const b of steps) b.disabled = !item.targets.length;
    // under a finger the knob follows the turn itself and settles on the whole degree when let go
    hand.to(grip ? { ...goals(), [grip.kind]: grip.value } : goals(), how);
  }
  const turn = (key, value, how) => { moves = key; update(act.aim(id, key, value), how); };
  steps.forEach((b, i) => { b.onclick = () => { turn(chosen().key, chosen().value + (i ? 1 : -1)); act.commit(id); }; });
  for (const b of el.querySelectorAll("[data-mode]")) b.onclick = () => act.mode(id, b.dataset.mode);
  ring.onkeydown = (e) => {
    const step = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const { key } = e.target.dataset;
    turn(key, item.targets.find((t) => t.key === key).value + step);
    act.commit(id);
  };
  // a drag moves the target by how far the finger turns, so a stray tap on the ring changes nothing
  const angle = (e) => { const r = ring.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * 280 - C[0], y = ((e.clientY - r.top) / r.height) * 214 - C[1]; return { deg: (Math.atan2(x, -y) * 180) / Math.PI, r: Math.hypot(x, y) }; };
  ring.onpointerdown = (e) => {
    const { deg, r } = angle(e);
    if (r < 76 || !item.targets.length) return;
    const near = item.targets.toSorted((a, b) => Math.abs(at(a.value) - deg) - Math.abs(at(b.value) - deg))[0];
    grip = { ...near, from: near.value, deg };
    knob[near.kind].classList.add("held");
    ring.setPointerCapture(e.pointerId);
    crowd();
  };
  ring.onpointermove = (e) => {
    if (!grip) return;
    const { deg } = angle(e), by = ((deg - grip.deg + 540) % 360) - 180;
    grip.deg = deg;
    grip.value = Math.min(max, Math.max(min, grip.value + (by / SWEEP) * (max - min)));
    turn(grip.key, Math.round(grip.value), FINGER);
    crowd();
  };
  ring.onpointerup = ring.onpointercancel = () => {
    if (!grip) return;
    const { key, kind, from } = grip;
    grip = null;
    crowd();
    knob[kind].classList.remove("held");
    if (item.targets.find((t) => t.key === key).value !== from) act.commit(id);
    else update(item);
  };
  update(item);
  return { el, update };
}
