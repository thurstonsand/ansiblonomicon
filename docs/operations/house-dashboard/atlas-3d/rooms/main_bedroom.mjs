export default {
  floor: "main",
  angle: [0.78, -0.42],
  /** The scan has the room six inches deeper than the plan, and one chimney behind both fireplaces. */
  plan({ walls, windows, doors, slabs, slab, floor }) {
    walls([
      [[355.8, 179.8], [355.8, 179.8, 54.2, 6.5]], [[507.2, 179.8], [506.5, 179.8, 15, 6.5]], [[557.6, 179.8], [553.5, 179.8, 159.4, 6.5]], // either side of the window and porch door
      [[597.7, 243.2], [600, 186.3, 31.2, 117.7]], [[626.2, 186.3]], [[602.9, 243.2]], [[602.9, 304], [600, 304, 10.7, 13]], [[610.7, 336.4], [610.7, 336.3, 3.9, 40.2]], // the chimney
      [[355.8, 341.6], [355.8, 348, 122.7, 3.9]], [[513.6, 341.6], [506, 348, 71, 3.9]], [[569.3, 341.6], [569, 351.9, 8, 74]], // the painting wall and the hall behind it
      [[509.7, 341.6], [509.7, 351.9, 3.9, 66]], [[425.6, 345.4], [425.6, 351.9, 3.9, 37.5]], [[469.6, 345.4], [469.6, 351.9, 3.9, 37.5]],
      [[610.7, 371.3], [610.7, 376.5, 65.3, 3.9]], [[573.1, 415.3], [577, 423.6, 59, 2.3]], [[637.8, 414], [636, 380.4, 5, 6.1], [636, 418.5, 5, 5.1], [636, 423.6, 5.7, 60.3]], [[643, 415.3], [641.7, 423.6, 34.3, 20.2]], // the passage, its door, and the alcove beyond that belongs to the foyer
    ]);
    // The bedroom sill and porch jamb both finish at 4 inches. Keep the rough opening below their top faces.
    windows([[[412.7, 182.4], [410, 182.4, 506.5, 182.4, 4 - 0.125]]]);
    doors([[[518.8, 182.4], [521.5, 182.4, 553.5, 182.4]]]);
    floor.doors.push([478.5, 350, 506, 350], [636, 386.5, 641, 418.5]);
    slabs([
      [[351.9, 186.8], slab("main_bedroom", 355.8, 186.3, 244.2, 161.7)], [[574, 308.7], slab("main_bedroom", 577, 317, 33.7, 106.6)], [[611.9, 375.6], slab("main_bedroom", 610.7, 380.4, 25.3, 43.2), slab("foyer", 641, 380.4, 35, 43.2)],
      [[357.7, 340.8], slab("main_bath", 357.7, 351.9, 153.7, 139)], [[511.4, 344.1], slab("main_floor_w_i_c", 511.4, 351.9, 60.2, 138.9)],
    ]);
  },
  at: {
    "light.main_bedroom_fluff_floor_lamp": [589, 285], "light.main_bedroom_yanie_fluff_lamp": [394.5, 194.4], "light.main_bedroom_thurston_fluff_lamp": [395.6, 341.5],
    "light.main_bedroom_cloud_painting": [443, 345.5], "media_player.main_bedroom_homepod": [398, 342],
  },
  fans: [{ entity: "fan.main_bedroom_ceiling_fan", name: "Ceiling fan", x: 481.5, z: 265.5, y: 93, blades: 5, span: 54, ceiling: 114, style: "drum" }],
  views: {
    open: [14, "none"], night: [20, ""], morning: [9, "none"], evening: [16.5, "none"],
    behind: [20, "", { look: [470, 30, 265, 0.95, 2.7, 34] }], bed: [14, "none", { look: [400, 15, 268, 0.95, 0.75, 17] }], fire: [14, "none", { look: [585, 30, 240, 1.15, -1.45, 16] }],
    corner: [14, "none", { look: [441, 14, 300, 1.05, 0.7, 8] }], perch: [14, "none", { look: [487, 48, 197, 1.1, 0.2, 8] }],
    chaise: [14, "none", { look: [518, 14, 261, 1.0, 0.7, 10] }], window: [14, "none", { look: [462, 28, 200, 1.05, 0.25, 14] }], yanie: [14, "none", { look: [389, 45, 193, 1.2, 0.35, 11] }], thurston: [14, "none", { look: [389, 42, 341, 1.2, 2.85, 11] }],
    east: [14, "none", { look: [480, 20, 268, 0.85, 1.4, 34] }], west: [14, "none", { look: [480, 20, 268, 0.85, -1.4, 34] }],
    mochi: [14, "none", { look: [460, 18, 210, 0.75, 0.15, 5] }], basket: [14, "none", { look: [589, 8, 303, 1.0, -0.7, 6] }], vent: [14, "none", { stand: [[392, 44, 338], [364, 8, 318], 50] }], poang: [14, "none", { look: [455, 18, 207, 1.15, 0.75, 8] }],
    painting: [20, "cloud", { stand: [[443, 58, 240], [440, 52, 348], 48] }],
    "p-bed": [14, "none", { stand: [[590, 62, 335], [420, 48, 235], 62] }], "p-fire": [14, "none", { stand: [[372, 68, 321], [560, 56, 268], 66] }], "p-hall": [14, "none", { stand: [[358, 65, 194], [540, 55, 300], 62] }],
    "n-fire": [22, "", { stand: [[395, 62, 270], [600, 46, 262], 62] }], "n-bed": [22, "", { stand: [[585, 64, 300], [390, 44, 262], 62] }], "n-floor": [22, "fluff_floor", { stand: [[510, 60, 270], [600, 46, 290], 50] }], "n-yanie": [22, "yanie", { stand: [[440, 62, 262], [392, 58, 190], 50] }],
  },
};
