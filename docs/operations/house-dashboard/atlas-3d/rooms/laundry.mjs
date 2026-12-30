export default {
  floor: "main",
  angle: [0.72, 0.55],
  /** The scan has the room three inches shallower than the plan and its kitchen wall an inch and a half nearer, with a door to the passage where the plan has only a gap. */
  plan({ walls, slabs, slab, floor }) {
    walls([
      [[750.4, 371.3], [750.4, 371.3, 63, 6.7]], [[815.1, 371.3], [813.4, 371.3, 4.2, 97.3]], [[818.9, 371.3], [817.6, 371.3, 11.7, 3.9]], // behind the machines, and the kitchen's side
      [[750.4, 464.5], [750.4, 464.6, 27.8, 4], [809.8, 464.6, 3.6, 4]], // either side of the door
    ]);
    floor.doors.push([778.2, 464.6, 809.8, 468.6]);
    slabs([[[749.1, 375.6], slab("laundry", 750.4, 378, 63, 86.6)], [[818.8, 375.6], slab("kitchen", 817.6, 375.6, 151.4, 91.5)], [[751.7, 467], slab("kitchen", 751.7, 466.6, 38.6, 68.7)], [[790.2, 467], slab("kitchen", 790.2, 466.6, 178.8, 167.3)]]);
  },
  // Home Assistant has no entity for it yet, so this one stands in until its switch is connected
  lights: [{ entity: "light.laundry_ceiling_light", name: "Ceiling Light", icon: "mdi:ceiling-light", x: 782.6, y: 424.8, rgb: [255, 226, 204] }],
  views: {
    lit: [21, "laundry"], "lit-day": [14, "laundry"], "n-photo": [22.5, "laundry", { stand: [[798, 62.3, 481.2], [784.1, 57.6, 423], 67.3] }], "n-rack": [22.5, "laundry", { stand: [[796, 50, 471], [766, 73, 419], 61.6] }], "n-sink": [22.5, "laundry", { stand: [[790, 57, 428], [762, 24, 450], 67.5] }],
    faucet: [14, "none", { stand: [[770, 48, 446], [754, 37, 461], 40] }], sill: [14, "none", { stand: [[794, 45, 440], [794, 0, 467], 45] }],
    open: [14, "none"], night: [21, ""], dark: [21, "none"], morning: [9, "none"],
    over: [14, "none", { look: [782, 30, 424, 0.05, 0, 14] }], west: [14, "none", { look: [782, 35, 420, 0.9, 0, 14] }], south: [14, "none", { look: [775, 35, 424, 0.9, 1.57, 14] }], north: [14, "none", { look: [782, 35, 424, 0.9, -1.57, 14] }], east: [14, "none", { look: [782, 35, 424, 0.9, 3.14, 14] }],
    "p-rack": [14, "none", { stand: [[796, 50, 471], [766, 73, 419], 61.6] }], "p-rack2": [14, "none", { stand: [[800, 66, 417], [766, 77, 447], 61.6] }],
    "p-door": [14, "none", { stand: [[793, 66, 480], [785, 22, 424], 67.5] }], "p-sink": [14, "none", { stand: [[790, 57, 428], [762, 24, 450], 67.5] }],
    "p-dryer": [14, "none", { stand: [[796, 57, 438], [796, 31, 400], 67.5] }], "p-washer": [14, "none", { stand: [[783, 57, 436], [768, 31, 402], 67.5] }],
    "p-cab": [14, "none", { stand: [[780, 54, 428], [774, 70, 390], 67.5] }], pal: [14, "none", { stand: [[800, 46, 425], [801, 42, 401], 40] }], cleat: [14, "none", { stand: [[772, 60, 436], [766, 66, 464], 60] }],
  },
};
