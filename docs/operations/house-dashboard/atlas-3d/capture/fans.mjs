export default async ({ open, run, settle, sleep, shot, expect }) => {
  for (const [room, name, { view = "main", label = "Ceiling fan", id = `fan.${room}_ceiling_fan`, count = 1 } = {}] of [["main_bedroom", "fan-bedroom"], ["living_room", "fan-living"], ["thurston_office", "fan-office", { view: "second" }], ["yanie_office", "fan-yanie", { view: "second" }], ["guest_bedroom", "fan-guest", { view: "second" }], ["screened_porch", "fan-porch", { label: "Fan over the table", id: "fan.screened_porch_fan_table", count: 2 }]]) {
    await open(`view=${view}&room=${room}&hour=16`, 1280, 800); await sleep(800);
    const row = `[...document.querySelectorAll("#panel .row")].find((r) => r.textContent.includes("${label}"))`;
    if (!(await run(`!!${row}`))) { console.log("no fan in", room); continue; }
    const turning = `atlas.floors.${view}.group.children.filter((c) => c.isGroup && c.visible && c.children.length === 2 && c.children[0].material.colorWrite === false).map((c) => c.rotation.y).join()`;
    const still = await run(turning); await sleep(400);
    expect(`${room}: its fans showing`, (await run(turning)).split(",").length, count); expect(`${room}: still while off`, await run(turning), still);
    await run(`${row}.querySelector(".power").click()`); expect(`${room}: panel turns it on`, await run(`atlas.states["${id}"].state`), "on"); await sleep(300); expect(`${room}: panel says On`, await run(`${row}.querySelector("b").textContent`), "On");
    await sleep(1500); const a = await run(turning); await sleep(300); expect(`${room}: turning`, (await run(turning)) !== a, true); await shot(name);
    await run(`${row}.querySelector(".power").click()`); await sleep(4500); const b = await run(turning); await sleep(400); expect(`${room}: stops`, await run(turning), b);
  }
};
