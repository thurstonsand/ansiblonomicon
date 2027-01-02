// The interface over the house (?ui), used by finger: a button's name, looking without pressing, a room's scenes for the hour, and the sheets with their lamps.
export default async ({ open, shot, tap, run, settle, sleep, send, expect, logs }) => {
  const box = (sel) => run(`(()=>{const r=document.querySelector('${sel}').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()`), on = (id) => run(`atlas.states["${id}"].state`), level = (id) => run(`atlas.states["${id}"].brightness`);
  const touch = (type, x, y) => send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] }), peek = () => run(`(()=>{const p=document.querySelector("#peek"),r=p.getBoundingClientRect();return p.classList.contains("show")&&[p.textContent,r.left>=0&&r.right<=innerWidth,r.bottom]})()`);
  const pin = (name) => run(`(()=>{const e=[...document.querySelectorAll(".tag.show")].find((e)=>atlas.named(e)==="${name}").getBoundingClientRect();return [e.left+e.width/2,e.top+e.height/2]})()`), lit = (id) => run(`atlas.lit("${id}")`);
  const scene = () => run(`atlas.scene("living_room")`), inside = () => run(`document.querySelector("#sheet h2").firstChild.textContent`);
  const start = async (w, h) => { await open("still=1&view=main&hour=19.5&ui", w, h, true); await run("atlas.aimed().then(()=>0)"); await settle(); };
  for (const [size, w, h] of [["duo", 951, 649], ["phone", 402, 874]]) {
    await start(w, h);
    await shot(`ui-${size}`);
    if (size === "duo") {
      await run(`document.querySelector('#house-tools').click()`);
      expect("House exposes Test mode", await run(`!!document.querySelector('#house-desk[open] #tune')?.offsetWidth`), true);
      await run(`document.querySelector('#tune').click()`);
      expect("Test mode shows weather controls", await run(`!!document.querySelector('#hour').offsetWidth`), true);
      await run(`document.querySelector('#done').click()`);
      const button = `document.querySelector('.tag.room.show[aria-label="Living Room lights"]')`;
      await run(`${button}.focus()`);
      for (const pressed of [false, true]) {
        for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, text: type === "keyDown" ? "\r" : "" });
        expect("Enter toggles the room lights without navigating", [await lit("living_room"), await run(`${button}.getAttribute('aria-pressed')`), await run("atlas.room")].join(), `${pressed},${pressed},`);
      }
      await open("view=main&hour=19.5&ui", w, h, true);
      await run(`document.querySelector("[data-topic=doors]").click()`);
      await sleep(250);
      expect("opening the sheet focuses Back", await run(`document.activeElement.matches("[data-shut]")`), true);
      const filling = (key) => run(`document.querySelector('[data-flip="${key}"] .fill').getClientRects().length > 0`);
      for (const [key, state] of [["lock.foyer_front_door", "locked"], ["cover.garage_door", "closed"]]) {
        const [left, top, width, height] = await box(`[data-flip="${key}"]`);
        await touch("touchStart", left + width / 2, top + height / 2);
        await sleep(250);
        expect(`holding ${key} lights the button`, await filling(key), true);
        await touch("touchEnd");
        await sleep(350);
        expect(`releasing halfway leaves ${key} alone`, await on(key), state);
      }
      await run(`document.querySelector('[data-flip="lock.foyer_front_door"]').focus(); document.activeElement.click()`);
      expect("a stray click cannot unlock the door", await on("lock.foyer_front_door"), "locked");
      await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 });
      await sleep(600);
      await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 });
      expect("the same door stays focused and names its new action", await run(`document.activeElement.getAttribute("aria-label")`), "Lock Front Door in Foyer");
      const [left, top, width, height] = await box('[data-flip="lock.foyer_front_door"]');
      await touch("touchStart", left + width / 3, top + height / 2);
      expect("pressing during the bounce starts a fresh fill", await filling("lock.foyer_front_door"), true);
      await sleep(600);
      expect("holding again relocks before release", await on("lock.foyer_front_door"), "locked");
      await touch("touchEnd");
      expect("lifting does not undo the second hold", await on("lock.foyer_front_door"), "locked");
      await touch("touchStart", left + width / 3, top + height / 2);
      await sleep(600);
      await touch("touchEnd");
      await run(`(() => {
        const close = document.querySelector("[data-shut]"), lock = document.querySelector('[data-flip="lock.foyer_front_door"]');
        const fire = (el, type, pointerId) => el.dispatchEvent(new PointerEvent(type, { pointerId, pointerType: "touch", isPrimary: pointerId === 1, bubbles: true, detail: type === "click" ? 1 : 0 }));
        fire(close, "pointerdown", 1);
        fire(lock, "pointerdown", 2);
        fire(close, "pointerup", 1);
        fire(lock, "pointerup", 2);
        fire(lock, "lostpointercapture", 2);
        fire(lock, "click", 2);
      })()`);
      expect("overlapping touches cannot relock the door", await on("lock.foyer_front_door"), "unlocked");
      await touch("touchStart", left + width / 3, top + height / 2);
      await touch("touchEnd");
      expect("a quick tap still relocks", await on("lock.foyer_front_door"), "locked");
      await run(`document.querySelector("[data-shut]").click()`);
      expect("closing the sheet returns to its opener", await run(`document.activeElement.dataset.topic`), "doors");
      await start(w, h);
    }
    let [x, y] = await pin("Living Room");
    await touch("touchStart", x, y); await sleep(200);
    const said = await peek(); expect(`${size}: the name shows before anything changes`, [said[0], said[1], said[2] < y - 30, await lit("living_room")].join(), "Living RoomTokyo,true,true,true");
    await touch("touchEnd");
    await shot(`ui-peek-${size}`);
    expect("lifting right away turns it off", await lit("living_room"), false);
    await settle();
    [x, y] = await pin("Living Room");
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x, y });
    expect("off shows just the room name", (await peek())[0], "Living Room");
    await send("Input.dispatchMouseEvent", { type: "mouseMoved", x: 1, y: 1 });
    await touch("touchStart", x, y); await touch("touchEnd"); await sleep(200);
    expect("and again plays Evening lights, as the TV is off", [await scene(), await on("light.living_room_front_right_floor_lamp")].join(), "Evening lights,on");
    await touch("touchStart", x, y); await sleep(650); await touch("touchEnd"); await sleep(200); expect("resting on it opens its lamps and changes nothing", [await inside(), await scene()].join(), "Living Room,Evening lights");
    await run(`document.querySelector("[data-back]").click()`); expect("back shows every room", await run(`document.querySelectorAll("[data-home]").length`), 15); await run(`document.querySelector("[data-shut]").click()`); await settle();
    const [x2, y2] = await pin("Main Bedroom");
    const swipe = [touch("touchStart", x, y)];
    for (let i = 1; i <= 6; i++) swipe.push(touch("touchMove", x + ((x2 - x) * i) / 6, y + ((y2 - y) * i) / 6));
    await Promise.all(swipe);
    await run("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))");
    expect("sliding on names what it passes", (await peek())[0].startsWith("Main Bedroom"), true); await touch("touchEnd"); await sleep(200);
    expect("and presses neither", [await lit("living_room"), await lit("main_bedroom")].join(), "true,true");

    await start(w, h);
    await run(`document.querySelector("[data-topic=lights]").click()`); await sleep(700); await shot(`ui-lights-${size}`);
    const press = async (id, ms = 0) => {
      await run(`document.querySelector('[data-home="${id}"]').scrollIntoView({block:"center"})`);
      const [l, t, w, h] = await box(`[data-home="${id}"]`);
      // Waiting for Chromium to acknowledge touchStart can turn a tap into a hold under GPU load.
      const down = touch("touchStart", l + w / 2, t + h / 2);
      if (ms) { await down; await sleep(ms); }
      await Promise.all([down, touch("touchEnd")]);
      await sleep(250);
    };
    await run(`document.querySelector('[data-expand=living_room]').click()`);
    expect("opening the scene row does not switch the room", await scene(), "Tokyo");
    await run(`document.querySelector('[data-in="living_room"][data-scene="late"]').click()`); await sleep(200); expect("a scene button plays it", await scene(), "Late night");
    await run(`document.querySelector('[data-collapse]').click()`);
    await press("laundry"); expect("a tap turns on a room without scenes", await lit("laundry"), true); await press("laundry"); expect("and off", await lit("laundry"), false);
    await press("thurston_office"); await press("thurston_office"); expect("the office comes on in its evening scene", await run(`atlas.states["light.thurston_office_desk_lamp_left"].scene`), "osaka");
    await press("thurston_office", 650); await sleep(500); expect("holding a room opens its lamps", await inside(), "Thurston Office"); await shot(`ui-within-${size}`);
    const lamp = "light.thurston_office_iris", bar = `[data-lamp="${lamp}"]`;
    await run(`document.querySelector('${bar}').scrollIntoView({block:"center"})`);
    const [l, t, width, tall] = await box(bar), mid = t + tall / 2;
    await touch("touchStart", l + width * 0.8, mid); for (let i = 1; i <= 8; i++) await touch("touchMove", l + width * (0.8 - i * 0.05), mid); await touch("touchEnd"); await sleep(300);
    expect("a finger slides a lamp to 40%", Math.abs((await level(lamp)) - 102) < 6, true);
    await touch("touchStart", l + width * 0.7, mid); await touch("touchEnd"); await sleep(300); expect("a tap toggles instead of setting 70%", await on(lamp), "off");
    await touch("touchStart", l + width * 0.7, mid); await sleep(650); await touch("touchEnd");
    expect("a hold reveals color without switching", await run(`!!document.querySelector('#sheet .wheel') && atlas.states['${lamp}'].state === 'off'`), true);
    await run(`document.querySelector('#sheet [data-back]').click()`);
    await run(`document.querySelector('${bar}').scrollIntoView({block:"center"})`);
    await touch("touchStart", l + width * 0.7, mid); await touch("touchEnd"); await sleep(300);
    expect("a second tap restores power", await on(lamp), "on");
    await touch("touchStart", l + width * 0.3, mid); for (let i = 1; i <= 8; i++) await touch("touchMove", l + width * (0.3 - i * 0.04), mid); await touch("touchEnd"); await sleep(300); expect("its left end is off", await on(lamp), "off");
    await run(`document.querySelector('[data-room="thurston_office"]').click()`); await settle(); expect("its button goes to the room", await run("atlas.room"), "thurston_office");
    expect("directory entry raises controls", await run(`document.querySelector('#handle').ariaExpanded`), "true");
    await run(`document.querySelector('#back').click()`);
    expect("back goes to the office floor, not the lights directory", await run(`JSON.stringify([atlas.view, atlas.room, document.querySelector('#sheet').hidden])`), '["second",null,true]');
    await run(`document.querySelector('#home').click()`); await settle();
    await tap(await run(`atlas.project('light.living_room_floor_light_left')`)); await settle();
    expect("tapping the model enters the living room", await run('atlas.room'), 'living_room');
    expect("map entry leaves the view clear", await run(`document.querySelector('#handle').ariaExpanded`), "false");
    await shot(`ui-room-${size}`);
    const fixture = await run(`atlas.project('light.living_room_floor_light_left')`);
    const bottom = await run(`document.querySelector('#panel').getBoundingClientRect().bottom`);
    for (const type of ["mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, x: fixture[0], y: fixture[1], button: "right", clickCount: 1 });
    await settle();
    expect("right click raises controls at the same bottom edge", await run(`document.querySelector('#handle').ariaExpanded === 'true' && Math.abs(document.querySelector('#panel').getBoundingClientRect().bottom - ${bottom}) < 1`), true);
    await run(`document.querySelector('#panel [data-individual]').click()`); await settle();
    expect("the room count opens all six switches and dimmers", await run(`Array.from(document.querySelectorAll('#panel [data-lamp]')).filter(e=>e.offsetHeight && e.querySelector('button,input')).map(e=>e.dataset.lamp.replace('light.living_room_', '')).sort().join()`), 'floor_light_left,floor_light_right,front_right_floor_lamp,rear_center_floor_lamp,tv,wall_wash_right');
    await shot(`ui-individual-${size}`);
    await run(`document.querySelector('#back').click()`);
    await run(`document.querySelector('#handle').click()`); await settle();
    await tap(fixture);
    expect("a physical fixture turns off the whole room", await lit("living_room"), false);
    await tap(fixture, 650);
    expect("holding selects without powering on", await lit("living_room"), false);
    expect("the held fixture is selected", await run(`document.querySelector('#panel [data-lamp]')?.dataset.lamp`), "light.living_room_floor_light_left");
    await shot(`ui-detail-${size}`);
    await run(`document.querySelector('#back').click()`); await settle();
    expect("one level up shows both floor lights together", await run(`['left','right'].every(side => document.querySelector('[data-lamp="light.living_room_floor_light_'+side+'"] input[type=range]'))`), true);
    await tap(await run(`atlas.project('light.living_room_floor_light_left')`));
    expect("individual power leaves the right light off", [await on("light.living_room_floor_light_left"), await on("light.living_room_floor_light_right")].join(), "on,off");
    await start(w, h);
    for (const topic of ["climate", "doors", "devices"]) { await run(`document.querySelector("[data-topic=${topic}]").click()`); await sleep(500); await shot(`ui-${topic}-${size}`); }
    const locations = () => run(`Array.from(document.querySelectorAll('.storey-list')).map(f => f.firstChild.textContent+':'+Array.from(f.querySelectorAll('[data-open^="vacuum."]')).map(b=>b.dataset.open)).join()`);
    expect("robots appear under their floors", await locations(), "Main:vacuum.main_floor_matic,Second:vacuum.second_floor_matic");
  }
  // Chromium sometimes stops forwarding touch events after touchCancel, even across navigation.
  await start(951, 649);
  const [x, y] = await pin("Living Room"), [otherX, otherY] = await pin("Main Bedroom");
  await send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x, y, id: 1 }, { x: otherX, y: otherY, id: 2 }] });
  await touch("touchEnd");
  await touch("touchStart", x, y);
  await send("Input.dispatchTouchEvent", { type: "touchCancel", touchPoints: [] });
  await sleep(600);
  expect("overlapping and cancelled touches leave no tap or hold", await run(`JSON.stringify([atlas.lit("living_room"), atlas.lit("main_bedroom"), document.querySelector("#sheet").hidden, document.querySelectorAll(".held").length])`), "[true,true,true,0]");
  expect("no errors", JSON.stringify([...new Set(logs)]), "[]");
};
