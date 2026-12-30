export default {
  floor: "basement", outdoor: true, angle: [1.1, 2.92, 83],
  plan({ slabs, slab }) {
    const board = (...rect) => ({ ...slab("covered_deck", ...rect), open: true });
    slabs([[[347.7, 27.3], board(374, 35, 377, 145), board(751, 85, 49, 95), board(800, 145, 115, 35)]]);
  },
  views: {
    open: [14, "none"],
    door: [14, "none", { stand: [[882, 53, 65], [864, 35, 180], 67] }],
    along: [14, "none", { stand: [[409, 61, 62], [753, 48, 116], 68] }],
    stairs: [14, "none", { stand: [[807, 61, 144], [458, 50, 57], 68] }],
    lawn: [14, "none", { stand: [[685, 59, 102], [683, 28, -240], 69] }],
  },
};
