export default {
  floor: "main",
  angle: [0.62, -1.5],
  ceiling: 96,
  /** The scan has its long wall and the arm's south wall thicker than the plan, and a boxed-in pipe beside the way to the bath. The opening and the garage wall are in main_bath.mjs. */
  plan({ walls, slabs, slab }) {
    walls([
      [[573.1, 351.9], [569, 351.9, 8, 74]], [[573.1, 415.3], [577, 415.3, 59, 10.6]], [[637.8, 414], [636, 414, 5.7, 69.9]], // round the arm
      [[610.7, 480], [612, 480.4, 24, 3.5]], [[610.7, 483.9], [612, 483.9, 3, 9.1], [513.6, 410, 4.4, 16]], // the pocket beside its end, and the pipe
    ]);
    slabs([[[511.4, 351.9], slab("main_floor_w_i_c", 513.6, 351.9, 55.4, 141.1)], [[568.1, 420], slab("main_floor_w_i_c", 569, 425.9, 67, 54.5)], [[611.9, 420], slab("main_floor_w_i_c", 569, 480.4, 43, 12.6)]]);
  },
  at: { "light.main_floor_w_i_c_lights": [[574, 459], [542.4, 389.9]] },
  views: {
    open: [14, "+w_i_c"], day: [14, "none"], north: [20, "+w_i_c", { look: [560, 30, 440, 0.7, 3.0, 17] }], east: [20, "+w_i_c", { look: [560, 30, 430, 0.7, 1.5, 17] }], south: [20, "+w_i_c", { look: [560, 30, 430, 0.7, 0.1, 17] }], over: [20, "+w_i_c", { look: [570, 30, 425, 0.05, -1.57, 19] }],
    "p-arm": [20, "+w_i_c", { stand: [[531, 59, 449], [600, 47, 459], 69] }], "p-west": [20, "+w_i_c", { stand: [[531, 58, 437], [540, 53, 352], 69] }], "p-hamper": [20, "+w_i_c", { stand: [[538, 60, 432], [556, 30, 482], 69] }],
    "p-tower": [20, "+w_i_c", { stand: [[540, 60, 396], [541, 46, 493], 69] }], "p-bath": [20, "+w_i_c", { stand: [[588, 60, 460], [512, 38, 448], 69] }], shoes: [20, "+w_i_c", { stand: [[570, 50, 474], [572, 22, 430], 60] }],
  },
};
