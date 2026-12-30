// The page in the shapes it has to fit, day and night. Duo sizes are Safari 27.1's smallest viewports, from webkit.org/blog/18486. ONLY=outer,... picks some.
export const POSES = { outer: [382, 580], "outer-wide": [594, 368], inner: [951, 585], "inner-tall": [669, 867], split: [385, 571], slab: [402, 760], "slab-wide": [760, 350], tablet: [1280, 800] };
export default async ({ open, shot, run, settle, expect }) => {
  const HOURS = { day: 13, night: 20 }, only = process.env.ONLY?.split(",");
  for (const [pose, [w, h]] of Object.entries(POSES)) {
    if (only && !only.includes(pose)) continue;
    for (const when of (process.env.WHEN ?? "day,night").split(",")) {
      await open(`still=1&view=main&date=12-26&hour=${HOURS[when]}`, w, h, true);
      for (const room of [null, "living_room", "main_bedroom", "foyer"]) {
        await run(`atlas.setView("main", ${JSON.stringify(room)})`); await settle(); await run("atlas.aimed().then(() => 0)"); await settle();
        if (room === "foyer") { await run(`document.querySelector("[aria-label=Warmer]").click(); document.querySelector("[aria-label=Warmer]").click()`); await settle(); }
        await run("new Promise((r) => setTimeout(r, 700))"); await shot(`${pose}-${when}-${room ?? "floor"}`);
        const bad = await run(`(() => { const out = [], seen = (e) => getComputedStyle(e).visibility !== "hidden" && e.offsetWidth; for (const e of document.querySelectorAll("#panel, #nav, #tools button, #nav button, #panel button")) { if (!seen(e)) continue; const r = e.getBoundingClientRect(), inPanel = e.closest("#panel") && e.id !== "panel"; if (r.left < -1 || r.right > innerWidth + 1 || (!inPanel && (r.top < -1 || r.bottom > innerHeight + 1))) out.push("off screen: " + (e.id || e.textContent)); if (e.matches("button") && Math.min(r.width, r.height) < 43.5) out.push("small: " + (e.textContent || e.ariaLabel) + " " + Math.round(r.width) + "x" + Math.round(r.height)); } const p = document.querySelector("#panel"); if (seen(p) && p.scrollHeight > p.clientHeight + 1) out.push("panel scrolls " + p.scrollHeight + " in " + p.clientHeight); const a = document.querySelector("#top p:last-of-type").getBoundingClientRect(), b = p.getBoundingClientRect(); if (seen(p) && a.right > b.left && a.bottom > b.top && a.left < b.right) out.push("panel covers the clock"); return out.join("; "); })()`);
        expect(`${pose} ${w}x${h} ${when} ${room ?? "floor"}`, bad, "");
      }
    }
  }
};
