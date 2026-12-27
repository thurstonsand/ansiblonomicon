// Films a finger using the controls, 60 frames a second. STYLE=cards|sliders, or CLOSE=1 for only the grabs and ticks; HOUR=13 for daylight
// The page's clock is stepped one frame at a time, so the film shows the motion as designed; smooth.mjs measures how well it is kept up live.
import fs from "node:fs";
export const clock = () => {
  const now = performance.now.bind(performance), raf = requestAnimationFrame.bind(window), later = setTimeout.bind(window), cancel = clearTimeout.bind(window);
  let v = null, frames = [], timers = new Map(), id = 0;
  performance.now = () => v ?? now();
  window.requestAnimationFrame = (f) => (v === null ? raf(f) : frames.push(f));
  window.setTimeout = (f, ms = 0, ...a) => (v === null ? later(f, ms, ...a) : (timers.set(--id, { f: () => f(...a), at: v + ms }), id));
  window.clearTimeout = (i) => (i < 0 ? timers.delete(i) : cancel(i));
  const seen = new WeakMap();
  window.film = {
    start() { v = now(); const dot = document.createElement("div"); dot.id = "finger"; dot.style.cssText = "position:fixed;left:-22px;top:-22px;width:44px;height:44px;border-radius:50%;background:rgb(255 255 255/.34);box-shadow:0 0 0 1.5px rgb(255 255 255/.85),0 3px 14px rgb(0 0 0/.45);pointer-events:none;z-index:99"; document.body.append(dot); },
    step(x, y, down, seen01) {
      v += 1000 / 60;
      for (const [i, t] of timers) if (t.at <= v) { timers.delete(i); t.f(); }
      const run = frames; frames = [];
      for (const f of run) f(v);
      document.querySelector("#finger").style.cssText += `;transform:translate(${x}px,${y}px) scale(${1 - 0.28 * down});opacity:${seen01}`;
      for (const a of document.getAnimations()) {
        const t = seen.has(a) ? seen.get(a) + 1000 / 60 : 0, { endTime } = a.effect.getComputedTiming();
        seen.set(a, t);
        if (t >= endTime) a.finish(); else { a.pause(); a.currentTime = t; }
      }
    },
  };
};
export default async ({ open, run, send, settle, sleep }) => {
  const { CLOSE } = process.env, style = CLOSE ? "cards" : process.env.STYLE, dir = `shots/film-${CLOSE ? "close" : style}${process.env.HOUR ?? ""}`;
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  await send("Page.addScriptToEvaluateOnNewDocument", { source: `(${clock})()` });
  const page = `view=main&hour=${process.env.HOUR ?? 20}&date=12-26`;
  await open(page, 402, 874, true); await run(`localStorage.controls = "${style}"`); await open(page, 402, 874, true);
  // the room's full detail is fetched the first time it opens; do that off camera
  await run(`atlas.setView("main", "living_room")`); await settle(); await run("atlas.aimed().then(() => 0)"); await run(`atlas.setView("main")`); await settle(); await sleep(1500);
  await run("film.start()"); await sleep(200);
  const J = (e) => run(`JSON.stringify(${e})`).then(JSON.parse), mid = (q, fx = 0.5, fy = 0.5) => J(`(({ left, top, width, height }) => [left + width * ${fx}, top + height * ${fy}])(document.querySelector('${q}').getBoundingClientRect())`);
  let at = [200, 640], n = 0, down = 0, press = false, seen = 0, show = true;
  const mouse = (type) => send("Input.dispatchMouseEvent", { type, x: at[0], y: at[1], button: type === "mouseMoved" && !press ? "none" : "left", buttons: press ? 1 : 0, clickCount: 1 });
  const frame = async () => {
    down += ((press ? 1 : 0) - down) * 0.35; seen += ((show ? 1 : 0) - seen) * 0.2;
    await run(`film.step(${at[0]}, ${at[1]}, ${down.toFixed(3)}, ${seen.toFixed(3)})`);
    fs.writeFileSync(`${dir}/${String(n++).padStart(5, "0")}.jpg`, Buffer.from((await send("Page.captureScreenshot", { format: "jpeg", quality: 90 })).result.data, "base64"));
  };
  const wait = async (ms) => { for (let i = 0; i < ms / 16.67; i++) await frame(); };
  const travel = async (path, ms) => { const steps = Math.round(ms / 16.67); for (let i = 1; i <= steps; i++) { const t = i / steps, k = t * t * t * (10 - 15 * t + 6 * t * t); at = path(k); if (press) await mouse("mouseMoved"); await frame(); } };
  const line = (from, to) => (k) => from.map((v, i) => v + (to[i] - v) * k);
  const go = async (to, ms = 420) => { await travel(line(at, to), ms); };
  const tap = async (to, after = 900) => { await go(to); await wait(60); press = true; down = 0.8; await mouse("mousePressed"); await mouse("mouseReleased"); await wait(70); press = false; await wait(after); };
  const drag = async (path, ms) => { press = true; await mouse("mousePressed"); await wait(80); await travel(path, ms); await wait(120); };
  const lift = async (after = 700) => { press = false; await mouse("mouseReleased"); await wait(after); };
  const mode = (m) => mid(`[data-mode=${m}]`), arc = (c, from, degrees) => (k) => { const a = (degrees * k * Math.PI) / 180, [x, y] = [from[0] - c[0], from[1] - c[1]]; return [c[0] + x * Math.cos(a) - y * Math.sin(a), c[1] + x * Math.sin(a) + y * Math.cos(a)]; };

  await wait(500);
  await tap(await J("atlas.spot(845, 350)"), 1500);
  const rows = `#panel [data-controls] > :nth-child`;
  if (CLOSE) {
    await go(await mid(`${rows}(1) .card`, 0.47)); const y = at[1], x = async (f) => [(await mid(`${rows}(1) .card`, f))[0], y];
    await tap(await x(0.86), 900); await tap(await x(0.25), 900); await go(await x(0.55));
    await drag(line(at, at), 500); await travel(line(at, await x(0.76)), 1100); await travel(line(at, await x(0.2)), 900); await lift(900);
    await tap(await mid(`${rows}(1) .power`), 900); await tap(at, 900);
  } else if (style === "cards") {
    await tap(await mid(`${rows}(1) .power`), 900); await tap(at, 1000);
    await go(await mid(`${rows}(1) .card`, 0.47)); const y = at[1], x = async (f) => [(await mid(`${rows}(1) .card`, f))[0], y];
    await drag(line(at, await x(0.76)), 800); await travel(line(at, await x(0.14)), 1100); await travel(line(at, await x(0.6)), 800); await lift(500);
    await tap(await mid(`${rows}(2) .power`), 600); await tap(await mid(`${rows}(3) .power`), 900);
    await tap(await mid(".scenes button:last-child"), 1900);
  } else {
    await tap(await mid(`${rows}(1) .power`), 900); await tap(at, 900);
    await go(await mid(`${rows}(1) input`, 0.47)); const y = at[1], x = async (f) => [(await mid(`${rows}(1) input`, f))[0], y];
    await drag(line(at, await x(0.85)), 800); await travel(line(at, await x(0.2)), 1100); await lift(500);
    await tap(await mid(`${rows}(2) .power`), 700); await tap(await mid(".choices button:last-child"), 1700);
  }
  await tap(await mid("#back"), 1300);
  const chip = await J(`(() => { const e = [...document.querySelectorAll(".tag.device.show")].find((e) => e.textContent.includes("71°")); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()`);
  if (!chip) throw new Error("the thermostat tag is not showing");
  await tap(chip, 1500);
  if (style === "cards") {
    const c = await mid(".dial svg", 0.5, 124 / 214), knob = async (k) => mid(`.knob.${k} .core`);
    if (CLOSE) {
      await go(await knob("heat")); await drag(arc(c, at, 75), 1500); await travel(arc(c, at, -55), 700); await lift(900);
      await tap(await mode("heat_cool"), 1000); await go(await knob("heat")); await drag(arc(c, at, 90), 1700); await lift(700); // pushes cool ahead of it
      await go(await knob("cool")); await drag(arc(c, at, -110), 1700); await lift(900); // and the other way
      show = false; await wait(400); return console.log(n, "frames");
    }
    await go(await knob("heat")); await drag(arc(c, at, 48), 1300); await travel(arc(c, at, -20), 700); await lift(900);
    await tap(await mid("[aria-label=Cooler]"), 350); await tap(at, 700);
    await tap(await mode("heat_cool"), 1000); await go(await knob("cool")); await drag(arc(c, at, 40), 900); await lift(500);
    await go(await knob("heat")); await drag(arc(c, at, 62), 1200); await lift(700);
    await tap(await mode("cool"), 900); await tap(await mode("off"), 900); await tap(await mode("heat"), 1100);
  } else {
    await go(await mid(".climate label.heat input", 0.525)); const y = at[1]; await drag(line(at, [(await mid(".climate label.heat input", 0.66))[0], y]), 900); await lift(600);
    await tap(await mode("heat_cool"), 1000); await tap(await mode("cool"), 900); await tap(await mode("off"), 900); await tap(await mode("heat"), 900);
  }
  show = false; await wait(500);
  console.log(n, "frames");
};
