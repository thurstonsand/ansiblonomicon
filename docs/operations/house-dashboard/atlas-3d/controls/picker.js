import "./picker.css";
import { single } from "../pointers.js";

export function lightRange(range, preview, settle, cancel) {
  let interrupted = false;
  const stop = () => {
    removeEventListener("pointerdown", stop, true);
    interrupted = true;
    cancel();
  };
  range.onpointerdown = (e) => {
    interrupted = !single(e);
    if (interrupted) e.preventDefault();
    else addEventListener("pointerdown", stop, true);
  };
  range.onpointerup = range.onlostpointercapture = () => removeEventListener("pointerdown", stop, true);
  range.onpointercancel = stop;
  range.onkeydown = () => { interrupted = false; };
  range.oninput = () => { if (!interrupted) preview(+range.value); };
  range.onchange = () => { if (!interrupted) settle(+range.value); };
}

/** Both styles keep the controls in place until a device or its capabilities change. */
export function panel(host, room, act, scenes, make, light) {
  let layout, parts;
  function update(next) {
    const shape = JSON.stringify([next.scenes.map((s) => s.key), ...next.items.map((i) => [i.id, i.available, i.dims, !!i.palette, i.picked, i.minKelvin, i.maxKelvin, i.min, i.max, i.modes])]);
    if (shape === layout) {
      if (next.scenes.length) parts[0].update(next.scenes);
      next.items.forEach((item, i) => parts[next.scenes.length ? i + 1 : i].update(item));
      return;
    }
    layout = shape;
    for (const p of parts ?? []) p.el.remove();
    light?.reset();
    parts = next.items.map((item) => {
      const { id, picked, kind } = item;
      const part = item.available === false ? unavailable(item) : make(item);
      if (picked && item.available !== false && (item.palette || item.minKelvin)) {
        const show = picker(part.el, item, act), refresh = part.update;
        part.update = (next) => { refresh(next); show(next); };
      }
      if (act.more && (picked || kind === "climate")) {
        const more = document.createElement("button");
        more.className = "more-info";
        more.textContent = "More controls";
        more.onclick = () => act.more(id);
        part.el.append(more);
      }
      return part;
    });
    const switches = parts.filter((p) => p.el.classList.contains("switch"));
    if (switches.length % 2) switches.at(-1).el.classList.add("alone");
    if (next.scenes.length) parts.unshift(scenes(next.scenes, act));
    host.prepend(...parts.map((p) => p.el));
    if (light) for (const p of parts) p.wire?.(light);
  }
  update(room);
  return { update, tint() { for (const p of parts) p.tint?.(); }, claim: light?.claim };
}

function unavailable(item) {
  const el = document.createElement("section");
  el.className = "unavailable";
  el.textContent = `${item.name} · Unavailable`;
  return { el, update() {} };
}

/** A Hue-style wheel and quick colors. The native color well also allows keyboard and exact RGB entry. */
function picker(el, item, act) {
  const { id, palette, minKelvin, maxKelvin } = item, box = document.createElement("div");
  box.className = "picker";
  el.append(box);
  let showColor, white, editing = false;
  if (palette) {
    box.innerHTML = `<div class="wheel"><i></i></div><div class="swatches">${palette.map((c) => `<button style="background:rgb(${c})" data-c="${c}" aria-label="Color ${c}"></button>`).join("")}<label><input type="color" aria-label="Light color"></label></div>`;
    for (const b of box.querySelectorAll("button")) b.onclick = () => act.color(id, b.dataset.c.split(",").map(Number));
    const color = box.querySelector("input");
    color.onchange = () => act.color(id, color.value.slice(1).match(/../g).map((v) => parseInt(v, 16)));
    showColor = wheel(box.querySelector(".wheel"), color, act, id);
  }
  if (act.kelvin && minKelvin > 0 && maxKelvin > minKelvin) {
    const label = document.createElement("label");
    label.className = "white";
    label.innerHTML = `Warm <input type="range" aria-label="White temperature" min="${minKelvin}" max="${maxKelvin}"> Cool`;
    box.append(label);
    white = label.querySelector("input");
    lightRange(white,
      (color_temp_kelvin) => { editing = true; act.previewLight(id, { color_temp_kelvin }); },
      (value) => { editing = false; act.kelvin(id, value); },
      () => { editing = false; act.cancelLight(id); });
  }
  function show(next) {
    showColor?.(next.shows()[0]);
    if (white && !editing && next.kelvin != null) white.value = next.kelvin;
  }
  show(item);
  return show;
}

function wheel(disc, color, act, id) {
  let pointer, last;
  const mark = (angle, radius, rgb) => {
    disc.firstChild.style.cssText = `left:${50 + 50 * radius * Math.sin(angle)}%;top:${50 - 50 * radius * Math.cos(angle)}%;background:rgb(${rgb})`;
    color.value = `#${rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
  };
  const show = (rgb = [255, 255, 255]) => {
    last = rgb;
    if (pointer != null) return;
    const [r, g, b] = rgb, max = Math.max(...rgb), delta = max - Math.min(...rgb);
    const hue = !delta ? 0 : max === r ? (g - b) / delta : max === g ? 2 + (b - r) / delta : 4 + (r - g) / delta;
    mark(hue * Math.PI / 3, max ? delta / max : 0, rgb);
  };
  const preview = (e) => {
    const { left, top, width } = disc.getBoundingClientRect(), x = (e.clientX - left) * 2 / width - 1, y = (e.clientY - top) * 2 / width - 1;
    const angle = Math.atan2(x, -y), radius = Math.min(1, Math.hypot(x, y)), hue = angle * 3 / Math.PI + 6;
    const rgb = [0, 4, 2].map((offset) => {
      const k = (hue + offset) % 6;
      return Math.round(255 * (1 - radius * Math.max(0, Math.min(k - 1, 5 - k, 1))));
    });
    mark(angle, radius, rgb);
    return rgb;
  };
  const cancel = () => {
    removeEventListener("pointerdown", cancel, true);
    pointer = null;
    act.cancelLight(id);
    show(last);
  };
  disc.onpointerdown = (e) => {
    if (!single(e) || e.button) return;
    pointer = e.pointerId;
    addEventListener("pointerdown", cancel, true);
    disc.setPointerCapture(pointer);
    preview(e);
  };
  disc.onpointermove = (e) => { if (pointer === e.pointerId) act.previewLight(id, { rgb_color: preview(e) }); };
  disc.onpointerup = disc.onpointercancel = disc.onlostpointercapture = (e) => {
    if (pointer !== e.pointerId) return;
    if (e.type !== "pointerup") return cancel();
    removeEventListener("pointerdown", cancel, true);
    pointer = null;
    act.color(id, preview(e));
  };
  return show;
}
