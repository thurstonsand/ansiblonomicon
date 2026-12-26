import "./sliders.css";
import { MODES } from "../climate.js";

export const name = "Sliders";

const percent = (v) => `${Math.round((v / 255) * 100)}%`;
export function render(host, room, act) {
  const lights = [];
  const section = (className, html) => { const el = document.createElement("section"); el.className = className; el.innerHTML = html; host.append(el); return el; };
  for (const item of room.items) {
    if (item.kind === "climate") { thermostat(item); continue; }
    const { id, on, dims, level, palette } = item;
    const el = section(`row${on ? " on" : ""}`, `<button class="power" aria-pressed="${on}"><span>${item.name}</span><b>${!on ? "Off" : dims ? percent(level) : "On"}</b></button>${dims ? `<input type="range" min="3" max="255" value="${level}" aria-label="${item.name} brightness">` : ""}${palette && (item.picked || room.items.length < 3) ? `<div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}</div>` : ""}`);
    el.querySelector(".power").onclick = () => act.toggle(id);
    if (dims) {
      const range = el.querySelector("input");
      range.oninput = () => { act.dim(id, +range.value); el.classList.add("on"); el.querySelector("b").textContent = percent(range.value); tint(); };
      range.onchange = () => act.commit(id);
    }
    for (const b of el.querySelectorAll("[data-c]")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
    lights.push({ el, item });
  }
  function thermostat({ id, name, now, humidity, mode, modes, targets, min, max }) {
    const el = section("climate", `<p><span>${name}</span><b>${now}° · ${humidity}%</b></p>${targets.map((t) => `<label class="${t.kind}"><span>${MODES[t.kind]} to</span><b>${t.value}°</b><input type="range" min="${min}" max="${max}" value="${t.value}" data-key="${t.key}" aria-label="${MODES[t.kind]} to"></label>`).join("")}<div class="choices">${modes.map((m) => `<button data-mode="${m}" aria-pressed="${m === mode}">${MODES[m]}</button>`).join("")}</div>`);
    for (const range of el.querySelectorAll("input")) {
      range.oninput = () => { for (const t of act.aim(id, range.dataset.key, +range.value).targets) { const other = el.querySelector(`[data-key=${t.key}]`); other.value = t.value; other.previousElementSibling.textContent = `${t.value}°`; } };
      range.onchange = () => act.commit(id);
    }
    for (const b of el.querySelectorAll("[data-mode]")) b.onclick = () => act.mode(id, b.dataset.mode);
  }
  if (room.scenes.length) {
    const el = section("choices", room.scenes.map((s) => `<button data-scene="${s.key}" aria-pressed="${s.on}">${s.name}</button>`).join(""));
    for (const b of el.children) b.onclick = () => act.scene(b.dataset.scene);
  }
  function tint() {
    for (const { el, item } of lights) { const [c] = item.shows(); if (c) el.style.setProperty("--glow", `rgb(${c.map(Math.round)})`); }
  }
  tint();
  return tint;
}
