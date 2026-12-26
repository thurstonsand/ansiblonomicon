import "./cards.css";
import { svg } from "../icons.js";
import { dial } from "./dial.js";

export const name = "Cards";

const percent = (v) => Math.round((v / 255) * 100), glass = (c) => `rgb(${c.map((v) => Math.round(v * 0.66 + 255 * 0.34))})`;
export function render(host, room, act) {
  const lights = [];
  for (const item of room.items) {
    if (item.kind === "climate") { host.append(dial(item, act)); continue; }
    const { id, on, dims, level, palette } = item, el = document.createElement("section");
    const face = (v) => `<b>${!v ? "Off" : dims ? percent(v) : "On"}</b><span>${item.name}</span>`;
    const show = (v) => { el.style.setProperty("--level", `${v ? (dims ? percent(v) : 100) : 0}%`); for (const f of el.querySelectorAll(".face")) f.innerHTML = face(v); };
    el.className = `row${on ? " on" : ""}${dims ? " dims" : ""}`;
    // the words are drawn twice, light on the card and dark on the part the lamp's color has filled
    el.innerHTML = `<div class="card"><div class="face"></div><div class="fill"><div class="face"></div></div>${dims ? `<input type="range" min="3" max="255" value="${level}" aria-label="${item.name} brightness">` : ""}<button class="power" aria-pressed="${on}" aria-label="${item.name}">${svg("power")}</button></div>${palette && item.picked ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`;
    show(on ? level : 0);
    el.querySelector(".power").onclick = () => act.toggle(id);
    if (dims) {
      const range = el.querySelector("input");
      range.oninput = () => { act.dim(id, +range.value); el.classList.add("on"); show(+range.value); tint(); };
      range.onchange = () => act.commit(id);
    }
    for (const b of el.querySelectorAll("[data-c]")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
    host.append(el);
    lights.push({ el, item });
  }
  if (room.scenes.length) {
    const list = document.createElement("div");
    list.className = "scenes";
    for (const s of room.scenes) {
      const b = document.createElement("button");
      b.innerHTML = `<i style="background:${s.swatch}"></i>${s.name}`;
      b.setAttribute("aria-pressed", s.on);
      b.onclick = () => act.scene(s.key);
      list.append(b);
    }
    host.append(list);
  }
  function tint() {
    for (const { el, item } of lights) {
      const colors = item.shows();
      if (!colors.length) continue;
      el.style.setProperty("--fill", colors.length > 1 ? `linear-gradient(90deg, ${colors.map(glass).join(", ")})` : glass(colors[0]));
      el.style.setProperty("--glow", `rgb(${colors[0].map(Math.round)})`);
    }
  }
  tint();
  return tint;
}
