/** Hue plays a dynamic scene by walking each light through the scene's palette. The bridge reports the palette and speed but never where a light has got to, so this walks the same colors at a similar pace; it cannot show which color a lamp is on right now. */
const xy = (x, y) => {
  const X = x / y, Z = (1 - x - y) / y;
  const c = [1.656492 * X - 0.354851 - 0.255038 * Z, -0.707196 * X + 1.655397 + 0.036152 * Z, 0.051713 * X - 0.121364 + 1.01153 * Z].map((v) => Math.max(0, v)), top = Math.max(...c);
  return c.map((v) => v / top);
};
const encode = (v) => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);

const YELLOW = "light.breakfast_nook_yellow_lamp", BLUE = "light.breakfast_nook_blue_lamp";
const BULBS = [xy(0.5393, 0.4205), xy(0.445, 0.448), xy(0.1995, 0.4599), xy(0.1593, 0.2346), xy(0.1553, 0.0903)], EMBERS = [xy(0.4418, 0.3496), xy(0.4658, 0.3667), xy(0.4777, 0.3856), xy(0.5068, 0.3702), xy(0.5321, 0.363)];
const still = (color, brightness) => ({ rgb: color.map(encode), brightness }), warm = still([1, 0.73, 0.55], 255); // the bridge says 370 mirek; this is how that looks in the photos of the lit room
// palette, speed and brightness as the bridge stores them. A scene with a `room` is offered there alone. `lamps` do not drift: each holds one color, or null for off.
export const SCENES = {
  tokyo: { name: "Tokyo", speed: 0.69, brightness: 120, palette: [xy(0.1753, 0.0585), xy(0.1562, 0.1626), xy(0.2676, 0.103), xy(0.5894, 0.2589), xy(0.5614, 0.406)] },
  pensive: { name: "Pensive", speed: 0.603, brightness: 79, palette: [xy(0.3664, 0.2621), xy(0.4918, 0.3272), xy(0.5413, 0.3873), xy(0.2329, 0.1662), xy(0.5561, 0.3443)] },
  evening: { name: "Evening lights", room: "breakfast_nook", speed: 0.73, brightness: 178, palette: BULBS, lamps: { [YELLOW]: warm, [BLUE]: warm } },
  christmas: { name: "Christmas tree", room: "breakfast_nook", speed: 0.73, brightness: 178, palette: BULBS, lamps: { [YELLOW]: null, [BLUE]: null } },
  silent: { name: "Silent night", room: "breakfast_nook", speed: 0.69, brightness: 97, palette: EMBERS, lamps: { [YELLOW]: still(EMBERS[3], 97), [BLUE]: still(EMBERS[2], 97) } },
};
/** The scenes a room offers: its own if it has any. */
export function scenesOf(room) {
  const all = Object.entries(SCENES), own = all.filter(([, s]) => s.room === room);
  return own.length ? own : all.filter(([, s]) => !s.room);
}
/** Puts a light in a scene. */
export function join(state, id, key) {
  const scene = SCENES[key], lamp = scene.lamps?.[id];
  if (lamp === null) state.state = "off";
  else Object.assign(state, { state: "on", brightness: scene.brightness, scene: key }, lamp && { ...lamp, segments: undefined });
}
/** Whether a light shows what a scene asks of it. */
export const plays = (state, id, key) => (SCENES[key].lamps?.[id] === null ? state.state === "off" : state.state === "on" && state.scene === key);
/** Whether a light is walking through its scene's palette. */
export const drifts = (state, id) => state.state === "on" && !!state.scene && !SCENES[state.scene].lamps?.[id];
// Judged from photos: at Pensive's speed a lamp went from pink to red in 13 seconds.
const pace = (scene) => 8 / scene.speed;

/** The color `steps` along the palette, resting on each color a little before moving on. */
function along({ palette }, steps) {
  const n = palette.length, i = Math.floor(steps), t = Math.min(1, Math.max(0, (steps - i - 0.15) / 0.7)), k = t * t * (3 - 2 * t);
  const a = palette[((i % n) + n) % n], b = palette[(((i + 1) % n) + n) % n];
  return a.map((v, c) => encode(v + (b[c] - v) * k));
}
/** Sets what a light shows after `seconds` of its scene. `place` keeps lights in one room out of step with each other. */
export function drift(state, place, seconds) {
  const scene = SCENES[state.scene], steps = seconds / pace(scene) + place * 1.7;
  state.segments = Array.from({ length: 5 }, (_, i) => along(scene, steps + i));
  state.rgb = state.segments[0];
}
const css = (c) => `rgb(${c.map((v) => Math.round(encode(v)))})`;
const shades = ({ palette, lamps = {} }) => [...Object.values(lamps).filter(Boolean).map((l) => `rgb(${l.rgb.map(Math.round)})`), ...palette.map(css)];
export const swatch = (scene) => `linear-gradient(90deg, ${shades(scene).join(", ")})`;
export const tint = (scene) => { const all = shades(scene); return all[all.length >> 1]; };
