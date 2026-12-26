// Writes dist/house.json: the measured plan, corrected by what each modeled room's scan showed. Every file in rooms/ is one modeled room and says what it changes.
import fs from "node:fs";
const file = "dist/house.json", house = JSON.parse(fs.readFileSync("model/house-before.json"));
/** Replaces each listed rectangle, found by its first two numbers, and fails when the plan no longer has it. */
const redraw = (list, at = (r) => r) => (changes) => changes.flatMap(([[x, z], ...to]) => {
  const i = list.findIndex((r) => at(r)[0] === x && at(r)[1] === z);
  if (i < 0) throw new Error(`nothing at ${x}, ${z}`);
  list.splice(i, 1);
  return to;
}).forEach((r) => list.push(r));
const slab = (room, ...rect) => ({ room, rect });
house.modeled = {};
for (const f of house.floors) f.fans = [];
for (const name of fs.readdirSync("rooms").sort()) {
  const id = name.replace(".mjs", ""), { default: room } = await import(`./rooms/${name}`), floor = house.floors.find((f) => f.id === room.floor);
  house.modeled[id] = room.angle;
  if (room.ceiling) house.rooms[id].ceiling = room.ceiling;
  room.plan?.({ floor, slab, walls: redraw(floor.walls), windows: redraw(floor.windows), doors: redraw(floor.doors), slabs: redraw(floor.slabs, (s) => s.rect) });
  // an entity with several fixtures lists a spot for each, in the plan's order
  for (const [entity, at] of Object.entries(room.at ?? {})) {
    const spots = Array.isArray(at[0]) ? at : [at], fixtures = floor.fixtures.filter((f) => f.entity === entity);
    if (spots.length !== fixtures.length) throw new Error(`${entity} has ${fixtures.length} fixtures, not ${spots.length}`);
    fixtures.forEach((f, i) => Object.assign(f, { x: spots[i][0], y: spots[i][1] }));
  }
  // Home Assistant has no fans yet, so these entities stand in until the Bond bridge brings them
  for (const { name, ...fan } of room.fans ?? []) {
    floor.fans.push({ ...fan, room: id });
    house.entities[fan.entity] = { name, state: "off" };
    house.rooms[id].controls.push({ entity: fan.entity, name });
  }
}
// lights on a plain switch have no color or level to report, and warm white bulbs in them
const modes = JSON.parse(fs.readFileSync("model/modes.json"));
for (const [id, e] of Object.entries(house.entities)) {
  const of = (e.members ?? [id]).map((m) => modes[m]?.join());
  if (!id.startsWith("light.")) continue;
  e.dims = of.some((m) => m !== "onoff"); e.colors = of.some((m) => m?.includes("xy"));
  if (!e.dims && id.includes("floor_lamp")) e.rgb = [255, 221, 176];
}
fs.writeFileSync(file, JSON.stringify(house));
