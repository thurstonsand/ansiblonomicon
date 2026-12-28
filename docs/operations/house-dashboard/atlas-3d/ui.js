// The interface laid over the house with ?ui: a light switch in each room and a bar that opens a sheet on any subject. What stands on the house is pinned to its place there, is chosen only once the view rests, and fades rather than moves.
import { gather } from "./controls/cards.js";
import { lighting } from "./controls/light.js";
import { svg } from "./icons.js";
import "./ui.css";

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
  const short = (id) => rooms[id].name.replace(/^(Main|Second) Floor /, "");

  // ---- what there is to know, by subject. Every state the old tags showed is in one of these.
  const kind = (id) => id.split(".")[0], device = (id) => anchors.find((a) => a.key === id), of = (...kinds) => anchors.filter((a) => a.device && kinds.includes(kind(a.key))).map((a) => a.key), home = (id) => rooms[device(id).room]?.name;
  const SAYS = { locked: "Locked", unlocked: "Unlocked", closed: "Closed", open: "Open", opening: "Opening", closing: "Closing", docked: "Docked", cleaning: "Cleaning", playing: "Playing", idle: "Off", off: "Off", on: "On", clear: "Nobody there", person: "Someone is there", package: "Package waiting", complete: "Charged", charging: "Charging", disconnected: "Unplugged" };
  const says = (id) => { const s = states[id], n = app.active.get(id); return kind(id) === "climate" ? `${s.current_temperature}°${s.action === "idle" ? "" : `, ${n?.text.toLowerCase() ?? s.action}`}` : n?.alert ? n.text.replace(/^.* (\w+)$/, (_, w) => w[0].toUpperCase() + w.slice(1)) : (SAYS[s.state] ?? s.state); };
  const lit = () => Object.keys(rooms).filter(app.lit), alerts = () => [...app.active.values()].filter((n) => n.alert);
  const some = (list) => list.map((id) => app.active.get(id)).filter(Boolean);
  const TOPICS = {
    lights: { name: "Lights", icon: BULB, value: () => (lit().length ? `${lit().length} rooms on` : "All off"), shows: (a) => !a.device && !a.storey && rooms[a.room].lights.length },
    climate: { name: "Climate", icon: svg("heat"), value: () => { const t = of("climate").map((id) => states[id].current_temperature); return [...new Set([Math.min(...t), Math.max(...t)])].join("–") + "°"; }, shows: (a) => kind(a.key) === "climate" },
    doors: { name: "Doors", icon: svg("locked"), value: () => { const n = alerts().length; return n ? `${n} open` : "Secure"; }, shows: (a) => ["lock", "cover", "camera"].includes(kind(a.key)) },
    devices: { name: "Devices", icon: svg("media"), value: () => { const n = some(of("media_player", "vacuum", "switch", "sensor")).length; return n ? `${n} running` : "All idle"; }, shows: (a) => ["media_player", "vacuum", "switch", "sensor"].includes(kind(a.key)) },
  };
  const ICONS = { lock: (s) => (s.state === "locked" ? "locked" : "unlocked"), cover: () => "cover", camera: () => "camera", media_player: () => "media", vacuum: () => "robot", switch: () => "switch", sensor: () => "charge", climate: () => "heat" };

  // ---- the sheet, opened by whichever button asks for it. Lights come as rooms side by side: the lit ones with their lamps, the dark ones as one short line.
  const rowsOf = (key) => anchors.filter((a) => a.device && TOPICS[key].shows(a)).map(({ key: id, room }) => { const k = kind(id), n = app.active.get(id); return { id, name: k === "climate" ? home(id) : k === "cover" ? "Garage door" : states[id].name, say: says(id), icon: svg(ICONS[k](states[id])), on: !!n, alert: !!n?.alert, open: () => (k === "camera" || !rooms[room] ? app.tapDevice(id) : app.openRoom(room)), flip: ["lock", "cover", "switch", "media_player", "vacuum"].includes(k) && (() => app.tapDevice(id)) }; }).sort((a, b) => b.alert - a.alert || b.on - a.on);
  const VERB = { lock: (s) => (s === "locked" ? "Unlock" : "Lock"), cover: (s) => (s === "closed" ? "Open" : s.endsWith("ing") ? "Stop" : "Close"), switch: (s) => (s === "on" ? "Turn off" : "Turn on"), media_player: (s) => (s === "playing" ? "Pause" : "Play"), vacuum: (s) => (s === "cleaning" ? "Dock" : "Clean") };
  const list = (key) => `<ul>${rowsOf(key).map((r) => `<li class="${r.on ? "on" : ""} ${r.alert ? "alert" : ""}"><button class="pane" data-open="${r.id}"><i></i>${r.icon}<span>${r.name}<small>${r.say}</small></span></button>${r.flip ? `<button class="pane flip" data-flip="${r.id}">${VERB[kind(r.id)](states[r.id].state)}</button>` : ""}</li>`).join("")}</ul>`;
  // a lit room stays where it is when its last lamp goes off, until the sheet is opened again
  let bright = [], columns = [], laid = "", drawnSheet, controls;
  /** Each goes in the shortest column and keeps its place, so turning a room on moves none of the others. */
  function deal(id) { bright.push(id); const tall = (c) => c.reduce((sum, one) => sum + 1.4 + app.lamps(one).length, 0); columns.reduce((a, b) => (tall(b) < tall(a) ? b : a)).push(id); }
  const lampsOf = (id) => app.lamps(id).map((l) => ({ ...l, name: l.name.replace(rooms[id].name, "").replace(/^ *(.)/, (_, c) => c.toUpperCase()) || "Light" }));
  function lights(dark) {
    const card = (id) => `<section data-of="${id}"><header><button data-room="${id}">${short(id)}</button><button class="pane" data-all="${id}" aria-label="${short(id)} lights">${svg("power")}</button></header></section>`;
    return `<div class="rooms">${columns.map((c) => `<div>${c.map(card).join("")}</div>`).join("")}</div>${dark.length ? `<h3>${bright.length ? "Off" : "All off"}</h3><div class="dark">${dark.map((id) => `<button class="pane" data-all="${id}">${short(id)}</button>`).join("")}</div>` : ""}`;
  }
  /** Lays the sheet out again only when what is on it changed; lamps otherwise move to their new state where they are. */
  function fill() {
    if (!topic) return;
    sheet.dataset.of = topic;
    if (!columns.length) columns = Array.from({ length: Math.max(1, Math.floor((sheet.clientWidth - 16) / 172)) }, () => []);
    if (topic === "lights") for (const id of Object.keys(rooms)) if (app.lit(id) && !bright.includes(id)) deal(id);
    const dark = Object.keys(rooms).filter((id) => rooms[id].lights.length && !bright.includes(id)), html = topic === "lights" ? lights(dark) : list(topic), top = sheet.scrollTop;
    if (`${topic}${html}` !== laid) {
      laid = `${topic}${html}`;
      sheet.innerHTML = `<header><h2>${TOPICS[topic].name}</h2><button class="shut" aria-label="Close">${svg("close")}</button></header><div data-controls="cards">${html}</div>`;
      const host = sheet.lastChild, panes = [...host.querySelectorAll(".pane")];
      drawnSheet = topic === "lights" ? columns.flat() : undefined;
      if (drawnSheet) controls = gather(host, drawnSheet.map((id) => ({ el: host.querySelector(`[data-of="${id}"]`), items: lampsOf(id) })), panes, app.act);
      else {
        const light = lighting(host);
        controls = { light, tint() {}, update() {} };
        for (const pane of panes) {
          const home = light.glass(pane), lamp = pane.querySelector("i"), rgb = pane.closest(".alert") ? [255, 92, 70] : [255, 190, 110];
          if (pane.closest(".on") && lamp) light.source(() => { const { x, y } = light.place(pane); return [{ x: x + lamp.offsetLeft + lamp.offsetWidth / 2, y: y + lamp.offsetTop + lamp.offsetHeight / 2, w: lamp.offsetWidth / 2, h: lamp.offsetHeight / 2, rgb, power: 1.2, lift: 20, home }]; });
        }
      }
      sheet.scrollTop = top;
      const row = (id) => rowsOf(topic).find((r) => r.id === id), each = (what, then) => { for (const b of sheet.querySelectorAll(`[data-${what}]`)) b.onclick = () => then(b.dataset[what]); };
      sheet.querySelector(".shut").onclick = () => show();
      each("open", (id) => { const { open } = row(id); show(); open(); });
      each("flip", (id) => row(id).flip());
      each("room", (id) => { show(); app.openRoom(id); });
      each("all", (id) => app.toggleRoom(id));
    } else if (drawnSheet) controls.update(drawnSheet.map(lampsOf));
    if (drawnSheet) for (const id of drawnSheet) { const on = app.lit(id), el = sheet.querySelector(`[data-of="${id}"]`); el.classList.toggle("lit", on); el.querySelector("[data-all]").setAttribute("aria-pressed", on); }
  }
  function show(next) { topic = next === topic ? undefined : next; bright = []; columns = []; laid = ""; sheet.hidden = !topic; floorsOpen = false; if (!topic) { sheet.replaceChildren(); controls = undefined; app.relight(); } fill(); draw(); rethink(); }
  addEventListener("pointerdown", (e) => { if (!e.target.closest("#sheet, #bar") && (topic || floorsOpen)) show(); }, { capture: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape") show(); });

  // ---- the bar: every subject has a button that never moves, says how things stand and opens its sheet. While the sheet is open the house shows that subject, and otherwise its light switches.
  const floorButton = () => `<div class="floors"${floorsOpen ? " data-open" : ""}>${Object.entries(FLOORS).map(([id, name]) => `<button data-floor="${id}" aria-current="${app.view === id}">${layers(id)}${name}</button>`).join("")}</div><button class="floor" aria-expanded="${floorsOpen}" aria-label="Floor: ${FLOORS[app.view]}">${layers(app.view)}<span>${FLOORS[app.view]}</span></button>`;
  const pins = (a) => TOPICS[topic ?? "lights"].shows(a);
  let drawn = "";
  function draw() {
    const html = `${floorButton()}<div class="body">${Object.entries(TOPICS).map(([k, { icon, name, value }]) => `<button data-topic="${k}" class="topic ${k === "doors" && alerts().length ? "alert" : ""} ${k === "lights" && lit().length ? "on" : ""}" aria-expanded="${topic === k}">${icon}<span>${name}<small>${value()}</small></span></button>`).join("")}</div>`;
    if (html === drawn) return;
    drawn = html; bar.innerHTML = html;
    bar.querySelector(".floor").onclick = () => { floorsOpen = !floorsOpen; topic = undefined; sheet.hidden = true; draw(); };
    for (const b of bar.querySelectorAll("[data-floor]")) b.onclick = () => { floorsOpen = false; app.setView(b.dataset.floor); };
    for (const b of bar.querySelectorAll("[data-topic]")) b.onclick = () => show(b.dataset.topic);
  }

  // ---- what stands on the house
  const named = new Map(anchors.filter((a) => !a.storey).map((a) => [a.el, a.device ? (kind(a.key) === "climate" ? `${home(a.key)} thermostat` : kind(a.key) === "cover" ? "Garage door" : states[a.key].name) : short(a.key)]));
  let quiet, touch;
  /** Says what a button is, beside it and clear of a finger on it. */
  function name(el, far) {
    clearTimeout(quiet);
    if (peek.textContent !== named.get(el)) peek.textContent = named.get(el);
    const b = el.getBoundingClientRect(), s = stage.getBoundingClientRect(), w = peek.offsetWidth, h = peek.offsetHeight, above = b.top - s.top - h - far, x = Math.min(s.width - w - 8, Math.max(8, (b.left + b.right - w) / 2 - s.left));
    peek.style.transform = `translate(${x.toFixed(1)}px,${(above > 8 ? above : b.bottom - s.top + far).toFixed(1)}px)`;
    peek.classList.add("show");
  }
  const hush = (after = 0) => { clearTimeout(quiet); quiet = setTimeout(() => peek.classList.remove("show"), after); }, under = (x, y) => { const el = document.elementFromPoint(x, y)?.closest(".tag"); return named.has(el) ? el : undefined; };
  // A finger gets the name the moment it lands. Lifting it right away presses the button; after a pause, or once it has slid off, it only looks, and names whatever it passes over.
  tags.addEventListener("pointerdown", (e) => {
    const el = under(e.clientX, e.clientY);
    if (e.pointerType === "mouse" || !el) return;
    tags.setPointerCapture(e.pointerId);
    touch = { el, at: el, timer: setTimeout(() => { touch.looking = true; peek.classList.add("looking"); }, 350) };
    el.classList.add("held");
    name(el, 26);
  });
  tags.addEventListener("pointermove", (e) => {
    if (!touch) return;
    const el = under(e.clientX, e.clientY);
    if (el === touch.at) return;
    touch.at?.classList.remove("held");
    Object.assign(touch, { at: el, looking: true });
    if (el) { el.classList.add("held"); name(el, 26); } else hush();
  });
  const lift = (e) => {
    if (!touch) return;
    const { el, at, looking, timer } = touch;
    clearTimeout(timer);
    at?.classList.remove("held");
    peek.classList.remove("looking");
    touch = undefined;
    hush(looking ? 0 : 1100);
    if (e.type === "pointerup" && !looking) (el.querySelector("i") ?? el).click();
  };
  for (const type of ["pointerup", "pointercancel"]) tags.addEventListener(type, lift);
  // the browser's own click after a touch would press it a second time, or press what was only looked at
  tags.addEventListener("click", (e) => { if (e.isTrusted && e.pointerType !== "mouse" && e.detail) e.stopImmediatePropagation(); }, { capture: true });
  tags.addEventListener("contextmenu", (e) => e.preventDefault());
  tags.addEventListener("pointerover", (e) => { const el = e.target.closest(".tag"); if (e.pointerType === "mouse" && named.has(el)) name(el, 8); });
  tags.addEventListener("pointerout", (e) => { if (e.pointerType === "mouse") hush(); });
  let shown = [], was = "", movedAt = 0, stale = true, timer;
  const rethink = () => { stale = true; app.redraw(); }, here = (a) => app.view === a.floor || (app.view === "yard" && a.floor === "main");
  const loud = (a) => app.active.get(a.key)?.alert;
  /** Picks what shows, most important first, leaving out whatever would cover something already there. What shows now is favored, so a small turn changes little. */
  function choose(width, height) {
    const taken = [...stage.querySelectorAll("#top, #bar, #tools, #sheet:not([hidden]), #porch:not([hidden])")].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - 6, r.top - 6, r.right + 6, r.bottom + 6]), kept = new Set(shown.map((s) => s.a)), score = (a) => (loud(a) ? 1e6 : 0) + (kept.has(a) ? 1e3 : 0) + (a.device ? 100 : 0) + (a.area ?? 0) / 1e4;
    shown = [];
    for (const a of anchors.filter((a) => (a.storey ? app.view === "all" : app.room ? loud(a) && a.room === app.room : here(a) || (app.view === "all" && loud(a))) && (a.storey || loud(a) || (!app.room && app.view !== "all" && pins(a)))).sort((m, n) => score(n) - score(m))) {
      const [x, y] = app.project(a, width, height), w = a.el.offsetWidth / 2, h = a.el.offsetHeight / 2;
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
    for (const { a, w, h } of shown) { const [x, y] = app.project(a, width, height); a.el.style.transform = `translate(${(x - w).toFixed(1)}px,${(y - h).toFixed(1)}px)`; }
    document.body.classList.toggle("strayed", app.strayed());
  }
  let ringed = 0;
  /** Gives each lit room's button the color of the light in it. */
  function ring() {
    ringed = performance.now();
    for (const a of anchors) if (!a.device && !a.storey) { const colors = app.lit(a.key) && app.lamps(a.key).find((l) => l.on)?.shows(); if (colors?.length) a.el.style.setProperty("--light", `rgb(${colors[Math.floor(colors.length / 2)].map((v) => Math.round(v * 0.85 + 38))})`); else a.el.style.removeProperty("--light"); }
  }
  return {
    place,
    refresh() {
      stale = true;
      draw(); fill();
      ring();
    },
    tint() { controls?.tint(); if (performance.now() - ringed > 2000) ring(); },
    named: (el) => named.get(el),
  };
}
