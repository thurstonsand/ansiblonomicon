/** The slab lies this far under the house's own floor, measured in the scan. Everything here is in heights above the house's floor. */
const SUNK = 9.4;

export default {
  floor: "main",
  ceiling: 96.4,
  sunk: SUNK,
  angle: [0.92, 2.36, 78],
  after: "foyer",
  credit: 'Tesla adapted from <a href="https://sketchfab.com/3d-models/tesla-m3-model-3a602469d7874d1397efa67182198705" target="_blank" rel="noopener">a model by wintrez</a>, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>',
  /** The overhead door is 191 inches wide, not 210, the long wall with the windows stands 2.5 inches further out, and the windows reach from 10.6 to 80.6. */
  plan({ walls, windows, doors, slabs, slab }) {
    walls([
      [[350.6, 499.5], [350.6, 499.5, 5.2, 31.5]], [[350.6, 731], [350.6, 722, 5.2, 37.5]],
      [[355.8, 753], [355.8, 755.5, 16.2, 4]], [[410.1, 753], [410, 755.5, 142.6, 4]], [[591.2, 753], [591, 755.5, 17.1, 4]],
    ]);
    windows([[[372.6, 755.6], [372, 759, 410, 759, 10.6, 80.6]], [[552.4, 755.6], [552.6, 759, 591, 759, 10.6, 80.6]]]);
    doors([[[353.2, 521.4], [352.7, 531, 352.7, 722]]]);
    slabs([[[357.7, 499.5], slab("garage", 355.8, 499.5, 252.3, 256)]]);
  },
  at: { "cover.garage_door": [357.2, 626.5] },
  // Home Assistant has only the opener's two bulbs. The lanterns by the house door do not work
  lights: [
    { entity: "light.garage_opener_light", name: "Opener light", icon: "mdi:garage", x: 470, y: 626, rgb: [255, 230, 205], bulb: { high: 85.5, watts: 28, size: 2.4, glass: [0.92, 0.89, 0.82] } },
    ...[585, 668].map((y) => ({ entity: "light.garage_bare_bulbs", name: "Bare bulbs", icon: "mdi:lightbulb", x: 452, y, rgb: [255, 248, 238], bulb: { high: 91.4, watts: 20, size: 1.2, glare: 1.1, glass: [0.95, 0.94, 0.92] } })),
  ],
  entities: {
    "binary_sensor.nausea_charge_cable": { state: "off", name: "Nausea Charge cable" },
    "cover.nausea_charge_port_door": { state: "closed", name: "Nausea Charge port door" },
    "sensor.trash_pickup_reminder": { state: "hidden", name: "Trash pickup reminder", pickup_types: [] },
  },
  views: {
    open: [14, "none"], morning: [9, "none"], evening: [17, "none"], night: [20, "garage_opener_light"],
    "p-tesla": [14, "garage_opener_light", { stand: [[588, 52, 652], [440, 24, 560], 67] }], "p-beetle": [14, "garage_opener_light", { stand: [[600, 56, 690], [430, 26, 690], 67] }],
    "p-shelves": [14, "none", { stand: [[500, 52, 512], [600, 24, 530], 60] }], "p-freezer": [14, "none", { stand: [[522, 52, 610], [600, 24, 570], 60] }],
    "p-bins": [14, "none", { stand: [[418, 44, 688], [404, 16, 745], 70] }], "p-washer": [14, "none", { stand: [[580, 52, 720], [500, 20, 745], 60] }],
    "p-charger": [14, "none", { stand: [[366, 38, 560], [364, 26, 500], 60] }], "p-sprinkler": [14, "none", { stand: [[400, 48, 738], [356, 48, 741], 40] }],
    "p-can": [14, "none", { stand: [[560, 52, 680], [604, 10, 712], 60] }], "p-opener": [14, "garage_opener_light", { stand: [[400, 50, 626], [500, 92, 626], 70] }], "p-door": [14, "garage_opener_light", { stand: [[590, 58, 640], [380, 66, 640], 80] }],
    west: [14, "none", { look: [470, 10, 600, 1.0, 0.7, 26] }], top: [14, "none", { look: [480, 0, 627, 0.1, 0, 32] }], house: [14, "none", { look: [560, 15, 610, 0.95, 5.2, 22] }],
  },
};
