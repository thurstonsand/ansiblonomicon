// The ceiling, from the scan: 92.5 inches at the side walls, climbing to a ridge down the middle.
const RIDGE = 835.8, FOOT = 92.5, SLOPE = 0.83, HALF = 85.4;
const roof = (x) => [x, FOOT + SLOPE * (HALF - Math.abs(x - RIDGE))], PEAK = roof(RIDGE);
// The front wall is open from 9 to 94 inches, behind the shutters and the strip of leaded glass, and again in a five-sided window under the ridge.
const over = [
  [[798, 94], [871.5, 94], [871.5, 109], [798, 109]],
  [[798, 109], [799, 109], [799, 127], [RIDGE, 156.6], PEAK, roof(798)],
  [[871.5, 109], roof(871.5), PEAK, [RIDGE, 156.6], [871, 127], [871, 109]],
];
const low = RIDGE - HALF + (107 - FOOT) / SLOPE, high = 2 * RIDGE - low; // where the ceiling passes the walls' own 107 inches

export default {
  floor: "main",
  angle: [0.86, Math.PI + 0.5],
  plan({ walls, windows, doors, slabs, slab, floor }) {
    walls([
      [[746.5, 600.3], [746.5, 600.3, 3.9, 39.7]], [[746.5, 698.6], [746.5, 701.2, 3.9, 2.6]], // the piers either side of the foyer opening
      [[743.9, 711.6], [743.9, 709, 6.5, 77.6]], [[786.6, 507.2], [786.6, 507.2, 3.9, 129.3]], // flush with their neighbors
      [[790.5, 632.6], [790.5, 632.6, 26.5, 3.9]], [[852.6, 632.6], [850.1, 632.6, 71.1, 3.9]], // the kitchen doorway
      [[877.2, 781.4], [871.5, 781.4, 49.7, 6.5]], [[750.4, 781.4], [750.4, 781.4, 47.6, 6.5]], // the front window
    ]);
    windows([[[793.1, 782.7], [798, 784.6, 871.5, 784.6, 9, 999]]]);
    floor.doors.push([746.5, 640, 750.4, 701.2], [817, 632.6, 850.1, 636.5]);
    slabs([[[749.1, 636.9], slab("breakfast_nook", 750.4, 636.5, 170.8, 144.9)]]);
    (floor.gables ??= []).push({
      room: "breakfast_nook", rect: [750.4, 636.5, 170.8, 144.9], ridge: RIDGE, foot: FOOT, slope: SLOPE,
      // `solid` closes the ends above the walls; `over` is the part of it above the window, drawn when the room is open
      fronts: [
        { z: [632.6, 636.5], solid: [[[low, 107], [high, 107], PEAK]] },
        { z: [781.4, 787.9], solid: [...over, [[low, 107], [798, 107], roof(798)], [[871.5, 107], [high, 107], roof(871.5)]], over },
      ],
    });
  },
  at: { "light.breakfast_nook_blue_lamp": [911.5, 774.5], "light.breakfast_nook_yellow_lamp": [757.3, 734], "light.breakfast_nook_christmas_tree_lights": [834.5, 745] },
  lamps: { "light.breakfast_nook_christmas_tree_lights": { balance: [1, 0.85, 1.1] } },
  views: {
    open: [14, "none"], night: [20, ""], morning: [9, "none"], evening: [17, ""],
    "p-table": [18.5, "", { stand: [[729, 67, 654], [827, 54, 664], 67.3] }], "p-tree": [17.4, "", { stand: [[896, 68, 658], [828, 54, 730], 67.3] }],
    "p-front": [17.3, "", { stand: [[735, 64, 651], [808, 63, 719], 67.3] }], "p-foyer": [17.5, "", { stand: [[898, 67, 647], [801, 54, 668], 67.3] }],
    "p-vault": [17.4, "", { stand: [[892, 75, 648], [842, 116, 725], 67.3] }], "p-corner": [17.5, "", { stand: [[903, 61, 663], [902, 42, 761], 67.3] }],
    north: [14, "none", { stand: [[836, 70, 765], [836, 95, 637], 80] }], arch: [14, "none", { stand: [[905, 70, 700], [750, 85, 700], 75] }], louvres: [14, "none", { stand: [[812, 50, 768], [809, 47, 782], 60] }],
    skirt: [17.3, "", { stand: [[860, 40, 700], [921, 4, 690], 60] }], "skirt-day": [14, "none", { stand: [[830, 40, 690], [830, 8, 637], 80] }], "skirt-west": [14, "none", { stand: [[800, 40, 730], [750, 4, 740], 60] }],
    chairs: [14, "none", { look: [884, 18, 684, 1.1, Math.PI + 1.1, 8] }], cabinet: [14, "none", { look: [890, 30, 765, 1.1, Math.PI + 0.3, 11] }], fridge: [14, "none", { look: [764, 18, 757, 1.05, Math.PI - 0.7, 9] }],
    glass: [14, "none", { stand: [[834, 80, 700], [834, 90, 784], 50] }], tree: [20, "tree", { look: [834, 46, 745, 1.15, Math.PI + 0.4, 19] }], star: [14, "none", { look: [834, 78, 745, 1.2, Math.PI + 0.6, 7] }],
    blue: [21, "blue", { stand: [[850, 62, 690], [905, 62, 778], 62] }], yellow: [21, "yellow", { stand: [[830, 62, 680], [757, 66, 745], 62] }], foot: [14, "none", { look: [830, 10, 735, 1.15, Math.PI + 0.2, 7] }],
  },
};
