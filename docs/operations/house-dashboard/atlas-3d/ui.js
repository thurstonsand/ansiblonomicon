// The interface laid over the house with ?ui: a light switch in each room and a bar that opens a sheet on any subject. What stands on the house is pinned to its place there, is chosen only once the view rests, and fades rather than moves.
import { render } from "./controls/cards.js";
import { lightRange } from "./controls/picker.js";
import { indicator, lighting } from "./controls/light.js";
import { svg } from "./icons.js";
import { consume, single } from "./pointers.js";
import "./ui.css";

const HOLD = 450;
const text = (value) => String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const FLOORS = { basement: "Basement", main: "Main", second: "Second", yard: "Yard" };
const BACK = '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg>';
const layers = (id) => `<svg viewBox="0 0 24 24">${id === "yard" ? '<path d="M12 21v-8M12 17l3.5-2.5M12 3a5 5 0 0 0-4.6 7A4 4 0 0 0 9 17h6a4 4 0 0 0 1.6-7A5 5 0 0 0 12 3z"/>' : ['M12 3.5l8 4-8 4-8-4z', 'M4 12l8 4 8-4', 'M4 16.5l8 4 8-4'].map((d, i) => `<path${id === "all" || ["second", "main", "basement"][i] === id ? "" : ' class="off"'} d="${d}"/>`).join("")}</svg>`;
const BULB = '<svg viewBox="0 0 24 24"><path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.7.5 1 1.1 1 1.9V16h5v-.2c0-.8.3-1.4 1-1.9A6 6 0 0 0 12 3z"/></svg>';

/** `app` is the page: its states, its rooms and what can be done to them. */
export function overlay(app) {
  const { states, rooms, anchors, stage } = app, make = (tag, id, html = "") => { const el = Object.assign(document.createElement(tag), { id, innerHTML: html }); stage.append(el); return el; };
  document.body.dataset.ui = "";
  const bar = make("div", "bar"), sheet = make("aside", "sheet"), peek = make("div", "peek"), tags = document.querySelector("#tags");
  sheet.hidden = true;
  let topic, query = "", expanded = false, individual = false, selected, pinned;
  const panel = stage.querySelector("#panel"), tools = stage.querySelector("#tools");
  tools.insertAdjacentHTML("afterbegin", `<button id="directory">Rooms</button><button id="home" aria-label="Home"><svg viewBox="0 0 24 24"><path d="M3 11l9-8 9 8M5 10v10h14V10"/></svg></button>`);
  const directory = tools.querySelector("#directory");
  directory.onclick = () => show("rooms", undefined, directory);
  tools.querySelector("#home").onclick = () => app.setView("main");
  const short = (id) => rooms[id].lightName ?? rooms[id].name.replace(/^(Main|Second) Floor /, "");

  const speaker = make("dialog", "homepod", `<header><button aria-label="Back">${BACK}</button><h2>HomePod</h2>${svg("media")}</header>
    <p aria-live="polite"><strong></strong><small></small></p>
    <div><button aria-label="Previous track"><svg viewBox="0 0 24 24"><path d="M6 5v14M18 5 8 12l10 7z"/></svg></button><button></button><button aria-label="Next track"><svg viewBox="0 0 24 24"><path d="M18 5v14M6 5l10 7-10 7z"/></svg></button></div>
    <label>Volume <output></output><input type="range" min="0" max="100" aria-label="Volume"></label>`);
  speaker.className = "device-detail";
  speaker.setAttribute("aria-label", "HomePod");
  const [leave, previous, play, next] = speaker.querySelectorAll("button"), volume = speaker.querySelector("input"), percent = speaker.querySelector("output");
  leave.onclick = () => speaker.close("back");
  tools.addEventListener("click", () => speaker.close(), true);
  previous.onclick = () => app.act.speaker("media_previous_track");
  play.onclick = () => app.tapDevice(app.pod);
  next.onclick = () => app.act.speaker("media_next_track");
  lightRange(volume, (value) => { percent.value = `${value}%`; }, (value) => app.act.speaker("volume_set", { volume_level: value / 100 }), () => {
    updateSpeaker(true);
    volume.addEventListener("lostpointercapture", () => updateSpeaker(true), { once: true });
  });
  function updateSpeaker(cancelled = false) {
    if (!speaker.open) return;
    const s = states[app.pod], ready = !app.ha || app.ha.available(app.pod), playing = s.state === "playing";
    const status = !ready ? "Unavailable" : playing ? "Playing" : s.state === "paused" ? "Paused" : "Not playing";
    speaker.querySelector("strong").textContent = ready && s.media_title || status;
    speaker.querySelector("small").textContent = ready && s.media_title ? [s.media_artist, status].filter(Boolean).join(" · ") : home(app.pod);
    play.textContent = playing ? "Pause" : "Play";
    play.disabled = !ready;
    previous.disabled = next.disabled = !ready || !(playing || s.state === "paused");
    volume.disabled = !ready || !Number.isFinite(s.volume_level);
    if (cancelled || !volume.matches(":active")) {
      volume.value = volume.disabled ? 0 : Math.round(s.volume_level * 100);
      percent.value = volume.disabled ? "Unavailable" : `${volume.value}%`;
    }
  }

  // ---- what there is to know, by subject. Every state the old tags showed is in one of these.
  const kind = (id) => id.split(".")[0], device = (id) => anchors.find((a) => a.key === id), of = (...kinds) => anchors.filter((a) => a.device && kinds.includes(kind(a.key))).map((a) => a.key), home = (id) => rooms[device(id).room]?.name;
  const SAYS = { locked: "Locked", unlocked: "Unlocked", closed: "Closed", open: "Open", opening: "Opening", closing: "Closing", docked: "Docked", cleaning: "Cleaning", playing: "Playing", idle: "Off", off: "Off", on: "On", clear: "Nobody there", person: "Someone is there", package: "Package waiting", complete: "Charged", charging: "Charging", disconnected: "Unplugged" };
  const says = (id) => { const s = states[id], n = app.active.get(id); return kind(id) === "climate" ? `${s.current_temperature}°${s.action === "idle" ? "" : `, ${n?.text.toLowerCase() ?? s.action}`}` : n?.alert ? n.text.replace(/^.* (\w+)$/, (_, w) => w[0].toUpperCase() + w.slice(1)) : (SAYS[s.state] ?? s.state); };
  const lit = () => Object.keys(rooms).filter(app.lit);
  const some = (list) => list.map((id) => app.active.get(id)).filter(Boolean);
  const incomplete = (ids) => app.ha && (!ids.length || ids.some((id) => !app.ha.available(id)));
  const TOPICS = {
    lights: { name: "Lights", status: () => {
      const n = lit().length;
      return { icon: BULB, tone: n ? "on" : "", value: n ? `${n} rooms on` : incomplete(Object.values(rooms).flatMap((r) => r.lights)) ? "Unknown" : "All off" };
    }, shows: (a) => !a.device && !a.storey && rooms[a.room].lights.length },
    climate: { name: "Climate", status: () => {
      const t = of("climate").filter((id) => !app.ha || app.ha.available(id)).map((id) => states[id].current_temperature).filter(Number.isFinite);
      return { icon: svg("thermometer"), value: t.length ? [...new Set([Math.min(...t), Math.max(...t)])].join("–") + "°" : "Unavailable" };
    }, shows: (a) => kind(a.key) === "climate" },
    doors: { name: "Doors", status: () => {
      const contacts = ["binary_sensor.front_door_contact", "binary_sensor.basement_door_contact"], covers = of("cover"), locks = of("lock");
      const open = contacts.filter((id) => states[id].state === "on").length + covers.filter((id) => states[id].state === "open").length;
      if (open) return { icon: svg("ajar"), value: `${open} open`, tone: "alert" };
      const alerts = some([...locks, ...covers]);
      if (incomplete([...contacts, ...covers, ...locks])) return { icon: svg("unknown"), value: "Unknown", tone: alerts.some(({ entity }) => app.ha.available(entity)) ? "alert" : "" };
      if (!alerts.length) return { icon: svg("locked"), value: "Secure" };
      if (alerts.every(({ entity }) => states[entity].state === "unlocked")) return { icon: svg("unlocked"), value: `${alerts.length} unlocked`, tone: "alert" };
      return { icon: svg("unknown"), value: "Check", tone: "alert" };
    }, shows: (a) => ["lock", "cover", "camera"].includes(kind(a.key)) },
    devices: { name: "Devices", status: () => {
      const ids = of("media_player", "vacuum", "switch", "sensor"), fans = Object.values(rooms).flatMap((r) => r.controls.map((c) => c.entity).filter((id) => kind(id) === "fan"));
      const n = some(ids).length + fans.filter((id) => states[id].state === "on").length;
      return { icon: svg("devices"), value: n ? `${n} running` : incomplete([...ids, ...fans]) ? "Unknown" : "All idle" };
    }, shows: (a) => ["media_player", "vacuum", "switch", "sensor"].includes(kind(a.key)) },
  };
  const ICONS = { lock: (s) => (s.state === "locked" ? "locked" : "unlocked"), cover: () => "cover", camera: () => "camera", media_player: () => "media", vacuum: () => "robot", switch: () => "switch", sensor: () => "charge", climate: () => "heat" };

  // ---- the sheet, opened by whichever button asks for it. Lights come as rooms side by side: the lit ones with their lamps, the dark ones as one short line.
  const rowsOf = (key) => anchors.filter((a) => a.device && TOPICS[key].shows(a)).map(({ key: id, room }) => {
    const k = kind(id), n = app.active.get(id), ready = !app.ha || app.ha.available(id);
    const open = () => {
      if (k === "camera" || k === "vacuum") return app.tapDevice(id);
      if (id === app.pod || (app.ha && (!ready || k !== "climate"))) return app.more(id);
      if (topic) visit(room);
      else app.more(id);
    };
    const canFlip = ready && VERB[k] && (k !== "lock" || ["locked", "unlocked"].includes(states[id].state));
    return { id, room, name: k === "climate" ? home(id) : k === "cover" ? "Garage door" : states[id].name, say: ready ? text(says(id)) : "Unavailable", icon: svg(ICONS[k](states[id])), on: !!n, alert: !!n?.alert, open, flip: canFlip && (() => app.tapDevice(id)) };
  });
  const VERB = { lock: (s) => (s === "locked" ? "Unlock" : "Lock"), cover: (s) => (s === "closed" ? "Open" : s.endsWith("ing") ? "Stop" : "Close"), switch: (s) => (s === "on" ? "Turn off" : "Turn on"), media_player: (s) => (s === "playing" ? "Pause" : "Play") };
  function command(r, sheetRow = false) {
    if (!r.flip) return "";
    const verb = VERB[kind(r.id)](states[r.id].state), room = rooms[r.room]?.name;
    const label = `${verb} ${r.name}${room && !r.name.includes(room) ? ` in ${room}` : ""}`;
    return `<button ${sheetRow ? 'class="pane flip" data-flip' : 'data-command'}="${r.id}" aria-label="${text(label).replaceAll('"', '&quot;')}">${verb}</button>`;
  }
  const groups = { media_player: "Media", vacuum: "Cleaning", switch: "Appliances", sensor: "Car", climate: "Thermostats", camera: "Front porch", cover: "Garage", lock: "Locks" };
  const inRoom = (r, room) => r.room === room || device(r.id).also === room;
  function list(key, room) {
    const rows = rowsOf(key).filter((r) => !room || inRoom(r, room));
    const group = (title, members, extra = "") => {
      if (!members.length && !extra) return "";
      return `<section class="group"><h3>${text(title)}</h3><ul>${members.map((r) => `<li class="${r.on ? "on" : ""} ${r.alert ? "alert" : ""}"><button class="pane" data-${room ? "details" : "open"}="${r.id}"><i></i>${r.icon}<span>${text(r.name)}<small>${!room && key !== "devices" && home(r.id) && !r.name.includes(home(r.id)) ? text(home(r.id)) + " · " : ""}${r.say}</small></span></button>${command(r, !room)}</li>`).join("")}</ul>${extra}</section>`;
    };
    if (key === "devices" && !room) return byFloor((ids, floor) => {
      const lost = rows.filter((r) => !r.room && device(r.id).floor === floor);
      return group("Location unknown", lost) + ids.map((id) => group(rooms[id].name, rows.filter((r) => r.room === id), fans(id, true))).join("");
    });
    return Object.entries(groups).map(([domain, title]) => group(title, rows.filter((r) => kind(r.id) === domain))).join("");
  }
  // Lights come as rooms, always in the same places. A tap turns one on in its usual scene for the hour, or off; one with several scenes shows them; holding one opens its lamps.
  const BRIEF = { screened_porch: "Porch", breakfast_nook: "Nook", thurston_office: "Office", main_bedroom: "Bedroom", main_floor_w_i_c: "Closet" }, brief = (id) => BRIEF[id] ?? short(id);
  let within, laid = "", controls, wait, unfolded = false, sheetLamp;
  const chip = (id, { key, name, swatch, tint }) => `<button class="pane" data-scene="${key}" data-in="${id}" aria-label="${text(`${name} in ${short(id)}`).replaceAll('"', '&quot;')}"><i style="background:${swatch};--tint:${tint}"></i>${text(name)}</button>`;
  const floorOf = (id) => id.endsWith("_yard") ? "yard" : rooms[id].floor;
  // Read across the plan in roughly room-deep bands, from the back of the house towards the street.
  const plan = anchors.filter((a) => a.area).sort((a, b) => Math.floor(a.z / 144) - Math.floor(b.z / 144) || a.x - b.x).map((a) => a.room);
  function byFloor(content) {
    return ["main", "second", "basement", "yard"].map((floor) => {
      const html = content(plan.filter((id) => floorOf(id) === floor), floor);
      return html ? `<section class="storey-list"><h3>${FLOORS[floor]}</h3>${html}</section>` : "";
    }).join("");
  }
  const power = (id) => `<button class="room-power" data-home="${id}" aria-label="${text(short(id))} lights">${svg("power")}</button>`;
  function tiles(order = plan) {
    const lights = topic === "lights", floor = topic === "floor";
    const ids = order.filter((id) => lights ? rooms[id].lights.length && id !== within : !floor || floorOf(id) === app.view);
    if (!ids.length) return "";
    return `<div class="homes">${ids.map((id) => `<section data-of="${id}">${rooms[id].lights.length ? power(id) : ""}<button class="home" data-${lights ? "expand" : "room"}="${id}"><span>${text(lights ? brief(id) : rooms[id].name)}<small>${floor ? "" : FLOORS[floorOf(id)]}</small></span></button></section>`).join("")}</div>`;
  }
  const lampsOf = (id) => app.lamps(id).map((l) => ({ ...l, name: l.name.replace(rooms[id].name, "").replace(/^ *(.)/, (_, c) => c.toUpperCase()) || "Light" }));
  const activeScene = (id) => app.lit(id) && app.offers(id).scenes.find((s) => s.on)?.name;
  const state = (id) => activeScene(id) || (app.lit(id) ? "On" : incomplete(rooms[id].lights) ? "Unavailable" : "Off");
  const hue = (id) => { const colors = app.lamps(id).find((l) => l.on)?.shows(); return colors?.length ? colors[Math.floor(colors.length / 2)] : [255, 190, 110]; };
  const scenes = (id) => `<div class="within">${app.offers(id).scenes.map((s) => chip(id, s)).join("")}</div>`;
  function lightHead(id, inline) {
    const n = rooms[id].lights.length;
    return `<div class="light-head" data-of="${id}">${power(id)}${inline ? `<button data-collapse>${text(brief(id))} ⌃</button>` : "Lights"}<small></small>${n > 1 ? `<button data-individual="${id}">${n} lights ›</button>` : ""}</div>${scenes(id)}`;
  }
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
    const search = topic === "rooms" ? '<input type="search" placeholder="Find a room or floor" aria-label="Find a room or floor">' : "";
    const fold = within ? `<section class="group">${lightHead(within, true)}<div data-levels data-controls="cards"></div><button data-room="${within}">Focus room ›</button></section>` : "";
    const html = topic === "lights" ? fold + byFloor(tiles) : search || topic === "floor" ? search + tiles() : list(topic) + (topic === "climate" ? fans() : ""), top = sheet.lastElementChild?.scrollTop ?? 0;
    const lights = within && (unfolded || rooms[within].lights.length === 1) ? lampsOf(within) : [];
    const items = sheetLamp ? lights.filter((l) => l.id === sheetLamp).map((l) => ({ ...l, picked: true })) : lights;
    const offered = { items, scenes: [], compact: !sheetLamp }, layout = `${topic} ${html} ${sheetLamp} ${items.length}`;
    if (layout !== laid) {
      laid = layout;
      cancelHold();
      const restore = rememberFocus(sheet);
      const title = within ? short(within) : topic === "rooms" ? "Rooms" : topic === "floor" ? FLOORS[app.view] : TOPICS[topic].name;
      sheet.innerHTML = `<header><button class="shut" ${within ? "data-back" : "data-shut"} aria-label="Back">${BACK}</button><h2>${text(title)}</h2></header><div data-controls="cards">${html}</div>`;
      const host = sheet.lastChild, panes = [...host.querySelectorAll(".pane")];
      if (items.length) controls = render(host.querySelector("[data-levels]"), offered, app.act);
      else { const light = lighting(host); controls = { light, tint() { if (topic === "lights") hues(); } }; }
      if (!items.length) glow(controls.light, panes, (pane) => pane.closest(".alert") ? [255, 92, 70] : [255, 190, 110]);
      if (search) {
        const input = host.querySelector("input");
        input.value = query;
        input.oninput = () => {
          query = input.value;
          for (const el of host.querySelectorAll("[data-of]")) {
            const id = el.dataset.of;
            el.hidden = !`${rooms[id].name} ${FLOORS[floorOf(id)]}`.toLowerCase().includes(query.trim().toLowerCase());
          }
        };
        input.oninput();
      }
      host.scrollTop = top;
      const row = (id) => rowsOf(topic).find((r) => r.id === id), each = (what, then) => { for (const b of sheet.querySelectorAll(`[data-${what}]`)) b.onclick = () => then(b.dataset[what], b); };
      each("shut", () => show());
      each("back", back);
      each("collapse", () => expand());
      each("expand", (id) => expand(id));
      each("individual", (id) => expand(id, !unfolded));
      each("fan", (id) => app.act.toggle(id));
      each("open", (id) => { row(id).open(); if (topic && !stage.querySelector(".device-detail[open]")) show(); });
      each("flip", (id) => row(id).flip());
      each("room", (id) => visit(id));
      each("home", (id) => app.toggleRoom(id));
      each("scene", (key, b) => app.act.scene(key, b.dataset.in));
      restore?.();
    } else if (items.length) controls.update(offered);
    updateLights(sheet);
    hues();
  }
  function updateLights(box) {
    for (const b of box.querySelectorAll("[data-scene]")) b.setAttribute("aria-pressed", app.offers(b.dataset.in).scenes.find((s) => s.key === b.dataset.scene).on);
    for (const b of box.querySelectorAll("[data-home]")) {
      const id = b.dataset.home, el = b.closest("[data-of]");
      b.setAttribute("aria-pressed", app.lit(id));
      b.disabled = !!app.ha && !app.ha.targets(id).length;
      if (el && (topic === "lights" || el.matches(".light-head"))) el.querySelector("small").textContent = state(id);
      el?.classList.toggle("on", app.lit(id));
    }
  }
  let huedAt = 0;
  function hues() {
    if (performance.now() - huedAt < 400) return;
    huedAt = performance.now();
    for (const el of sheet.querySelectorAll("[data-of].on")) el.style.setProperty("--glow", `rgb(${hue(el.dataset.of).map(Math.round)})`);
    controls?.light?.shine();
  }
  let opener;
  function show(next, room, anchor) {
    cancelHold();
    const previous = topic;
    topic = room || next !== topic ? next : undefined;
    within = room; sheetLamp = null; laid = ""; sheet.hidden = !topic; unfolded = !!room;
    query = "";
    if (!topic) { sheet.replaceChildren(); controls = undefined; roomCards?.claim?.(); }
    fill(); draw(); rethink();
    if (topic) { opener = anchor; sheet.querySelector(".shut").focus(); }
    else if (previous) (opener ?? bar.querySelector(previous === "floor" ? '[aria-current="true"]' : `[data-topic="${previous}"]`))?.focus();
  }
  // holding a room on the sheet opens its lamps; so does a right click, or the keyboard's menu key
  function cancelHold() { clearTimeout(wait?.timer); wait = undefined; }
  function expand(id, detail = false, lamp) {
    cancelHold();
    const old = within;
    within = id;
    sheetLamp = lamp;
    unfolded = detail;
    fill();
    if (id) sheet.lastElementChild.scrollTop = 0;
    sheet.querySelector(id ? "[data-collapse]" : `[data-expand="${old}"]`)?.focus();
  }
  function lamps(el) {
    if (el.dataset.lamp) return sheet.contains(el) ? expand(within, true, el.dataset.lamp) : inspect(el.dataset.lamp);
    const id = el.dataset.home ?? el.dataset.expand ?? el.dataset.fixture;
    if (el.dataset.fixture) inspect(id);
    else if (app.room && panel.contains(el)) inspect();
    else if (topic === "lights") expand(id, true);
    else show("lights", id);
  }
  const holdable = "[data-home], [data-expand], [data-fixture], .small[data-lamp]";
  stage.addEventListener("pointerdown", (e) => {
    const el = e.target.closest(holdable);
    if (!el || !single(e) || e.button) return;
    const timer = setTimeout(() => {
      // Replacing the sheet can put another button under the releasing finger.
      consume(e.pointerId);
      lamps(el);
    }, HOLD);
    wait = { id: e.pointerId, x: e.clientX, y: e.clientY, timer };
  });
  stage.addEventListener("pointermove", (e) => { if (wait?.id === e.pointerId && Math.hypot(e.clientX - wait.x, e.clientY - wait.y) >= 6) { consume(e.pointerId); cancelHold(); } });
  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) addEventListener(type, (e) => { if (wait?.id === e.pointerId) cancelHold(); });
  stage.addEventListener("contextmenu", (e) => { const el = e.target.closest(holdable); if (el) { e.preventDefault(); if (e.pointerType !== "touch") lamps(el); } });
  addEventListener("pointerdown", (e) => {
    cancelHold();
    if (touch) lift();
    if (!single(e) || stage.querySelector(".device-detail[open]")) return;
    if (!e.target.closest("#sheet, #bar, #directory") && topic) show();
  }, { capture: true });
  addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const detail = stage.querySelector(".device-detail[open]");
    if (detail || topic || app.room) { e.stopImmediatePropagation(); detail ? detail.close("back") : back(); }
  });

  // ---- the bar: every subject has a button that never moves, says how things stand and opens its sheet. While the sheet is open the house shows that subject, and otherwise its light switches.
  const floorButton = () => `<div class="floors">${Object.entries(FLOORS).map(([id, name]) => `<button data-floor="${id}" aria-current="${app.view === id}">${layers(id)}${name}</button>`).join("")}</div>`;
  const pins = (a) => (TOPICS[topic] ?? TOPICS.lights).shows(a);
  let drawn = "";
  function draw() {
    const html = `${floorButton()}<div class="body">${Object.entries(TOPICS).map(([k, { name, status }]) => {
      const { icon, value, tone = "" } = status();
      return `<button data-topic="${k}" class="topic ${tone}" aria-expanded="${topic === k}">${icon}<span>${name}<small>${value}</small></span></button>`;
    }).join("")}</div>`;
    if (html === drawn) return;
    const restore = rememberFocus(bar);
    drawn = html; bar.innerHTML = html;
    restore?.();
    for (const b of bar.querySelectorAll("[data-floor]")) b.onclick = () => b.dataset.floor === app.view ? show("floor") : app.setView(b.dataset.floor);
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
        consume(e.pointerId);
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
  tags.addEventListener("click", (e) => { if (e.isTrusted && e.pointerType !== "mouse" && e.detail && !e.target.closest("[data-fixture]")) e.stopImmediatePropagation(); }, { capture: true });
  function details(el) {
    const id = homeOf(el), device = anchors.find((a) => a.el === el && a.device);
    if (id) show("lights", id, el);
    else if (device && (app.ha || device.key === app.pod)) {
      if (["camera", "vacuum", "climate"].includes(kind(device.key))) app.tapDevice(device.key);
      else app.more(device.key);
    } else return false;
    return true;
  }
  tags.addEventListener("contextmenu", (e) => { e.preventDefault(); if (!touch && e.pointerType !== "touch" && details(e.target.closest(".tag"))) hush(); });
  tags.addEventListener("pointerover", (e) => { const el = e.target.closest(".tag"); if (e.pointerType === "mouse" && named.has(el)) name(el, 8); });
  tags.addEventListener("pointerout", (e) => { if (e.pointerType === "mouse") hush(); });
  let shown = [], was = "", movedAt = 0, stale = true, timer;
  const rethink = () => { stale = true; app.redraw(); }, here = (a) => app.view === "yard" ? a.room?.endsWith("_yard") || states[a.key]?.parcel : app.view === a.floor;
  new ResizeObserver(rethink).observe(stage.querySelector("#porch"));
  const loud = (a) => app.active.get(a.key)?.alert || states[a.key]?.parcel;
  /** Picks what shows, most important first, leaving out whatever would cover something already there. What shows now is favored, so a small turn changes little. */
  function choose(width, height) {
    const taken = [...stage.querySelectorAll("#top, body:not(.focused) #bar, #tools, #sheet:not([hidden]), #panel.open, #porch:not([hidden])")].map((e) => e.getBoundingClientRect()).filter((r) => r.width).map((r) => [r.left - 6, r.top - 6, r.right + 6, r.bottom + 6]), kept = new Set(shown.map((s) => s.a)), score = (a) => (loud(a) ? 1e6 : 0) + (kept.has(a) ? 1e3 : 0) + (a.device ? 100 : 0) + (a.area ?? 0) / 1e4;
    shown = [];
    const visible = anchors.filter((a) => app.room ? a.room === app.room && states[a.key]?.parcel : a.storey ? app.view === "all" : here(a) && (loud(a) || pins(a)));
    for (const a of visible.concat(markers).sort((m, n) => score(n) - score(m))) {
      const point = app.project(a, width, height);
      if (!point) continue;
      const [x, y] = point, w = a.el.offsetWidth / 2, h = a.el.offsetHeight / 2;
      if (!(x > w + 4 && x < width - w - 4 && y > h + 4 && y < height - h - 4) || taken.some((t) => x - w < t[2] && x + w > t[0] && y - h < t[3] && y + h > t[1])) continue;
      taken.push([x - w - 4, y - h - 4, x + w + 4, y + h + 4]);
      shown.push({ a, w, h });
    }
    const on = new Set(shown.map((s) => s.a));
    for (const a of [...anchors, ...markers]) a.el.classList.toggle("show", on.has(a));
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
  function fans(only, directory = false) {
    const buttons = Object.entries(rooms).flatMap(([id, r]) => only && id !== only ? [] : r.controls.filter((c) => kind(c.entity) === "fan").map(({ name, entity }) => {
      const on = states[entity].state === "on", ready = !app.ha || app.ha.available(entity);
      return `<button data-fan="${entity}" aria-pressed="${on}" ${ready ? "" : "disabled"}>${svg("power")}${text(only ? name : `${r.name} · ${name}`)}<small>${ready ? on ? "On" : "Off" : "Unavailable"}</small></button>`;
    }));
    if (directory) return buttons.join("");
    return buttons.length ? `<section class="group"><h3>Fans</h3>${buttons.join("")}</section>` : "";
  }
  function visit(id) {
    app.setView(rooms[id].floor, id, { expanded: true });
  }
  function back() {
    if (sheetLamp) return expand(within, true);
    if (topic) return within ? expand() : show();
    if (individual) return inspect(null, !!selected && rooms[app.room].lights.length > 1);
    app.setView(floorOf(app.room));
  }
  let roomCards, layout, markers = [];
  function inspect(id, showLights = true) {
    individual = showLights;
    expanded = true;
    const lights = rooms[app.room].lights;
    selected = showLights && lights.length === 1 ? lights[0] : id;
    focusRoom();
    app.reframe();
    rethink();
    panel.querySelector("#handle").focus({ preventScroll: true });
  }
  function focusRoom() {
    const id = app.room;
    panel.classList.toggle("open", !!id);
    if (!id) { roomCards = layout = undefined; panel.replaceChildren(); return; }
    const r = rooms[id], lights = lampsOf(id), pin = lights.find((l) => l.id === pinned);
    if (selected && !lights.some((l) => l.id === selected)) selected = null;
    const detail = lights.find((l) => l.id === selected), open = expanded || individual;
    const items = detail ? [{ ...detail, picked: true }] : individual ? lights : !open ? [] : [
      ...(lights.length === 1 ? lights : pin ? [pin] : []),
      ...app.offers(id).items.filter((l) => l.kind === "climate"),
    ];
    const offered = { items, scenes: [], compact: !detail };
    const heading = `<header><button id="back" aria-label="Back">${BACK}</button><button id="handle" aria-expanded="${open}">${text(r.name)} ${individual ? "· Lights" : '<svg viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></svg>'}</button>${!open && lights.length ? power(id) : ""}</header>`;
    const lighting = lights.length > 1 ? lightHead(id, false) : scenes(id);
    const picks = detail && lights.length > 1 ? `<div class="picks"><button data-pin>${pinned === selected ? "Unpin" : "Pin to room"}</button></div>` : "";
    const html = heading + (open ? `<div class="room-body"><section class="group">${individual ? picks : lighting}<div data-controls="cards"></div></section><div class="devices"></div></div>` : "");
    if (layout !== html) {
      const before = panel.firstElementChild?.getBoundingClientRect().top;
      const restore = rememberFocus(panel);
      panel.innerHTML = layout = html;
      panel.querySelector("#back").onclick = back;
      panel.querySelector("#handle").onclick = () => {
        if (individual) return back();
        expanded = !expanded;
        focusRoom(); rethink(); app.reframe();
        panel.querySelector("#handle").focus({ preventScroll: true });
      };
      for (const b of panel.querySelectorAll("[data-home]")) b.onclick = () => app.toggleRoom(id);
      for (const b of panel.querySelectorAll("[data-scene]")) b.onclick = () => app.act.scene(b.dataset.scene, id);
      for (const b of panel.querySelectorAll("[data-individual]")) b.onclick = () => inspect();
      if (picks) panel.querySelector("[data-pin]").onclick = () => {
        pinned = pinned === selected ? null : selected;
        if (pinned) localStorage.setItem(pinKey(id), pinned); else localStorage.removeItem(pinKey(id));
        focusRoom();
      };
      roomCards = items.length ? render(panel.querySelector("[data-controls]"), offered, app.act) : undefined;
      for (const a of markers) a.el.remove();
      markers = [];
      if (individual) for (const f of app.fixtures()) {
        if (f.room !== id || !r.lights.includes(f.entity)) continue;
        const el = document.createElement("button");
        el.className = "tag fixture";
        el.dataset.fixture = f.entity;
        el.innerHTML = svg("power");
        el.ariaLabel = `Toggle ${states[f.entity].name}`;
        el.onclick = () => app.act.toggle(f.entity);
        tags.append(el);
        markers.push({ el, key: f.entity, floor: r.floor, x: f.x, z: f.y, h: f.height });
      }
      const header = panel.firstElementChild;
      if (before != null && !app.still && !matchMedia("(prefers-reduced-motion:reduce)").matches) requestAnimationFrame(() => {
        if (!header.isConnected) return;
        const delta = before - header.getBoundingClientRect().top, timing = { duration: 360, easing: "cubic-bezier(.22,.9,.23,1)" };
        header.animate([{ transform: `translateY(${delta}px)` }, { transform: "none" }], timing);
        if (delta > 0) header.nextElementSibling?.animate([{ clipPath: `inset(${delta}px 0 0)` }, { clipPath: "inset(0)" }], timing);
      });
      restore?.();
    } else roomCards?.update(offered);
    updateLights(panel);
    for (const { el, key } of markers) {
      el.setAttribute("aria-pressed", states[key].state === "on");
      el.disabled = !!app.ha && !app.ha.available(key);
      el.classList.toggle("chosen", key === selected);
    }
    if (!open || individual) return;
    const devices = panel.querySelector(".devices"), markup = list("doors", id) + list("devices", id) + fans(id) + (r.credit ? `<p class="credit">${r.credit}</p>` : "");
    if (devices.dataset.layout === markup) return;
    const restore = rememberFocus(devices);
    devices.innerHTML = devices.dataset.layout = markup || (!items.length && !lights.length ? '<p class="empty">Nothing to control here yet.</p>' : "");
    for (const row of [...rowsOf("doors"), ...rowsOf("devices")].filter((r) => inRoom(r, id))) {
      devices.querySelector(`[data-details="${row.id}"]`).onclick = row.open;
      if (row.flip) devices.querySelector(`[data-command="${row.id}"]`).onclick = row.flip;
    }
    for (const b of devices.querySelectorAll("[data-fan]")) b.onclick = () => app.act.toggle(b.dataset.fan);
    restore?.();
  }
  const pinKey = (id) => `atlas:pin:${window.atlasHost?.hass.user.id ?? "preview"}:${id}`;
  return {
    place, back, visit,
    speaker() {
      const restore = rememberFocus(topic ? sheet : panel);
      speaker.returnValue = "";
      speaker.onclose = () => { if (speaker.returnValue === "back") restore?.(); };
      speaker.show();
      updateSpeaker();
    },
    reveal(id) {
      if (id !== app.room) return visit(id);
      if (!expanded && !individual) panel.querySelector("#handle").click();
    },
    get individual() { return individual; },
    inspect(id, light) {
      if (id === app.room) inspect(light);
      else app.setView(rooms[id].floor, id, { selected: light });
    },
    enter(id, entry) {
      stage.querySelector(".device-detail[open]")?.close();
      if (topic) show();
      for (const a of markers) a.el.remove();
      markers = [];
      expanded = !!entry?.expanded;
      selected = entry?.selected;
      individual = !!selected;
      layout = null;
      pinned = id && localStorage.getItem(pinKey(id));
    },
    refresh() {
      stale = true;
      updateSpeaker();
      draw(); fill(); focusRoom();
      ring();
    },
    tint() { roomCards?.tint(); controls?.tint(); if (performance.now() - ringed > 2000) ring(); },
    lamps: (id) => app.room === id ? inspect() : show("lights", id),
    named: (el) => named.get(el),
  };
}
