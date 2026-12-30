// Walking between rooms keeps the viewer's heading; recentering restores the room's own; slow frames never leave the picture soft.
export default async ({ open, run, settle, sleep, expect }) => {
  const heading = () => run("atlas.heading().toFixed(2)"), width = () => run("document.querySelector('#scene').width");
  await open("view=main&hour=14&room=main_bath", 402, 874, true); const bath = await heading();
  await run(`atlas.setView("main", "main_floor_w_i_c")`); await settle(); expect("the next room is seen from the same side", await heading(), bath);
  await run(`(() => { const s = document.querySelector("#style"); s.value = "sliders"; s.onchange({ target: s }); return 0; })()`); await settle(); expect("changing controls does not turn the room", await heading(), bath);
  await run(`document.querySelector("#recenter").click()`); await settle(); expect("recentering turns to the room's own view", (await heading()) !== bath, true);
  await open("hour=21&view=main&room=living_room", 402, 874, true); const sharp = await width();
  await run(`(() => { window.slowed = true; (function f() { if (!slowed) return; const t = performance.now(); while (performance.now() - t < 60); requestAnimationFrame(f); })(); atlas.setView("main", "main_bedroom"); return 0; })()`);
  await sleep(900); expect("a slow page moves with fewer pixels", (await width()) < sharp, true);
  await sleep(4000); expect("and is sharp again once it stops, still slow", await width(), sharp);
  await run("(slowed = false, 0)");
};
