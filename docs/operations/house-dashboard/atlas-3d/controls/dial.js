import { MODES, cancelClimate, limits } from "../climate.js";
import { FINGER, appear, embers, near, passed, springs } from "../motion.js";
import { LIFT, share } from "./light.js";

const C = [140, 124], R = 88, DISC = 73, BEAD = 12.5, SWEEP = 270, polar = (deg, r) => [C[0] + r * Math.sin((deg * Math.PI) / 180), C[1] - r * Math.cos((deg * Math.PI) / 180)].map((v) => v.toFixed(2));
const KINDS = ["heat", "cool"];
/** The theme's heat and cool colors as numbers. */
const tone = (kind) => { const hex = getComputedStyle(document.documentElement).getPropertyValue(`--${kind}`).trim(); return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)); };
let moves = "target_temp_low"; // in Auto, the target the buttons move: the last one touched

/** A ring of whole degrees. The arc is what the house still has to gain or lose; drag anywhere on the ring to turn the nearest target. */
export function dial(item, act) {
  const el = document.createElement("section"), { id, min, max } = item, at = (t) => ((t - min) / (max - min) - 0.5) * SWEEP;
  el.className = "dial";
  const line = (t) => { const [x1, y1] = polar(at(t), 101), [x2, y2] = polar(at(t), 112); return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" data-t="${t}"${t % 5 ? "" : ' class="fifth"'}/>`; };
  const ticks = Array.from({ length: max - min + 1 }, (_, i) => line(min + i)).join(""), [x, y] = polar(-SWEEP / 2, R), [X, Y] = polar(SWEEP / 2, R), top = C[1] - R;
  el.innerHTML = `<svg viewBox="0 0 280 214"><circle class="disc" cx="${C[0]}" cy="${C[1]}" r="${DISC}"/><g class="ticks">${ticks}</g>${KINDS.map((k) => `<g class="embers ${k}">${ticks}</g>`).join("")}<path class="track" d="M${x} ${y}A${R} ${R} 0 1 1 ${X} ${Y}"/>${KINDS.map((k) => `<path class="arc ${k}"/>`).join("")}<circle class="now" cx="${C[0]}" cy="${top}" r="3.6"/>${KINDS.map((k) => `<g class="knob ${k}"><circle cx="${C[0]}" cy="${top}" r="${BEAD}" role="slider" aria-label="${MODES[k]} to" aria-valuemin="${min}" aria-valuemax="${max}"/><circle class="core" cx="${C[0]}" cy="${top}" r="4.6"/></g>`).join("")}</svg><span class="humid"></span><span class="doing"></span><div class="reading"><div class="aims"></div><span class="room-now"></span></div><div class="steps"><button aria-label="Cooler">−</button><button aria-label="Warmer">+</button></div><div class="modes"><i style="width:calc((100% - 6px) / ${item.modes.length})"></i>${item.modes.map((m) => `<button data-mode="${m}">${MODES[m]}</button>`).join("")}</div>`;
  const $ = (q) => el.querySelector(q), each = (q) => Object.fromEntries(KINDS.map((k) => [k, $(`${q}.${k}`)]));
  const ring = $("svg"), lines = [...$(".ticks").children], steps = el.querySelectorAll(".steps button"), knob = each(".knob"), arc = each(".arc"), glow = each(".embers"), handle = { heat: knob.heat.firstChild, cool: knob.cool.firstChild };
  const target = (kind) => item.targets.find((t) => t.kind === kind), chosen = () => item.targets.find((t) => t.key === moves) ?? item.targets[0], working = (kind) => (item.action === `${kind}ing` ? 1 : 0);
  let grip = null, mode, light, timer;
  const press = { heat: 0, cool: 0 }, relight = () => light?.shine(), surge = embers(2, (i, v) => { press[KINDS[i]] = v; knob[KINDS[i]].style.setProperty("--press", v.toFixed(3)); relight(); });
  const lit = Object.fromEntries(KINDS.map((k) => [k, embers(lines.length, (i, v) => { glow[k].children[i].style.opacity = v.toFixed(3); })])), was = {};
  /** Ticks burn between the room and where it is heading, and brightest around a held marker. */
  const shine = (v) => { for (const k of KINDS) { const [a, b] = [item.now, v[k]].sort((m, n) => m - n), ahead = k === "heat" ? v[k] > item.now : v[k] < item.now; lines.forEach((_, i) => { const t = min + i; lit[k].to(i, Math.max(working(k) && ahead && target(k) && t >= a && t <= b ? 0.62 : 0, grip?.kind === k ? near(t - grip.value, 2.2) : 0)); }); } };

  const now = () => Math.max(min, Math.min(max, item.now ?? min));
  const goals = () => Object.fromEntries([["now", now()], ...KINDS.flatMap((k) => [...(target(k) ? [[k, target(k).value]] : []), [`${k}Shown`, target(k) ? 1 : 0], [`${k}Works`, working(k)], [`${k}Held`, grip?.kind === k ? 1 : 0]])]);
  const hand = springs({ heat: now(), cool: now(), ...goals() }, (v) => {
    for (const k of KINDS) {
      if (v[`${k}Shown`] > 0.3 && k in was && grip?.kind !== k) passed(was[k], v[k], 1, (t) => lit[k].flash(t - min));
      was[k] = v[k];
      knob[k].style.transform = `rotate(${at(v[k]).toFixed(2)}deg)`;
      knob[k].style.opacity = v[`${k}Shown`];
      const [a, b] = [at(v.now), at(v[k])], span = k === "heat" ? b - a : a - b, alpha = v[`${k}Works`] * v[`${k}Shown`];
      if (span > 0.3 && alpha > 0.01) { const [x1, y1] = polar(Math.min(a, b), R), [x2, y2] = polar(Math.max(a, b), R); arc[k].setAttribute("d", `M${x1} ${y1}A${R} ${R} 0 ${span > 180 ? 1 : 0} 1 ${x2} ${y2}`); }
      arc[k].style.opacity = span > 0.3 ? alpha * Math.min(1, span / 4) : 0;
    }
    $(".now").style.transform = `rotate(${at(v.now).toFixed(2)}deg)`;
    const band = v.heatShown * v.coolShown > 0.5;
    for (const l of lines) { const t = +l.dataset.t; l.classList.toggle("between", band && t >= v.heat - 0.5 && t <= v.cool + 0.5); }
    for (const b of el.querySelectorAll("[data-kind]")) { const text = `${Math.round(v[b.dataset.kind])}`; if (b.textContent !== text) b.textContent = text; }
    shine(v);
    relight();
  });

  function update(next, how) {
    const before = item;
    item = next;
    // a target that was not showing sets out from the one that was
    for (const k of KINDS) if (target(k) && hand.at[`${k}Shown`] < 0.05) { const other = KINDS.find((o) => o !== k); hand.put({ [k]: hand.at[`${other}Shown`] > 0.5 ? hand.at[other] : now() }); }
    if (mode !== item.mode || before.targets.length !== item.targets.length) {
      clearTimeout(timer);
      timer = undefined;
      if (grip) { surge.to(KINDS.indexOf(grip.kind), 0); grip = null; }
      const first = mode === undefined;
      mode = item.mode;
      $(".aims").innerHTML = item.targets.length ? item.targets.map((t) => `<button data-aim="${t.key}" data-kind="${t.kind}">${Math.round(hand.at[t.kind])}</button>`).join("<i></i>") : mode === "off" ? "<b>Off</b>" : "<b>—</b>";
      for (const b of el.querySelectorAll("[data-aim]")) b.onclick = () => { moves = b.dataset.aim; update(item); };
      if (!first) appear($(".aims"), { opacity: 0, scale: 0.9 });
      $(".modes").dataset.mode = mode;
      $(".modes i").style.translate = `${item.modes.indexOf(mode) * 100}%`;
      for (const b of el.querySelectorAll(".modes button")) b.setAttribute("aria-pressed", b.dataset.mode === mode);
    }
    const doing = working("heat") || working("cool") ? item.action[0].toUpperCase() + item.action.slice(1) : item.targets.length ? "Holding" : "";
    if ($(".doing").textContent !== doing) { $(".doing").textContent = doing; if (before !== next) appear($(".doing"), { opacity: 0, translate: "0 5px" }); }
    $(".now").style.opacity = item.now == null ? 0 : 1;
    $(".room-now").innerHTML = item.now == null ? "" : `Now <strong>${item.now}°</strong>`;
    $(".humid").textContent = item.humidity == null ? "" : `${item.humidity}% humidity`;
    for (const k of KINDS) {
      const t = target(k), h = handle[k];
      h.toggleAttribute("data-key", !!t);
      h.setAttribute("tabindex", t ? 0 : -1);
      h.setAttribute("aria-hidden", !t);
      if (t) {
        const [lo, hi] = limits(t.key, min, max);
        h.dataset.key = t.key;
        h.setAttribute("aria-valuemin", lo);
        h.setAttribute("aria-valuemax", hi);
        h.setAttribute("aria-valuenow", t.value);
      }
    }
    for (const b of el.querySelectorAll("[data-aim]")) { const t = item.targets.find((t) => t.key === b.dataset.aim); b.classList.toggle("chosen", t === chosen()); b.setAttribute("aria-label", `${MODES[t.kind]} to ${t.value}°`); }
    for (const b of steps) b.disabled = !item.targets.length;
    // under a finger the knob follows the turn itself and settles on the whole degree when let go
    hand.to(grip ? { ...goals(), [grip.kind]: grip.value } : goals(), how);
    shine(hand.at);
  }
  const turn = (key, value, how) => { moves = key; update(act.aim(id, key, value), how); };
  // A run of steps, even across both targets, shares one preview and one commit.
  const commit = () => { clearTimeout(timer); timer = undefined; act.commit(id); };
  const nudge = (t, by) => {
    if (!t || grip) return;
    turn(t.key, t.value + by);
    clearTimeout(timer);
    timer = setTimeout(commit, 700);
  };
  steps.forEach((b, i) => { b.onclick = () => nudge(chosen(), i ? 1 : -1); });
  for (const b of el.querySelectorAll(".modes button")) b.onclick = () => { clearTimeout(timer); timer = undefined; act.mode(id, b.dataset.mode); };
  ring.onkeydown = (e) => {
    const step = { ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    const { key } = e.target.dataset;
    nudge(item.targets.find((t) => t.key === key), step);
  };
  // a drag moves the target by how far the finger turns, so a stray tap on the ring changes nothing
  const angle = (e) => { const r = ring.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * 280 - C[0], y = ((e.clientY - r.top) / r.height) * 214 - C[1]; return { deg: (Math.atan2(x, -y) * 180) / Math.PI, r: Math.hypot(x, y) }; };
  ring.onpointerdown = (e) => {
    const { deg, r } = angle(e);
    if (grip || r < 74 || !item.targets.length) return;
    clearTimeout(timer);
    const near = item.targets.toSorted((a, b) => Math.abs(at(a.value) - deg) - Math.abs(at(b.value) - deg))[0];
    grip = { ...near, from: item.targets, deg, pointer: e.pointerId };
    surge.to(KINDS.indexOf(near.kind), 1);
    ring.setPointerCapture(e.pointerId);
    update(item);
  };
  ring.onpointermove = (e) => {
    if (grip?.pointer !== e.pointerId) return;
    const { deg } = angle(e), by = ((deg - grip.deg + 540) % 360) - 180;
    grip.deg = deg;
    const [lo, hi] = limits(grip.key, min, max);
    grip.value = Math.min(hi, Math.max(lo, grip.value + (by / SWEEP) * (max - min)));
    turn(grip.key, Math.round(grip.value), FINGER);
  };
  ring.onpointerup = ring.onpointercancel = (e) => {
    if (grip?.pointer !== e.pointerId) return;
    const { kind, from } = grip;
    grip = null;
    surge.to(KINDS.indexOf(kind), 0);
    if (e.type === "pointercancel") {
      update(cancelClimate(act, id, from, timer !== undefined));
    } else if (from.some(({ key, value }) => item.targets.find((t) => t.key === key).value !== value)) return commit();
    else update(item);
    if (timer) timer = setTimeout(commit, 700);
  };
  update(item);
  /** Heat still to come is a lit tube in the groove, and each handle is a glass bead with a lamp in it. A bead is round, so its light is too. */
  function wire(lighting) {
    light = lighting;
    const spot = (deg, r) => { const { x, y, w } = light.place(el), [a, b] = polar(deg, r).map(Number), s = w / 280; return { x: x + a * s, y: y + b * s }; }, scale = () => light.place(el).w / 280;
    light.glass(() => ({ ...spot(0, 0), r: DISC * scale() }));
    for (const b of [...steps, $(".modes")]) light.glass(b);
    for (const k of KINDS) {
      const bead = () => ({ ...spot(at(hand.at[k]), R), r: target(k) || hand.at[`${k}Shown`] > 0.5 ? BEAD * scale() : 0 }), home = light.glass(bead);
      light.source(() => {
        const v = hand.at, shown = v[`${k}Shown`], works = v[`${k}Works`], rgb = tone(k), [a, b] = [at(v.now), at(v[k])], span = k === "heat" ? b - a : a - b, STEP = 9, gap = ((STEP * Math.PI) / 180) * R * scale();
        const tube = span > 0.3 ? Array.from({ length: Math.ceil(span / STEP) }, (_, i) => ({ ...spot(a + Math.sign(b - a) * (i + 0.5) * (span / Math.ceil(span / STEP)), R), rgb, power: 0.42 * works * shown * share(gap, 11), lift: 11, home: 0 })) : [];
        return [...tube, { ...spot(b, R), w: 3, h: 3, rgb, power: shown * (0.3 + 0.25 * works + 1.5 * press[k]), lift: LIFT * 1.3, home }];
      });
    }
  }
  return { el, update, wire };
}
