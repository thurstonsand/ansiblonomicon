// Compare two builds at the same poses. Like ?bench, wait for the GPU after every draw;
// these are warmed still-frame costs, not animation fps or the cost of opening a room.
export default async ({ open, run, shot, settle, expect }) => {
  const { HOUR = "14.5", DATE = "12-26" } = process.env;
  await open(`still=1&hour=${HOUR}&date=${DATE}&view=main`, 1280, 800);
  for (const [view, room = null] of [["main"], ["main", "living_room"], ["main", "kitchen"], ["main", "garage"], ["main", "main_bath"], ["yard"], ["main", "front_yard"], ["second"], ["all"]]) {
    const name = room ?? view;
    await run(`atlas.setView('${view}', ${JSON.stringify(room)}); atlas.aimed().then(() => 0)`);
    await settle();
    expect(`${name} view`, await run("atlas.view"), view);
    expect(name, await run("atlas.full()"), room);
    const cost = await run(`(() => {
      const { renderer, draw } = atlas.lab, gl = renderer.getContext(), pixel = new Uint8Array(4);
      const frame = () => { draw(4.2, 0.016); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); };
      frame(); frame();
      const times = Array.from({ length: 21 }, () => { const start = performance.now(); frame(); return performance.now() - start; });
      const { triangles, calls } = renderer.info.render;
      return { triangles, calls, medianMs: +times.sort((a, b) => a - b)[10].toFixed(1) };
    })()`);
    console.log(name, cost);
    await shot(name);
  }
};
