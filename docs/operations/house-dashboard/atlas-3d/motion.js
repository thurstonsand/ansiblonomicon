const reduced = matchMedia("(prefers-reduced-motion: reduce)");
export const EASE = "cubic-bezier(.2,.8,.2,1)";
/** How hard a spring pulls: to answer a tap, or to stay under a finger. */
export const TAP = 15, FINGER = 48;

const running = new Set();
function frame(t) {
  for (const s of running) s.step(t);
  if (running.size) requestAnimationFrame(frame);
}
/** Numbers that travel to where they are sent and can be redirected on the way without a jolt. `draw` gets them all on each frame. */
export function springs(values, draw) {
  const at = { ...values }, goal = { ...values }, speed = Object.fromEntries(Object.keys(values).map((k) => [k, 0]));
  let pull = TAP, last;
  const self = {
    at,
    step(t) {
      const dt = Math.min(0.05, Math.max(0, (t - (last ?? t - 16)) / 1000)), fade = Math.exp(-pull * dt);
      last = t;
      let moving = false;
      for (const k in at) {
        const off = at[k] - goal[k], push = (speed[k] + pull * off) * dt;
        speed[k] = (speed[k] - pull * push) * fade;
        at[k] = goal[k] + (off + push) * fade;
        if (Math.abs(at[k] - goal[k]) < 0.002 && Math.abs(speed[k]) < 0.02) { at[k] = goal[k]; speed[k] = 0; } else moving = true;
      }
      if (!moving) { running.delete(self); last = undefined; }
      draw(at);
    },
    to(next, how = TAP) {
      Object.assign(goal, next);
      pull = how;
      if (reduced.matches) return self.put(next);
      if (Object.keys(at).every((k) => at[k] === goal[k])) return;
      if (!running.size) requestAnimationFrame(frame);
      running.add(self);
    },
    /** Moves there with no travel. */
    put(next) {
      Object.assign(goal, next);
      Object.assign(at, next);
      for (const k in next) speed[k] = 0;
      draw(at);
    },
  };
  draw(at);
  return self;
}
export const appear = (el, from, options = {}) => reduced.matches || el.animate([from, {}], { duration: 260, easing: EASE, fill: "backwards", ...options });
