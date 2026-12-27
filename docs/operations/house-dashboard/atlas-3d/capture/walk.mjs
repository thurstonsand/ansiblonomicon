// Films walking from room to room, then once round the living room, 30 frames a second on a stepped clock: ffmpeg turns shots/walk/ into a film.
import fs from "node:fs";
import { clock } from "./film.mjs";
export default async ({ open, run, send, settle, sleep }) => {
  const dir = "shots/walk"; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `(${clock})()` });
  await open("view=main&hour=14&date=12-26&room=main_floor_w_i_c", 402, 874, true);
  for (const room of ["main_bedroom", "living_room", "main_bath"]) { await run(`atlas.setView("main", "${room}")`); await settle(); await run("atlas.aimed().then(() => 0)"); }
  await sleep(1000); await run("film.start()"); await sleep(200);
  let n = 0;
  const wait = async (ms, each) => { for (let i = 0, last = Math.round(ms / 33.3); i < last; i++) { if (each) await run(each(i / last)); await run("(film.step(0, 0, 0, 0), film.step(0, 0, 0, 0), 0)"); fs.writeFileSync(`${dir}/${String(n++).padStart(5, "0")}.jpg`, Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 88 })).result.data, "base64")); } };
  await wait(600);
  for (const room of ["main_floor_w_i_c", "main_bedroom", "living_room"]) { await run(`atlas.setView("main", "${room}")`); await wait(2000); }
  await wait(6000, (t) => `atlas.look(770, 20, 300, 0.75, ${(2 * Math.PI * t).toFixed(4)}, 78)`);
  console.log(n, "frames");
};
