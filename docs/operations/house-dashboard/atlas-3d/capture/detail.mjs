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
  await run(`atlas.setView("main","screened_porch")`); await full("another room is light", null);
};
