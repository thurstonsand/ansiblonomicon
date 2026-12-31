// A pinch can start on one surface and end on another. Let OrbitControls see
// both fingers, but neither gets to operate a device, even via a native click.
export const pointers = new Set();
const interrupted = new Map();
export const consume = (id) => interrupted.set(id, null);
addEventListener("pointerdown", (e) => {
  pointers.add(e.pointerId);
  clearTimeout(interrupted.get(e.pointerId));
  interrupted.delete(e.pointerId);
  if (pointers.size > 1 || !e.isPrimary) pointers.forEach(consume);
}, true);
for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
  addEventListener(type, ({ pointerId }) => {
    // Normal release also loses capture, before the browser dispatches click.
    if (!pointers.delete(pointerId)) return;
    if (type !== "pointerup" || interrupted.has(pointerId)) {
      interrupted.set(pointerId, setTimeout(() => interrupted.delete(pointerId), 500));
    }
  }, true);
}
addEventListener("click", (e) => {
  if (e.detail && interrupted.has(e.pointerId)) {
    e.preventDefault();
    e.stopImmediatePropagation();
  }
}, true);
export const single = (e) => e.isPrimary && !interrupted.has(e.pointerId);
