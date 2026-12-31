// The interface laid over the house with ?ui: a light switch in each room and a bar that opens a sheet on any subject. What stands on the house is pinned to its place there, is chosen only once the view rests, and fades rather than moves.
import { gather } from "./controls/cards.js";
import { indicator, lighting } from "./controls/light.js";
import { svg } from "./icons.js";
import { consume, single } from "./pointers.js";
import "./ui.css";

const HOLD = 450;
const text = (value) => String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const FLOORS = { all: "All", second: "Second", main: "Main", basement: "Basement", yard: "Yard" };
const layers = (id) => `<svg viewBox="0 0 24 24">${id === "yard" ? '<path d="M12 21v-8M12 17l3.5-2.5M12 3a5 5 0 0 0-4.6 7A4 4 0 0 0 9 17h6a4 4 0 0 0 1.6-7A5 5 0 0 0 12 3z"/>' : ['M12 3.5l8 4-8 4-8-4z', 'M4 12l8 4 8-4', 'M4 16.5l8 4 8-4'].map((d, i) => `<path${id === "all" || ["second", "main", "basement"][i] === id ? "" : ' class="off"'} d="${d}"/>`).join("")}</svg>`;
const BULB = '<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.7.5 1 1.1 1 1.9V16h5v-.2c0-.8.3-1.4 1-1.9A6 6 0 0 0 12 3z"/></svg>';

/** `app` is the page: its states, its rooms and what can be done to them. */
export function overlay(app) {
  const { states, rooms, anchors, stage } = app, make = (tag, id, html = "") => { const el = Object.assign(document.createElement(tag), { id, innerHTML: html }); stage.append(el); return el; };
  document.body.dataset.ui = "";
  const bar = make("div", "bar"), sheet = make("aside", "sheet"), peek = make("div", "peek"), tags = document.querySelector("#tags");
  sheet.hidden = true;
  let topic, floorsOpen = false;
  const short = (id) => rooms[id].lightName ?? rooms[id].name.replace(/^(Main|Second) Floor /, "");

  // ---- what there is to know, by subject. Every state the old tags showed is in one of these.
  const kind = (id) => id.split(".")[0], device = (id) => anchors.find((a) => a.key === id), of = (...kinds) => anchors.filter((a) => a.device && kinds.includes(kind(a.key))).map((a) => a.key), home = (id) => rooms[device(id).room]?.name;
  const SAYS = { locked: "Locked", unlocked: "Unlocked", closed: "Closed", open: "Open", opening: "Opening", closing: "Closing", docked: "Docked", cleaning: "Cleaning", playing: "Playing", idle: "Off", off: "Off", on: "On", clear: "Nobody there", person: "Someone is there", package: "Package waiting", complete: "Charged", charging: "Charging", disconnected: "Unplugged" };
  const says = (id) => { const s = states[id], n = app.active.get(id); return kind(id) === "climate" ? `${s.current_temperature}°${s.action === "idle" ? "" : `, ${n?.text.toLowerCase() ?? s.action}`}` : n?.alert ? n.text.replace(/^.* (\w+)$/, (_, w) => w[0].toUpperCase() + w.slice(1)) : (SAYS[s.state] ?? s.state); };
  const lit = () => Object.keys(rooms).filter(app.lit), alerts = () => [...app.active.values()].filter((n) => n.alert);
  const some = (list) => list.map((id) => app.active.get(id)).filter(Boolean);
  const incomplete = (ids) => app.ha && (!ids.length || ids.some((id) => !app.ha.available(id)));
  const TOPICS = {
    lights: { name: "Lights", icon: BULB, value: () => {
      const n = lit().length;
      return n ? `${n} rooms on` : incomplete(Object.values(rooms).flatMap((r) => r.lights)) ? "Unknown" : "All off";
    }, shows: (a) => !a.device && !a.storey && rooms[a.room].lights.length },
    climate: { name: "Climate", icon: svg("heat"), value: () => { const t = of("climate").filter((id) => !app.ha || app.ha.available(id)).map((id) => states[id].current_temperature).filter(Number.isFinite); return t.length ? [...new Set([Math.min(...t), Math.max(...t)])].join("–") + "°" : "Unavailable"; }, shows: (a) => kind(a.key) === "climate" },
    doors: { name: "Doors", icon: svg("locked"), value: () => {
      const ids = of("lock", "cover");
      if (incomplete([...ids, "binary_sensor.front_door_contact", "binary_sensor.basement_door_contact"])) return "Unknown";
      const n = ids.filter((id) => app.active.has(id)).length;
      return n ? `${n} open` : "Secure";
    }, shows: (a) => ["lock", "cover", "camera"].includes(kind(a.key)) },
    devices: { name: "Devices", icon: svg("media"), value: () => {
      const ids = of("media_player", "vacuum", "switch", "sensor"), n = some(ids).length;
      return n ? `${n} running` : incomplete(ids) ? "Unknown" : "All idle";
    }, shows: (a) => ["media_player", "vacuum", "switch", "sensor"].includes(kind(a.key)) },
  };
  const ICONS = { lock: (s) => (s.state === "locked" ? "locked" : "unlocked"), cover: () => "cover", camera: () => "camera", media_player: () => "media", vacuum: () => "robot", switch: () => "switch", sensor: () => "charge", climate: () => "heat" };

  // ---- the sheet, opened by whichever button asks for it. Lights come as rooms side by side: the lit ones with their lamps, the dark ones as one short line.
  const rowsOf = (key) => anchors.filter((a) => a.device && TOPICS[key].shows(a)).map(({ key: id, room }) => {
    const k = kind(id), n = app.active.get(id), ready = !app.ha || app.ha.available(id);
    const open = () => {
      if (k === "camera" || k === "vacuum") return app.tapDevice(id);
      if (app.ha && (!ready || k !== "climate")) return app.more(id);
      app.openRoom(room);
    };
    const canFlip = ready && VERB[k] && (k !== "lock" || ["locked", "unlocked"].includes(states[id].state));
    return { id, room, name: k === "climate" ? home(id) : k === "cover" ? "Garage door" : states[id].name, say: ready ? text(says(id)) : "Unavailable", icon: svg(ICONS[k](states[id])), on: !!n, alert: !!n?.alert, open, flip: canFlip && (() => app.tapDevice(id)) };
  }).sort((a, b) => b.alert - a.alert || b.on - a.on);
  const VERB = { lock: (s) => (s === "locked" ? "Unlock" : "Lock"), cover: (s) => (s === "closed" ? "Open" : s.endsWith("ing") ? "Stop" : "Close"), switch: (s) => (s === "on" ? "Turn off" : "Turn on"), media_player: (s) => (s === "playing" ? "Pause" : "Play") };
  function command(r, sheetRow = false) {
    if (!r.flip) return "";
    const verb = VERB[kind(r.id)](states[r.id].state), room = rooms[r.room]?.name;
    const label = `${verb} ${r.name}${room && !r.name.includes(room) ? ` in ${room}` : ""}`;
    return `<button ${sheetRow ? 'class="pane flip" data-flip' : 'data-command'}="${r.id}" aria-label="${text(label).replaceAll('"', '&quot;')}">${verb}</button>`;
  }
  const list = (key) => `<ul>${rowsOf(key).map((r) => `<li class="${r.on ? "on" : ""} ${r.alert ? "alert" : ""}"><button class="pane" data-open="${r.id}"><i></i>${r.icon}<span>${text(r.name)}<small>${r.say}</small></span></button>${command(r, true)}</li>`).join("")}</ul>`;
  // Lights come as rooms, always in the same places. A tap turns one on in its usual scene for the hour, or off; one with several scenes shows them; holding one opens its lamps.
  const BRIEF = { screened_porch: "Porch", breakfast_nook: "Nook", thurston_office: "Office", main_bedroom: "Bedroom", main_floor_w_i_c: "Closet" }, brief = (id) => BRIEF[id] ?? short(id);
  let within, laid = "", controls, wait;
  const chip = (id, { key, name, swatch, tint }) => `<button class="pane" data-scene="${key}" data-in="${id}" aria-label="${text(`${name} in ${short(id)}`).replaceAll('"', '&quot;')}"><i style="background:${swatch};--tint:${tint}"></i>${text(name)}</button>`;
  const homes = () => Object.keys(rooms).filter((id) => rooms[id].lights.length).map((id) => ({ id, many: app.offers(id).scenes.length > 1 })).sort((a, b) => b.many - a.many);
  const lights = () => `<div class="homes">${homes().map(({ id, many }) => `<section data-of="${id}"${many ? ' class="many"' : ""}><button class="pane home" data-home="${id}"><i></i><span>${brief(id)}<small></small></span></button>${many ? `<div>${app.offers(id).scenes.map((s) => chip(id, s)).join("")}</div>` : ""}</section>`).join("")}</div>`;
  const lampsOf = (id) => app.lamps(id).map((l) => ({ ...l, name: l.name.replace(rooms[id].name, "").replace(/^ *(.)/, (_, c) => c.toUpperCase()) || "Light" }));
  const activeScene = (id) => app.lit(id) && app.offers(id).scenes.find((s) => s.on)?.name;
  const state = (id) => activeScene(id) || (app.lit(id) ? "On" : incomplete(rooms[id].lights) ? "Unavailable" : "Off");
  const hue = (id) => { const colors = app.lamps(id).find((l) => l.on)?.shows(); return colors?.length ? colors[Math.floor(colors.length / 2)] : [255, 190, 110]; };
  const inside = (id) => `<div class="within">${app.offers(id).scenes.map((s) => chip(id, s)).join("")}<button class="pane" data-room="${id}">Go to room</button></div>`;
  /** Lets the small lamp set in each of these panes light the glass while its row is on. */
  function glow(light, panes, color) {
    if (!light) return;
    for (const pane of panes) {
      const home = light.glass(pane), lamp = pane.querySelector("i");
      if (lamp && !pane.dataset.scene) light.source(() => {
        if (!pane.closest(".on")) return [];
        const { x, y } = light.place(pane);
        return [indicator(home, x + lamp.offsetLeft, y + lamp.offsetTop, lamp.offsetWidth, lamp.offsetHeight, color(pane), 1)];
      });
    }
  }
  // A change of state can move a row and change its verb. Follow the control, not its position.
  function rememberFocus(box) {
    const active = document.activeElement;
    if (!box.contains(active)) return;
    const lamp = active.closest("[data-lamp]");
    const selector = lamp ? `[data-lamp="${CSS.escape(lamp.dataset.lamp)}"] :is(input, button)` : Object.entries(active.dataset).map(([key, value]) => `[data-${key}="${CSS.escape(value)}"]`).join("") || ".floor";
    const fallback = active.dataset.flip ?? active.dataset.command;
    return () => (box.querySelector(selector) ?? (fallback && box.querySelector(`[data-open="${fallback}"], [data-details="${fallback}"]`)) ?? box.querySelector(".shut"))?.focus({ preventScroll: true });
  }
  /** Lays the sheet out again only when what is on it changed; lights otherwise move to their new state where they are. */
  function fill() {
    if (!topic) return;
    sheet.dataset.of = topic;
    const html = topic !== "lights" ? list(topic) : within ? inside(within) : lights(), top = sheet.scrollTop;
    const items = within && lampsOf(within), layout = `${topic} ${within} ${html} ${JSON.stringify(items && items.map(({ id, name, dims }) => [id, name, dims]))}`;
    if (layout !== laid) {
      laid = layout;
      cancelHold();
      const restore = rememberFocus(sheet);
      sheet.innerHTML = `<header>${within ? `<button class="shut" data-back aria-label="All rooms"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button><h2>${short(within)}<small></small></h2><button class="shut" data-all="${within}" aria-label="${rooms[within].lightName ?? `${short(within)} lights`}">${svg("power")}</button>` : `<h2>${TOPICS[topic].name}</h2>${topic === "lights" ? "<p>Tap to toggle, hold for lamps</p>" : ""}<button class="shut" data-shut aria-label="Close">${svg("close")}</button>`}</header><div data-controls="cards">${html}</div>`;
      const host = sheet.lastChild, panes = [...host.querySelectorAll(".pane")];
      if (within) {
        controls = gather(host, items, app.act);
        host.querySelectorAll(".row").forEach((el, i) => { el.dataset.lamp = items[i].id; });
      }
      else { const light = lighting(host); controls = { light, tint() { if (topic === "lights") hues(); } }; }
      glow(controls.light, panes, (pane) => (pane.dataset.home ? hue(pane.dataset.home) : pane.closest(".alert") ? [255, 92, 70] : [255, 190, 110]));
      sheet.scrollTop = top;
      const row = (id) => rowsOf(topic).find((r) => r.id === id), each = (what, then) => { for (const b of sheet.querySelectorAll(`[data-${what}]`)) b.onclick = () => then(b.dataset[what], b); };
      each("shut", () => show());
      each("back", () => { const id = within; within = undefined; fill(); sheet.querySelector(`[data-home="${id}"]`)?.focus(); });
      each("open", (id) => { const { open } = row(id); show(); open(); });
      each("flip", (id) => row(id).flip());
      each("room", (id) => { show(); app.openRoom(id); });
      each("all", (id) => app.toggleRoom(id));
      each("home", (id) => app.toggleRoom(id));
      each("scene", (key, b) => app.act.scene(key, b.dataset.in));
      restore?.();
    } else if (within) controls.update(items);
    if (topic !== "lights") return;
    for (const b of sheet.querySelectorAll("[data-scene]")) b.setAttribute("aria-pressed", app.offers(b.dataset.in).scenes.find((s) => s.key === b.dataset.scene).on);
    for (const el of sheet.querySelectorAll("[data-of]")) { const id = el.dataset.of; el.classList.toggle("on", app.lit(id)); el.querySelector(".home").setAttribute("aria-pressed", app.lit(id)); el.querySelector("small").textContent = state(id); }
    if (within) { sheet.querySelector("h2 small").textContent = state(within); sheet.querySelector("[data-all]").setAttribute("aria-pressed", app.lit(within)); } else hues();
  }
  let huedAt = 0;
  function hues() {
    if (within || (controls && performance.now() - huedAt < 400)) return;
    huedAt = performance.now();
    for (const el of sheet.querySelectorAll("[data-of].on")) el.style.setProperty("--glow", `rgb(${hue(el.dataset.of).map(Math.round)})`);
    controls?.light?.shine();
  }
  let opener;
  function show(next, room, anchor) {
    cancelHold();
    const previous = topic, floor = floorsOpen;
    topic = room || next !== topic ? next : undefined;
    within = room; laid = ""; sheet.hidden = !topic; floorsOpen = false;
    if (!topic) { sheet.replaceChildren(); controls = undefined; app.relight(); }
    fill(); draw(); rethink();
    if (topic) { opener = anchor; sheet.querySelector(".shut").focus(); }
    else if (previous) (opener ?? bar.querySelector(`[data-topic="${previous}"]`)).focus();
    else if (floor) bar.querySelector(".floor").focus();
  }
  // holding a room on the sheet opens its lamps; so does a right click, or the keyboard's menu key
  function cancelHold() { clearTimeout(wait?.timer); wait = undefined; }
  function lamps(el) {
    cancelHold();
    within = el.dataset.home;
    fill();
    sheet.querySelector("[data-back]").focus();
  }
  sheet.addEventListener("pointerdown", (e) => {
    const el = e.target.closest("[data-home]");
    if (!el || !single(e) || e.button) return;
    const timer = setTimeout(() => {
      // Replacing the sheet can put another button under the releasing finger.
      consume(e.pointerId);
      lamps(el);
    }, HOLD);
    wait = { id: e.pointerId, x: e.clientX, y: e.clientY, timer };
  });
  sheet.addEventListener("pointermove", (e) => { if (wait?.id === e.pointerId && Math.hypot(e.clientX - wait.x, e.clientY - wait.y) > 8) cancelHold(); });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) addEventListener(type, (e) => { if (wait?.id === e.pointerId) cancelHold(); });
  sheet.addEventListener("contextmenu", (e) => { const el = e.target.closest("[data-home]"); e.preventDefault(); if (el && e.pointerType !== "touch") lamps(el); });
  addEventListener("pointerdown", (e) => {
    cancelHold();
    if (touch) lift();
    if (!single(e)) return;
    if (!e.target.closest("#sheet, #bar") && (topic || floorsOpen)) show();
  }, { capture: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape" && (topic || floorsOpen)) { e.stopImmediatePropagation(); show(); } });

  // ---- the bar: every subject has a button that never moves, says how things stand and opens its sheet. While the sheet is open the house shows that subject, and otherwise its light switches.
  const floorButton = () => `<div class="floors"${floorsOpen ? " data-open" : ""}>${Object.entries(FLOORS).map(([id, name]) => `<button data-floor="${id}" aria-current="${app.view === id}">${layers(id)}${name}</button>`).join("")}</div><button class="floor" aria-expanded="${floorsOpen}" aria-label="Floor: ${FLOORS[app.view]}">${layers(app.view)}<span>${FLOORS[app.view]}</span></button>`;
  const pins = (a) => TOPICS[topic ?? "lights"].shows(a);
  let drawn = "";
  function draw() {
    const html = `${floorButton()}<div class="body">${Object.entries(TOPICS).map(([k, { icon, name, value }]) => `<button data-topic="${k}" class="topic ${k === "doors" && alerts().length ? "alert" : ""} ${k === "lights" && lit().length ? "on" : ""}" aria-expanded="${topic === k}">${icon}<span>${name}<small>${value()}</small></span></button>`).join("")}</div>`;
    if (html === drawn) return;
    const restore = rememberFocus(bar);
    drawn = html; bar.innerHTML = html;
    restore?.();
    bar.querySelector(".floor").onclick = () => { floorsOpen = !floorsOpen; topic = undefined; sheet.hidden = true; draw(); bar.querySelector(floorsOpen ? '[data-floor][aria-current="true"]' : '.floor').focus(); };
    for (const b of bar.querySelectorAll("[data-floor]")) b.onclick = () => { floorsOpen = false; app.setView(b.dataset.floor); bar.querySelector(".floor").focus(); };
    for (const b of bar.querySelectorAll("[data-topic]")) b.onclick = () => show(b.dataset.topic);
  }

  // ---- what stands on the house
  const named = new Map(anchors.filter((a) => !a.storey).map((a) => [a.el, a.device ? (kind(a.key) === "climate" ? `${home(a.key)} thermostat` : kind(a.key) === "cover" ? "Garage door" : states[a.key].name) : short(a.key)]));
  const homeOf = (el) => anchors.find((a) => a.el === el && !a.storey && !a.device && rooms[a.key].lights.length)?.key;
  const saying = (el) => {
    const id = homeOf(el), scene = id && activeScene(id);
    return `${named.get(el)}${scene ? `<small>${text(scene)}</small>` : ""}`;
  };
  let quiet, touch, told;
  /** Says what a button is, beside it and clear of a finger on it. */
  function name(el, far) {
    clearTimeout(quiet);
    const words = saying(el);
    if (told !== words) peek.innerHTML = told = words;
    const b = el.getBoundingClientRect(), s = stage.getBoundingClientRect(), w = peek.offsetWidth, h = peek.offsetHeight, above = b.top - s.top - h - far, x = Math.min(s.width - w - 8, Math.max(8, (b.left + b.right - w) / 2 - s.left));
    peek.style.transform = `translate(${x.toFixed(1)}px,${(above > 8 ? above : b.bottom - s.top + far).toFixed(1)}px)`;
    peek.classList.add("show");
  }
  const hush = (after = 0) => { clearTimeout(quiet); quiet = setTimeout(() => peek.classList.remove("show"), after); }, under = (x, y) => { const el = document.elementFromPoint(x, y)?.closest(".tag"); return named.has(el) ? el : undefined; };
  // A finger gets the name the moment it lands. Lifting it right away presses the button; resting on a room opens its lamps; once it has slid off, or rested on anything else, it only looks, and names whatever it passes over.
  tags.addEventListener("pointerdown", (e) => {
    if (!single(e) || e.pointerType === "mouse" || e.button) return;
    const el = under(e.clientX, e.clientY);
    if (!el) return;
    tags.setPointerCapture(e.pointerId);
    touch = { id: e.pointerId, el, at: el, timer: setTimeout(() => {
      if (touch.at === el && !touch.looking && details(el)) {
        el.classList.remove("held"); touch = undefined; hush();
      } else { touch.looking = true; peek.classList.add("looking"); }
    }, HOLD) };
    el.classList.add("held");
    name(el, 26);
  });
  tags.addEventListener("pointermove", (e) => {
    if (!touch || touch.id !== e.pointerId) return;
    const el = under(e.clientX, e.clientY);
    if (el === touch.at) return;
    touch.at?.classList.remove("held");
    Object.assign(touch, { at: el, looking: true });
    if (el) { el.classList.add("held"); name(el, 26); } else hush();
  });
  const lift = (e) => {
    if (!touch || (e && touch.id !== e.pointerId)) return;
    const { el, at, looking, timer } = touch;
    clearTimeout(timer);
    at?.classList.remove("held");
    peek.classList.remove("looking");
    touch = undefined;
    const tap = e?.type === "pointerup" && !looking;
    hush(tap ? 1100 : 0);
    if (tap) el.click();
  };
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) tags.addEventListener(type, lift);
  // the browser's own click after a touch would press it a second time, or press what was only looked at
  tags.addEventListener("click", (e) => { if (e.isTrusted && e.pointerType !== "mouse" && e.detail) e.stopImmediatePropagation(); }, { capture: true });
  function details(el) {
    const id = homeOf(el), device = anchors.find((a) => a.el === el && a.device);
    if (id) show("lights", id, el);
    else if (device && app.ha) {
      if (["camera", "vacuum", "climate"].includes(kind(device.key))) app.tapDevice(device.key);
      else app.more(device.key);
    } else return false;
    return true;
  }
  tags.addEventListener("contextmenu", (e) => { e.preventDefault(); if (!touch && e.pointerType !== "touch" && details(e.target.closest(".tag"))) hush(); });
  tags.addEventListener("pointerover", (e) => { const el = e.target.closest(".tag"); if (e.pointerType === "mouse" && named.has(el)) name(el, 8); });
  tags.addEventListener("pointerout", (e) => { if (e.pointerType === "mouse") hush(); });
  let shown = [], was = "", movedAt = 0, stale = true, timer;
  const rethink = () => { stale = true; app.redraw(); }, here = (a) => app.view === a.floor || (app.view === "yard" && a.floor === "main");
  new ResizeObserver(rethink).observe(stage.querySelector("#porch"));
  const loud = (a) => app.active.get(a.key)?.alert || states[a.key]?.parcel;
  /** Picks what shows, most important first, leaving out whatever would cover something already there. What shows now is favored, so a small turn changes little. */
  function choose(width, height) {
    const taken = [...stage.querySelectorAll("#top, #bar, #tools, #sheet:not([hidden]), #porch:not([hidden])")].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - 6, r.top - 6, r.right + 6, r.bottom + 6]), kept = new Set(shown.map((s) => s.a)), score = (a) => (loud(a) ? 1e6 : 0) + (kept.has(a) ? 1e3 : 0) + (a.device ? 100 : 0) + (a.area ?? 0) / 1e4;
    shown = [];
    for (const a of anchors.filter((a) => (a.storey ? app.view === "all" : app.room ? a.also === app.room || (loud(a) && a.room === app.room) : here(a) || (app.view === "all" && loud(a))) && (a.storey || loud(a) || a.also === app.room || (!app.room && app.view !== "all" && pins(a)))).sort((m, n) => score(n) - score(m))) {
      const point = app.project(a, width, height);
      if (!point) continue;
      const [x, y] = point, w = a.el.offsetWidth / 2, h = a.el.offsetHeight / 2;
      if (!(x > w + 4 && x < width - w - 4 && y > h + 4 && y < height - h - 4) || taken.some((t) => x - w < t[2] && x + w > t[0] && y - h < t[3] && y + h > t[1])) continue;
      taken.push([x - w - 4, y - h - 4, x + w + 4, y + h + 4]);
      shown.push({ a, w, h });
    }
    const on = new Set(shown.map((s) => s.a));
    for (const a of anchors) a.el.classList.toggle("show", on.has(a));
    stale = false;
  }
  function place() {
    const { width, height } = app.size(), at = app.eye(), moved = at !== was, now = performance.now(), going = app.flying;
    was = at;
    if (moved) movedAt = now;
    const rests = !going && (app.still || now - movedAt > 140);
    clearTimeout(timer);
    if (!rests) timer = setTimeout(app.redraw, 150);
    tags.classList.toggle("moving", !rests);
    if (rests && (stale || moved || tags.dataset.at !== at)) { choose(width, height); tags.dataset.at = at; }
    for (const { a, w, h } of shown) {
      const point = app.project(a, width, height);
      a.el.classList.toggle("show", !!point);
      if (point) a.el.style.transform = `translate(${(point[0] - w).toFixed(1)}px,${(point[1] - h).toFixed(1)}px)`;
    }
    document.body.classList.toggle("strayed", app.strayed());
  }
  let ringed = 0;
  /** Gives each lit room's button the color of the light in it. */
  function ring() {
    ringed = performance.now();
    for (const a of anchors) if (!a.device && !a.storey) { if (app.lit(a.key)) a.el.style.setProperty("--light", `rgb(${hue(a.key).map((v) => Math.round(v * 0.85 + 38))})`); else a.el.style.removeProperty("--light"); }
  }
  return {
    place,
    focus(panel, room) {
      const rows = [...rowsOf("doors"), ...rowsOf("devices")].filter((r) => r.room === room);
      if (!rows.length) { panel.querySelector(".room-devices")?.remove(); return; }
      panel.querySelector(".empty")?.remove();
      const box = panel.querySelector(".room-devices") ?? document.createElement("div");
      box.className = "room-devices";
      if (!box.isConnected) panel.querySelector("header").after(box);
      rows.sort((a, b) => Number(kind(b.id) === "camera") - Number(kind(a.id) === "camera"));
      const markup = rows.map((r) => `<div><button data-details="${r.id}">${r.icon}<span>${text(r.name)}<small>${r.say}</small></span></button>${command(r)}</div>`).join("");
      if (box.dataset.layout === markup) return;
      const restore = rememberFocus(box);
      box.innerHTML = box.dataset.layout = markup;
      restore?.();
      for (const row of rows) {
        box.querySelector(`[data-details="${row.id}"]`).onclick = row.open;
        if (row.flip) box.querySelector(`[data-command="${row.id}"]`).onclick = row.flip;
      }
    },
    refresh() {
      stale = true;
      draw(); fill();
      ring();
    },
    tint() { controls?.tint(); if (performance.now() - ringed > 2000) ring(); },
    lamps: (id) => show("lights", id),
    named: (el) => named.get(el),
  };
}
