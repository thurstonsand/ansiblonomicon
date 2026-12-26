import "./cards.css";
import { svg } from "../icons.js";
import { FINGER, embers, near, passed, springs } from "../motion.js";
import { dial } from "./dial.js";

export const name = "Cards";

const MARKS = Array.from({ length: 19 }, (_, i) => 5 * (i + 1)); // every 5%
const glass = (c) => `rgb(${c.map((v) => Math.round(v * 0.66 + 255 * 0.34))})`;
export function render(host, room, act) {
  const parts = room.items.map((item) => (item.kind === "climate" ? dial : item.dims ? card : button)(item, act));
  // switches stand two to a line; one left over takes the whole line
  const switches = parts.filter((p) => p.el.classList.contains("switch"));
  if (switches.length % 2) switches.at(-1).el.classList.add("alone");
  if (room.scenes.length) parts.push(scenes(room.scenes, act));
  host.append(...parts.map((p) => p.el));
  return {
    update(next) { [...next.items, ...(next.scenes.length ? [next.scenes] : [])].forEach((value, i) => parts[i].update(value)); },
    tint() { for (const p of parts) p.tint?.(); },
  };
}

/** A lamp that dims: the whole card is its slider, filled with the color it shows. */
function card(item, act) {
  const { id, name, palette } = item, el = document.createElement("section");
  el.className = "row dims";
  // the words are drawn twice, light on the card and dark on the part the lamp's color has filled
  const face = `<div class="face"><b></b><span>${name}</span><div class="marks">${MARKS.map((m) => `<i style="left:${m}%"></i>`).join("")}</div></div>`;
  el.innerHTML = `<div class="card"><div class="spill"></div>${face}<div class="fill">${face}</div><input type="range" min="3" max="255" aria-label="${name} brightness"><button class="power" aria-label="${name}">${svg("power")}</button></div>${palette && item.picked ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`;
  const range = el.querySelector("input"), power = el.querySelector(".power"), words = el.querySelectorAll("b"), marks = [...el.querySelectorAll(".marks")].map((m) => m.children), level = ({ on, level }) => (on ? (level / 255) * 100 : 0);
  const lit = embers(MARKS.length, (i, v) => { for (const m of marks) m[i].style.setProperty("--lit", v.toFixed(3)); });
  let was = level(item), held = false;
  const shine = () => MARKS.forEach((mark, i) => lit.to(i, held ? near((mark - was) / 5, 1.5) : 0));
  const fill = springs({ level: was }, (at) => {
    if (!held) passed(was, at.level, 5, (mark) => { if (MARKS.includes(mark)) lit.flash(mark / 5 - 1); });
    was = at.level;
    if (held) shine();
    el.style.setProperty("--at", (was / 100).toFixed(4));
    const text = was < 0.5 ? "Off" : `${Math.round(was)}`;
    for (const b of words) if (b.textContent !== text) b.textContent = text;
  });
  const hold = (on) => { held = on; el.classList.toggle("held", on); shine(); };
  power.onclick = () => act.toggle(id);
  range.onpointerdown = () => {
    const done = new AbortController();
    hold(true);
    for (const end of ["pointerup", "pointercancel"]) addEventListener(end, () => { done.abort(); hold(false); }, { signal: done.signal });
  };
  range.oninput = () => { act.dim(id, +range.value); el.classList.add("on"); fill.to({ level: (range.value / 255) * 100 }, FINGER); tint(); };
  range.onchange = () => act.commit(id);
  for (const b of el.querySelectorAll("[data-c]")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
  function tint() {
    const colors = item.shows();
    if (!colors.length) return;
    for (let i = 0; i < 5; i++) el.style.setProperty(`--c${i}`, glass(colors[Math.round((i / 4) * (colors.length - 1))]));
    el.style.setProperty("--glow", `rgb(${colors[0].map(Math.round)})`);
  }
  function update(next) {
    item = next;
    el.classList.toggle("on", item.on);
    power.setAttribute("aria-pressed", item.on);
    range.value = item.level;
    fill.to({ level: level(item) });
    tint();
  }
  update(item);
  return { el, update, tint };
}

/** A lamp or fan that is only on or off: one button. */
function button(item, act) {
  const el = document.createElement("section");
  el.className = "row switch";
  el.innerHTML = `<button class="power"><i></i><b></b><span>${item.name}</span></button>`;
  const power = el.firstChild, word = el.querySelector("b");
  power.onclick = () => act.toggle(item.id);
  function tint() { const [c] = item.shows(); if (c) el.style.setProperty("--glow", `rgb(${c.map(Math.round)})`); }
  function update(next) {
    item = next;
    el.classList.toggle("on", item.on);
    power.setAttribute("aria-pressed", item.on);
    word.textContent = item.on ? "On" : "Off";
    tint();
  }
  update(item);
  return { el, update, tint };
}

function scenes(list, act) {
  const el = document.createElement("div");
  el.className = "scenes";
  el.innerHTML = list.map((s) => `<button><i style="background:${s.swatch};--tint:${s.tint}"></i>${s.name}</button>`).join("");
  list.forEach((s, i) => (el.children[i].onclick = () => act.scene(s.key)));
  const update = (next) => next.forEach((s, i) => el.children[i].setAttribute("aria-pressed", s.on));
  update(list);
  return { el, update };
}
