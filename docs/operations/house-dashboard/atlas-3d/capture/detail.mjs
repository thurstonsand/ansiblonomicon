// A modeled room is drawn in full only while it is open, and only one at a time.
export default async ({ open, run, settle, sleep, expect }) => {
  await open("hour=13.5&view=main", 1280, 800);
  const full = async (label, want) => { await settle(); await run("atlas.aimed().then(() => 0)"); await settle(); expect(label, await run("atlas.full()"), want); };
  await full("floor starts light", null);
  await run(`atlas.setView("main","living_room")`); await full("opening brings the full room", "living_room");
  await run(`atlas.setView("main")`); await full("leaving returns to light", null);
  await run(`atlas.setView("main","living_room"); atlas.setView("main")`); await full("open then leave at once stays light", null);
  await run(`atlas.setView("main","living_room")`); await sleep(1500); await run(`atlas.setView("main")`); await sleep(200); await run(`atlas.setView("main","living_room")`); await full("reopened mid-exit is full", "living_room");
  await run(`atlas.setView("main","main_bedroom")`); await full("going straight to the bedroom swaps rooms", "main_bedroom");
  await run(`atlas.setView("main","garage")`); await full("the garage swaps in too", "garage");
  await run(`atlas.setView("main","wood_deck")`); await full("and the deck", "wood_deck");
  await run(`atlas.setView("basement","basement")`); await full("the basement opens across storeys", "basement");
  await run(`atlas.setView("basement")`); await full("the basement floor returns to light", null);
  for (const r of ["kitchen", "living_room", "garage", "foyer"]) await run(`atlas.setView("main","${r}")`).then(() => full(`${r} after others`, r));
  expect("closed rooms keep no more than their share of memory", await run("atlas.kept() <= 160e6"), true);
  // leaving before a room arrives drops it; whichever was asked for last is the one that shows
  for (let i = 0; i < 25; i++) { await run(`atlas.setView("main","${["kitchen", "garage", "main_bath", "laundry", "main_bedroom"][i % 5]}")`); await sleep(40 + ((i * 97) % 500)); }
  await full("after two dozen quick changes the last room is full", "main_bedroom");
  const lamp = "light.main_bedroom_cloud_painting", here = () => run(`(() => { const m = atlas.floors.main.modeled.get("main_bedroom"); return m.shown.light.slots[m.layers.get("${lamp}").index].y; })()`);
  await run(`atlas.states["${lamp}"].state = "on"; atlas.refresh()`); await settle(); await sleep(600); expect("a lamp switched on brings its light", await here(), 1);
};
