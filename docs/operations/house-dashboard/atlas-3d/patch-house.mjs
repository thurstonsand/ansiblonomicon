// What the scans show and the floor plan does not: the chimney is solid, the main bedroom is six inches deeper, windows and doors sit a little to one side, and some windows start near the floor.
import fs from "node:fs";
const file = "dist/house.json", house = JSON.parse(fs.readFileSync("model/house-before.json")), main = house.floors.find((f) => f.id === "main");
/** Replaces each listed rectangle, found by its first two numbers, and fails when the plan no longer has it. */
const redraw = (list, changes, at = (r) => r) => changes.flatMap(([[x, z], ...to]) => {
  const i = list.findIndex((r) => at(r)[0] === x && at(r)[1] === z);
  if (i < 0) throw new Error(`nothing at ${x}, ${z}`);
  list.splice(i, 1);
  return to;
}).forEach((r) => list.push(r));
redraw(main.walls, [
  [[355.8, 179.8], [355.8, 179.8, 54.2, 6.5]], [[507.2, 179.8], [506.5, 179.8, 15, 6.5]], [[557.6, 179.8], [553.5, 179.8, 159.4, 6.5]], // either side of the bedroom window and porch door
  [[597.7, 243.2], [600, 186.3, 31.2, 117.7]], [[626.2, 186.3]], [[602.9, 243.2]], [[602.9, 304], [600, 304, 10.7, 13]], [[610.7, 336.4], [610.7, 336.3, 3.9, 35]], // one chimney for both fireplaces
  [[355.8, 341.6], [355.8, 348, 122.7, 3.9]], [[513.6, 341.6], [506, 348, 71, 3.9]], [[569.3, 341.6], [573.1, 351.9, 3.9, 67.3]], // the painting wall and the hall behind it
  [[509.7, 341.6], [509.7, 351.9, 3.9, 66]], [[425.6, 345.4], [425.6, 351.9, 3.9, 37.5]], [[469.6, 345.4], [469.6, 351.9, 3.9, 37.5]],
]);
redraw(main.windows, [[[412.7, 182.4], [410, 182.4, 506.5, 182.4, 4]], [[756.8, 182.4], [756.8, 182.4, 851.3, 182.4, 9]]]);
redraw(main.doors, [[[518.8, 182.4], [521.5, 182.4, 553.5, 182.4]]]);
main.doors.push([478.5, 350, 506, 350]);
const slab = (room, ...rect) => ({ room, rect });
redraw(main.slabs, [
  [[351.9, 186.8], slab("main_bedroom", 355.8, 186.3, 244.2, 161.7)], [[574, 308.7], slab("main_bedroom", 577, 317, 33.7, 98.3)],
  [[357.7, 340.8], slab("main_bath", 357.7, 351.9, 153.7, 139)], [[511.4, 344.1], slab("main_floor_w_i_c", 511.4, 351.9, 60.2, 138.9)],
], (s) => s.rect);
// where the scans put the lamps, screens, speakers and robot
const at = { "light.living_room_rear_center_floor_lamp": [761, 198], "light.living_room_floor_light_left": [640, 366], "light.living_room_floor_light_right": [671, 190.5], "light.living_room_front_right_floor_lamp": [915, 344], "media_player.living_room_living_room": [645.6, 281], "vacuum.main_floor_matic": [656, 361],
  "light.main_bedroom_fluff_floor_lamp": [589, 285], "light.main_bedroom_yanie_fluff_lamp": [394.5, 194.4], "light.main_bedroom_thurston_fluff_lamp": [395.6, 341.5], "light.main_bedroom_cloud_painting": [443, 345.5], "media_player.main_bedroom_homepod": [398, 342] };
for (const [id, [x, y]] of Object.entries(at)) Object.assign(main.fixtures.find((f) => f.entity === id), { x, y });
// Home Assistant has no fans yet, so these entities stand in until the Bond bridge brings them. Lengths in inches; y is blade height
for (const f of house.floors) f.fans = [];
const fan = (floor, f, name) => { floor.fans.push(f); house.entities[f.entity] = { name, state: "off" }; house.rooms[f.room].controls.push({ entity: f.entity, name }); };
fan(main, { entity: "fan.living_room_ceiling_fan", room: "living_room", x: 769, z: 285, y: 105, blades: 5, span: 60, ceiling: 167, style: "classic" }, "Ceiling fan");
fan(main, { entity: "fan.main_bedroom_ceiling_fan", room: "main_bedroom", x: 481.5, z: 265.5, y: 93, blades: 5, span: 54, ceiling: 114, style: "drum" }, "Ceiling fan");
// lights on a plain switch have no color or level to report, and warm white bulbs in them
const modes = JSON.parse(fs.readFileSync("model/modes.json"));
for (const [id, e] of Object.entries(house.entities)) {
  const of = (e.members ?? [id]).map((m) => modes[m]?.join());
  if (!id.startsWith("light.")) continue;
  e.dims = of.some((m) => m !== "onoff"); e.colors = of.some((m) => m?.includes("xy"));
  if (!e.dims && id.includes("floor_lamp")) e.rgb = [255, 221, 176];
}
fs.writeFileSync(file, JSON.stringify(house));
