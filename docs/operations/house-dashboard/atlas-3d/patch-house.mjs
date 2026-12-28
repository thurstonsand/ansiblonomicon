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
// The upstairs sheet was lined up by its far outer wall, but its living room is drawn 17.4 inches short, so all before that is too far along x. Moved back, its walls stand on the main floor's, and the window over the front door is centered on it. The guest rooms take up the difference until they are scanned.
{
  const { walls, windows, voids, slabs, fixtures, grid } = house.floors.find((f) => f.id === "second"), fix = (x) => +(x < 771 ? x - 17.4 : x).toFixed(1);
  for (const r of [...walls, ...voids, ...slabs.map((s) => s.rect)]) { const end = fix(r[0] + r[2]); r[0] = fix(r[0]); r[2] = +(end - r[0]).toFixed(1); }
  for (const w of windows) { w[0] = fix(w[0]); w[2] = fix(w[2]); }
  for (const f of fixtures) f.x = fix(f.x);
  grid.x = fix(grid.x);
  // the guest bedroom's outer wall stands on the nook's, whose ceiling climbs past it; the sheet has it 3.9 inches out into the nook
  const outer = walls.find((w) => w[1] === 634.4), side = walls.find((w) => w[1] === 640.4 && w[3] === 70.5), guest = slabs.find((s) => s.room === "guest_bedroom" && s.rect[1] === 446.6);
  outer[1] = 630.5; side[1] = 636.5; side[3] = 74.4; guest.rect[3] = 186.7;
}
house.modeled = {};
for (const f of house.floors) f.fans = [];
const STOREY = { main: 0, second: 107 };
const rooms = await Promise.all(fs.readdirSync("rooms").sort().map(async (name) => ({ id: name.replace(".mjs", ""), room: (await import(`./rooms/${name}`)).default })));
// a room that corrects walls another room has already corrected names that room as `after`
for (const r of rooms.filter(({ room }) => room.after)) { rooms.splice(rooms.indexOf(r), 1); rooms.splice(rooms.findIndex(({ id }) => id === r.room.after) + 1, 0, r); }
for (const { id, room } of rooms) {
  const floor = house.floors.find((f) => f.id === room.floor);
  house.modeled[id] = room.angle;
  house.rooms[id].outdoor = false; // once modeled it stands, opens and clears like any other room
  if (room.ceiling) house.rooms[id].ceiling = room.ceiling;
  if (room.within) house.rooms[id].within = room.within;
  if (room.boards) house.rooms[id].boards = room.boards;
  if (room.credit) house.rooms[id].credit = room.credit;
  if (room.sunk) house.rooms[id].sunk = room.sunk;
  Object.assign(house.entities, room.entities);
  room.plan?.({ floor, slab, walls: redraw(floor.walls), windows: redraw(floor.windows), doors: redraw(floor.doors), slabs: redraw(floor.slabs, (s) => s.rect) });
  // an entity with several fixtures lists a spot for each, in the plan's order
  for (const [entity, at] of Object.entries(room.at ?? {})) {
    const spots = Array.isArray(at[0]) ? at : [at], fixtures = floor.fixtures.filter((f) => f.entity === entity);
    if (spots.length !== fixtures.length) throw new Error(`${entity} has ${fixtures.length} fixtures, not ${spots.length}`);
    // what hangs on a wall also says how high, and which way along z it faces
    fixtures.forEach((f, i) => { const [x, y, high, facing] = spots[i]; Object.assign(f, { x, y }, facing && { high, facing }); });
  }
  // what a light's fixtures are really like: how brightly it burns at each setting, and the white of each color zone
  for (const [entity, { rgb, ...look }] of Object.entries(room.lamps ?? {})) {
    if (rgb) house.entities[entity].rgb = rgb;
    for (const f of floor.fixtures) if (f.entity === entity) Object.assign(f, look);
  }
  // lights added to Home Assistant after the plan was measured; -1 because light.bin has no map of where they shine
  for (const { entity, name, icon, x, y, rgb, bulb, through } of room.lights ?? []) {
    const f = { entity, room: id, icon, x, y, extra: false, layer: -1, ...bulb }, far = through && house.floors.find((o) => o.id === house.rooms[through].floor);
    floor.fixtures.push(f);
    // a light that also shines on the other storey, through a stairwell: the room there that it lights, and its height from that floor
    if (far) (far.passing ??= []).push({ ...f, room: through, high: +(f.high + STOREY[floor.id] - STOREY[far.id]).toFixed(1) });
    house.entities[entity] = { name, state: "off", ...(rgb && { rgb }) };
    if (!house.rooms[id].lights.includes(entity)) house.rooms[id].lights.push(entity);
  }
  for (const [entity, path] of Object.entries(room.robots ?? {})) Object.assign(floor.fixtures.find((f) => f.entity === entity), path);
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
