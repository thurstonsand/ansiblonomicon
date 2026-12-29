export default {
  floor: "second",
  angle: [0.57, -1.82, 94],
  ceiling: 96,
  after: "landing",
  plan({ walls, slabs, slab }) {
    // The double wall beside the landing thins to a single partition beside the tub. Keep the landing's opening and the office face where they are.
    walls([
      [[549.6, 510.8], [549.6, 510.8, 4.2, 9], [549.6, 519.8, 0.8, 116.4], [549.6, 636.2, 4.2, 125.3]],
      [[590.2, 632], [553.8, 636.2, 33.5, 6.2], [594.2, 636.2, 16.2, 4.2]],
    ]);
    slabs([[[547.6, 522.2], slab("second_floor_hall_bath", 550.4, 519.8, 60, 116.4)]]);
  },
  views: {
    open: [14, "none"],
    over: [14, "none", { look: [580, 16, 578, 0.03, -1.57, 23] }],
    reverse: [14, "none", { look: [580, 33, 578, 0.62, 1.14, 23] }],
    vanity: [14, "none", { stand: [[556, 59, 587], [600, 42, 544], 77] }],
    entry: [14, "none", { stand: [[570, 60, 519], [583, 47, 625], 68] }],
    shower: [14, "none", { stand: [[568, 58, 562], [581, 48, 630], 72] }],
    seat: [14, "none", { stand: [[562, 58, 562], [593, 21, 589], 71] }],
    door: [14, "none", { stand: [[572, 60, 580], [578, 48, 520], 71] }],
  },
};
