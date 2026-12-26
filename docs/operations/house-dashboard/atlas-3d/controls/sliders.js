import "./sliders.css";
import { MODES } from "../climate.js";
import { FINGER, springs } from "../motion.js";

export const name = "Sliders";

export function render(host, room, act) {
  const parts = room.items.map((item) => (item.kind === "climate" ? thermostat : lamp)(item, act));
  if (room.scenes.length) parts.push(scenes(room.scenes, act));
  host.append(...parts.map((p) => p.el));
  return {
    update(next) { [...next.items, ...(next.scenes.length ? [next.scenes] : [])].forEach((value, i) => parts[i].update(value)); },
    tint() { for (const p of parts) p.tint?.(); },
  };
}
const section = (className, html) => Object.assign(document.createElement("section"), { className, innerHTML: html });
const write = (el, text) => { if (el.textContent !== text) el.textContent = text; };

function lamp(item, act) {
  const { id, name, dims, palette } = item;
  const el = section("row", `<button class="power"><span>${name}</span><b></b></button>${dims ? `<input type="range" min="3" max="255" step="any" aria-label="${name} brightness">` : ""}${palette && item.picked ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`);
  const power = el.querySelector(".power"), word = el.querySelector("b"), range = el.querySelector("input");
  let held = false;
  const goals = () => ({ thumb: item.level, shown: item.on ? item.level : 0 });
  const hand = springs(goals(), ({ thumb, shown }) => {
    if (dims && !held) range.value = thumb;
    write(word, shown < 2 ? "Off" : dims ? `${Math.round((shown / 255) * 100)}%` : "On");
  });
  power.onclick = () => act.toggle(id);
  if (dims) {
    range.oninput = () => { held = true; const v = Math.round(range.value); act.dim(id, v); el.classList.add("on"); hand.to({ thumb: v, shown: v }, FINGER); tint(); };
    range.onchange = () => { held = false; act.commit(id); };
  }
  for (const b of el.querySelectorAll("[data-c]")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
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
  const el = section("climate", `<p><span>${name}</span><b></b></p>${KINDS.map((k) => `<div class="fold"><label class="${k}"><span>${MODES[k]} to</span><b></b><input type="range" min="${min}" max="${max}" step="any" aria-label="${MODES[k]} to"></label></div>`).join("")}<div class="choices">${modes.map((m) => `<button data-mode="${m}">${MODES[m]}</button>`).join("")}</div>`);
  const label = Object.fromEntries(KINDS.map((k) => [k, el.querySelector(`label.${k}`)])), target = (k) => item.targets.find((t) => t.kind === k);
  let held = null;
  const goals = () => Object.fromEntries(item.targets.map((t) => [t.kind, t.value]));
  const hand = springs({ heat: item.now, cool: item.now, ...goals() }, (at) => {
    for (const k of KINDS) { if (held !== k) label[k].querySelector("input").value = at[k]; write(label[k].querySelector("b"), `${Math.round(at[k])}°`); }
  });
  for (const k of KINDS) {
    const range = label[k].querySelector("input");
    range.oninput = () => { held = k; update(act.aim(id, target(k).key, Math.round(range.value)), FINGER); };
    range.onchange = () => { held = null; act.commit(id); };
  }
  for (const b of el.querySelectorAll("[data-mode]")) b.onclick = () => act.mode(id, b.dataset.mode);
  function update(next, how) {
    item = next;
    write(el.querySelector("p b"), `${item.now}° · ${item.humidity}%`);
    for (const k of KINDS) { label[k].parentElement.classList.toggle("open", !!target(k)); label[k].inert = !target(k); }
    for (const b of el.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === item.mode);
    hand.to(goals(), how);
  }
  update(item);
  return { el, update };
}

function scenes(list, act) {
  const el = section("choices", list.map((s) => `<button data-scene="${s.key}">${s.name}</button>`).join(""));
  for (const b of el.children) b.onclick = () => act.scene(b.dataset.scene);
  const update = (next) => next.forEach((s, i) => el.children[i].setAttribute("aria-pressed", s.on));
  update(list);
  return { el, update };
}
