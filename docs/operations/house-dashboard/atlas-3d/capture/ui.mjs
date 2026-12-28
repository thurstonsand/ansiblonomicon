// The interface over the house (?ui), used by finger and by mouse: a button's name, looking without pressing, the sheets and their lamps.
export default async ({ open, shot, run, settle, sleep, send, expect, logs }) => {
  const box = (sel) => run(`(()=>{const r=document.querySelector('${sel}').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()`), on = (id) => run(`atlas.states["${id}"].state`), level = (id) => run(`atlas.states["${id}"].brightness`);
  const touch = (type, x, y) => send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] }), peek = () => run(`(()=>{const p=document.querySelector("#peek"),r=p.getBoundingClientRect();return p.classList.contains("show")&&[p.textContent,r.left>=0&&r.right<=innerWidth,r.bottom]})()`);
  const pin = (name) => run(`(()=>{const e=[...document.querySelectorAll(".tag.show")].find((e)=>atlas.named(e)==="${name}").getBoundingClientRect();return [e.left+e.width/2,e.top+e.height/2]})()`), lit = (id) => run(`document.querySelector(".tag.room.show") && atlas.lit("${id}")`);
  const start = async (w, h) => { await open("still=1&view=main&hour=19.5&ui", w, h, true); await run("atlas.aimed().then(()=>0)"); await settle(); };
  for (const [size, w, h] of [["duo", 951, 649], ["phone", 402, 874]]) {
    await start(w, h);
    await shot(`ui-${size}`);
    let [x, y] = await pin("Living Room");
    await touch("touchStart", x, y); await sleep(200);
    const said = await peek(); expect(`${size}: the name shows before anything changes`, [said[0], said[1], said[2] < y - 30, await lit("living_room")].join(), "Living Room,true,true,true");
    await shot(`ui-peek-${size}`);
    await touch("touchEnd"); await touch("touchStart", x, y); await touch("touchEnd"); await sleep(200); expect("lifting right away turns it off", await lit("living_room"), false);
    await touch("touchStart", x, y); await sleep(500); await touch("touchEnd"); await sleep(200); expect("after a pause it only looked", await lit("living_room"), false);
    const [x2, y2] = await pin("Main Bedroom");
    await touch("touchStart", x, y); for (let i = 1; i <= 6; i++) await touch("touchMove", x + ((x2 - x) * i) / 6, y + ((y2 - y) * i) / 6); await sleep(100);
    expect("sliding on names what it passes", (await peek())[0], "Main Bedroom"); await touch("touchEnd"); await sleep(200);
    expect("and presses neither", [await lit("living_room"), await lit("main_bedroom")].join(), "false,true");

    await start(w, h);
    await run(`document.querySelector("[data-topic=lights]").click()`); await sleep(700); await shot(`ui-lights-${size}`);
    const lamp = "light.thurston_office_iris", bar = `[data-lamp="${lamp}"]`;
    await run(`document.querySelector('${bar}').scrollIntoView({block:"center"})`);
    const [l, t, width, tall] = await box(bar), mid = t + tall / 2;
    await touch("touchStart", l + width * 0.8, mid); for (let i = 1; i <= 8; i++) await touch("touchMove", l + width * (0.8 - i * 0.05), mid); await touch("touchEnd"); await sleep(300);
    expect("a finger slides a lamp to 40%", Math.abs((await level(lamp)) - 102) < 6, true);
    await touch("touchStart", l + width * 0.7, mid); await touch("touchEnd"); await sleep(300); expect("a tap takes it to 70%", Math.abs((await level(lamp)) - 178) < 6, true);
    await touch("touchStart", l + width * 0.3, mid); for (let i = 1; i <= 8; i++) await touch("touchMove", l + width * (0.3 - i * 0.04), mid); await touch("touchEnd"); await sleep(300); expect("its left end is off", await on(lamp), "off");
    await run(`document.querySelector('.dark [data-all="laundry"]').click()`); await sleep(200); expect("a dark room turns on and gets its lamps", await run(`!!document.querySelector('section.lit[data-of="laundry"] .row')`), true);
    await run(`document.querySelector('section [data-all="laundry"]').click()`); await sleep(200); expect("off again, it stays where it was", await run(`!!document.querySelector('section:not(.lit)[data-of="laundry"]')`), true);
    await run(`document.querySelector('[data-room="living_room"]').click()`); await settle(); expect("its name opens the room", await run("atlas.room"), "living_room");
    await start(w, h);
    for (const topic of ["climate", "doors", "devices"]) { await run(`document.querySelector("[data-topic=${topic}]").click()`); await sleep(500); await shot(`ui-${topic}-${size}`); }
  }
  expect("no errors", JSON.stringify([...new Set(logs)]), "[]");
};
