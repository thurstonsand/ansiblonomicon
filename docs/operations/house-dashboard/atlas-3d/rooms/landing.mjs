// The landing, down to the little hall between Yanie's office and the second floor hall bath. The well beside it belongs to the foyer.
export default {
  floor: "second",
  angle: [0.86, -0.6, 60],
  ceiling: 96.5,
  boards: "x",
  plan({ walls, windows, slabs, slab, floor }) {
    walls([
      [[610.1, 425], [616.3, 416.4, 60.2, 20.4]], [[610.1, 336.7], [610.9, 336.7, 5.4, 104.1]], [[615.1, 372.4], [616.3, 372.4, 60.2, 8]], [[672.6, 376.4], [672.6, 380.4, 3.9, 4]], [[672.6, 410.1], [672.6, 404, 3.9, 12.4]], // the litter closet, and the air duct behind the return grille
      [[610.1, 479.6], [610.4, 472.2, 4.2, 164]], [[576.4, 438.9], [581, 433.2, 29.9, 4]], [[576.4, 432.9]], [[579.3, 520.3], [581, 515.8, 29.9, 4], [549.6, 510.8, 4.2, 250.7], [553.8, 515.8, 5, 4], [549.6, 465, 4.2, 15]], // the little hall, and its side of the wall to Thurston's office
      [[747.1, 376.4], [746.5, 376.4, 4.6, 70.6]], [[747.1, 486.5], [746.5, 477, 4.6, 47.6], [747.1, 524.6, 4, 109.8]], [[747.1, 636.5], [767.2, 636.5, 6, 74.4]], // round the guest bedroom's door, and the alcove past it
      [[582.3, 643.4], [587.3, 636.2, 6.9, 74.8]], [[590.2, 642.4], [590.2, 632, 19.9, 4.2]], [[589.3, 704.9], [589.3, 704.9, 62.7, 6]], [[719.3, 704.9], [708, 704.9, 65.2, 6]],
    ]);
    windows([[[641.9, 707.9], [652, 707.9, 708, 707.9, 6, 999]]]);
    floor.doors.push([746.5, 447, 751.1, 477], [672.6, 384.4, 676.5, 404], [610.4, 440.8, 614.6, 472.2], [549.6, 480, 553.8, 510.8], [558.8, 515.8, 581, 519.8]);
    // two edges stand short of the stairs by as much as the page lays a floor past its room
    slabs([[[677.3, 376.6], slab("landing", 676.5, 378.8, 70, 58)], [[615.3, 443], slab("landing", 616.3, 436.8, 130.2, 45.2), slab("landing", 676, 482, 70.5, 42.6)], [[561.9, 438.3]], [[547.6, 449.5], slab("landing", 553.8, 437.2, 57.1, 78.6)], [[615.3, 376.6], slab("linen_closet", 616.3, 380.4, 56.3, 36)]]);
  },
  lights: [
    ...[[704.4, 461.8], [660, 461.8]].map(([x, y]) => ({ entity: "light.landing_lights", name: "Landing lights", icon: "mdi:light-recessed", x, y, rgb: [255, 240, 196], bulb: { high: 96, watts: 8, size: 2.4, down: true }, through: "foyer" })),
    { entity: "light.landing_hall_sconce", name: "Hall sconce", icon: "mdi:wall-sconce", x: 598, y: 510.9, rgb: [255, 238, 222], bulb: { high: 83, watts: 6.5, size: 1 } },
  ],
  at: { "climate.landing_second_floor_thermostat": [664, 438, 55, 1], "vacuum.second_floor_matic": [738, 510] },
  robots: { "vacuum.second_floor_matic": { lane: [[722, 510], [722, 448], [660, 452], [660, 468], [722, 500]], parked: Math.PI / 2 } },
  views: {
    open: [14, "none"], morning: [9, "none"], night: [20, ""],
    shelf: [14, "none", { stand: [[694, 56, 440], [737, 19, 409], 58] }], cats: [14, "none", { look: [718, 0, 413, 0.5, -1.5, 9] }], painting: [14, "none", { stand: [[690, 56, 490], [747, 66, 499], 40] }],
    matic: [14, "none", { look: [736, 5, 510, 0.9, -1.3, 5] }], latch: [14, "none", { stand: [[712, 43, 425], [677, 36, 405], 40] }], picture: [14, "none", { stand: [[704, 58, 421], [677, 58, 421], 40] }],
    "n-sconce": [23, "sconce", { stand: [[592, 62, 456], [581, 65, 516], 67.3] }], "n-thermostat": [23, "landing_lights", { stand: [[690, 60, 518], [650, 64, 437], 67.3] }], "n-arch": [23, "landing_lights", { stand: [[706, 58, 520], [712, 63, 380], 67.3] }], "n-well": [23, "foyer_"],
    "p-shelf": [15, "none", { stand: [[697, 60, 470], [735, 15, 405], 62] }], "p-matic": [15, "none", { stand: [[684, 57, 470], [747, 38, 492], 66] }], "p-grille": [15, "none", { stand: [[655, 57, 505], [650, 38, 437], 62] }],
    "p-closet": [15, "none", { stand: [[726, 58, 432], [676, 43, 402], 62] }], "p-ceiling": [15, "none", { stand: [[684, 53, 500], [712, 93, 400], 66] }], "p-sconce": [15, "none", { stand: [[575, 58, 470], [601, 67, 516], 62] }],
  },
};
