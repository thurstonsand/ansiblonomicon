// Named looks at the modeled rooms, for judging models and light: ROOM=main_bedroom ONLY=open,night node capture/shot.mjs shots ./rooms.mjs
// Each room lists its own in rooms/ROOM.mjs: the hour, the lights left on ("" for the scene as it starts, "none", or part of the names of those to turn on), and where to look from: orbit (target, polar, azimuth, distance) or stand (eye, target, field of view).
export default async ({ open, shot, run, settle }) => {
  const room = process.env.ROOM, { floor, views } = (await import(`${process.cwd()}/rooms/${room}.mjs`)).default;
  for (const n of (process.env.ONLY ?? Object.keys(views).join()).split(",")) {
    const [hour, lit, { look, stand } = {}] = views[n];
    await open(`still=1&view=${floor}&room=${room}&date=${process.env.DATE ?? "12-26"}&hour=${hour}&pets`, 1280, 800);
    await run(`for (const k in atlas.states) if (k.startsWith("light.")) { if (${JSON.stringify(lit)}) atlas.states[k].state = k.includes(${JSON.stringify(lit)}) ? "on" : "off"; } for (const q of ["#panel", "#top", "#tools", "#tags", "#nav"]) document.querySelector(q).style.visibility = "hidden"; atlas.refresh()`);
    await settle();
    if (look) await run(`atlas.look(${look})`);
    if (stand) await run(`atlas.stand(...${JSON.stringify(stand)})`);
    await settle(); await shot(`${room}-${n}`);
  }
};
