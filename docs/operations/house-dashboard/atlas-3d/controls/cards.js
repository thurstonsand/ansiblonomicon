import "./cards.css";
import { svg } from "../icons.js";
import { FINGER, TAP, embers, near, passed, springs } from "../motion.js";
import { dial } from "./dial.js";
import { LIFT, lighting, share } from "./light.js";

export const name = "Cards";

const MARKS = Array.from({ length: 19 }, (_, i) => 5 * (i + 1)); // every 5%
const glass = (c) => `rgb(${c.map((v) => Math.round(v * 0.66 + 255 * 0.34))})`;
/** Several rooms' lamps on one sheet, each in the small form of its control. `rooms` pairs an element to fill with the lamps that go in it, and `glass` lists what else the light should find. */
export function gather(host, rooms, glass, act) {
  const light = lighting(host), parts = rooms.map(({ el, items }) => items.map((item) => { const p = (item.dims ? card : button)(item, act, true); el.append(p.el); return p; }));
  for (const p of parts.flat()) p.wire(light);
  for (const g of glass) light.glass(g);
  return { light, update(next) { next.forEach((items, i) => items.forEach((item, k) => parts[i][k].update(item))); }, tint() { for (const p of parts.flat()) p.tint(); } };
}
export function render(host, room, act) {
  const parts = room.items.map((item) => (item.kind === "climate" ? dial : item.dims ? card : button)(item, act));

  // switches stand two to a line; one left over takes the whole line
  const switches = parts.filter((p) => p.el.classList.contains("switch"));
  if (switches.length % 2) switches.at(-1).el.classList.add("alone");
  if (room.scenes.length) parts.push(scenes(room.scenes, act));
  host.append(...parts.map((p) => p.el));
  const light = lighting(host);
  for (const p of parts) p.wire(light);
  return {
    update(next) { [...next.items, ...(next.scenes.length ? [next.scenes] : [])].forEach((value, i) => parts[i].update(value)); },
    tint() { for (const p of parts) p.tint?.(); },
    claim: light.claim,
  };
}

/** Eases what a lamp shows, so its light changes color as softly as the card does. */
function hues(item, changed) {
  const now = springs(Object.fromEntries(Array.from({ length: 15 }, (_, i) => [i, 0])), changed);
  let first = true;
  return {
    at: (x) => { const f = Math.min(3.999, Math.max(0, x * 4)), i = Math.floor(f); return [0, 1, 2].map((k) => now.at[i * 3 + k] + (now.at[i * 3 + 3 + k] - now.at[i * 3 + k]) * (f - i)); },
    show(colors) {
      const next = Object.fromEntries(Array.from({ length: 5 }, (_, i) => colors[Math.round((i / 4) * (colors.length - 1))].map((v, k) => [i * 3 + k, v])).flat());
      // a drifting scene moves in steps too small to need easing
      now[first || Object.entries(next).every(([k, v]) => Math.abs(now.at[k] - v) < 12) ? "put" : "to"](next);
      first = false;
    },
  };
}

/** A lamp that dims: a glass bar holding light as far as its level. Touching it anywhere brings the level there, and it follows from then on; its left end is off. A `small` one has only the bar. */
function card(item, act, small) {
  const { id, name, palette } = item, el = document.createElement("section");
  el.className = `row dims${small ? " small" : ""}`;
  el.dataset.lamp = id;
  // the words are drawn twice, light on the card and dark on the part the lamp's color has filled
  const face = `<div class="face"><b></b><span>${name}</span><div class="marks">${small ? "" : MARKS.map((m) => `<i style="left:${m}%"></i>`).join("")}</div></div>`;
  el.innerHTML = `<div class="card">${face}<div class="fill">${face}</div><input type="range" min="0" max="255" aria-label="${name} brightness"></div>${small ? "" : `<button class="power" aria-label="${name}">${svg("power")}</button>`}${palette && item.picked ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`;
  const bar = el.querySelector(".card"), range = el.querySelector("input"), power = el.querySelector(".power"), words = el.querySelectorAll("b"), marks = [...el.querySelectorAll(".marks")].map((m) => m.children), level = ({ on, level }) => (on ? (level / 255) * 100 : 0);
  let light, home, was = level(item), held = false, press = 0;
  let color;
  color = hues(item, relight);
  function relight() { if (color) el.style.setProperty("--tip", `rgb(${color.at(was / 100).map(Math.round)})`); light?.shine(); }
  const lit = embers(MARKS.length, (i, v) => { for (const m of marks) m[i]?.style.setProperty("--lit", v.toFixed(3)); });
  const surge = embers(1, (_, v) => { press = v; el.style.setProperty("--press", v.toFixed(3)); relight(); });
  // marks are cut into the glass, so they catch what the end of the light throws at them
  const catches = () => MARKS.forEach((mark, i) => lit.to(i, was < 0.5 ? 0 : near((mark - was) / 5, 1.3) * (held ? 1 : 0.3)));
  const fill = springs({ level: was }, (at) => {
    if (!held) passed(was, at.level, 5, (mark) => { if (MARKS.includes(mark)) lit.flash(mark / 5 - 1); });
    was = at.level;
    catches();
    el.style.setProperty("--at", (was / 100).toFixed(4));
    const text = was < 0.5 ? "Off" : `${Math.round(was)}`;
    for (const b of words) if (b.textContent !== text) b.textContent = text;
    relight();
  });
  const hold = (on) => { held = on; surge.to(0, on ? 1 : 0); catches(); };
  const set = (value, how) => {
    if (value) act.dim(id, value); else act.restore(id, { on: false, level: item.level });
    range.value = value; el.classList.toggle("on", value > 0); fill.to({ level: (value / 255) * 100 }, how); tint();
  };
  const settle = (value) => (value ? act.commit(id) : act.off(id));
  if (power) power.onclick = () => act.toggle(id);
  bar.onpointerdown = (e) => {
    if (!e.isPrimary || e.button) return;
    const { left, width } = bar.getBoundingClientRect(), before = item, value = (x) => { const at = (x - left) / width; return at < 0.03 ? 0 : Math.round(Math.min(255, at * 255)); }, done = new AbortController(), on = (type, f) => bar.addEventListener(type, f, { signal: done.signal });
    bar.setPointerCapture(e.pointerId);
    let from = small && e.pointerType === "touch" ? e.clientX : undefined; // on a sheet that scrolls, a finger has to lift or move sideways before it means the bar
    if (from === undefined) { hold(true); set(value(e.clientX), TAP); }
    on("pointermove", (e) => {
      if (!e.isPrimary || (from !== undefined && Math.abs(e.clientX - from) < 6)) return;
      if (from !== undefined) { from = undefined; hold(true); }
      set(value(e.clientX), FINGER);
    });
    on("pointerup", (e) => { done.abort(); if (from !== undefined) set(value(e.clientX), TAP); hold(false); settle(value(e.clientX)); });
    // the finger turned out to be scrolling the panel
    on("pointercancel", () => { done.abort(); hold(false); if (from === undefined) act.restore(id, before); });
  };
  range.oninput = () => set(+range.value, TAP);
  range.onchange = () => settle(+range.value);
  for (const b of el.querySelectorAll("[data-c]")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
  function tint() {
    const colors = item.shows();
    if (!colors.length) return;
    for (let i = 0; i < 5; i++) el.style.setProperty(`--c${i}`, glass(colors[Math.round((i / 4) * (colors.length - 1))]));
    el.style.setProperty("--glow", `rgb(${colors[0].map(Math.round)})`);
    color.show(colors);
  }
  function update(next) {
    item = next;
    el.classList.toggle("on", item.on);
    power?.setAttribute("aria-pressed", item.on);
    range.value = item.on ? item.level : 0;
    fill.to({ level: level(item) });
    tint();
  }
  /** The filled length glows by its brightness; the bright line at its end is a second, stronger source while held. */
  function wire(lighting) {
    light = lighting;
    home = light.glass(bar);
    if (power) light.glass(power);
    const PIECES = small ? 4 : 8;
    light.source(() => {
      const { x, y, w, h } = light.place(bar), at = was / 100, length = at * w, piece = length / PIECES, on = Math.min(1, was / 3), tip = color.at(at);
      if (on < 0.01) return [];
      const body = Array.from({ length: PIECES }, (_, i) => ({ x: x + (i + 0.5) * piece, y: y + h / 2, w: piece / 2, h: h / 2, rgb: color.at((at * (i + 0.5)) / PIECES), power: on * (0.22 + 0.8 * at) * (1 + 0.35 * press) * share(piece), home }));
      return [...body, { x: x + Math.max(2, length - 7), y: y + h / 2, w: 1.5, h: h * 0.3, rgb: tip.map((v) => v * 0.8 + 51), power: on * (0.12 + 1.6 * press), lift: LIFT * 1.4, home }];
    });
  }
  update(item);
  return { el, update, tint, wire };
}

/** A lamp or fan that is only on or off: one button of glass with a small lamp set in it. */
function button(item, act, small) {
  const el = document.createElement("section");
  el.className = `row switch${small ? " small" : ""}`;
  el.innerHTML = `<button class="power"><i></i><b></b><span>${item.name}</span></button>`;
  const power = el.firstChild, word = el.querySelector("b");
  let light;
  const relight = () => light?.shine(), color = hues(item, relight), glow = springs({ on: item.on ? 1 : 0 }, relight);
  power.onclick = () => act.toggle(item.id);
  function tint() { const [c] = item.shows(); if (c) { el.style.setProperty("--glow", `rgb(${c.map(Math.round)})`); color.show([c]); } }
  function update(next) {
    item = next;
    el.classList.toggle("on", item.on);
    power.setAttribute("aria-pressed", item.on);
    word.textContent = item.on ? "On" : "Off";
    glow.to({ on: item.on ? 1 : 0 });
    tint();
  }
  function wire(lighting) {
    light = lighting;
    const home = light.glass(power);
    light.source(() => { const { x, y } = light.place(power), { offsetLeft, offsetTop, offsetWidth, offsetHeight } = power.firstChild; return [{ x: x + offsetLeft + offsetWidth / 2, y: y + offsetTop + offsetHeight / 2, w: offsetWidth / 2, h: offsetHeight / 2, rgb: color.at(0), power: 1.5 * glow.at.on, lift: 22, home }]; });
  }
  update(item);
  return { el, update, tint, wire };
}

function scenes(list, act) {
  const el = document.createElement("div");
  el.className = "scenes";
  el.innerHTML = list.map((s) => `<button><i style="background:${s.swatch};--tint:${s.tint}"></i>${s.name}</button>`).join("");
  list.forEach((s, i) => (el.children[i].onclick = () => act.scene(s.key)));
  const update = (next) => next.forEach((s, i) => el.children[i].setAttribute("aria-pressed", s.on));
  update(list);
  return { el, update, wire: (light) => { for (const b of el.children) light.glass(b); } };
}
