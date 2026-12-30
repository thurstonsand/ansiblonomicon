// The bedroom and both doors off it, measured from the landing jamb. The living room's high wall ends at the step back to the guest bath.
export default {
  floor: "second",
  after: "landing",
  angle: [0.72, -2.36, 84],
  ceiling: 96,
  plan({ walls, windows, slabs, slab, floor }) {
    walls([
      [[920.3, 179.8], [920.3, 179.8, 6.9, 196.6], [902, 378, 6.9, 63], [902, 441, 6.9, 129]],
      [[747.1, 372.4], [747.1, 372.4, 50.9, 5.6], [798, 372.4, 122.3, 5.6]],
      [[920.3, 570.9]], [[920.3, 625.5], [902, 620, 6.9, 10.5]],
      [[747.1, 630.5], [747.1, 630.5, 161.8, 6]],
      [[818.1, 376.4], [798, 378, 4, 63]],
      [[751, 443.9], [751.1, 437, 11, 4]], [[808.1, 443.9], [787.1, 437, 10.9, 4]],
      [[822, 443.9], [802, 437, 47.5, 4]], [[893.5, 443.9], [874.5, 437, 27.5, 4]],
    ]);
    windows([[[923.3, 573.9], [905.45, 570, 905.45, 620, 44, 80]]]);
    floor.doors.push([762.1, 437, 787.1, 441], [849.5, 437, 874.5, 441]);
    slabs([
      [[751.4, 446.6], slab("guest_bedroom", 751.1, 441, 150.9, 189.5)],
      [[751.4, 376.6], slab("second_floor_w_i_c", 751.1, 378, 46.9, 59)],
      [[822.7, 376.6], slab("guest_bath", 802, 378, 100, 59)],
    ]);
  },
  fans: [{ entity: "fan.guest_bedroom_ceiling_fan", name: "Ceiling fan", x: 827, z: 535, y: 85, blades: 5, span: 52, ceiling: 96, style: "chains" }],
  views: {
    open: [14, "none"], night: [21, "none"],
    bed: [14, "none", { stand: [[783, 53, 467], [789, 6, 567], 65] }],
    window: [14, "none", { stand: [[761, 61, 478], [864, 50, 618], 66] }],
    tables: [14, "none", { stand: [[852, 43, 551], [852, 21, 620], 55] }],
    fan: [14, "none", { stand: [[807, 55, 481], [827, 82, 535], 63] }],
    doors: [14, "none", { stand: [[830, 58, 590], [825, 42, 441], 54] }],
  },
};
