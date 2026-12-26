// What the photos show and the floor plan does not: the chimney is solid, the living room windows start near the floor, and which of its walls stand tall when it is open.
import fs from "node:fs";
const file = "dist/house.json", house = JSON.parse(fs.readFileSync("model/house-before.json")), main = house.floors.find((f) => f.id === "main");
main.walls = main.walls.flatMap((w) => {
  const [x, z, width, d] = w;
  if (x === 557.6 && z === 179.8) return [[x, z, 626.2 - x, d], [626.2, z, x + width - 626.2, d, 1]];
  const tall = (x === 852.6 && z === 179.8) || (x === 626.2 && z === 186.3) || (x === 610.7 && z === 304) || (x === 610.7 && z === 336.4) || (x === 750.4 && z === 172.1);
  // these stand between the viewer and the room, so they drop to knee height when it opens
  const near = z === 371.3 || (x === 921.2 && z === 179.8);
  return [tall ? [...w, 1] : near ? [...w, 2] : w];
});
main.walls.push([602.8, 247.1, 28.4, 56.9, 1]);
main.windows = main.windows.map((w) => (w[0] === 756.8 && w[1] === 182.4 ? [...w, 9, 1] : w));
main.doors = main.doors.map((d) => (d[0] === 712.9 && d[1] === 182.4 ? [...d, 1] : d));
// where the scan puts the lamps, TV and robot
const at = { "light.living_room_rear_center_floor_lamp": [761, 198], "light.living_room_floor_light_left": [640, 366], "light.living_room_floor_light_right": [671, 190.5], "light.living_room_front_right_floor_lamp": [915, 344], "media_player.living_room_living_room": [645.6, 281], "vacuum.main_floor_matic": [656, 361] };
for (const [id, [x, y]] of Object.entries(at)) Object.assign(main.fixtures.find((f) => f.entity === id), { x, y });
// Home Assistant has no fans yet, so these entities stand in until the Bond bridge brings them. Lengths in inches; y is blade height
for (const f of house.floors) f.fans = [];
const fan = (floor, f, name) => { floor.fans.push(f); house.entities[f.entity] = { name, state: "off" }; house.rooms[f.room].controls.push({ entity: f.entity, name }); };
fan(main, { entity: "fan.living_room_ceiling_fan", room: "living_room", x: 769, z: 285, y: 105, blades: 5, span: 60, ceiling: 167 }, "Ceiling fan");
if (main.walls.filter((w) => w[4] === 1).length !== 7) throw new Error("living room walls moved");
// lights on a plain switch have no color or level to report, and warm white bulbs in them
const modes = JSON.parse(fs.readFileSync("model/modes.json"));
for (const [id, e] of Object.entries(house.entities)) {
  const of = (e.members ?? [id]).map((m) => modes[m]?.join());
  if (!id.startsWith("light.")) continue;
  e.dims = of.some((m) => m !== "onoff"); e.colors = of.some((m) => m?.includes("xy"));
  if (!e.dims && id.includes("floor_lamp")) e.rgb = [255, 221, 176];
}
fs.writeFileSync(file, JSON.stringify(house));
