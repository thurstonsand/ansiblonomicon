import "./sliders.css";
import { MODES, cancelClimate, limits } from "../climate.js";
import { FINGER, springs } from "../motion.js";
import { panel } from "./picker.js";

export const name = "Sliders";

export function render(host, room, act) {
  return panel(host, room, act, scenes, (item) => (item.kind === "climate" ? thermostat : lamp)(item, act));
}
const section = (className, html) => Object.assign(document.createElement("section"), { className, innerHTML: html });
const write = (el, text) => { if (el.textContent !== text) el.textContent = text; };

function lamp(item, act) {
  const { id, name, dims } = item;
  const el = section("row", `<button class="power"><span>${name}</span><b aria-hidden="true"></b></button>${dims ? `<input type="range" min="0" max="255" step="1" aria-label="${name} brightness">` : ""}`);
  const power = el.querySelector(".power"), word = el.querySelector("b"), range = el.querySelector("input");
  let held = false;
  const goals = () => ({ thumb: item.level, shown: item.on ? item.level : 0 });
  const hand = springs(goals(), ({ thumb, shown }) => {
    if (dims && !held) range.value = thumb;
    write(word, shown < 2 ? "Off" : dims ? `${Math.round((shown / 255) * 100)}%` : "On");
    if (dims) range.setAttribute("aria-valuetext", word.textContent);
  });
  power.onclick = () => act.toggle(id);
  if (dims) {
    range.oninput = () => {
      held = true;
      const v = +range.value;
      if (v) act.dim(id, v); else act.restore(id, { on: false, level: item.level });
      el.classList.toggle("on", !!v);
      hand.to({ thumb: v, shown: v }, FINGER);
      tint();
    };
    range.onchange = () => { held = false; if (+range.value) act.commit(id); else act.off(id); };
  }
  function tint() { const [c] = item.shows(); if (c) el.style.setProperty("--glow", `rgb(${c.map(Math.round)})`); }
  function update(next) {
    item = next;
    el.classList.toggle("on", item.on);
    power.setAttribute("aria-pressed", item.on);
    hand.to(goals());
    tint();
  }
  update(item);
  return { el, update, tint };
}

function thermostat(item, act) {
  const { id, name, min, max, modes } = item, KINDS = ["heat", "cool"];
  const el = section("climate", `<p><span>${name}</span><b></b></p>${KINDS.map((k) => `<div class="fold"><label class="${k}"><span>${MODES[k]} to</span><b></b><input type="range" min="${min}" max="${max}" step="1" aria-label="${MODES[k]} to"></label></div>`).join("")}<div class="choices">${modes.map((m) => `<button data-mode="${m}">${MODES[m]}</button>`).join("")}</div>`);
  const label = Object.fromEntries(KINDS.map((k) => [k, el.querySelector(`label.${k}`)])), target = (k) => item.targets.find((t) => t.kind === k);
  let held = null;
  const goals = () => Object.fromEntries(item.targets.map((t) => [t.kind, t.value]));
  const hand = springs({ heat: item.now ?? min, cool: item.now ?? min, ...goals() }, (at) => {
    for (const k of KINDS) { if (held?.kind !== k) label[k].querySelector("input").value = at[k]; write(label[k].querySelector("b"), `${Math.round(at[k])}°`); }
  });
  for (const k of KINDS) {
    const range = label[k].querySelector("input");
    range.oninput = () => {
      if (!target(k)) return;
      held ??= { kind: k, from: item.targets };
      update(act.aim(id, target(k).key, +range.value), FINGER);
    };
    range.onchange = () => { if (held?.kind === k) { held = null; act.commit(id); } };
    range.onpointercancel = () => {
      if (held?.kind !== k) return;
      const { from } = held;
      held = null;
      update(cancelClimate(act, id, from));
      hand.put(goals());
    };
  }
  for (const b of el.querySelectorAll("[data-mode]")) b.onclick = () => act.mode(id, b.dataset.mode);
  function update(next, how) {
    if (next.mode !== item.mode || !next.targets.length) held = null;
    item = next;
    write(el.querySelector("p b"), [item.now != null && `${item.now}°`, item.humidity != null && `${item.humidity}%`].filter(Boolean).join(" · "));
    for (const k of KINDS) {
      const t = target(k), range = label[k].querySelector("input");
      label[k].parentElement.classList.toggle("open", !!t);
      label[k].inert = !t;
      if (t) [range.min, range.max] = limits(t.key, min, max);
    }
    for (const b of el.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === item.mode);
    hand.to(goals(), how);
  }
  update(item);
  return { el, update };
}

function scenes(list, act) {
  const el = section("choices", "");
  for (const s of list) {
    const b = document.createElement("button");
    b.dataset.scene = s.key;
    b.onclick = () => act.scene(s.key);
    el.append(b);
  }
  const update = (next) => next.forEach((s, i) => {
    const b = el.children[i];
    write(b, s.name);
    b.disabled = s.available === false;
    b.setAttribute("aria-pressed", s.on);
  });
  update(list);
  return { el, update };
}
