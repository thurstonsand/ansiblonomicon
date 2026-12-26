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
/** Things that wobble before they rest: `to` sends one to a value and past it, `kick` flicks one away from where it sits. */
export function bounces(count, draw) {
  const STIFF = 26, LOOSE = 0.34, at = new Float32Array(count), goal = new Float32Array(count), speed = new Float32Array(count);
  let last;
  const self = {
    step(t) {
      const dt = Math.min(0.05, Math.max(0, (t - (last ?? t - 16)) / 1000)) / 4;
      last = t;
      let moving = false;
      for (let i = 0; i < count; i++) {
        if (at[i] === goal[i] && !speed[i]) continue;
        for (let n = 0; n < 4; n++) { speed[i] -= (STIFF * STIFF * (at[i] - goal[i]) + 2 * LOOSE * STIFF * speed[i]) * dt; at[i] += speed[i] * dt; }
        if (Math.abs(at[i] - goal[i]) < 0.004 && Math.abs(speed[i]) < 0.1) { at[i] = goal[i]; speed[i] = 0; } else moving = true;
        draw(i, at[i]);
      }
      if (!moving) { running.delete(self); last = undefined; }
    },
    to(i, value) { goal[i] = value; wake(); },
    kick(i) { speed[i] = 38; wake(); }, // peaks near 1
  };
  function wake() {
    if (reduced.matches) return void goal.fill(0);
    if (!running.size) requestAnimationFrame(frame);
    running.add(self);
  }
  return self;
}
/** Which of the evenly spaced marks a value went past on its way from `a` to `b`. */
export function passed(a, b, spacing, visit) {
  for (let i = Math.floor(Math.min(a, b) / spacing); i * spacing <= Math.max(a, b); i++) { const mark = i * spacing; if (b > a ? a <= mark && mark < b : b < mark && mark <= a) visit(mark); }
}
/** How far marks near a held handle stand out, by their distance from it in marks; `reach` has to clear the handle and the finger on it. */
export const swell = (away, reach) => Math.exp(-((away / reach) ** 2));
export const appear = (el, from, options = {}) => reduced.matches || el.animate([from, {}], { duration: 260, easing: EASE, fill: "backwards", ...options });
