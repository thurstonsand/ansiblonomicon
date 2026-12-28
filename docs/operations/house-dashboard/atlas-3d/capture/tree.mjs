// The Christmas tree is up from the day after Thanksgiving through January 6. Out of season nothing of it is left: no tree, light, control, scene or download.
import fs from "node:fs";
import { treeStands } from "../tree.js";
const { tree } = JSON.parse(fs.readFileSync("dist/packed/rooms.json")).plain;
export default async ({ open, run, sleep, expect }) => {
  // Thanksgiving falls on November 26, 25, 23 and 28 in these years
  for (const [day, up] of [[[2026, 10, 26], false], [[2026, 10, 27], true], [[2027, 10, 25], false], [[2027, 10, 26], true], [[2028, 10, 23], false], [[2028, 10, 24], true], [[2024, 10, 28], false], [[2024, 10, 29], true], [[2026, 11, 25], true], [[2027, 0, 6], true], [[2027, 0, 7], false], [[2027, 6, 1], false]])
    expect(`${new Date(...day).toDateString()}: ${up ? "up" : "away"}`, treeStands(new Date(...day)), up);
  const L = "light.breakfast_nook_christmas_tree_lights", panel = `document.querySelector("#panel").textContent.includes("Christmas")`;
  for (const [date, up] of [["12-26", true], ["7-1", false]]) {
    await open(`still=1&view=main&room=breakfast_nook&hour=19&date=${date}`, 1280, 800);
    expect(`${date}: drawn`, await run(`!!atlas.floors.main.group.getObjectByName("tree")`), up);
    expect(`${date}: its light`, await run(`!!atlas.states["${L}"] && atlas.floors.main.glows.some((g) => g.fixture.entity === "${L}")`), up);
    expect(`${date}: its control`, await run(panel), up);
    expect(`${date}: its scene`, await run(`[...document.querySelectorAll(".scenes button")].map((b) => b.textContent).join()`), up ? "Evening lights,Christmas tree,Silent night" : "Evening lights,Silent night");
    expect(`${date}: fetched`, await run(`performance.getEntriesByType("resource").some((r) => r.name.endsWith("${tree.far}"))`), up);
    await run(`atlas.toggleRoom("breakfast_nook")`); await sleep(300);
    expect(`${date}: the room still turns off`, await run(`Object.entries(atlas.states).some(([id, s]) => id.startsWith("light.breakfast_nook") && s.state === "on")`), false);
  }
};
