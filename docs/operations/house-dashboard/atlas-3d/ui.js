// Four ways to lay the interface over the house, tried with ?ui=quiet, dock, center or lens. All of them pin what stands on the house to its place there, decide what shows only once the view rests, and fade rather than move.
import { svg } from "./icons.js";
import "./ui.css";

const FLOORS = { all: "All", second: "Second", main: "Main", basement: "Basement", yard: "Yard" };
const layers = (id) => `<svg viewBox="0 0 24 24">${id === "yard" ? '<path d="M12 21v-8M12 17l3.5-2.5M12 3a5 5 0 0 0-4.6 7A4 4 0 0 0 9 17h6a4 4 0 0 0 1.6-7A5 5 0 0 0 12 3z"/>' : ['M12 3.5l8 4-8 4-8-4z', 'M4 12l8 4 8-4', 'M4 16.5l8 4 8-4'].map((d, i) => `<path${id === "all" || ["second", "main", "basement"][i] === id ? "" : ' class="off"'} d="${d}"/>`).join("")}</svg>`;
const BULB = '<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.7.5 1 1.1 1 1.9V16h5v-.2c0-.8.3-1.4 1-1.9A6 6 0 0 0 12 3z"/></svg>', TAGS = '<svg viewBox="0 0 24 24"><path d="M4 5h7l9 9-6.5 6.5L4.5 11.5zM8 9v.01"/></svg>', LIST = '<svg viewBox="0 0 24 24"><path d="M8 6h12M8 12h12M8 18h12M4 6v.01M4 12v.01M4 18v.01"/></svg>';

/** `app` is the page: its states, its rooms and what can be done to them. */
export function interfaces(app, chosen) {
  const { states, rooms, anchors, stage } = app, make = (tag, id, html = "") => { const el = Object.assign(document.createElement(tag), { id, innerHTML: html }); stage.append(el); return el; };
  document.body.dataset.ui = chosen;
  const bar = make("div", "bar"), sheet = make("aside", "sheet"), ring = make("div", "ring"), tags = document.querySelector("#tags");
  sheet.hidden = ring.hidden = true;
  let topic, floorsOpen = false, names = false, lens = "lights", near, message = "";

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

  // ---- the sheet: one list, opened by whichever button asks for it
  const rowsOf = (key) => {
    if (key === "lights") return Object.entries(rooms).filter(([, r]) => r.lights.length).map(([id, r]) => { const n = r.lights.filter((l) => states[l].state === "on").length; return { id, name: r.name.replace(/^(Main|Second) Floor /, ""), say: n ? `${n} of ${r.lights.length} on` : "Off", icon: BULB, on: n > 0, floor: r.floor, open: () => app.openRoom(id), flip: () => app.toggleRoom(id) }; }).sort((a, b) => b.on - a.on || a.name.localeCompare(b.name));
    return anchors.filter((a) => a.device && TOPICS[key].shows(a)).map(({ key: id, room }) => { const k = kind(id), n = app.active.get(id); return { id, name: k === "climate" ? home(id) : k === "cover" ? "Garage door" : states[id].name, say: says(id), icon: svg(ICONS[k](states[id])), on: !!n, alert: !!n?.alert, open: () => (k === "camera" || !rooms[room] ? app.tapDevice(id) : app.openRoom(room)), flip: ["lock", "cover", "switch", "media_player", "vacuum"].includes(k) && (() => app.tapDevice(id)) }; }).sort((a, b) => b.alert - a.alert || b.on - a.on);
  };
  const VERB = { lock: (s) => (s === "locked" ? "Unlock" : "Lock"), cover: (s) => (s === "closed" ? "Open" : s.endsWith("ing") ? "Stop" : "Close"), switch: (s) => (s === "on" ? "Turn off" : "Turn on"), media_player: (s) => (s === "playing" ? "Pause" : "Play"), vacuum: (s) => (s === "cleaning" ? "Dock" : "Clean") };
  function fill() {
    if (!topic) return;
    const top = sheet.scrollTop, keys = topic === "all" ? ["doors", "climate", "devices", "lights"] : [topic];
    sheet.innerHTML = `<header><h2>${topic === "all" ? "House" : TOPICS[topic].name}</h2><button class="shut" aria-label="Close">${svg("close")}</button></header>${keys.map((k) => `${topic === "all" ? `<h3>${TOPICS[k].name}</h3>` : ""}<ul>${rowsOf(k).map((r) => `<li class="${r.on ? "on" : ""} ${r.alert ? "alert" : ""}"><button data-open="${r.id}">${r.icon}<span>${r.name}<small>${r.say}</small></span></button>${r.flip ? `<button class="flip" data-flip="${r.id}" ${k === "lights" ? `aria-label="Turn ${r.name} ${r.on ? "off" : "on"}" aria-pressed="${r.on}">${svg("power")}` : `>${VERB[kind(r.id)](states[r.id].state)}`}</button>` : ""}</li>`).join("")}</ul>`).join("")}`;
    sheet.scrollTop = top;
    const row = (id) => keys.flatMap(rowsOf).find((r) => r.id === id);
    sheet.querySelector(".shut").onclick = () => show();
    for (const b of sheet.querySelectorAll("[data-open]")) b.onclick = () => { const { open } = row(b.dataset.open); show(); open(); };
    for (const b of sheet.querySelectorAll("[data-flip]")) b.onclick = () => row(b.dataset.flip).flip();
  }
  function show(next) { topic = next === topic ? undefined : next; sheet.hidden = !topic; floorsOpen = false; fill(); draw(); }
  addEventListener("pointerdown", (e) => { if (!e.target.closest("#sheet, #bar") && (topic || floorsOpen)) show(); }, { capture: true });
  addEventListener("keydown", (e) => { if (e.key === "Escape") show(); });

  // ---- the bar
  const floorButton = () => `<div class="floors"${floorsOpen ? " data-open" : ""}>${Object.entries(FLOORS).map(([id, name]) => `<button data-floor="${id}" aria-current="${app.view === id}">${layers(id)}${name}</button>`).join("")}</div><button class="floor" aria-expanded="${floorsOpen}" aria-label="Floor: ${FLOORS[app.view]}">${layers(app.view)}<span>${FLOORS[app.view]}</span></button>`;
  const piece = (key, { icon, name, value }, extra = "") => `<button data-topic="${key}" class="topic ${key === "doors" && alerts().length ? "alert" : ""}" ${extra}>${icon}<span>${name}<small>${value()}</small></span></button>`;
  const FACES = {
    // nothing over the house but what needs someone; a line says the rest in words, and names come when asked for
    quiet: { body: () => { const n = alerts(); return `<button class="line ${n.length ? "alert" : ""}" data-topic="all">${n.length ? n.map((a) => a.text).slice(0, 2).join(" · ") : `${lit().length ? `${lit().length} rooms lit` : "All dark"}`}${n.length > 2 ? ` +${n.length - 2}` : ""}<small>${[...app.active.values()].filter((a) => !a.alert).map((a) => a.text).slice(0, 2).join(" · ") || "Everything else is quiet"}</small></button><button class="names" aria-pressed="${names}" aria-label="Names on the house">${TAGS}</button>`; }, pins: (a) => names && !a.storey },
    // every subject has a button that never moves and says how things stand; its list does the rest
    dock: { body: () => Object.entries(TOPICS).map(([k, t]) => piece(k, t, `aria-expanded="${topic === k}"`)).join(""), pins: () => false },
    // the room in the middle of the view has the controls
    center: { body: () => { const r = rooms[near]; if (!r) return `<button class="line" data-topic="all">House<small>${lit().length} rooms lit</small></button>`; const here = anchors.filter((a) => a.device && a.room === near), n = r.lights.filter((l) => states[l].state === "on").length; return `<button class="line" data-room="${near}">${r.name.replace(/^(Main|Second) Floor /, "")}<small>${[r.lights.length ? (n ? `${n} of ${r.lights.length} lights on` : "Lights off") : "", ...here.map((a) => (kind(a.key) === "climate" ? says(a.key) : app.active.get(a.key)?.text)).filter(Boolean)].filter(Boolean).slice(0, 3).join(" · ") || "Nothing to control"}</small></button>${r.lights.length ? `<button class="flip" data-flip-room aria-pressed="${n > 0}" aria-label="Lights">${svg("power")}</button>` : ""}<button class="names ${alerts().length ? "alert" : ""}" data-topic="all" aria-label="Whole house">${LIST}</button>`; }, pins: () => false },
    // one subject at a time stands on the house
    lens: { body: () => Object.entries(TOPICS).map(([k, t]) => piece(k, t, `aria-pressed="${lens === k}"`)).join(""), pins: (a) => lens && !a.storey && TOPICS[lens].shows(a) },
  };
  const face = FACES[chosen];
  let drawn = "";
  function draw() {
    const html = `${floorButton()}<div class="body">${face.body()}</div>`;
    if (html === drawn) return;
    drawn = html; bar.innerHTML = html;
    bar.querySelector(".floor").onclick = () => { floorsOpen = !floorsOpen; topic = undefined; sheet.hidden = true; draw(); };
    for (const b of bar.querySelectorAll("[data-floor]")) b.onclick = () => { floorsOpen = false; app.setView(b.dataset.floor); };
    for (const b of bar.querySelectorAll("[data-topic]")) b.onclick = () => { if (chosen !== "lens") return show(b.dataset.topic); lens = lens === b.dataset.topic ? undefined : b.dataset.topic; rethink(); draw(); };
    const n = bar.querySelector(".names:not([data-topic])"); if (n) n.onclick = () => { names = !names; rethink(); draw(); };
    const r = bar.querySelector("[data-room]"); if (r) r.onclick = () => app.openRoom(near);
    const f = bar.querySelector("[data-flip-room]"); if (f) f.onclick = () => app.toggleRoom(near);
  }

  // ---- what stands on the house
  let shown = [], was = "", movedAt = 0, stale = true, timer;
  const rethink = () => { stale = true; app.redraw(); }, here = (a) => app.view === a.floor || (app.view === "yard" && a.floor === "main");
  const loud = (a) => app.active.get(a.key)?.alert;
  /** Picks what shows, most important first, leaving out whatever would cover something already there. What shows now is favored, so a small turn changes little. */
  function choose(width, height) {
    const taken = [...stage.querySelectorAll("#top, #bar, #tools, #sheet:not([hidden]), #porch:not([hidden])")].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - 6, r.top - 6, r.right + 6, r.bottom + 6]), kept = new Set(shown.map((s) => s.a)), score = (a) => (loud(a) ? 1e6 : 0) + (kept.has(a) ? 1e3 : 0) + (a.device ? 100 : 0) + (a.area ?? 0) / 1e4;
    shown = [];
    for (const a of anchors.filter((a) => (a.storey ? app.view === "all" : app.room ? loud(a) && a.room === app.room : here(a) || (app.view === "all" && loud(a))) && (a.storey || loud(a) || (!app.room && app.view !== "all" && face.pins(a)))).sort((m, n) => score(n) - score(m))) {
      const [x, y] = app.project(a, width, height); let w, h;
      // a label with no room for its words keeps its button
      const fits = [false, ...(a.device || a.storey || !rooms[a.room].lights.length ? [] : [true])].some((small) => { a.el.classList.toggle("small", small); w = a.el.offsetWidth / 2; h = a.el.offsetHeight / 2; return x > w + 4 && x < width - w - 4 && y > h + 4 && y < height - h - 4 && !taken.some((t) => x - w < t[2] && x + w > t[0] && y - h < t[3] && y + h > t[1]); });
      if (!fits) continue;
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
    if (chosen === "center") {
      const free = [width / 2, height * 0.46], far = (a) => { const [x, y] = app.project(a, width, height); return Math.hypot(x - free[0], y - free[1]); };
      if (app.room || app.view === "all" || app.view === "yard" || going) ring.hidden = true;
      else {
        const list = anchors.filter((a) => !a.device && !a.storey && here(a)), best = list.reduce((m, a) => (far(a) < far(m) ? a : m)), held = list.find((a) => a.key === near);
        if (!held || far(best) < 0.75 * far(held)) { near = best.key; draw(); }
        const [x, y] = app.project(list.find((a) => a.key === near), width, height);
        ring.hidden = false; ring.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
      }
    }
    document.body.classList.toggle("strayed", app.strayed());
  }
  return { place, refresh() { if (app.view === "all" || app.view === "yard") near = undefined; stale = true; draw(); fill(); } };
}
/** For trying them side by side: a row of buttons that switches between them. */
export function chooser(chosen, link) {
  const row = Object.assign(document.createElement("div"), { id: "chooser", innerHTML: [["", "Now"], ["quiet", "Quiet"], ["dock", "Dock"], ["center", "Center"], ["lens", "Lens"]].map(([k, n]) => `<a href="${link(k)}"${k === chosen ? ' aria-current="true"' : ""}>${n}</a>`).join("") });
  document.querySelector("#stage").append(row);
}
