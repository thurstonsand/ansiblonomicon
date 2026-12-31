import { svg } from "./icons.js";
import { between, continuous, current, recording, verified } from "./matic-track.js";
import "./matics.css";

// Open floor in plan inches. The card's coordinates are on a different, schematic map.
const spots = {
  living_room: [768, 352], kitchen: [880, 562], laundry: [790, 435], main_floor_w_i_c: [542, 447],
  main_bedroom: [553, 290], main_bath: [451, 427], main_floor_hall_bath: [768, 587], foyer: [708, 573],
  landing: [706, 456], guest_bath: [847, 412], guest_bedroom: [815, 480],
  second_floor_hall_bath: [580, 569], thurston_office: [500, 558], yanie_office: [512, 408],
};
const known = (value) => value != null && value !== "" && !["unknown", "unavailable"].includes(value);

export function matics({ states, config, house, anchors, send, live, refresh, host, redraw, setView, wake }) {
  const robots = anchors.filter((a) => a.key.startsWith("vacuum.")).map((anchor) => {
    const id = anchor.key, key = id.split(".")[1];
    const floor = house.floors.find((f) => f.id === anchor.floor);
    const fixture = floor.fixtures.find((f) => f.entity === id);
    return { id, key, anchor, fixture, floor, map: house.maticMaps?.[floor.id], next: 0, history: [] };
  });
  const missing = document.createElement("button"), dialog = document.createElement("dialog");
  missing.className = "matic-missing";
  missing.hidden = true;
  dialog.className = "device-detail";
  dialog.setAttribute("aria-labelledby", "matic-name");
  dialog.innerHTML = `<header><button aria-label="Back"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button><h2 id="matic-name"></h2>${svg("robot")}</header>
    <div aria-live="polite"><b data-status></b><small></small></div>
    <button data-start>Start clean</button><button data-stop></button><button data-sink>Summon to sink</button>
    <section hidden><label><input type="checkbox"> Show fading trail</label><button data-history>Recorded runs</button><select hidden aria-label="Recorded run"></select><button hidden data-replay>Replay</button></section>
    <p role="alert"></p>`;
  const bar = document.createElement("div");
  bar.className = "matic-replay";
  bar.hidden = true;
  bar.innerHTML = `<strong>Replay</strong><output></output><button data-play>Pause</button><input aria-label="Run time" type="range" step="0.01"><select aria-label="Speed"><option value="1">1×</option><option value="4" selected>4×</option><option value="16">16×</option></select><button data-exit>Exit</button>`;
  document.querySelector("#stage").append(missing, dialog, bar);
  const get = (selector) => dialog.querySelector(selector);
  const start = get("[data-start]"), stop = get("[data-stop]"), sink = get("[data-sink]"), error = get("p");
  get("header button").onclick = () => dialog.close();
  document.querySelector("#tools").addEventListener("click", () => dialog.close(), true);
  const pending = new Set();

  const list = get("select"), history = get("[data-history]"), replay = get("[data-replay]"), trail = get("input");
  const seek = bar.querySelector("input"), play = bar.querySelector("[data-play]");
  let session, request;
  function entry(r) {
    return live && r.map && known(states[r.id]?.state) && states[r.id].matic_entry_id;
  }
  async function read(path) {
    const response = await host.hass.fetchWithAuth(`/api/matic_robot/${path}`, { cache: "no-store", signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error(response.status === 403 ? "No permission to read Matic data." : `Matic data unavailable (${response.status}).`);
    return response.json();
  }
  function clear(r) {
    r.fix = r.from = r.pose = undefined;
    r.history = [];
    r.fixture.trail = [];
  }
  function exit() {
    session.robot.next = 0;
    clear(session.robot);
    session = undefined;
    bar.hidden = true;
    wake();
    refresh();
  }
  bar.querySelector("[data-exit]").onclick = exit;
  play.onclick = () => {
    if (session.time >= +seek.max) session.time = +seek.min;
    session.playing = !session.playing;
    session.last = performance.now();
    play.textContent = session.playing ? "Pause" : "Play";
  };
  seek.oninput = () => { session.time = +seek.value; session.last = performance.now(); session.changed = true; };
  dialog.onclose = () => { request = null; };
  trail.onchange = () => { robots.find((r) => r.id === dialog.dataset.matic).trail = trail.checked; };
  history.onclick = replay.onclick = async ({ currentTarget }) => {
    const r = robots.find((r) => r.id === dialog.dataset.matic), id = entry(r), token = request = {};
    const valid = () => request === token && dialog.open && id === entry(r);
    if (!id) return;
    error.textContent = "";
    history.disabled = replay.disabled = true;
    try {
      const data = await read(`runs/${encodeURIComponent(id)}${currentTarget === replay ? `?trail=${encodeURIComponent(list.value)}` : ""}`);
      if (!valid()) return;
      if (data.map_session_key !== r.map.key || !verified(r.map, await read(`household_map/${encodeURIComponent(id)}`))) throw new Error("Map changed. Recalibrate before replaying.");
      if (!valid()) return;
      if (currentTarget === history) {
        const choices = new Map();
        for (const run of data.runs) for (const ref of run.trails) {
          if (ref.id === "live" || ref.map_session_key !== r.map.key) continue;
          choices.set(ref.id, new Option(new Date(ref.started_at).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }), ref.id));
        }
        if (!choices.size) throw new Error("No archived trails for this map.");
        list.replaceChildren(...choices.values());
        list.hidden = replay.hidden = false;
        history.hidden = true;
      } else {
        const points = recording(r.map, data);
        clear(r);
        session = { robot: r, id, points, playing: true, last: performance.now(), time: points[0].t };
        r.next = performance.now() + 5000;
        seek.min = points[0].t;
        seek.max = points.at(-1).t;
        play.textContent = "Pause";
        bar.hidden = false;
        dialog.close();
        wake();
        setView(r.floor.id);
        refresh();
      }
    } catch (e) { if (valid()) error.textContent = e.message; }
    finally { if (valid()) history.disabled = replay.disabled = false; }
  };

  async function poll(r, id) {
    const token = r.reading = {};
    const watching = session;
    let data;
    try {
      // Archive access is admin-only even for a user allowed to see the live map.
      if (watching?.robot === r) await read(`runs/${encodeURIComponent(id)}?coverage=live`);
      data = await read(`household_map/${encodeURIComponent(id)}`);
    }
    catch { /* Lost access or connection: drop measured positions and use the area sensor. */ }
    if (r.reading !== token) return;
    r.reading = null;
    if (id !== entry(r) || watching !== session) return;
    if (session?.robot === r) {
      if (!data || !verified(r.map, data)) exit();
      return;
    }
    const fix = data && current(r.map, data, Date.now() / 1000);
    r.next = performance.now() + (data ? 900 : 10000);
    if (!fix) {
      if (r.fix) { clear(r); refresh(); }
      return;
    }
    if (fix.t <= r.fix?.t) return;
    if (!continuous(r.fix, fix)) clear(r);
    r.from = r.pose;
    r.start = performance.now();
    r.fix = fix;
    r.history = [...r.history.slice(-47), fix];
  }

  let lastFrame = 0;
  function frame(now) {
    if (now - lastFrame < 40) return;
    lastFrame = now;
    for (const r of robots) {
      const id = entry(r), watching = session?.robot === r;
      if (!id || (!watching && states[r.id].state === "docked")) continue;
      if (!r.reading && now >= r.next) {
        r.next = now + 5000;
        poll(r, id);
      }
      if (watching) {
        const s = session, points = s.points;
        if (!s.playing && !s.changed) continue;
        if (s.playing) s.time = Math.min(+seek.max, s.time + Math.max(0, now - s.last) * +bar.querySelector("select").value / 1000);
        s.changed = false;
        s.last = now;
        if (s.time >= +seek.max) { s.playing = false; play.textContent = "Play"; }
        seek.value = s.time;
        const i = points.findLastIndex((p) => p.t <= s.time), a = points[i], b = points[i + 1];
        const gap = b?.cut && s.time > a.t + 0.1;
        r.pose = gap ? undefined : !b || b.cut ? a : between(a, b, (s.time - a.t) / (b.t - a.t));
        r.history = points.slice(Math.max(0, i - 47), i + 1);
        bar.querySelector("output").textContent = new Date(s.time * 1000).toLocaleTimeString() + (gap ? " · gap" : "");
      } else {
        if (!r.fix) continue;
        if (Date.now() / 1000 - r.fix.t > 5) { clear(r); refresh(); continue; }
        if (r.pose === r.fix && !r.fixture.trail?.length && !r.trail) continue;
        const k = Math.min(1, Math.max(0, (now - r.start) / 900));
        r.pose = !r.from || k === 1 ? r.fix : between(r.from, r.fix, k);
      }
      const time = watching ? session.time : Date.now() / 1000;
      r.fixture.trail = r.pose && r.trail && (watching || states[r.id].state === "cleaning") ? r.history.filter((p) => time - p.t < 30 && p.t <= r.pose.t).map((p) => ({ ...p, age: time - p.t })) : [];
      const previousRoom = r.anchor.room, hidden = r.anchor.el.hidden;
      locate(r);
      if (!watching && (hidden || previousRoom !== r.anchor.room)) refresh();
      else redraw(r.floor.id);
    }
  }

  function locate(r) {
    const { id, key, anchor, fixture, pose, floor } = r;
    const s = states[id], sensor = states[`sensor.${key}_current_area`];
    const demo = !live && !sensor && ["cleaning", "docked"].includes(s?.state);
    const area = (sensor?.state ?? "").trim().toLowerCase().replace(/^the\s+/, "");
    const docked = s?.state === "docked";
    const watching = session?.robot === r;
    const room = pose ? floor.slabs.find(({ rect: [x, z, w, d] }) => pose.x >= x && pose.x <= x + w && pose.z >= z && pose.z <= z + d)?.room : docked || demo ? fixture.room : config?.matics?.[id]?.rooms[area]?.[0];
    const point = pose ? [pose.x, pose.z] : !watching && known(s?.state) && (docked || demo ? [fixture.x, fixture.y] : spots[room]);
    fixture.yaw = pose?.yaw;
    fixture.reported = !point ? null : demo ? undefined : point;
    anchor.el.hidden = !point;
    anchor.el.classList.toggle("matic-cleaning", s?.state === "cleaning");
    anchor.el.classList.toggle("matic-problem", states[`binary_sensor.${key}_problem`]?.state === "on");
    anchor.room = point ? room : undefined;
    if (point) [anchor.x, anchor.z] = point;
  }

  function update() {
    if (session && entry(session.robot) !== session.id) return exit();
    for (const r of robots) {
      const id = entry(r);
      if (r.entry !== id || (session?.robot !== r && states[r.id]?.state === "docked")) {
        r.entry = id;
        r.reading = null;
        r.next = 0;
        clear(r);
      }
      locate(r);
    }
    const floor = document.querySelector('#nav [aria-current="true"]')?.dataset.view;
    const lost = robots.find(({ anchor }) => anchor.floor === floor && anchor.el.hidden);
    missing.hidden = !!session || !lost;
    if (lost) {
      missing.textContent = `${house.entities[lost.id].name} · ${states[lost.id]?.state || "unavailable"} · Location unknown`;
      missing.onclick = () => open(lost.id);
    }
    if (!dialog.open) return;
    const { id, key, anchor } = robots.find((r) => r.id === dialog.dataset.matic);
    const s = states[id] ?? {}, state = s.state || "unavailable", battery = states[`sensor.${key}_battery`]?.state;
    const problem = states[`binary_sensor.${key}_problem`]?.state === "on", low = states[`binary_sensor.${key}_low_charge`]?.state === "on";
    const trip = s.water_refill === "waiting_for_refill" ? "Waiting for a refill" : s.water_refill === "heading_to_sink" || s.going_to === "sink" ? "Heading to the sink" : s.going_to ? "On its way" : "";
    const room = house.rooms[anchor.room]?.name || "Location unknown";
    get("[data-status]").textContent = [state[0].toUpperCase() + state.slice(1), room, trip, problem && "Needs attention", low && "Low charge", s.recharge_and_resume && "Task on hold"].filter(Boolean).join(" · ");
    get("small").textContent = known(battery) ? `Battery ${battery}%` : "Battery unknown";
    const active = ["cleaning", "paused", "returning"].includes(state), toDock = state === "idle" || !!s.going_to;
    const busy = !!session || pending.has(id) || !known(state);
    start.hidden = active;
    start.disabled = busy || state !== "docked" || problem || low || !!s.recharge_and_resume;
    stop.hidden = !active && !toDock;
    stop.disabled = busy || stop.hidden;
    stop.textContent = toDock ? "Send to dock" : "Stop clean & dock";
    sink.disabled = busy || !["docked", "idle"].includes(state) || !!s.recharge_and_resume;
  }

  function open(id) {
    if (session) return;
    const r = robots.find((item) => item.id === id);
    get("section").hidden = !entry(r);
    trail.checked = !!r.trail;
    history.hidden = history.disabled = replay.disabled = false;
    list.hidden = replay.hidden = true;
    list.replaceChildren();
    dialog.dataset.matic = id;
    get("h2").textContent = house.entities[id].name;
    error.textContent = "";
    dialog.show();
    update();
  }

  for (const button of [start, stop, sink]) button.onclick = async () => {
    if (session || !dialog.open) return;
    const id = dialog.dataset.matic, label = button.textContent;
    update();
    if (button.disabled || button.hidden || label !== button.textContent) return;
    const s = states[id];
    pending.add(id);
    error.textContent = "";
    update();
    try {
      if (!live) {
        Object.assign(s, { state: button === start ? "cleaning" : button === sink ? "idle" : "docked", going_to: null, water_refill: button === sink ? "waiting_for_refill" : null });
        refresh();
      } else if (button === start) await send("matic_robot", "run_selected_plan", { entity_id: id, run_behavior: "intelligent" });
      else if (button === sink) await send("vacuum", "send_command", { entity_id: id, command: "sink_summon" });
      else if (s.state === "idle" || s.going_to) await send("vacuum", "return_to_base", { entity_id: id });
      else await send("matic_robot", "stop_intelligent_cleaning", { entity_id: id, include_unmanaged: true });
      if (dialog.dataset.matic === id) dialog.close();
    } catch (e) {
      if (dialog.dataset.matic === id) error.textContent = e.message || String(e);
    } finally {
      pending.delete(id);
      update();
    }
  };
  update();
  return { open, update, frame, get replaying() { return !!session; } };
}
