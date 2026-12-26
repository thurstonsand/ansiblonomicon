export default async ({ open, tap, run, settle, sleep, expect }) => {
  const J = (e) => run(`JSON.stringify(${e})`).then(JSON.parse), L = "light.living_room_rear_center_floor_lamp";
  await open("still=1&view=main&hour=19", 1280, 800);
  const on = () => run(`atlas.states["${L}"].state`), at = (e) => J(e);
  expect("lamp starts off", await on(), "off");
  await tap(await at(`atlas.project("${L}")`)); expect("tap on modeled lamp turns it on", await on(), "on");
  await tap(await at(`atlas.project("${L}")`)); expect("tap again turns it off", await on(), "off");
  await tap(await at("atlas.spot(845, 350)")); expect("tap floor opens room", await run("atlas.room"), "living_room");
  await tap(await at("atlas.spot(845, 350)"), 600); expect("hold floor turns room off", await run(`atlas.states["light.living_room_floor_light_left"].state`), "off");
  await run(`document.querySelector("#back").click()`); await settle(); expect("back leaves room", await run("atlas.room"), null);
  await tap(await at("atlas.spot(480, 260)")); expect("tap bedroom opens bedroom", await run("atlas.room"), "main_bedroom");
  await run(`dispatchEvent(new KeyboardEvent("keydown",{key:"Escape"}))`); await settle();
  await run(`document.querySelector("[data-sim=Garage]").click()`); await settle();
  expect("garage raises an alert", (await J("atlas.shown()")).includes("Garage open"), true);
  for (const v of ["all", "second", "basement", "yard"]) { await run(`document.querySelector("[data-view=${v}]").click()`); await settle(); expect(`view ${v}`, await run("atlas.view"), v); }
  await open("still=1&view=main&room=living_room&hour=19", 402, 874, true); expect("phone opens room", await run("atlas.room"), "living_room");
};
