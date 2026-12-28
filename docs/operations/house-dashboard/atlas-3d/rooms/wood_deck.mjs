// The inside edge of the rail's cap, from the porch's end wall round the alcove and the house's corner to the kitchen, as (x, z). Four photos place it; the scan slipped there and draws the angled stretch twice.
const LINE = [[747.5, 37.6], [775, 37.6], [775, 60.8], [853.2, 139.6], [974, 139.6], [974, 371.3]];
// The porch's end wall, the living room's wall, the wall beside the kitchen run, and the kitchen's.
const PORCH = 747.5, LIVING = 179.8, RUN = 927.7, KITCHEN = 371.3;
const legs = LINE.slice(1).map(([bx, bz], i) => { const [ax, az] = LINE[i], long = Math.hypot(bx - ax, bz - az); return { x: ax, z: az, dx: (bx - ax) / long, dz: (bz - az) / long, long }; });
const round = (p) => p.map((v) => +v.toFixed(2));
/** The rail's line moved outward, its corners mitred. */
const outward = (by) => LINE.map(([x, z], i) => {
  const a = legs[Math.max(0, i - 1)], b = legs[Math.min(legs.length - 1, i)], k = by / (1 + a.dx * b.dx + a.dz * b.dz);
  return round([x + (a.dz + b.dz) * k, z - (a.dx + b.dx) * k]);
});
const spot = (leg, along, out) => { const { x, z, dx, dz } = legs[leg]; return [...round([x + dx * along + dz * out, z + dz * along - dx * out]), +((Math.atan2(dz, dx) * 180) / Math.PI).toFixed(2)]; };
const strip = (from, to, y0, y1) => { const near = outward(from), far = outward(to); return legs.map((_, i) => [[near[i], near[i + 1], far[i + 1], far[i]], y0, y1]); };
/** The deck in four-sided pieces, out to a line round its open sides. */
const pieces = ([start, corner, bend, turn, end, last]) => [
  [[PORCH, start[1]], corner, bend, [PORCH, bend[1]]], [[PORCH, bend[1]], bend, turn, [PORCH, turn[1]]],
  [[PORCH, turn[1]], [RUN, turn[1]], [RUN, LIVING], [PORCH, LIVING]], [[RUN, end[1]], end, last, [RUN, KITCHEN]],
];
const edge = outward(1.8), [start, corner, , turn, end] = edge;

export const DECK = {
  room: "wood_deck", line: LINE, walls: { porch: PORCH, living: LIVING, run: RUN, kitchen: KITCHEN },
  // its floor, where the boards run along x in the first three pieces and along z in the last; and the joists under it, set back so they never share a face with the rim
  parts: pieces(edge),
  joists: pieces(outward(-1.2)),
  edge,
  // the cap, the board on its inner side and the one at the foot, each as (corners, foot, top)
  rails: [...strip(0, 5.5, 37.4, 38.9), ...strip(0.3, 1.8, 33.9, 37.4), ...strip(0.3, 1.8, 1.7, 5.2)],
  // where each stands and which way it is turned, by stretch: the first baluster, the last and how many
  balusters: [[0, 3.5, 27, 6], [1, 3, 19, 4], [2, 6.5, 55.7, 10], [2, 60.7, 104.5, 9], [3, 5.5, 71.9, 16], [3, 83.8, 118.6, 9], [4, 2.6, 70.3, 16], [4, 82.7, 150.3, 16], [4, 162.7, 224.2, 15]]
    .flatMap(([leg, a, b, n]) => Array.from({ length: n }, (_, i) => spot(leg, a + ((b - a) * i) / (n - 1), 2.55))),
  posts: [[0, 31.05], [2, 4], [2, 58.2], [2, 107], [3, 78], [3, 124.35], [4, 76.5], [4, 156.5]].map(([leg, along]) => spot(leg, along, 3.55)),
  // round posts from under it to the ground: placeholders until the deck below is scanned
  ground: [[770, 43], [785, 78], [849, 143], [915, 143], [969, 144], [969, 255], [969, 340]],
  // the eaves of the living room and of the run, closed on top where the roof is left out
  eaves: [[[[PORCH, 161.5], [946, 161.5], [RUN, LIVING], [PORCH, LIVING]], 85.2, 90.4], [[[946, 161.5], [946, KITCHEN], [RUN, KITCHEN], [RUN, LIVING]], 85.2, 90.4]],
};

export default {
  floor: "main",
  angle: [0.9, Math.PI - 0.65],
  after: "screened_porch",
  plan({ slabs, slab, floor }) {
    // rectangles that cover it, for tapping it and lighting its surroundings; one stops short of the house's corner so each wall there belongs to one side
    const s = slab.bind(null, "wood_deck");
    slabs([
      [[747.5, 30.8], s(PORCH, start[1], corner[0] - PORCH, turn[1] - start[1]), s(corner[0], 99, 38.6, turn[1] - 99), s(PORCH, turn[1], 913 - PORCH, LIVING - turn[1]), s(913, turn[1], RUN - 913, 40.5)],
      [[926.1, 179.8], s(RUN, end[1], end[0] - RUN, KITCHEN - end[1])],
    ]);
    (floor.decks ??= []).push(DECK);
  },
  views: {
    open: [14, "none"], night: [21, ""], late: [21, "", { stand: [[957, 59.2, 158.5], [918, 48, 150.8], 67.3] }], lamp: [21, "rear_center", { look: [810, 0, 140, 0.8, Math.PI - 0.5, 20] }], tv: [21, "none", { look: [800, 0, 140, 0.8, Math.PI - 0.5, 20] }], string: [21, "string", { look: [800, 0, 110, 0.8, Math.PI - 0.5, 20] }], evening: [16.5, "none"], morning: [9, "none"],
    top: [14, "none", { look: [860, 0, 190, 0.05, 0, 46] }], over: [14, "none", { look: [860, 10, 180, 0.75, -2.4, 36] }], house: [14, "none", { look: [860, 20, 180, 0.9, 0.6, 40] }], alcove: [14, "none", { look: [800, 20, 90, 1.05, 2.6, 18] }],
    "p-run": [14, "none", { stand: [[762, 60.2, 150.8], [800, 56.5, 151.6], 67.3] }], "p-porch": [14, "none", { stand: [[957, 59.2, 158.5], [918, 54.5, 150.8], 67.3] }], "p-alcove": [14, "none", { stand: [[768.8, 50.1, 158.7], [778, 34, 121], 67.3] }],
    "p-chairs": [14, "none", { stand: [[938, 58, 334], [966, 24, 350], 67.3] }], "p-lantern": [14, "none", { stand: [[945, 72, 318], [930, 74, 334], 60] }], "p-feeder": [14, "none", { stand: [[960, 68, 292], [936, 75, 281], 50] }], "p-flood": [14, "none", { stand: [[931, 78, 136], [928.5, 82.5, 170], 67.3] }], "p-windows": [14, "none", { stand: [[790, 60, 60], [800, 50, 180], 67.3] }], "p-door": [14, "none", { stand: [[948, 60, 290], [948, 45, 371], 67.3] }], "p-end": [14, "none", { stand: [[948, 60, 350], [948, 40, 140], 67.3] }],
    chairs: [14, "none", { look: [964, 20, 345, 0.95, -1.9, 9] }], corner: [14, "none", { look: [930, 60, 172, 1.0, 2.2, 10] }],
  },
};
