// Control styles switch and are remembered, thermostats answer in each, and the real page has no pretend weather.
export default async ({ open, run, tap, settle, expect, send }) => {
  const T = "climate.foyer_main_floor_thermostat", J = (e) => run(`JSON.stringify(${e})`).then(JSON.parse);
  const state = (key) => run(`atlas.states["${T}"].${key}`), click = async (q) => { await run(`document.querySelector('${q}').click()`); await settle(); };
  const choose = async (key) => { await run(`(() => { const s = document.querySelector("#style"); s.value = "${key}"; s.dispatchEvent(new Event("change")); })()`); await settle(); };
  const at = (q) => J(`(({ left, top, width, height }) => [left + width / 2, top + height / 2])(document.querySelector('${q}').getBoundingClientRect())`);
  await open("still=1&view=main&hour=19&awake", 1280, 800); await run("localStorage.clear()");
  expect("the real page has no testing drawer", await run(`getComputedStyle(document.querySelector("#tune")).display`), "none");
  await run(`[...document.querySelectorAll(".tag.device")].find((e) => e.textContent === "71°").click()`); await settle();
  expect("the thermostat tag opens its room", await run("atlas.room"), "foyer"); expect("with the dial showing", await run(`!!document.querySelector(".dial")`), true);
  await click("[aria-label=Warmer]"); expect("plus warms by a degree", await state("temperature"), 72); expect("and the heat comes on", await state("action"), "heating");
  const [x, y] = await at(".dial [data-key]"), ring = await J(`(({ left, top, width }) => [left + width / 2, top + (width * 124) / 280])(document.querySelector(".dial svg").getBoundingClientRect())`);
  await tap([x, y]); expect("a tap on the ring changes nothing", await state("temperature"), 72);
  // ten degrees of temperature are a quarter of the 270° ring
  const turn = (10 / 40) * 270 * (Math.PI / 180), mouse = (type, a) => send("Input.dispatchMouseEvent", { type, button: "left", buttons: 1, clickCount: 1, x: ring[0] + (x - ring[0]) * Math.cos(a) - (y - ring[1]) * Math.sin(a), y: ring[1] + (x - ring[0]) * Math.sin(a) + (y - ring[1]) * Math.cos(a) });
  await mouse("mousePressed", 0); for (let i = 1; i <= 12; i++) await mouse("mouseMoved", (turn * i) / 12); await mouse("mouseReleased", turn); await settle();
  expect("dragging a quarter of the ring adds ten degrees", await state("temperature"), 82);
  await run(`document.querySelector(".dial [data-key]").focus()`); for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "ArrowDown", code: "ArrowDown", windowsVirtualKeyCode: 40 }); await settle();
  expect("arrow keys step it", await state("temperature"), 81); expect("and keep the focus", await run("document.activeElement.dataset.key"), "temperature");
  await click("[data-mode=heat_cool]"); await click("[data-aim=target_temp_low]"); for (let i = 0; i < 6; i++) await click("[aria-label=Warmer]");
  expect("warming the low target pushes the high one", `${await state("target_temp_low")} ${await state("target_temp_high")}`, "74 77");
  await click("[aria-label=Cooler]");
  const [lowX, lowY] = await at(".dial [data-key=target_temp_low]");
  await send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: lowX, y: lowY }] });
  await send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: ring[0] + 80, y: ring[1] }] });
  expect("the drag pushes both targets", await state("target_temp_high") > 77, true);
  await send("Input.dispatchTouchEvent", { type: "touchCancel", touchPoints: [] }); await settle();
  expect("cancel restores both targets", `${await state("target_temp_low")} ${await state("target_temp_high")}`, "73 77");
  await click("[data-aim=target_temp_high]"); for (let i = 0; i < 5; i++) await click("[aria-label=Cooler]");
  expect("cooling the high target pushes the low one", `${await state("target_temp_low")} ${await state("target_temp_high")}`, "69 72");
  await click("[data-mode=cool]"); expect("cooling to 81 from 71 rests", await state("action"), "idle");
  await click("[data-mode=off]"); expect("off shows no targets", await run(`document.querySelectorAll(".dial [data-key]").length`), 0);
  await choose("sliders"); expect("the other style draws the thermostat", await run(`!!document.querySelector(".climate") && !document.querySelector(".dial")`), true);
  await click("[data-mode=heat]"); await run(`(() => { const r = document.querySelector(".climate input"); r.value = 66; r.dispatchEvent(new Event("input")); r.dispatchEvent(new Event("change")); })()`); expect("its slider sets the same target", await state("temperature"), 66);
  await open("still=1&view=main&room=living_room&hour=19", 402, 874, true); expect("the choice survives a reload", await run(`document.querySelector("#panel [data-controls]").dataset.controls`), "sliders");
  await run(`document.querySelector("#panel .power").click()`); expect("its lamps answer", await run(`atlas.states["light.living_room_floor_light_left"].state`), "off");
  await choose("cards"); expect("and it switches back", await run(`!!document.querySelector(".card")`), true);
  const L = "light.living_room_floor_light_left", level = () => run(`Math.round(atlas.states["${L}"].brightness / 2.55)`), on = (f) => J(`(({ left, top, width, height }) => [left + width * ${f}, top + height / 2])(document.querySelector(".card").getBoundingClientRect())`);
  const touch = (type, p) => send("Input.dispatchTouchEvent", { type, touchPoints: p ? [{ x: p[0], y: p[1] }] : [] }), near = (got, want) => Math.abs(got - want) <= 1;
  for (const f of [0.9, 0.12, 0.55, 0.98]) { await touch("touchStart", await on(f)); await touch("touchEnd"); await settle(); const got = await level(); expect(`a finger tapping at ${Math.round(f * 100)}% sets that, got ${got}`, near(got, f * 100), true); }
  for (const [from, to] of [[0.95, 0.3], [0.05, 0.7], [0.4, 0.9]]) {
    const [a, b] = [await on(from), await on(to)]; await touch("touchStart", a);
    for (let i = 1; i <= 10; i++) await touch("touchMove", [a[0] + ((b[0] - a[0]) * i) / 10, a[1]]);
    await touch("touchEnd"); await settle(); const got = await level(); expect(`a finger dragging ${from * 100} to ${to * 100}, got ${got}`, near(got, to * 100), true);
  }
  await open("still=1&test", 1280, 800); await click("#tune"); expect("the test link opens the drawer", await run(`document.querySelector("#preview").classList.contains("open")`), true);
};
