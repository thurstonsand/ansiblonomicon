import { indicator, lighting, share } from "./light.js";

// The canvas lives in the scrolling content. Scrolling moves one composited layer;
// a viewport overlay redrawn from scroll events trails the controls on a phone.
export function illuminate(root, items, day) {
  const layer = document.createElement("div"), host = document.createElement("div");
  layer.className = "atlas-glass";
  layer.ariaHidden = "true";
  layer.style.cssText = "position:absolute;inset:0 0 auto;height:100%;overflow:hidden;pointer-events:none;z-index:-1";
  host.style.cssText = "position:absolute;inset:0";
  layer.append(host);
  root.append(layer);
  const light = lighting(host, () => day);
  if (!light) { layer.remove(); return; }
  const events = new AbortController(), { signal } = events;
  const finger = { power: 0, rgb: [182, 225, 255], lift: 26, home: 0, w: 6, h: 5 };
  let pressed, fade;
  function touch(e) {
    if (e.type === "pointerdown") {
      if (!e.isPrimary || e.pointerType === "mouse") return;
      pressed = e.pointerId;
    }
    if (pressed !== e.pointerId) return;
    cancelAnimationFrame(fade);
    if (e.type === "pointerdown" || e.type === "pointermove") {
      const rect = layer.getBoundingClientRect();
      Object.assign(finger, { x: e.clientX - rect.x, y: e.clientY - rect.y, power: 0.94 });
      light.shine();
    } else {
      pressed = undefined;
      const start = performance.now();
      function decay(now) {
        finger.power = 0.94 * Math.max(0, 1 - (now - start) / 210) ** 2;
        light.draw();
        if (finger.power) fade = requestAnimationFrame(decay);
      }
      fade = requestAnimationFrame(decay);
    }
  }
  for (const type of ["pointerdown", "pointermove", "pointerup", "pointercancel"]) root.addEventListener(type, touch, { capture: true, passive: true, signal });

  const panes = new Map();
  function layout() {
    panes.clear();
    light.reset();
    light.source(() => [finger]);
    const origin = layer.getBoundingClientRect();
    let height = root.clientHeight;
    for (const { el, icon, level } of items) {
      const rect = el.getBoundingClientRect();
      if (!rect.width || !rect.height) continue;
      const x = rect.x - origin.x, y = rect.y - origin.y, w = rect.width, h = rect.height;
      height = Math.max(height, Math.ceil(y + h));
      const pane = { x, y, w, h, r: level ? 32 : parseFloat(getComputedStyle(el).borderTopLeftRadius) };
      panes.set(el, pane);
      const home = light.glass(() => pane);
      if (level) {
        light.source(() => {
          const { fraction, rgb } = level();
          const center = x + w / 2, fill = h * fraction;
          return [
            { home, x: center, y: y + h - fill / 2, w: w / 2, h: fill / 2, rgb, power: fraction * 6 * share(w / 6, 29) * 0.85, lift: 29 },
            { home, x: center, y: y + h - fill, w: w * 0.23, h: 2, rgb: rgb.map(v => v * 0.6 + 102), power: 0.48 * Math.min(1, fraction * 10), lift: 19 },
          ];
        });
      } else if (icon) {
        const b = icon.getBoundingClientRect(), rgb = getComputedStyle(icon).backgroundColor.match(/^rgb\((\d+), (\d+), (\d+)\)$/)?.slice(1).map(Number);
        const source = indicator(home, b.x - origin.x, b.y - origin.y, b.width, b.height, rgb ?? [104, 195, 255], 1);
        light.source(() => [source]);
      }
    }
    layer.style.height = `${height}px`;
    light.draw();
  }
  const resize = new ResizeObserver(layout);
  resize.observe(root);
  for (const { el } of items) resize.observe(el);
  layout();
  return {
    panes,
    redraw: light.shine,
    remove() {
      events.abort(); cancelAnimationFrame(fade); resize.disconnect();
      light.release(); layer.remove();
    },
  };
}
