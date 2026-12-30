export default {
  floor: "second",
  ceiling: 96,
  angle: [0.62, -0.72, 96],
  plan({ floor }) {
    // Section through the skylight: a short vertical reveal and then a shaft leaning north to the roof.
    const section = [[830, 96], [830, 102], [846, 156], [888, 179], [872, 113], [872, 96]];
    const sides = [section.slice(0, 3), section.slice(3)];
    floor.shafts = [{ rect: [830, 398, 42, 19], section, walls: [
      [section, 394, 398], [section, 417, 421],
      ...sides.map((side, i) => [[...side, ...side.toReversed().map(([x, y]) => [x + (i ? 4 : -4), y])], 398, 417]),
    ] }];
  },
  views: {
    open: [14, "none"], night: [21, "none"],
    vanity: [14, "none", { stand: [[838, 50, 402], [902, 36, 409], 84] }],
    mirror: [14, "none", { stand: [[853, 58, 422], [902, 58, 408], 55] }],
    bath: [14, "none", { stand: [[871, 56, 419], [824, 40, 385], 85] }],
    shower: [14, "none", { stand: [[805, 51, 394], [829, 51, 422], 96] }],
    sky: [14, "none", { stand: [[841, 49, 407], [853, 104, 408], 61] }],
  },
};
