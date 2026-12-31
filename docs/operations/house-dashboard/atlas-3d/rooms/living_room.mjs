export default {
  floor: "main",
  angle: [0.8, 0.44],
  after: "main_bedroom",
  lights: [{ entity: "light.living_room_tv", name: "TV strip", icon: "mdi:led-strip-variant", x: 645.6, y: 281, group: "light.living_room_ambient_light" }],
  /** Its scan and the porch's both put the door and window on their shared wall nearer the bedroom than the plan does. */
  plan({ walls, windows, doors }) {
    windows([[[756.8, 182.4], [752.5, 182.4, 848, 182.4, 9]]]);
    doors([[[712.9, 182.4], [705, 182.4, 737, 182.4]]]);
    walls([[[553.5, 179.8], [553.5, 179.8, 151.5, 6.5]], [[750.4, 172.1], [737, 179.8, 15.5, 6.5]], [[852.6, 179.8], [848, 179.8, 73.2, 6.5]]]);
  },
  at: {
    "light.living_room_rear_center_floor_lamp": [761, 198], "light.living_room_floor_light_left": [640, 366], "light.living_room_floor_light_right": [671, 190.5], "light.living_room_front_right_floor_lamp": [915, 344],
    "media_player.living_room_living_room": [645.6, 281], "vacuum.main_floor_matic": [656, 361],
  },
  robots: { "vacuum.main_floor_matic": { lane: [[690, 352], [885, 352], [885, 360], [690, 360]], parked: 0 } },
  fans: [{ entity: "fan.living_room_ceiling_fan", name: "Ceiling fan", x: 769, z: 285, y: 105, blades: 5, span: 60, ceiling: 167, style: "classic" }],
  views: {
    open: [14, "none"], chance: [14, "none", { look: [786, 22, 264, 0.95, -1.35, 7] }], near: [14, "none", { look: [789, 22, 266, 0.8, -1.35, 5.2] }], front: [14, "none", { look: [789, 22, 266, 1.2, -1.75, 5.2] }], poang: [14, "none", { look: [676, 20, 242, 1.15, 1.0, 8] }], table: [14, "none", { look: [782, 14, 209, 1.0, -0.6, 5] }], couch: [20, "", { look: [790, 20, 280, 1.0, -1.2, 16] }],
  },
};
