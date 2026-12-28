// Two ways to lay the interface over the house, tried with ?ui=dock or lens. Both pin what stands on the house to its place there, decide what shows only once the view rests, and fade rather than move.
import { svg } from "./icons.js";
import "./ui.css";

const FLOORS = { all: "All", second: "Second", main: "Main", basement: "Basement", yard: "Yard" };
const layers = (id) => `<svg viewBox="0 0 24 24">${id === "yard" ? '<path d="M12 21v-8M12 17l3.5-2.5M12 3a5 5 0 0 0-4.6 7A4 4 0 0 0 9 17h6a4 4 0 0 0 1.6-7A5 5 0 0 0 12 3z"/>' : ['M12 3.5l8 4-8 4-8-4z', 'M4 12l8 4 8-4', 'M4 16.5l8 4 8-4'].map((d, i) => `<path${id === "all" || ["second", "main", "basement"][i] === id ? "" : ' class="off"'} d="${d}"/>`).join("")}</svg>`;
const BULB = '<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.7.5 1 1.1 1 1.9V16h5v-.2c0-.8.3-1.4 1-1.9A6 6 0 0 0 12 3z"/></svg>';

/** `app` is the page: its states, its rooms and what can be done to them. */
export function interfaces(app, chosen) {
  const { states, rooms, anchors, stage } = app, make = (tag, id, html = "") => { const el = Object.assign(document.createElement(tag), { id, innerHTML: html }); stage.append(el); return el; };
  document.body.dataset.ui = chosen;
  const bar = make("div", "bar"), sheet = make("aside", "sheet"), tags = document.querySelector("#tags");
  sheet.hidden = true;
  let topic, floorsOpen = false, lens = "lights";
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
  const list = (key) => `<ul>${rowsOf(key).map((r) => `<li class="${r.on ? "on" : ""} ${r.alert ? "alert" : ""}"><button data-open="${r.id}">${r.icon}<span>${r.name}<small>${r.say}</small></span></button>${r.flip ? `<button class="flip" data-flip="${r.id}">${VERB[kind(r.id)](states[r.id].state)}</button>` : ""}</li>`).join("")}</ul>`;
  const hues = (shows) => { const all = shows().map((c) => c.join(" ")); return { "--glow": `rgb(${all.at(-1)})`, "--fill": `linear-gradient(90deg,${[all[0], ...all].map((c) => `rgb(${c}/.42)`).join()})` }; };
  const glow = ({ on, level, dims, shows }) => on ? `style="${Object.entries({ "--at": `${dims === false ? 100 : Math.round((level / 255) * 100)}%`, ...hues(shows) }).map((p) => p.join(":")).join(";")}"` : "";
  // a lit room stays where it is when its last lamp goes off, until the sheet is opened again
  let bright = [], columns = [];
  /** Each goes in the shortest column and keeps its place, so turning a room on moves none of the others. */
  function deal(id) { bright.push(id); const tall = (c) => c.reduce((sum, one) => sum + 1.6 + app.lamps(one).length, 0); columns.reduce((a, b) => (tall(b) < tall(a) ? b : a)).push(id); }
  function lights() {
    const all = Object.keys(rooms).filter((id) => rooms[id].lights.length), dark = all.filter((id) => !bright.includes(id));
    const card = (id) => `<section class="${app.lit(id) ? "on" : ""}"><header><button data-room="${id}">${short(id)}</button><button class="flip" data-all="${id}" aria-pressed="${app.lit(id)}" aria-label="${short(id)} lights">${svg("power")}</button></header><div>${app.lamps(id).map((l) => `<button class="lamp" data-lamp="${l.id}" data-in="${id}" aria-pressed="${l.on}" ${glow(l)}><span>${l.name.replace(rooms[id].name, "").replace(/^ *(.)/, (_, c) => c.toUpperCase()) || "Light"}</span></button>`).join("")}</div></section>`;
    return `${bright.length ? `<div class="cards">${columns.map((c) => `<div>${c.map(card).join("")}</div>`).join("")}</div>` : ""}${dark.length ? `<h3>${bright.length ? "Off" : "All off"}</h3><div class="dark">${dark.map((id) => `<button data-all="${id}">${short(id)}</button>`).join("")}</div>` : ""}`;
  }
  function fill() {
    if (!topic) return;
    const top = sheet.scrollTop;
    sheet.dataset.of = topic;
    if (!columns.length) columns = Array.from({ length: Math.max(1, Math.floor((sheet.clientWidth - 16) / 172)) }, () => []);
    for (const id of Object.keys(rooms)) if (topic === "lights" && app.lit(id) && !bright.includes(id)) deal(id);
    sheet.innerHTML = `<header><h2>${TOPICS[topic].name}</h2><button class="shut" aria-label="Close">${svg("close")}</button></header>${topic === "lights" ? lights() : list(topic)}`;
    sheet.scrollTop = top;
    const row = (id) => rowsOf(topic).find((r) => r.id === id), each = (what, then) => { for (const b of sheet.querySelectorAll(`[data-${what}]`)) b.onclick = () => then(b.dataset[what], b); };
    sheet.querySelector(".shut").onclick = () => show();
    each("open", (id) => { const { open } = row(id); show(); open(); });
    each("flip", (id) => row(id).flip());
    each("room", (id) => { show(); app.openRoom(id); });
    each("all", (id) => app.toggleRoom(id));
    for (const b of sheet.querySelectorAll(".lamp")) dimmer(b);
  }
  /** A lamp is its own slider: a tap turns it on or off, a sideways drag sets how bright it is. */
  function dimmer(b) {
    const { lamp: id, in: room } = b.dataset, { dims } = app.lamps(room).find((l) => l.id === id);
    let from;
    b.onpointerdown = (e) => { from = { x: e.clientX, at: parseFloat(b.style.getPropertyValue("--at")) || 0, level: undefined }; b.setPointerCapture(e.pointerId); };
    b.onpointermove = (e) => {
      if (!from || dims === false || (from.level === undefined && Math.abs(e.clientX - from.x) < 8)) return;
      const at = Math.min(100, Math.max(1, from.at + ((e.clientX - from.x) / b.offsetWidth) * 100));
      from.level = Math.round(at * 2.55); app.act.dim(id, from.level);
      const { shows } = app.lamps(room).find((l) => l.id === id);
      for (const [key, value] of Object.entries({ "--at": `${at}%`, ...hues(shows) })) b.style.setProperty(key, value); b.setAttribute("aria-pressed", true);
    };
    b.onpointercancel = () => { from = undefined; fill(); };
    b.onpointerup = () => { const set = from?.level !== undefined; from = undefined; if (set) { b.dataset.set = ""; app.act.commit(id); } };
    b.onclick = () => { if (b.dataset.set === undefined) app.act.toggle(id); };
  }
  function show(next) { topic = next === topic ? undefined : next; bright = []; columns = []; sheet.hidden = !topic; floorsOpen = false; fill(); draw(); }
  addEventListener("pointerdown", (e) => { if (!e.target.closest("#sheet, #bar") && (topic || floorsOpen)) show(); }, { capture: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape") show(); });

  // ---- the bar: every subject has a button that never moves and says how things stand. In Dock it opens the subject's sheet, in Lens it puts the subject's buttons on the house.
  const floorButton = () => `<div class="floors"${floorsOpen ? " data-open" : ""}>${Object.entries(FLOORS).map(([id, name]) => `<button data-floor="${id}" aria-current="${app.view === id}">${layers(id)}${name}</button>`).join("")}</div><button class="floor" aria-expanded="${floorsOpen}" aria-label="Floor: ${FLOORS[app.view]}">${layers(app.view)}<span>${FLOORS[app.view]}</span></button>`;
  const pins = (a) => chosen === "lens" && lens && !a.storey && TOPICS[lens].shows(a);
  let drawn = "";
  function draw() {
    const html = `${floorButton()}<div class="body">${Object.entries(TOPICS).map(([k, { icon, name, value }]) => `<button data-topic="${k}" class="topic ${k === "doors" && alerts().length ? "alert" : ""}" ${chosen === "lens" ? `aria-pressed="${lens === k}"` : `aria-expanded="${topic === k}"`}>${icon}<span>${name}<small>${value()}</small></span></button>`).join("")}</div>`;
    if (html === drawn) return;
    drawn = html; bar.innerHTML = html;
    bar.querySelector(".floor").onclick = () => { floorsOpen = !floorsOpen; topic = undefined; sheet.hidden = true; draw(); };
    for (const b of bar.querySelectorAll("[data-floor]")) b.onclick = () => { floorsOpen = false; app.setView(b.dataset.floor); };
    for (const b of bar.querySelectorAll("[data-topic]")) b.onclick = () => { if (chosen !== "lens") return show(b.dataset.topic); lens = lens === b.dataset.topic ? undefined : b.dataset.topic; rethink(); draw(); };
  }

  // ---- what stands on the house
  for (const a of anchors.filter((a) => !a.storey)) {
    let quiet;
    a.el.dataset.name = a.device ? (kind(a.key) === "climate" ? `${home(a.key)} thermostat` : kind(a.key) === "cover" ? "Garage door" : states[a.key].name) : short(a.key);
    a.el.addEventListener("click", () => { a.el.classList.add("said"); clearTimeout(quiet); quiet = setTimeout(() => a.el.classList.remove("said"), 1600); });
  }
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
  return { place, refresh() { stale = true; draw(); fill(); } };
}
/** For trying them side by side: a row of buttons that switches between them. */
export function chooser(chosen, link) {
  const row = Object.assign(document.createElement("div"), { id: "chooser", innerHTML: [["", "Now"], ["dock", "Dock"], ["lens", "Lens"]].map(([k, n]) => `<a href="${link(k)}"${k === chosen ? ' aria-current="true"' : ""}>${n}</a>`).join("") });
  document.querySelector("#stage").append(row);
}
