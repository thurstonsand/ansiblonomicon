// Between the deck door and the peninsula the outer wall is glass from the sill to the ceiling and on up its slope. That end of the room rises into a well around it: flat at 94.5 inches, up to a peak, and down again to the top of the wall.
const FLAT = 94.5, WELL = { room: "kitchen", rect: [913.5, 375.2, 55.5, 116], line: [[913.5, FLAT], [937.2, 121.5], [969.3, 94.6]], glass: { from: 943.5, z: [[388.8, 430.6], [435.3, 476]] } };

export default {
  floor: "main",
  boards: "z",
  ceiling: FLAT,
  angle: [0.8, Math.PI + 0.42],
  after: "laundry",
  /** The plan has no deck door, no pantry front and no head over the living room's opening, and draws the glass wall as an ordinary window. */
  plan({ walls, windows, slabs, slab, floor }) {
    walls([
      [[914.7, 371.3], [914.7, 371.3, 17.2, 3.9]], [[966.4, 370], [962.9, 371.3, 12.6, 3.9]], // either side of the deck door
      [[969, 375.2], [969, 375.2, 6.5, 13.6]], [[969, 480], [969, 476, 6.5, 64]], [[969, 592.5], [969, 587, 6.5, 45.6]], // round the glass wall and the window over the sink
      [[786.6, 507.2], [786.6, 508.9, 3.9, 127.6], [750.4, 508.9, 5.4, 4.2], [780.4, 508.9, 6.2, 4.2]], // the pantry's front
    ]);
    windows([[[972.9, 392], [972.9, 388.8, 972.9, 476, 9.6, 999]], [[972.9, 539.5], [972.9, 540, 972.9, 587, 45.2, 78.5]]]);
    slabs([[[751.7, 466.6], slab("kitchen", 750.4, 466.6, 39.8, 68.7)]]); // as far as the foyer's wall, which then rises with the room
    floor.doors.push([829.3, 371.3, 914.7, 375.2], [931.9, 371.3, 962.9, 375.2], [755.8, 508.9, 780.4, 513.1]);
    (floor.heads ??= {})[[829.3, 371.3]] = "kitchen"; // the living room does not raise the wall this stands in
    (floor.wells ??= []).push(WELL);
  },
  // on plain switches Home Assistant does not have yet
  lights: [
    { entity: "light.kitchen_ceiling_light", name: "Ceiling light", icon: "mdi:ceiling-light", x: 893.5, y: 561.5, rgb: [255, 226, 204], bulb: { high: 92.1, watts: 38, size: 11, down: true } },
    ...[[879.7, 510], [934.7, 509.3]].map(([x, y]) => ({ entity: "light.kitchen_pendants", name: "Pendants", icon: "mdi:ceiling-light", x, y, rgb: [255, 221, 176], bulb: { high: 69, watts: 12, size: 3, glass: [0.84, 0.92, 0.74] } })),
  ],
  at: { "switch.espresso_machine_power": [809.7, 598.9], "media_player.kitchen_homeview": [945, 508] },
  views: {
    open: [14, "none"], morning: [9, "none"], evening: [17, "none"], night: [20, ""],
    "p-bar": [14, "none", { stand: [[852.6, 61.9, 349.7], [902.5, 45, 434.8], 53] }], "p-island": [14, "none", { stand: [[834, 63.5, 614], [896.6, 44.6, 538.4], 53] }], "p-sink": [14, "none", { stand: [[880, 62, 565], [944, 49, 563.5], 67.3] }],
    "p-well": [14, "none", { stand: [[850.6, 59.3, 488.8], [937.6, 56.4, 445.1], 67.3] }], "p-door": [14, "none", { stand: [[874, 62, 470], [935, 56, 385], 67.3] }], "p-stools": [14, "none", { stand: [[850, 55, 455], [905, 25, 497], 56] }],
    "p-hall": [14, "none", { stand: [[836, 62, 385], [845, 50, 500], 56] }], "p-fridge": [14, "none", { stand: [[892, 62, 548], [874, 42, 601], 67.3] }], "p-oven": [14, "none", { stand: [[850, 60, 540], [815, 40, 527], 67.3] }],
    "p-brew": [14, "none", { stand: [[832, 53, 583], [802, 43, 590], 50] }], "p-toast": [14, "none", { stand: [[826, 52, 560], [800, 42, 551], 50] }], "p-rice": [14, "none", { stand: [[918, 60, 580], [926, 32, 622], 56] }], "p-faucet": [14, "none", { stand: [[938, 58, 556], [963, 42, 566], 53] }],
    "p-pull": [14, "none", { stand: [[934, 37, 540], [943, 30.8, 536], 40] }], "p-vent": [14, "none", { stand: [[922, 16, 555], [945, 1.8, 558.8], 45] }], "p-rack": [14, "none", { stand: [[826, 48, 555], [805, 42, 552], 50] }],
    "p-shelves": [14, "none", { stand: [[783, 60, 517], [760, 45, 530], 80] }], "p-slats": [14, "none", { stand: [[872, 44, 455], [890, 20, 498], 40] }],
    "p-pantry": [14, "none", { stand: [[781, 60, 484], [768, 34, 523], 60] }], "p-food": [14, "none", { stand: [[905, 60, 420], [958, 5, 420], 60] }],
    north: [14, "none", { look: [930, 30, 500, 0.95, 3.9, 20] }], south: [14, "none", { look: [820, 35, 560, 0.95, 1.2, 16] }], east: [14, "none", { look: [900, 25, 560, 0.8, 2.6, 17] }], top: [14, "none", { look: [880, 0, 505, 0.1, 0, 32] }], hall: [14, "none", { look: [790, 20, 500, 0.75, 2.6, 14] }], cook: [14, "none", { look: [905, 36, 510, 0.95, 0.5, 9] }], stools: [14, "none", { look: [915, 22, 487, 1.05, 3.6, 11] }], food: [14, "none", { look: [957, 6, 418, 0.95, 4.2, 9] }],
    lamps: [14, "none", { stand: [[860, 62, 470], [905, 78, 520], 80] }], sinklight: [14, "none", { stand: [[955, 48, 563], [964, 83, 563], 80] }],
  },
};
