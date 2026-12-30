// Scenes drift while they show, stop when they should, and the lamp cards answer touch.
export default async ({ open, run, tap, settle, sleep, expect, send }) => {
  const L = "light.living_room_floor_light_left", rgb = () => run(`atlas.states["${L}"].rgb.map(Math.round).join()`), draws = () => run("atlas.draws");
  const press = (text) => run(`[...document.querySelectorAll(".scenes button")].find((b) => b.textContent === "${text}").click()`);
  await open("view=main&room=living_room&hour=20", 1280, 800); await run(`atlas.toggleRoom("main_bedroom"); atlas.toggleRoom("breakfast_nook")`); await sleep(1500); // they would drift on next door
  const a = await rgb(), fill = await run(`document.querySelector(".row.on").style.getPropertyValue("--c0")`), n = await draws(); await sleep(5000);
  expect("Tokyo drifts", (await rgb()) !== a, true);
  expect("the card follows the lamps", (await run(`document.querySelector(".row.on").style.getPropertyValue("--c0")`)) !== fill, true);
  const rate = ((await draws()) - n) / 5; expect(`drifting draws sparingly, ${rate} frames a second`, rate > 5 && rate < 15, true);
  await press("Late night"); expect("a scene button switches the room", await run(`atlas.states["${L}"].scene`), "late");
  expect("and puts out the lamps it leaves dark", await run(`atlas.states["light.living_room_front_right_floor_lamp"].state`), "off");
  const box = JSON.parse(await run(`JSON.stringify((({ left, top, width, height }) => [left + width * 0.3, top + height * 0.3])(document.querySelector(".card").getBoundingClientRect()))`));
  await tap(box); const level = await run(`atlas.states["${L}"].brightness`); expect("touching a card sets its level", level > 60 && level < 90, true);
  expect("dimming keeps the scene", await run(`atlas.states["${L}"].scene`), "late");
  await run(`document.querySelector(".power").click()`); await sleep(2500); const still = await draws(); await sleep(2000);
  expect("off stops the drawing", (await draws()) - still < 3, true);
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 800, deviceScaleFactor: 2, mobile: false });
  await settle();
  expect("moving to a denser display sharpens both canvases without resizing the window", await run(`[document.querySelector('#scene'),document.querySelector('#panel canvas.light')].map(c=>c.width/c.clientWidth).join()`), "2,2");
  const { result: { nodes } } = await send("Accessibility.getFullAXTree");
  const sliders = nodes.filter(n => n.role.value === "slider" && n.name.value === "Ambient light brightness");
  expect("one named ambient dimmer", sliders.length, 1);
  expect("dimmer is at zero after power off", sliders[0].value.value, 0);
  await send("DOM.focus", { backendNodeId: sliders[0].backendDOMNodeId });
  for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "End", code: "End", windowsVirtualKeyCode: 35 });
  expect("keyboard control of the named dimmer sets the lamp to full", await run(`atlas.states["${L}"].brightness`), 255);
};
