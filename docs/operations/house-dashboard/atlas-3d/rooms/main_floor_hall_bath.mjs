export default {
  floor: "main",
  angle: [0.6, -2.0],
  ceiling: 95,
  /** Its doorway is in foyer.mjs. */
  plan({ slabs, slab }) {
    slabs([[[749.1, 540.7], slab("main_floor_hall_bath", 750.4, 540.8, 36.2, 91.8)]]);
  },
  // Home Assistant has no entity for the sconce over the mirror yet, so this one stands in
  lights: [{ entity: "light.main_floor_hall_bath_vanity_lights", name: "Vanity Lights", icon: "mdi:lightbulb", x: 768.6, y: 627.2, rgb: [255, 236, 214] }],
  views: {
    open: [14, "none"], night: [21, "none"], morning: [9, "none"],
    north: [14, "none", { look: [768, 30, 586, 0.6, 1.8, 13] }], west: [14, "none", { look: [768, 30, 586, 0.62, 0.35, 13] }], east: [14, "none", { look: [768, 30, 586, 0.62, 2.8, 13] }], over: [14, "none", { look: [768, 30, 586, 0.02, 1.57, 13] }],
    "p-counter": [14, "none", { stand: [[768, 62, 600], [768, 32, 621], 54] }], "p-mirror": [14, "none", { stand: [[768, 60, 592], [768.5, 63, 632], 69] }],
    "p-toilet": [14, "none", { stand: [[766, 50, 592], [768, 17, 554], 69] }], "p-prints": [14, "none", { stand: [[767, 60, 588], [768, 51, 541], 69] }], "p-switch": [14, "none", { stand: [[768, 52, 578], [751, 30, 563], 69] }], "p-fan": [14, "none", { stand: [[768, 58, 586], [768, 90, 560], 69] }],
    door: [14, "none", { stand: [[784, 58, 580], [750, 44, 588], 85] }], sink: [14, "none", { look: [768, 36, 621, 0.7, -2.6, 6.5] }], seat: [14, "none", { look: [767, 14, 556, 0.75, 0.4, 7] }], bottles: [14, "none", { stand: [[768, 50, 606], [776, 38, 627], 42] }],
    bells: [14, "none", { stand: [[768, 66, 606], [768.6, 76, 628], 30] }],
    lit: [21, "hall_bath_vanity"], "lit-photo": [21, "hall_bath_vanity", { stand: [[750.6, 62, 592], [771, 55.4, 612.6], 73.7] }], "lit-toilet": [21, "hall_bath_vanity", { stand: [[766, 50, 592], [768, 17, 554], 69] }], "lit-bells": [21, "hall_bath_vanity", { stand: [[768, 66, 606], [768.6, 76, 628], 30] }], "lit-mirror": [21, "hall_bath_vanity", { stand: [[768, 60, 592], [768.5, 63, 632], 69] }], "lit-day": [14, "hall_bath_vanity"],
    "n-mirror": [21, "none", { stand: [[768, 60, 592], [768.5, 63, 632], 69] }],
  },
};
