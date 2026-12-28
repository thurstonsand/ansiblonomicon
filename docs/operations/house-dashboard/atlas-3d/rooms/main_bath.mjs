export default {
  floor: "main",
  angle: [0.66, 1.8],
  ceiling: 96,
  after: "main_bedroom",
  /** The scan has the vanity wall 2.7 inches further out, the toilet wall 8.5 inches further in, and both windows and the closet opening elsewhere than the plan. */
  plan({ walls, windows, doors, slabs, slab, floor }) {
    walls([
      [[350.6, 178.5], [350.6, 178.5, 5.2, 184]], [[350.6, 380.4], [350.6, 386.5, 5.2, 31.5]], [[350.6, 389.4]], [[350.6, 470.9], [350.6, 474.6, 5.2, 18.4]], // either side of the two windows
      [[350.6, 385.5], [355.8, 394, 38.7, 3.9], [419.5, 394, 8.5, 3.9]], [[425.6, 351.9], [423.8, 351.9, 4.2, 42.1]], [[469.6, 351.9], [470, 351.9, 3.9, 44.5]], // toilet and shower
      [[509.7, 351.9], [509.7, 351.9, 3.9, 74.1]], [[509.7, 451.5], [509.7, 456, 3.9, 37]], // either side of the closet opening
      [[350.6, 490.3], [350.6, 493, 263.9, 6.5]], [[350.6, 496.8], [350.6, 499.5, 5.2, 21.9]], // the garage wall
    ]);
    windows([[[353.2, 349.3], [352.6, 362.5, 352.6, 386.5, 44]], [[353.2, 406.2], [352.6, 418, 352.6, 474.6, 30]]]);
    doors([[[478.5, 350], [478.5, 348.1, 506, 351.8]]]);
    floor.doors.push([509.8, 426, 513.5, 456], [394.5, 394.2, 419.5, 397.7]);
    slabs([
      [[357.7, 351.9], slab("main_bath", 355.8, 396, 153.9, 97), slab("main_bath", 355.8, 351.9, 68, 42.1), slab("main_bath", 428, 351.9, 42, 44.1), slab("main_bath", 473.9, 351.9, 35.8, 44.1)],
      [[357.7, 495.5], slab("garage", 357.7, 499.5, 249.4, 256)],
    ]);
  },
  at: { "light.main_bath_vanity_lights": [465.4, 486], "light.main_bath_tub_light": [378, 445.4] },
  lights: [{ entity: "light.main_bath_shower_light", name: "Shower Light", icon: "mdi:ceiling-light", x: 448.5, y: 371.5, rgb: [255, 234, 184] },
    // Home Assistant has no entity yet for the light in the toilet room's fan, so this one stands in
    { entity: "light.main_bath_toilet_light", name: "Toilet Light", icon: "mdi:ceiling-light", x: 393, y: 375, rgb: [250, 255, 250] }],
  /** Whites from photos of each light alone; watts from its switch, whose highest steady reading stands for full. */
  lamps: {
    "light.main_bath_vanity_lights": { rgb: [255, 240, 226], curve: [[1, 2.74], [10, 3.32], [22, 4.18], [33, 4.95], [63, 5.66], [90, 10.56], [128, 20.08], [180, 28.1], [255, 28.1]] },
    "light.main_bath_tub_light": { rgb: [255, 251, 243], curve: [[1, 1.99], [10, 2.41], [22, 2.97], [33, 3.53], [40, 3.97], [63, 4.6], [90, 8.46], [128, 15.33], [255, 19.8]] },
  },
  views: {
    open: [14, "none"], night: [20, "main_bath"], morning: [9, "none"], evening: [16.5, "none"],
    south: [14, "none", { look: [420, 25, 440, 0.8, 1.57, 24] }], east: [14, "none", { look: [440, 25, 440, 0.85, 3.14, 24] }], west: [14, "none", { look: [430, 25, 410, 0.8, 0, 26] }], north: [14, "none", { look: [440, 25, 430, 0.8, -1.57, 24] }],
    "p-vanity": [15, "main_bath", { stand: [[424, 64, 436], [474, 50, 493], 66] }], "p-table": [15, "main_bath", { stand: [[424, 62, 440], [404, 34, 488], 66] }],
    "p-tub": [15, "main_bath", { stand: [[474, 62, 447], [366, 50, 442], 62] }], "p-nook": [15, "main_bath", { stand: [[447, 62, 462], [376, 48, 398], 66] }],
    "p-shower": [15, "main_bath", { stand: [[449, 58, 444], [449, 46, 352], 66] }], "p-toilet": [15, "main_bath", { stand: [[399, 60, 392], [368, 22, 366], 78] }],
    "p-closet": [15, "main_bath", { stand: [[432, 60, 462], [509, 44, 418], 66] }], "p-hall": [15, "main_bath", { stand: [[482, 60, 432], [496, 40, 350], 66] }], "p-window": [15, "main_bath", { stand: [[425, 56, 446], [354, 54, 446], 58] }],
    // where the night photos were taken, each with its one light on
    "n-vanity": [22, "main_bath_vanity", { stand: [[497.6, 61, 386.4], [479.2, 54, 443.1], 53] }], "n-tub": [22, "main_bath_tub", { stand: [[483.2, 50.9, 442.8], [423.4, 56.1, 441], 53] }],
    "crystal-day": [14, "none", { stand: [[483.2, 50.9, 442.8], [378, 89, 445.4], 11] }], "crystal-night": [22, "main_bath_tub", { stand: [[483.2, 50.9, 442.8], [378, 89, 445.4], 11] }],
    "n-shower": [22, "main_bath_shower", { stand: [[448.5, 64.7, 456.4], [447.6, 59.2, 396.7], 67.3] }], "n-toilet": [22, "main_bath_toilet", { stand: [[414.6, 60.1, 406.6], [391.4, 48.6, 363.8], 67.3] }],
    mirror: [14, "none", { look: [465, 45, 480, 1.1, 2.6, 9] }], glass: [14, "none", { look: [356, 50, 446, 1.15, 1.7, 9] }], shower: [14, "none", { look: [449, 35, 380, 1.0, 0.3, 10] }], light: [21, "main_bath", { stand: [[410, 70, 430], [378, 91, 445], 26] }],
  },
};
