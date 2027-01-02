const reduced = matchMedia("(prefers-reduced-motion: reduce)");
export const EASE = "cubic-bezier(.2,.8,.2,1)";
/** How hard a spring pulls: to answer a tap, or to stay under a finger. */
export const TAP = 15, FINGER = 48;

const running = new Set(), painters = new Set();
let booked = false;
function book() {
  if (!booked) requestAnimationFrame(frame);
  booked = true;
}
function frame(t) {
  booked = false;
  for (const s of running) s.step(t);
  for (const p of painters) { painters.delete(p); p(); }
  if (running.size) book();
}
/** Runs `draw` once, after everything has moved for this frame, however often it is asked for. */
export const paint = (draw) => { painters.add(draw); book(); };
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
      running.add(self);
      book();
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
/** Marks that light up at once and cool slowly, so a moving light leaves a trail. `to` holds one at a brightness from 0 to 1, `flash` lights one in passing. */
export function embers(count, draw) {
  const at = new Float32Array(count), goal = new Float32Array(count);
  let last;
  const self = {
    step(t) {
      const dt = Math.min(0.05, Math.max(0, (t - (last ?? t - 16)) / 1000));
      last = t;
      let moving = false;
      for (let i = 0; i < count; i++) {
        if (at[i] === goal[i]) continue;
        at[i] += (goal[i] - at[i]) * (1 - Math.exp(-dt / (goal[i] > at[i] ? 0.03 : 0.38)));
        if (Math.abs(at[i] - goal[i]) < 0.008) at[i] = goal[i]; else moving = true;
        draw(i, at[i]);
      }
      if (!moving) { running.delete(self); last = undefined; }
    },
    to(i, value) {
      if (goal[i] === value) return;
      goal[i] = value;
      if (reduced.matches) { at[i] = value; draw(i, value); }
      else wake();
    },
    flash(i) { if (!reduced.matches) { at[i] = 1; wake(); } },
  };
  function wake() {
    running.add(self);
    book();
  }
  return self;
}
/** Which of the evenly spaced marks a value went past on its way from `a` to `b`. */
export function passed(a, b, spacing, visit) {
  for (let i = Math.floor(Math.min(a, b) / spacing); i * spacing <= Math.max(a, b); i++) { const mark = i * spacing; if (b > a ? a <= mark && mark < b : b < mark && mark <= a) visit(mark); }
}
/** How much light reaches a mark from a source, by inverse square; both distances are in marks. */
export const near = (away, lift) => 1 / (1 + (away / lift) ** 2);
export const appear = (el, from, options = {}) => reduced.matches || el.animate([from, {}], { duration: 260, easing: EASE, fill: "backwards", ...options });
