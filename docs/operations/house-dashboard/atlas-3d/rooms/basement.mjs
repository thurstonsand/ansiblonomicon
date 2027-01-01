const at = {
  "light.basement_under_main_bedroom_rear_bulb": [461, 259],
  "light.basement_under_main_bedroom_front_bulb": [459, 412],
  "light.basement_under_living_room_left_bulb": [698, 287],
  "light.basement_under_living_room_right_bulb": [834, 277],
  "light.basement_entryway_rear_bulb": [692, 444],
  "light.basement_entryway_front_bulb": [682, 678],
  "light.basement_under_kitchen_rear_bulb": [849, 454],
  "light.basement_under_kitchen_front_bulb": [852, 689],
};
const shop = { stand: [[840, 48, 482], [762, 28, 443], 61] };
const poles = { stand: [[520, 60, 471], [492, 46, 246], 73] };
const door = { stand: [[802, 59, 314], [891, 46, 210], 70] };
export default {
  floor: "basement", angle: [0.64, 0.48, 105], ceiling: 109,
  plan({ floor, slab }) {
    // The interior lines on the drawing are open studs. Only the foundation and insulated perimeter stop light.
    floor.walls = floor.walls.filter(([x, z]) => x < 355 || (z === 180.3 && x !== 609.8) || x >= 921 || z === 783.9 || z === 705.8 || x === 744.1 || x === 607.8 || z === 492.5);
    floor.walls.push([609.8, 180.3, 4.2, 6.2], [921, 372.8, 26, 4.2]);
    floor.slabs = [
      slab("basement", 354.9, 186.5, 257, 306),
      slab("basement", 611.9, 186.5, 309.1, 306),
      slab("basement", 921, 377, 19.8, 115.5),
      slab("basement", 614, 492.5, 326.8, 142.6),
      slab("basement", 614, 635.1, 307, 70.7),
      { ...slab("basement", 750.3, 705.8, 170.7, 78.1), framed: true },
      ...floor.slabs.filter((s) => s.room !== "basement"),
    ];
    // Match the two outside faces drawn by the covered deck and side yard.
    for (const w of floor.windows) w.push(28, 81);
  },
  at,
  lamps: Object.fromEntries(Object.keys(at).map((e) => [e, { high: 96, size: 1.2, watts: 11, glare: 0.35 }])),
  views: {
    open: [14, "none"], night: [22, "basement"], shop: [14, "basement", shop], "shop-night": [22, "basement", shop],
    poles: [14, "none", poles], "poles-night": [22, "basement", poles],
    aisle: [14, "basement", { stand: [[693, 60, 684], [688, 49, 248], 66] }],
    stairs: [14, "basement", { stand: [[636, 55, 698], [636, 84, 550], 64] }],
    storage: [14, "basement", { stand: [[831, 62, 677], [879, 42, 770], 70] }],
    door: [14, "basement", door], "door-night": [22, "basement", door],
    plant: [14, "basement", { stand: [[708, 54, 323], [631, 46, 398], 68] }],
  },
};
