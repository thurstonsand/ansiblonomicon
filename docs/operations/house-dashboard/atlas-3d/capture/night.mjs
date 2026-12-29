// The living room from where its night photos were taken, to compare light against photos/night/.
export const VIEWS = {
  "n-tv": [[868, 62, 300], [640, 42, 270], "tokyo"], "n-dining": [[668, 62, 262], [915, 48, 268], "tokyo"], "n-shelf": [[742, 58, 372], [640, 38, 338], "tokyo"],
  "n-lamps-dining": [[668, 62, 262], [915, 48, 268], "lamps"], "n-lamps-window": [[905, 60, 335], [720, 50, 215], "lamps"],
};
export default async ({ open, shot, run, settle }) => {
  // Tokyo drifts, so each photo caught its own colors; these are read off the walls, foot first
  const seen = { "n-tv": [[40, 110, 255], [50, 70, 255], [120, 20, 255], [255, 20, 190], [150, 20, 255]], "n-shelf": [[90, 20, 255], [130, 20, 255], [255, 70, 100], [220, 20, 255], [170, 20, 255]], "n-dining": [[60, 200, 255], [120, 60, 255], [255, 40, 150], [255, 40, 150], [150, 20, 255]] };
  for (const n of (process.env.ONLY ?? Object.keys(VIEWS).join()).split(",")) {
    const [eye, to, scene] = VIEWS[n];
    await open("still=1&view=main&room=living_room&hour=23.5&date=12-25", 1200, 900);
    await run(`for (const k in atlas.states) if (k.startsWith("light.") && (${scene === "lamps"} ? !/living_room_(front|rear)/.test(k) : !/living_room_(floor_light|wall_wash)/.test(k))) atlas.states[k].state = "off"; else if (k.startsWith("light.living_room")) atlas.states[k].state = "on"; for (const k in atlas.states) if (atlas.states[k].scene) { atlas.states[k].segments = ${JSON.stringify(seen[n] ?? null)} ?? atlas.states[k].segments; atlas.states[k].scene = undefined; } for (const q of ["#panel", "#top", "#tools", "#tags", "#nav"]) document.querySelector(q).style.visibility = "hidden"; atlas.refresh()`);
    await settle(); await run(`atlas.stand(${JSON.stringify(eye)}, ${JSON.stringify(to)}, 53)`); await settle(); await shot(n);
  }
};
