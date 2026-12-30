// The inside faces of the porch, from its scan: the end wall by the road, the screens, the end wall by the deck, and the house.
const ROAD = 358, SCREENS = 36.8, DECK = 742, HOUSE = 179.8, HEAD = 81;
// The roof is one slope: its underside is 86.1 inches up at the screens and 114.9 at the house.
const FOOT = 86.1, SLOPE = 0.2016, under = (z) => +(FOOT + SLOPE * (z - 37)).toFixed(2);
const POSTS = [406.5, 455.5, 504, 550.5, 600, 641, 688];
// a solid stretch of an end wall as (z, y) corners, and what closes both ends above their openings
const upright = (a, b, y0 = 0, y1 = HEAD) => [[a, y0], [b, y0], [b, y1], [a, y1]], gable = [[32.3, HEAD], [HOUSE, HEAD], [HOUSE, under(HOUSE)], [32.3, under(32.3)]];

export const PORCH = {
  room: "screened_porch",
  inside: [ROAD, SCREENS, DECK, HOUSE], head: HEAD,
  // over the house, the screens and both ends, and where its three skylights open it: x, z, width, depth
  roof: { start: 37, foot: FOOT, slope: SLOPE, over: [346, 22, 408, 157.8], skylights: [[441, 95.5, 18, 40], [541.5, 95.5, 18, 40], [646, 95.5, 18, 40]] },
  // x, z, width, depth, foot, top
  posts: [...POSTS.map((x) => [x - 2.25, 32.8, 4.5, 5, 0, HEAD]), [742, 82.5, 5.5, 5.5, 0, HEAD]],
  beams: [[352.5, 32.3, 395, 4.5, HEAD, 86]],
  // balusters stand along each line, under a cap and over a foot rail, inside the screens
  rails: [...[ROAD, ...POSTS, DECK].slice(1).map((x, i) => [[ROAD, ...POSTS][i], 39, x, 39]), [738.9, 39, 738.9, 85.2], [738.9, 85.2, 738.9, 132]],
  // each end wall: from x to x, the shapes that make it up, and beside the road a wall whose top follows the stairs outside
  ends: [
    { x: [352.5, ROAD], shapes: [upright(32.3, 44.5), upright(77.5, 82.5), [[82.5, 0], [HOUSE, 0], [HOUSE, 74.4], [82.5, 39.4]], [[126.5, 55.2], [131.5, 57], [131.5, HEAD], [126.5, HEAD]], [[176, 73], [HOUSE, 74.4], [HOUSE, HEAD], [176, HEAD]], gable] },
    { x: [DECK, 747.5], shapes: [upright(32.3, 38.5), upright(132, 137), upright(171.5, HOUSE), gable] },
  ],
};
/** How much light a screen lets by. */
PORCH.sheer = 0.66;

export default {
  floor: "main",
  angle: [0.86, 0.42],
  after: "living_room",
  plan({ walls, slabs, slab, floor }) {
    walls([[[749.1, 29.8]], [[350.6, 29.8]]]); // the plan's corner posts
    // each reaches 3.5 inches under the walls round it, and the deck's now meets the end wall
    slabs([[[351.9, 30.8], slab("screened_porch", 356, 34.5, 388, 145.3)], [[760.5, 30.8], slab("wood_deck", 747.5, 30.8, 226.3, 149)]]);
    (floor.porches ??= []).push(PORCH);
  },
  lamps: {
    // Hue's Festavia Globe, the 22 foot string of eight: x, z and height of each bulb, and which of its five reported colors each showed in the night photo
    "light.screened_porch_string_lights": { x: 628, y: 105.2, high: 61, watts: 2.3, glare: 0.5, balance: [1, 1.7, 2.9], zones: [3, 0, 4, 1, 2, 2, 3, 0], bulbs: [[593, 106, 61.6], [604.8, 104.6, 59.7], [613.2, 105.8, 61.6], [627.4, 104.4, 63], [633.6, 106, 58.5], [643, 104.8, 62.2], [657.6, 105.7, 61.2], [664, 104.8, 59]] },
  },
  fans: [
    { entity: "fan.screened_porch_fan_road", name: "Fan by the road", x: 500, z: 114.5, y: 90.7, blades: 5, span: 52, ceiling: 101.7, style: "bowl" },
    { entity: "fan.screened_porch_fan_table", name: "Fan over the table", x: 609, z: 115, y: 90.8, blades: 5, span: 52, ceiling: 101.8, style: "bowl" },
  ],
  views: {
    open: [14, "none"], night: [21, "string"], morning: [9, "none"], evening: [16.5, "none"],
    "p-table": [14, "none", { stand: [[703, 64, 152], [600, 38, 84], 67.3] }], "p-road": [14, "none", { stand: [[697, 64, 62], [560, 50, 135], 67.3] }], "p-spun": [14, "none", { stand: [[596, 50, 84], [500, 12, 108], 67.3] }],
    "p-door": [14, "none", { stand: [[558, 60, 112], [534, 46, 180], 67.3] }], "p-window": [14, "none", { stand: [[482, 60, 104], [452, 44, 180], 67.3] }], "p-deck": [14, "none", { stand: [[520, 62, 128], [672, 42, 104], 67.3] }],
    "p-wall": [14, "none", { stand: [[472, 62, 106], [368, 42, 96], 67.3] }], "p-screens": [14, "none", { stand: [[402, 62, 146], [432, 48, 38], 67.3] }], "p-fan": [14, "none", { stand: [[486, 58, 146], [520, 100, 100], 67.3] }], "p-bar": [14, "none", { stand: [[566, 62, 132], [668, 44, 92], 67.3] }],
    yard: [14, "none", { look: [555, 30, 108, 0.86, Math.PI + 0.2, 52] }], top: [14, "none", { look: [555, 0, 108, 0.1, 0, 52] }], road: [14, "none", { look: [555, 30, 108, 0.9, -1.3, 50] }], deck: [14, "none", { look: [555, 30, 108, 0.9, 1.3, 50] }],
    chair: [14, "none", { look: [537, 16, 98, 1.05, 0.5, 9] }], table: [14, "none", { look: [628, 26, 105, 0.95, 0.35, 17] }], tablenight: [21, "string", { look: [628, 34, 105, 1.0, 0.35, 17] }], sconce: [14, "none", { stand: [[520, 60, 130], [516, 68, 180], 40] }], rail: [14, "none", { look: [557, 30, 40, 1.0, 0.2, 9] }], matt: [14, "none", { look: [735, 10, 154, 1.0, -0.8, 11] }],
  },
};
