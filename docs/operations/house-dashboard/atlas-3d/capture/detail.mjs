// The modeled room is drawn in full only while it is open.
export default async ({ open, run, settle, sleep, expect }) => {
  await open("hour=13.5&view=main", 1280, 800);
  const full = async (label, want) => { await settle(); await run("atlas.aimed().then(() => 0)"); await settle(); expect(label, await run("atlas.full()"), want); };
  await full("floor starts light", false);
  await run(`atlas.setView("main","living_room")`); await full("opening brings the full room", true);
  await run(`atlas.setView("main")`); await full("leaving returns to light", false);
  await run(`atlas.setView("main","living_room"); atlas.setView("main")`); await full("open then leave at once stays light", false);
  await run(`atlas.setView("main","living_room")`); await sleep(1500); await run(`atlas.setView("main")`); await sleep(200); await run(`atlas.setView("main","living_room")`); await full("reopened mid-exit is full", true);
  await run(`atlas.setView("main","kitchen")`); await full("another room is light", false);
};
