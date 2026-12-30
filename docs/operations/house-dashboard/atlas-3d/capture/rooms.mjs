// Named looks at the modeled rooms, for judging models and light: ROOM=main_bedroom ONLY=open,night node capture/shot.mjs shots ./rooms.mjs
// Each room lists its own in rooms/ROOM.mjs: the hour, the lights left on ("" for the scene as it starts, "none", or part of the names of those to turn on), and where to look from, in heights above its own floor: orbit (target, polar, azimuth, distance) or stand (eye, target, field of view).
const STOREY = { basement: -115.2, main: 0, second: 107 };
export default async ({ open, shot, run, settle }) => {
  const room = process.env.ROOM, { floor, views, within = room } = (await import(`${process.cwd()}/rooms/${room}.mjs`)).default, up = ([x, y, z, ...more]) => [x, y + STOREY[floor], z, ...more];
  for (const n of (process.env.ONLY ?? Object.keys(views).join()).split(",")) {
    const [hour, lit, { look, stand } = {}] = views[n];
    await open(`still=1&view=${floor}&room=${within}&date=${process.env.DATE ?? "12-26"}&hour=${hour}&pets`, 1280, 800);
    await run(`for (const k in atlas.states) if (k.startsWith("light.")) { if (${JSON.stringify(lit)}) atlas.states[k].state = k.includes(${JSON.stringify(lit)}) ? "on" : "off"; } for (const q of ["#panel", "#top", "#tools", "#tags", "#nav"]) document.querySelector(q).style.visibility = "hidden"; atlas.refresh()`);
    await settle();
    if (look) await run(`atlas.look(${up(look)})`);
    if (stand) await run(`atlas.stand(...${JSON.stringify([up(stand[0]), up(stand[1]), stand[2]])})`);
    await settle(); await shot(`${room}-${n}`);
  }
};
