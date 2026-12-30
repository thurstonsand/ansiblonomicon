// Films scenes drifting at their true pace, frame by frame. FILM=tokyo|pensive, ROOM=living_room|main_bedroom
import fs from "node:fs";
export default async ({ open, run, settle, send }) => {
  const { FILM, ROOM, SECONDS = 30 } = process.env, FPS = 15, dir = `shots/${FILM}-${ROOM}`;
  fs.mkdirSync(dir, { recursive: true });
  await open(`still=1&view=main&room=${ROOM}&hour=20&date=12-25`, 1280, 800);
  await run(`[...document.querySelectorAll(".scenes button")].find((b) => b.textContent.toLowerCase() === "${FILM}").click()`); await settle();
  await run(`document.querySelector("#toast").style.display = "none"`);
  for (let i = 0; i < SECONDS * FPS; i++) {
    await run(`atlas.pose(${i / FPS}).then(() => 0)`);
    fs.writeFileSync(`${dir}/${String(i).padStart(4, "0")}.jpg`, Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 92 })).result.data, "base64"));
  }
};
