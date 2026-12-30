// The far part's ceiling, from the scan: 42 inches at the side walls, climbing to a ridge down the middle. Its front wall stands across the room at z = 637.5, open below the slopes.
const RIDGE = 481.05, FOOT = 42, SLOPE = 0.8, HALF = 64.55, FRONT = 637.5, BACK = 754.5, UP = 107;
const PEAK = [RIDGE, FOOT + SLOPE * HALF], WEST = RIDGE - HALF, EAST = RIDGE + HALF;
// the far window's half-round head, as the corners it leaves of a square one
const ARCH = { r: 15.3, y: 58.6 }, corner = (side) => [[RIDGE + side * ARCH.r, ARCH.y], [RIDGE + side * ARCH.r, ARCH.y + ARCH.r], [RIDGE, ARCH.y + ARCH.r], ...[72, 54, 36, 18].map((a) => [RIDGE + side * ARCH.r * Math.cos((a * Math.PI) / 180), ARCH.y + ARCH.r * Math.sin((a * Math.PI) / 180)])];

export default {
  floor: "second",
  angle: [0.8, 0.52],
  ceiling: 95.4,
  plan({ walls, windows, slabs, slab, floor }) {
    walls([
      [[390.7, 472.6], [390.7, 472.6, 7, 33.4]], [[390.7, 503.4]], [[390.7, 534.2], [390.7, 528.5, 7, 74.5]], [[390.7, 631.5], [390.7, 625.5, 7, 12]], // round the two south windows
      [[397.7, 498.4], [397.7, 496.2, 9.9, 4.7]], [[485, 498.4], [485, 496.2, 11, 4.7]], [[496, 472.6], [492, 472.6, 4, 23.6]], // the closet
      [[390.7, 642.4], [390.7, 637.5, 25.8, 6.9]], [[414.6, 643.4]], [[409.6, 649.3], [409.6, 644.4, 6.9, 116.8]], // the step in to the far part
      [[545.6, 514.3], [545.6, 514.3, 4, 127.2], [545.6, 641.5, 4, 120]], // in two, where the ceiling changes
      [[416.5, 754.5], [416.5, 754.5, 49.25, 6.9]], [[502.9, 754.5], [496.35, 754.5, 49.25, 6.9]],
    ]);
    windows([[[393.7, 504.4], [394.2, 506, 394.2, 528.5, 45, 80]], [[393.7, 604.7], [394.2, 603, 394.2, 625.5, 45, 80]], [[461.2, 757.5], [465.75, 757.5, 496.35, 757.5, 21, ARCH.y + ARCH.r]]]);
    floor.doors.push([545.6, 479.6, 549.6, 512.6]);
    floor.walls.push([545.6, 478.6, 4, 1], [545.6, 512.6, 4, 1.7]); // the door's jambs
    slabs([[[397.7, 469.7], slab("thurston_office", 397.7, 472.6, 147.9, 164.9)], [[415.5, 641.8], slab("thurston_office", WEST, FRONT, EAST - WEST, BACK - FRONT)]]);
    // the roof starts behind the front wall, whose own thickness fills the rest
    (floor.gables ??= []).push({
      room: "thurston_office", rect: [WEST, 646.5, EAST - WEST, BACK - 646.5], ridge: RIDGE, foot: FOOT, slope: SLOPE,
      fronts: [{ z: [FRONT, 644.4], solid: [[[WEST, FOOT], PEAK, [RIDGE, UP], [WEST, UP]], [PEAK, [EAST, FOOT], [EAST, UP], [RIDGE, UP]]] }, { z: [BACK, 761.4], solid: [corner(-1), corner(1)] }],
    });
  },
  at: {
    "light.thurston_office_floor_lamp": [530.5, 585.1], "light.thurston_office_desk_lamp_right": [525, 598.2], "light.thurston_office_iris": [468.3, 605.5], "light.thurston_office_desk_lamp_left": [413.4, 556.8],
    "light.thurston_office_wall_wash_left": [429.8, 739.2], "light.thurston_office_wall_wash_right": [524.5, 744], "media_player.thurston_office_nest_hub": [467.6, 612],
  },
  // from photos at 35% and at full
  lamps: Object.fromEntries(["left", "right"].map((side) => [`light.thurston_office_wall_wash_${side}`, { curve: [[0, 0.3], [89, 2.2], [255, 9]] }])),
  fans: [{ entity: "fan.thurston_office_ceiling_fan", name: "Ceiling fan", x: 470, z: 571, y: 84.4, blades: 5, span: 44, ceiling: 95.4, style: "chains" }],
  views: {
    open: [14, "none"], night: [20, "thurston_office"], morning: [9, "none"], evening: [16.5, "none"],
    front: [14, "none", { look: [482, 20, 600, 0.75, Math.PI - 0.35, 34] }], south: [14, "none", { look: [482, 20, 600, 0.8, -1.3, 36] }], north: [14, "none", { look: [482, 20, 600, 0.8, 1.3, 36] }],
    desk: [14, "none", { look: [497, 32, 609, 0.95, 0.35, 9.5] }], "desk-back": [14, "none", { look: [497, 30, 609, 1.05, Math.PI + 0.3, 10] }], chair: [14, "none", { look: [494, 22, 648, 1.15, -0.9, 8] }], "chair-back": [14, "none", { look: [494, 24, 648, 1.15, 1.9, 8] }],
    piano: [14, "none", { look: [440, 22, 696, 1.05, 1.15, 10] }], sack: [14, "none", { look: [500, 8, 708, 0.95, -0.7, 11] }], closet: [14, "none", { look: [450, 40, 490, 1.15, 0.2, 14] }], windows: [14, "none", { look: [400, 45, 565, 1.2, 1.35, 15] }], arch: [14, "none", { look: [481, 45, 752, 1.4, Math.PI, 12] }], ikea: [20, "desk_lamp_left", { look: [413, 10, 557, 1.2, 0.9, 6] }],
    "p-door": [18.03, "thurston_office", { stand: [[528.4, 65.4, 510.6], [512.6, 47, 571.8], 67.3] }], "p-fan": [18.03, "thurston_office", { stand: [[517.2, 67, 529.9], [468, 76, 573], 67.3] }], "p-desk": [18.03, "thurston_office", { stand: [[466.7, 56.6, 653.4], [493, 31.5, 615.9], 53.2] }], "p-mic": [18.03, "thurston_office", { stand: [[516.3, 50.1, 652.2], [522, 26, 602], 53.2] }],
    "p-closet": [18.03, "thurston_office", { stand: [[500.5, 62.9, 558.4], [444.8, 45, 535.2], 67.3] }], "p-piano": [18.03, "thurston_office", { stand: [[488.8, 50.5, 669.9], [441.6, 19, 689.2], 53.2] }], "p-sack": [18.03, "thurston_office", { stand: [[463.5, 45.7, 655.4], [493, 16, 698.8], 53.2] }], "p-arch": [18.03, "thurston_office", { stand: [[472, 58.4, 666.4], [473.5, 50, 730], 53.2] }], "p-chair": [18.03, "thurston_office", { stand: [[463, 58, 622], [505, 22, 652], 67.3] }],
  },
};
