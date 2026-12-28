/** Hue plays a dynamic scene by walking each light through the scene's palette. The bridge reports the palette and speed but never where a light has got to, so this walks the same colors at a similar pace; it cannot show which color a lamp is on right now. */
const xy = (x, y) => {
  const X = x / y, Z = (1 - x - y) / y;
  const c = [1.656492 * X - 0.354851 - 0.255038 * Z, -0.707196 * X + 1.655397 + 0.036152 * Z, 0.051713 * X - 0.121364 + 1.01153 * Z].map((v) => Math.max(0, v)), top = Math.max(...c);
  return c.map((v) => v / top);
};
const encode = (v) => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055);

const YELLOW = "light.breakfast_nook_yellow_lamp", BLUE = "light.breakfast_nook_blue_lamp", CORNER = "light.living_room_front_right_floor_lamp", COUCH = "light.living_room_rear_center_floor_lamp", IRIS = "light.thurston_office_iris", FLOOR = "light.thurston_office_floor_lamp", WASHES = { "light.thurston_office_wall_wash_left": 89, "light.thurston_office_wall_wash_right": 89 };
const still = (color, brightness) => ({ rgb: color.map(encode), brightness }), WARM = [1, 0.73, 0.55], WHITE = [1, 0.85, 0.7]; // the bridge says 370 and 260 mirek; WARM is how the first looks in the photos of the lit room
// what Hue calls its scenes' colors, and how fast it walks through them
const BULBS = { speed: 0.73, palette: [xy(0.5393, 0.4205), xy(0.445, 0.448), xy(0.1995, 0.4599), xy(0.1593, 0.2346), xy(0.1553, 0.0903)] }, EMBERS = { speed: 0.69, palette: [xy(0.4418, 0.3496), xy(0.4658, 0.3667), xy(0.4777, 0.3856), xy(0.5068, 0.3702), xy(0.5321, 0.363)] };
const TOKYO = { speed: 0.69, palette: [xy(0.1753, 0.0585), xy(0.1562, 0.1626), xy(0.2676, 0.103), xy(0.5894, 0.2589), xy(0.5614, 0.406)] }, GOLD = { speed: 0.627, palette: [xy(0.4636, 0.4073), xy(0.4427, 0.4017), xy(0.4436, 0.4271), xy(0.4714, 0.3964), xy(0.457, 0.4406)] }, HAZE = { speed: 0.563, palette: [xy(0.4575, 0.4031), xy(0.518, 0.41), xy(0.5182, 0.3734), xy(0.5393, 0.3518), xy(0.242, 0.1755)] };
// Brightness is as the bridge stores it. `lamps` do not drift: each holds one color, or is true for just on, or null for off. `levels` are lamps with a brightness of their own.
export const SCENES = {
  gold: { name: "Evening lights", ...GOLD, brightness: 178, lamps: { [CORNER]: true, [COUCH]: true } },
  tokyo: { name: "Tokyo", ...TOKYO, brightness: 120, lamps: { [CORNER]: null, [COUCH]: null } },
  late: { name: "Late night", ...HAZE, brightness: 140, lamps: { [CORNER]: null, [COUCH]: null } },
  pensive: { name: "Pensive", speed: 0.603, brightness: 79, levels: { "light.main_bedroom_thurston_fluff_lamp": 44 }, palette: [xy(0.3664, 0.2621), xy(0.4918, 0.3272), xy(0.5413, 0.3873), xy(0.2329, 0.1662), xy(0.5561, 0.3443)] },
  evening: { name: "Evening lights", ...BULBS, brightness: 178, lamps: { [YELLOW]: still(WARM, 255), [BLUE]: still(WARM, 255) } },
  christmas: { name: "Christmas tree", ...BULBS, brightness: 178, lamps: { [YELLOW]: null, [BLUE]: null } },
  silent: { name: "Silent night", ...EMBERS, brightness: 97, lamps: { [YELLOW]: still(EMBERS.palette[3], 97), [BLUE]: still(EMBERS.palette[2], 97) } },
  blossom: { name: "Blossom", speed: 0.627, brightness: 204, levels: WASHES, lamps: { [IRIS]: still(WHITE, 204), [FLOOR]: still(WHITE, 255) }, palette: [xy(0.3972, 0.4025), xy(0.24, 0.2761), xy(0.4419, 0.4164), xy(0.2674, 0.3018), xy(0.5119, 0.4249)] },
  neon: { name: "Tokyo", ...TOKYO, brightness: 120, lamps: { [IRIS]: null, [FLOOR]: null } },
  misty: { name: "Misty ridge", speed: 0.627, brightness: 204, lamps: { [IRIS]: null, [FLOOR]: null }, palette: [xy(0.4125, 0.3328), xy(0.3955, 0.3272), xy(0.3793, 0.3219), xy(0.3648, 0.3209), xy(0.3441, 0.3135)] },
  haze: { name: "November haze", ...HAZE, brightness: 140 },
  birds: { name: "Lovebirds", speed: 0.627, brightness: 102, palette: [xy(0.5202, 0.4369), xy(0.5014, 0.4153), xy(0.5149, 0.4116), xy(0.5528, 0.3806), xy(0.5787, 0.393)] },
};
// Each room's scenes, and the one that turning it on plays, by the hour and whether its TV is on. They repeat Home Assistant's scripts, except that the living room plays Evening lights by day, when its script leaves it dark.
const ROOMS = {
  living_room: { keys: ["gold", "tokyo", "late"], usual: ({ hour, tv }) => (tv || hour >= 21 || hour < 6 ? "tokyo" : "gold") },
  main_bedroom: { keys: ["pensive"], usual: () => "pensive" },
  breakfast_nook: { keys: ["evening", "christmas", "silent"], usual: () => "evening" },
  thurston_office: { keys: ["blossom", "neon", "misty"], usual: ({ hour }) => (hour >= 6 && hour < 18 ? "blossom" : "neon") },
  screened_porch: { keys: ["haze", "birds"], usual: () => "haze" },
};
export const scenesOf = (room) => (ROOMS[room]?.keys ?? []).filter((key) => SCENES[key]).map((key) => [key, SCENES[key]]);
/** The scene that turning a room on plays; most rooms have none and simply turn on. */
export const usual = (room, now) => ROOMS[room]?.usual(now);
/** Puts a light in a scene. */
export function join(state, id, key) {
  const scene = SCENES[key], lamp = scene.lamps?.[id];
  if (lamp === null) state.state = "off";
  else if (lamp === true) state.state = "on";
  else Object.assign(state, { state: "on", brightness: scene.levels?.[id] ?? scene.brightness, scene: key }, lamp && { ...lamp, segments: undefined });
}
/** Whether a light shows what a scene asks of it. */
export const plays = (state, id, key) => { const lamp = SCENES[key].lamps?.[id]; return lamp === null ? state.state === "off" : state.state === "on" && (lamp === true || state.scene === key); };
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
const shades = ({ palette, lamps = {} }) => [...Object.values(lamps).filter((l) => l?.rgb).map((l) => `rgb(${l.rgb.map(Math.round)})`), ...palette.map(css)];
export const swatch = (scene) => `linear-gradient(90deg, ${shades(scene).join(", ")})`;
export const tint = (scene) => { const all = shades(scene); return all[all.length >> 1]; };
