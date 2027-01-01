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
  const sim = async (name) => { await run(`document.querySelector('[data-sim="${name}"]').click()`); await settle(); }, set = async (states) => { await run(`Object.entries(${JSON.stringify(states)}).forEach(([k, v]) => Object.assign(atlas.states[k], v)); atlas.refresh()`); await settle(); };
  const door = () => run("atlas.floors.main.ajar()"), there = (name) => run(`atlas.floors.main.modeled.get("garage").moves.${name}.visible`), DOOR = "cover.garage_door";
  expect("garage door starts shut", await door(), 0);
  await sim("Garage"); expect("garage raises an alert", (await J("atlas.shown()")).includes("Garage open"), true); expect("and its door is up", await door(), 100);
  await set({ [DOOR]: { state: "open", current_position: 50 } }); expect("a door stopped halfway stands halfway", await door(), 50);
  await set({ [DOOR]: { state: "closed", current_position: 0 } }); expect("a shut door is down", await door(), 0);
  await set({ "binary_sensor.nausea_charge_cable": { state: "on" } }); expect("the cable runs to the Tesla", `${await there("cable_across")} ${await there("cable_away")}`, "true false");
  await sim("Tesla away"); expect("with the Tesla away, plugged in elsewhere, the cable hangs up", `${await there("tesla")} ${await there("cable_across")} ${await there("cable_away")}`, "false false true");
  expect("the Beetle stays", await there("beetle"), true); await sim("Beetle away"); expect("until it leaves", await there("beetle"), false);
  for (const v of ["all", "second", "basement", "yard"]) { await run(`document.querySelector("[data-view=${v}]").click()`); await settle(); expect(`view ${v}`, await run("atlas.view"), v); }
  await open("still=1&view=basement&hour=14.5", 951, 661);
  await tap(await at("atlas.spot(490, 338)"));
  expect("tap the slab to enter the basement", await run("atlas.room"), "basement");
  await tap(await at("atlas.spot(548, 104)"));
  expect("tap the lower boards from the basement", await run("atlas.room"), "covered_deck");
  await open("still=1&view=basement&room=covered_deck&hour=14.5", 951, 661);
  expect("no sky through the ground behind the covered deck", await run(`(() => {
    const { renderer, draw } = atlas.lab, gl = renderer.getContext(), pixels = new Uint8Array(951 * 661 * 4);
    draw(4.2, 0);
    gl.readPixels(0, 0, 951, 661, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    return pixels.some((value, i) => i % 4 === 3 && value === 0);
  })()`), false);
  await open("still=1&view=main&room=living_room&hour=19", 402, 874, true); expect("phone opens room", await run("atlas.room"), "living_room");
  const { x, height, y } = await J(`atlas.floors.main.glows.find(g => g.fixture.entity === "${L}").fixture`);
  for (const [distance, visible] of [[55, true], [1, false], [-20, false], [20000, false]]) {
    await run(`atlas.stand([${x},${height},${y + distance}], [${x},${height},${y + distance - 50}], 50); atlas.pose(0)`);
    expect(`center tap targets the lamp ${distance} inches ahead only inside the camera range`, await run(`atlas.hit(201,437)?.light === "${L}"`), visible);
  }
  // the garage door takes 13 seconds up and 14.3 down, though Home Assistant may report no position on the way
  await open("view=main&room=garage&hour=13", 1280, 800); const moving = async (state, seconds, from) => { await run(`Object.assign(atlas.states["cover.garage_door"], { state: "${state}", current_position: ${from} }); atlas.refresh()`); await sleep(seconds * 1000); return run("atlas.floors.main.ajar()"); };
  const half = await moving("opening", 6.5, 0); expect(`halfway up after 6.5 seconds, got ${half}`, Math.abs(half - 50) < 10, true); await sleep(8000); expect("and all the way after 13", await run("atlas.floors.main.ajar()"), 100);
  expect("the sun it lets in came with it", await run(`atlas.floors.main.modeled.get("garage").shown.aired`), 1);
  const down = await moving("closing", 7.15, 100); expect(`halfway down after 7.15, got ${down}`, Math.abs(down - 50) < 10, true);
  await open("still=1&view=main&room=front_yard&hour=13", 1280, 800); const press = () => run(`document.querySelector('.tag.show[aria-label^="Door"], .tag.show[aria-label^="Garage"]').click()`);
  await press(); await settle(); expect("the front yard's button opens the garage door", await run("atlas.floors.main.ajar()"), 100);
  await press(); await settle(); expect("and shuts it", await run("atlas.floors.main.ajar()"), 0);
  await open("still=1&view=main&hour=21&date=12-26&sim=Both+tomorrow", 950, 640);
  await run(`for (const [id, s] of Object.entries(atlas.states)) {
    if (id.startsWith('light.')) Object.assign(s, { state: 'on', brightness: 255 });
    if (id.startsWith('media_player.')) s.state = 'playing';
  } atlas.refresh()`);
  await settle();
  await tap(await at("atlas.spot(480, 260)")); await settle();
  expect("the house still responds with every lamp, screen, tree and pickup reminder lit", await run("atlas.room"), "main_bedroom");
};
