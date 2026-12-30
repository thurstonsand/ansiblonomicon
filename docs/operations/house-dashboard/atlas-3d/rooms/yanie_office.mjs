export default {
  floor: "second",
  angle: [0.45, 0.56, 62],
  boards: "x",
  ceiling: 95.5,
  plan({ walls, windows, slabs, slab, floor }) {
    walls([
      [[390.7, 336.7], [390.7, 336.7, 7, 76.3]], [[390.7, 465.7], [390.7, 462, 7, 6.7]],
      [[576.4, 336.7], [576.8, 336.7, 4.2, 18.3], [576.8, 415, 4.2, 22.2]],
    ]);
    windows([[[393.7, 414.1], [394.2, 413, 394.2, 462, 45, 80]]]);
    floor.doors.push([576.8, 355, 581, 415]);
    slabs([
      [[397.7, 335.4], slab("yanie_office", 397.7, 336.7, 179.1, 100.5)],
      [[561.9, 335.4], slab("yanie_office", 581, 336.7, 29.9, 96.5)],
      [[397.7, 449.5], slab("yanie_office", 397.7, 437.2, 151.9, 31.5)],
    ]);
  },
  fans: [{ entity: "fan.yanie_office_ceiling_fan", name: "Ceiling fan", x: 484.5, z: 404, y: 84.5, blades: 5, span: 44, ceiling: 95.5, style: "chains" }],
  views: {
    open: [14, "none"],
    fan: [14, "none", { stand: [[542, 59, 407], [485, 83, 404], 43] }],
    plugs: [14, "none", { stand: [[435, 47, 460], [431, 31, 412], 51] }],
    entry: [14, "none", { stand: [[555, 52, 449], [491, 32, 340], 46] }],
    collection: [14, "none", { stand: [[528, 56, 395], [528, 52, 337], 49] }],
    crafts: [14, "none", { stand: [[498, 43, 414], [499, 25, 345], 47] }],
    desk: [14, "none", { stand: [[456, 52, 355], [427, 32, 409], 49] }],
    window: [14, "none", { stand: [[514, 54, 369], [398, 36, 407], 49] }],
    bed: [14, "none", { stand: [[504, 48, 377], [470, 24, 464], 55] }],
    wire: [14, "none", { stand: [[489, 57, 429], [489, 56, 466], 36] }],
    closet: [14, "none", { stand: [[451, 45, 399], [574, 38, 405], 54] }],
  },
};
