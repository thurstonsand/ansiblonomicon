export default async ({ open, shot, run, settle, sleep }) => {
  const off = `for (const k in atlas.states) if (k.startsWith("light.")) atlas.states[k].state = "off";`, lamps = `for (const k in atlas.states) if (k.startsWith("light.living_room")) atlas.states[k].state = k.includes("floor_lamp") ? "on" : "off"; for (const k in atlas.states) if (k.includes("floor_lamp")) 0;`;
  const scenes = {
    "s-ambient": [19, ""], "s-lamps": [19, lamps], "s-tv": [19, `${off} atlas.states["media_player.living_room_living_room"].state = "playing";`], "s-day": [13.5, off],
    "c-day": [13.5, off, [858, 20, 290, 0.75, 0.4, 42]], "c-lamp": [19, lamps, [765, 30, 200, 1.05, 0.35, 26]], "c-matic": [19, lamps, [657, 5, 357, 1.0, 2.55, 7]], "c-shade": [20.5, lamps, [761, 38, 198, 1.2, 0.3, 11]], "c-foot": [19, lamps, [628, 14, 350, 1.25, 1.4, 9]], "c-fan": [16, off, [769, 60, 285, 1.2, 0.6, 30]], "c-table": [13.5, off, [875, 32, 277, 0.8, 1.1, 17]], "c-cab": [13.5, off, [643, 29, 222, 1.12, 1.62, 5]], "c-toys": [13.5, off, [781, 6, 196, 0.8, 0.95, 6]], "c-wash": [19, `atlas.states["light.living_room_wall_wash_right"].brightness = 45;`, [903, 5, 200, 1.0, -0.35, 7]], "c-washtop": [19, `atlas.states["light.living_room_wall_wash_right"].brightness = 30;`, [904, 4, 199, 0.5, 2.3, 4]], "c-shelf": [19, lamps, [625, 48, 352, 1.15, 1.3, 13]], "c-sofa": [13.5, off, [800, 20, 280, 0.85, -0.9, 20]], "c-tv": [19, `${lamps} atlas.states["media_player.living_room_living_room"].state = "playing";`, [650, 50, 281, 1.15, 1.35, 34]],
  };
  for (const n of (process.env.ONLY ?? Object.keys(scenes).join()).split(",")) {
    const [hour, js, look] = scenes[n];
    await open(`still=1&view=main&room=living_room&hour=${hour}`, 1280, 800);
    await run(`${js}; document.querySelector("#panel").style.opacity=0; atlas.refresh()`); await settle();
    if (look) { await run(`atlas.look(${look})`); await settle(); }
    await shot(n);
  }
};
