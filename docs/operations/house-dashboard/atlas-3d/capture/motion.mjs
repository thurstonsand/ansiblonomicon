// Films a motion in real time; frames.txt keeps each frame's true duration for ffmpeg's concat reader.
import fs from "node:fs";
export default async ({ open, run, settle, sleep, send }) => {
  const TVID = "media_player.living_room_living_room", name = process.env.FILM, dir = `shots/film-${name}`; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir);
  const base = `for (const k in atlas.states) if (k.startsWith("light.living_room")) atlas.states[k].state = k.includes("floor_lamp") ? "on" : "off"; for (const k in atlas.states) if (k.includes("floor_lamp")) 0; document.querySelector("#panel").style.opacity=0;`;
  const tv = (s) => `atlas.states["${TVID}"].state="${s}"`;
  const plan = { tv: { look: [650, 50, 281, 1.2, 1.05, 32], events: [[1, tv("playing")], [22.5, tv("off")]], end: 44 }, matic: { look: [735, 5, 345, 0.85, 2.75, 19], events: [[1, `atlas.sims.Matic.go()`], [14, `atlas.sims.Matic.go()`]], end: 34 } }[name];
  await open("view=main&room=living_room&hour=19", 960, 600);
  await run(`${base} atlas.refresh(); atlas.look(${plan.look})`); await settle();
  const start = Date.now(), until = (t) => sleep(Math.max(0, start + t * 1000 - Date.now()));
  // reads the canvas inside the frame that drew it: DevTools screenshots stall the animation loop
  await run(`window.film = []; { const c = document.querySelector("canvas"); let seen = -1; const grab = (t) => { if (film.done) return; requestAnimationFrame(grab); if (atlas.draws === seen) return; seen = atlas.draws; film.push([t, c.toDataURL("image/jpeg", .92)]); }; requestAnimationFrame(grab); } 0`);
  for (const [t, js] of plan.events) { await until(t); await run(`${js}; atlas.refresh()`); }
  await until(plan.end); const n = await run("film.done = true, film.length"), list = []; let last;
  for (let i = 0; i < n; i++) {
    const [t, url] = await run(`film[${i}]`); fs.writeFileSync(`${dir}/${i}.jpg`, Buffer.from(url.split(",")[1], "base64"));
    if (i) list.push(`duration ${((t - last) / 1000).toFixed(3)}`); list.push(`file ${i}.jpg`); last = t;
  }
  fs.writeFileSync(`${dir}/frames.txt`, list.join("\n")); console.log("frames", n, name === "tv" ? await run("atlas.floors.main.mount") : "");
};
