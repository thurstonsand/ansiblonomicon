// Named looks at the modeled rooms, for judging models and light: ROOM=main_bedroom ONLY=open,night node capture/shot.mjs shots ./rooms.mjs
// Each is the hour, the lights left on ("" for the scene as it starts, "none", or part of an entity's name), and where to look from: orbit (target, polar, azimuth, distance) or stand (eye, target, field of view).
const VIEWS = {
  main_bedroom: {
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
  living_room: {
    open: [14, "none"], chance: [14, "none", { look: [786, 22, 264, 0.95, -1.35, 7] }], near: [14, "none", { look: [789, 22, 266, 0.8, -1.35, 5.2] }], front: [14, "none", { look: [789, 22, 266, 1.2, -1.75, 5.2] }], poang: [14, "none", { look: [676, 20, 242, 1.15, 1.0, 8] }], table: [14, "none", { look: [782, 14, 209, 1.0, -0.6, 5] }], couch: [20, "", { look: [790, 20, 280, 1.0, -1.2, 16] }],
  },
};
export default async ({ open, shot, run, settle }) => {
  const room = process.env.ROOM, views = VIEWS[room];
  for (const n of (process.env.ONLY ?? Object.keys(views).join()).split(",")) {
    const [hour, lit, { look, stand } = {}] = views[n];
    await open(`still=1&view=main&room=${room}&date=${process.env.DATE ?? "12-26"}&hour=${hour}&pets`, 1280, 800);
    await run(`for (const k in atlas.states) if (k.startsWith("light.")) { if (${JSON.stringify(lit)} && !k.includes(${JSON.stringify(lit)})) atlas.states[k].state = "off"; } for (const q of ["#panel", "#top", "#tools", "#tags", "#nav"]) document.querySelector(q).style.visibility = "hidden"; atlas.refresh()`);
    await settle();
    if (look) await run(`atlas.look(${look})`);
    if (stand) await run(`atlas.stand(...${JSON.stringify(stand)})`);
    await settle(); await shot(`${room}-${n}`);
  }
};
