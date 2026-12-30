// The foyer reaches the second floor's ceiling past z 526. Its own model draws the stairs, the low walls round them and everything over them; the landing draws what stands on its own floor.
export default {
  floor: "main",
  boards: "z",
  angle: [0.86, 0.6, 80],
  after: "main_bedroom",
  plan({ walls, doors, slabs, slab, floor }) {
    walls([
      [[610.7, 376.5], [610.7, 369.8, 65.3, 10.6]], [[641.7, 480], [641.7, 480, 30.4, 3.9]], [[655.9, 525.3]], [[659.8, 525.3]], // the bedroom's hall; the wall beside the stairs is low, and modeled
      [[636, 423.6], [636, 423.6, 5.7, 60.3], [672.1, 443.8, 3.9, 8.7], [672.1, 475.5, 3.9, 13], [672.1, 520.5, 3.9, 8]], // round the closet's and basement's doors
      [[608.1, 496.8], [608.1, 496.8, 6.5, 162.7]], [[608.1, 693.4], [608.1, 692.5, 6.5, 66.9]], // round the garage door
      [[746.5, 505.9], [746.5, 505.9, 3.9, 70.7]], // up to the powder room's door
      [[711.6, 703.8], [709.5, 703.8, 40.9, 5.2]], [[614.5, 703.8], [614.5, 703.8, 36, 5.2]], // round the front door
    ]);
    doors([[[645.6, 706.4], [650.5, 706.9, 709.5, 706.9, 94]]]);
    floor.doors.push([746.5, 469.6, 750.4, 505.9], [746.5, 576.6, 750.4, 600.3], [672.1, 452.5, 676, 475.5], [672.1, 488.5, 676, 520.5], [608.1, 659.5, 614.6, 692.5]);
    slabs([[[678.1, 369.6], slab("foyer", 676, 369.6, 70.5, 115)], [[642.2, 445.1]], [[658.5, 484.6], slab("foyer", 676, 484.6, 70.5, 219.2), slab("foyer", 614.6, 528.5, 61.4, 175.3)], [[615, 643.9]]]);
    // the side walls stop at the alcoves' floors, and the front one at the round window
    floor.stops = [[640, 520, 38, 9, 95], [600, 636.5, 16, 130, 120.2], [745, 636.5, 8, 73, 120.2], [649, 700, 62, 12, 106]];
  },
  lights: [
    { entity: "light.foyer_chandelier", name: "Chandelier", icon: "mdi:chandelier", x: 679, y: 627, rgb: [255, 238, 224], bulb: { high: 147, watts: 60, size: 10 }, through: "landing" },
    ...[[756.8, 662.6], [603.7, 662.6]].map(([x, y]) => ({ entity: "light.foyer_alcove_lights", name: "Alcove lights", icon: "mdi:ceiling-light", x, y, rgb: [255, 240, 196], bulb: { high: 166, watts: 13, size: 5, down: true }, through: "landing" })),
    ...[[709, 402], [712, 489]].map(([x, y]) => ({ entity: "light.foyer_hallway_lights", name: "Hallway lights", icon: "mdi:light-recessed", x, y, rgb: [255, 232, 190], bulb: { high: 94.5, watts: 5, size: 2.4, down: true } })),
  ],
  at: { "climate.foyer_main_floor_thermostat": [659.7, 381.7, 56.4, 1], "lock.foyer_front_door": [680, 706.4] },
  views: {
    open: [14, "none"], morning: [9, "none"], evening: [17, "none"], night: [20, ""],
    up: [14, "none", { look: [680, 80, 610, 1.15, Math.PI + 0.5, 34] }],
    "p-door": [15, "none", { stand: [[705, 62, 560], [676, 60, 706], 62] }], "p-hall": [15, "none", { stand: [[700, 62, 680], [712, 50, 400], 62] }],
    "p-stairs": [15, "none", { stand: [[715, 62, 668], [625, 60, 560], 66] }], "p-well": [15, "none", { stand: [[712, 60, 520], [675, 125, 700], 66] }],
    "p-table": [15, "none", { stand: [[735, 60, 640], [662, 28, 565], 56] }], "p-bedroom": [15, "none", { stand: [[700, 60, 470], [655, 50, 385], 62] }],
    mirror: [15, "none", { stand: [[735, 60, 520], [668, 32, 543], 50] }], racks: [14, "none", { look: [730, 12, 697, 1.0, 3.3, 8] }], coats: [14, "none", { stand: [[668, 58, 625], [628, 34, 702], 55] }],
    "n-chandelier": [23, "chandelier", { stand: [[705, 178, 530], [684, 98, 704], 67.3] }], "n-garage": [23, "alcove", { stand: [[672, 60, 668], [606, 128, 662], 67.3] }], "n-nook": [23, "alcove", { stand: [[690, 60, 668], [756, 128, 662], 67.3] }], "n-hall": [23, "hallway", { stand: [[714, 58, 590], [708, 88, 380], 67.3] }],
    top: [14, "none", { look: [630, 100, 495, 0.86, 0.6, 12] }],
    seam: [14, "none", { stand: [[668, 80, 560], [747, 100, 610], 72] }], nook: [14, "none", { stand: [[668, 64, 668], [760, 50, 671], 72] }], passage: [14, "none", { stand: [[697, 66, 410], [641, 50, 400], 62] }], chandelier: [14, "none", { stand: [[712, 125, 560], [679, 140, 627], 55] }], rug: [14, "none", { look: [698, 0, 610, 0.5, 0.2, 17] }], mat: [14, "none", { look: [692, 0, 691, 0.5, 0.1, 8] }],
  },
};
