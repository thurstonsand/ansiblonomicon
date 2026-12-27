export default {
  floor: "main",
  angle: [0.62, -1.5],
  ceiling: 95.4,
  /** The scan has its long wall and the arm's south wall thicker than the plan, and a boxed-in pipe beside the way to the bath. The opening and the garage wall are in main_bath.mjs. */
  plan({ walls, slabs, slab }) {
    walls([
      [[610.7, 480], [612, 480.4, 24, 3.5]], [[610.7, 483.9], [612, 483.9, 3, 9.1], [513.6, 410, 4.4, 16]], // the pocket beside its end, and the pipe
    ]);
    slabs([[[511.4, 351.9], slab("main_floor_w_i_c", 513.6, 351.9, 55.4, 141.1)], [[568.1, 420], slab("main_floor_w_i_c", 569, 425.9, 67, 54.5)], [[611.9, 420], slab("main_floor_w_i_c", 569, 480.4, 43, 12.6)]]);
  },
  at: { "light.main_floor_w_i_c_lights": [[574, 459], [542.4, 389.9]] },
  /** Watts measured at the switch for each brightness: the bulbs are near full light from half way up. The bowl's zones run up its glass; the last is the disc. */
  lamps: { "light.main_floor_w_i_c_lights": { curve: [[40, 2.19], [50, 7.19], [63, 14.82], [90, 26.56], [128, 29.86], [180, 32.24], [255, 33.38]], segments: [[255, 219, 182], [255, 219, 182], [250, 220, 188], [232, 203, 172], [255, 230, 207]] } },
  views: {
    open: [14, "w_i_c"], day: [14, "none"], north: [20, "w_i_c", { look: [560, 30, 440, 0.7, 3.0, 17] }], east: [20, "w_i_c", { look: [560, 30, 430, 0.7, 1.5, 17] }], south: [20, "w_i_c", { look: [560, 30, 430, 0.7, 0.1, 17] }], over: [20, "w_i_c", { look: [570, 30, 425, 0.05, -1.57, 19] }],
    "n-disc": [22.5, "w_i_c", { stand: [[491.2, 64.9, 437.8], [549.3, 53.6, 447.8], 69.4] }], "n-bowl": [22.5, "w_i_c", { stand: [[533.2, 70.1, 453.3], [535.6, 63.8, 393.7], 69.4] }],
    "p-arm": [20, "w_i_c", { stand: [[531, 59, 449], [600, 47, 459], 69] }], "p-west": [20, "w_i_c", { stand: [[531, 58, 437], [540, 53, 352], 69] }], "p-hamper": [20, "w_i_c", { stand: [[538, 60, 432], [556, 30, 482], 69] }],
    "p-tower": [20, "w_i_c", { stand: [[540, 60, 396], [541, 46, 493], 69] }], "p-bath": [20, "w_i_c", { stand: [[588, 60, 460], [512, 38, 448], 69] }], shoes: [20, "w_i_c", { stand: [[570, 50, 474], [572, 22, 430], 60] }],
  },
};
