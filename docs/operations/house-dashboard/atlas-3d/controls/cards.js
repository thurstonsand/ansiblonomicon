import "./cards.css";
import { svg } from "../icons.js";
import { FINGER, springs } from "../motion.js";
import { dial } from "./dial.js";

export const name = "Cards";

const glass = (c) => `rgb(${c.map((v) => Math.round(v * 0.66 + 255 * 0.34))})`;
export function render(host, room, act) {
  const parts = room.items.map((item) => (item.kind === "climate" ? dial : card)(item, act));
  if (room.scenes.length) parts.push(scenes(room.scenes, act));
  host.append(...parts.map((p) => p.el));
  return {
    update(next) { [...next.items, ...(next.scenes.length ? [next.scenes] : [])].forEach((value, i) => parts[i].update(value)); },
    tint() { for (const p of parts) p.tint?.(); },
  };
}

function card(item, act) {
  const { id, name, dims, palette } = item, el = document.createElement("section");
  el.className = `row${dims ? " dims" : ""}`;
  // the words are drawn twice, light on the card and dark on the part the lamp's color has filled
  const face = `<div class="face"><b></b><span>${name}</span></div>`;
  el.innerHTML = `<div class="card">${face}<div class="fill">${face}</div>${dims ? `<input type="range" min="3" max="255" aria-label="${name} brightness">` : ""}<button class="power" aria-label="${name}">${svg("power")}</button></div>${palette && item.picked ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`;
  const range = el.querySelector("input"), power = el.querySelector(".power"), words = el.querySelectorAll("b"), level = ({ on, level }) => (on ? (dims ? (level / 255) * 100 : 100) : 0);
  const fill = springs({ level: level(item) }, (at) => {
    el.style.setProperty("--level", `${at.level.toFixed(2)}%`);
    const text = at.level < 0.5 ? "Off" : dims ? Math.round(at.level) : "On";
    for (const b of words) if (b.textContent !== `${text}`) b.textContent = text;
  });
  power.onclick = () => act.toggle(id);
  if (dims) {
    range.oninput = () => { act.dim(id, +range.value); el.classList.add("on"); fill.to({ level: (range.value / 255) * 100 }, FINGER); tint(); };
    range.onchange = () => act.commit(id);
  }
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
    if (dims) range.value = item.level;
    fill.to({ level: level(item) });
    tint();
  }
  update(item);
  return { el, update, tint };
}

function scenes(list, act) {
  const el = document.createElement("div");
  el.className = "scenes";
  el.innerHTML = list.map((s) => `<button><i style="background:${s.swatch}"></i>${s.name}</button>`).join("");
  list.forEach((s, i) => (el.children[i].onclick = () => act.scene(s.key)));
  const update = (next) => next.forEach((s, i) => el.children[i].setAttribute("aria-pressed", s.on));
  update(list);
  return { el, update };
}
