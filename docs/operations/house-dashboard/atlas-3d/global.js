import { svg } from "./icons.js";
import { lightRange } from "./controls/picker.js";
import "./global.css";

function homeScenes(hass, area) {
  return Object.values(hass?.entities ?? {}).flatMap(({ entity_id: id, platform, hidden, area_id, device_id }) => {
    if (platform !== "hue" || !id.startsWith("scene.") || hidden || (area_id || hass.devices?.[device_id]?.area_id) !== area) return [];
    const s = hass.states[id];
    if (!s) return [];
    const name = hass.formatEntityName?.(s, { type: "entity" }) ?? s.attributes.friendly_name ?? id;
    return [{ id, name, disabled: s.state === "unavailable" }];
  }).sort((a, b) => a.name.localeCompare(b.name));
}

export function globals({ states, config, house, openRoom, send, targets, live, available, more, refresh, lights: controls }) {
  const { override, lamps = [] } = config, rooms = config.floors.flatMap((f) => f.rooms);
  const lights = () => [...new Set([...Object.values(house.rooms).flatMap((r) => r.lights), ...lamps.map((l) => l.entity)])];
  const on = (id) => states[id]?.state === "on";
  const ready = (id) => ["on", "off"].includes(states[id]?.state);
  const doors = rooms.filter((r) => /^(lock|cover)\./.test(r.entity));
  const unsecured = () => doors.filter(({ entity }) => available(entity)).filter(({ entity }) => entity.startsWith("lock.")
    ? states[entity]?.state === "unlocked" : ["open", "opening"].includes(states[entity]?.state));
  if (!live) {
    states[override] ??= { state: "off" };
    for (const { entity, name } of lamps) states[entity] ??= { name, state: "off", brightness: 180 };
  }

  const trigger = document.createElement("button"), desk = document.createElement("dialog");
  trigger.id = "house-tools";
  trigger.setAttribute("aria-label", "House controls and room list");
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.innerHTML = `<svg viewBox="0 0 24 24"><path d="M3 7h4m5 0h9M3 17h9m5 0h4"/><circle cx="9.5" cy="7" r="2.5"/><circle cx="14.5" cy="17" r="2.5"/></svg><span hidden>Auto-lock paused</span>`;
  document.querySelector("#tools").prepend(trigger);
  desk.id = "house-desk";
  desk.setAttribute("aria-label", "House controls and room list");
  desk.innerHTML = `<header>House<button aria-label="Close">${svg("close")}</button></header>
    <section><div hidden><span></span><button id="all-off">Turn all off</button></div>
    <div hidden><span></span><button id="secure-house">Secure</button></div>
    <div><span>Auto-lock &amp; close<small></small></span><button id="auto-lock"></button></div></section>
    <p role="alert"></p><div id="house-lamps"></div><h2>Rooms</h2><nav></nav>`;
  document.body.append(desk);
  if (window.atlasHost?.immersive) {
    const menu = document.createElement("button");
    menu.setAttribute("aria-label", "Home Assistant menu");
    menu.innerHTML = `<svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg>`;
    menu.onclick = () => window.atlasHost.menu();
    trigger.after(menu);
    const toolbar = document.createElement("button");
    toolbar.textContent = "Show Home Assistant toolbar";
    toolbar.onclick = () => { window.parent.location.search = "?toolbar"; };
    desk.append(toolbar);
  }
  const get = (selector) => desk.querySelector(selector), stamp = trigger.querySelector("span"), error = get("[role=alert]");
  trigger.onclick = () => { desk.showModal(); desk.scrollTop = 0; update(); };
  get("header button").onclick = () => desk.close();
  desk.onkeydown = (e) => { if (e.key === "Escape") e.stopPropagation(); };
  desk.onpointerdown = (e) => {
    const b = desk.getBoundingClientRect();
    if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) desk.close();
  };

  async function act(request, simulate) {
    error.textContent = "";
    try {
      if (live) await request();
      else { simulate(); refresh(); update(); }
    } catch (e) { error.textContent = e.message || "Could not complete that action."; }
  }
  const off = get("#all-off"), secure = get("#secure-house"), policy = get("#auto-lock");
  off.onclick = () => act(() => {
    const available = [...new Set([...Object.keys(house.rooms).flatMap(targets), ...lamps.map((l) => l.entity)])].filter(ready);
    if (available.length) return send("light", "turn_off", { entity_id: available });
  }, () => { for (const id of lights()) if (on(id)) states[id].state = "off"; });
  secure.onclick = () => act(() => Promise.all(unsecured().map(({ entity }) => entity.startsWith("lock.")
    ? send("lock", "lock", { entity_id: entity }) : send("cover", "close_cover", { entity_id: entity }))), () => {
    for (const { entity } of unsecured()) {
      if (entity.startsWith("lock.")) states[entity].state = "locked";
      else Object.assign(states[entity], { state: "closed", current_position: 0 });
    }
  });
  const toggle = (id) => act(() => send(id.split(".")[0], on(id) ? "turn_off" : "turn_on", { entity_id: id }),
    () => { states[id].state = on(id) ? "off" : "on"; });
  policy.onclick = () => toggle(override);
  get("section small").textContent = doors.map((d) => d.mapNote ?? d.name).join(" · ");

  const showLamps = lamps.map(({ entity, name, sceneArea }) => {
    const lampName = name;
    const tile = document.createElement("section");
    tile.innerHTML = `<div><button class="lamp-toggle">${svg("power")}<b></b></button><output></output><button class="lamp-more">•••</button></div>
      <input type="range" min="1" max="255"><div class="home-scenes"></div>`;
    get("#house-lamps").append(tile);
    const power = tile.querySelector("button"), detail = tile.querySelector(".lamp-more"), slider = tile.querySelector("input"), output = tile.querySelector("output"), scenes = tile.querySelector(".home-scenes");
    tile.querySelector("b").textContent = name;
    power.onclick = () => toggle(entity);
    detail.setAttribute("aria-label", `${name} details`);
    detail.onclick = () => { desk.close(); more(entity); };
    slider.setAttribute("aria-label", `${name} brightness`);
    const percent = () => `${Math.round(slider.valueAsNumber / 255 * 100)}%`;
    let editing = false, previous;
    lightRange(slider, (brightness) => {
      editing = true;
      slider.ariaValueText = output.value = percent();
      controls.previewLight(entity, { brightness });
    }, (brightness) => {
      editing = false;
      controls.settle(entity, brightness);
    }, () => { editing = false; controls.cancelLight(entity); update(); });
    return () => {
      power.setAttribute("aria-pressed", on(entity));
      power.disabled = slider.disabled = !ready(entity);
      if (!editing) {
        slider.value = on(entity) ? states[entity].brightness ?? 255 : 1;
        slider.ariaValueText = output.value = !ready(entity) ? "Unavailable" : on(entity) ? percent() : "Off";
      }
      if (!sceneArea) return;
      const choices = live ? homeScenes(window.atlasHost?.hass, sceneArea) : [{ name: "Relax", brightness: 110 }, { name: "Read", brightness: 230 }];
      const key = JSON.stringify(choices);
      if (key === previous) return;
      previous = key;
      scenes.replaceChildren(...choices.map(({ id, name, disabled, brightness }) => {
        const b = document.createElement("button");
        b.textContent = name;
        b.setAttribute("aria-label", `${name} for ${lampName}`);
        b.disabled = !!disabled;
        b.onclick = () => act(() => send("hue", "activate_scene", { entity_id: id, dynamic: true }),
          () => Object.assign(states[entity], { state: "on", brightness }));
        return b;
      }));
    };
  });

  const list = Object.entries(house.rooms).sort(([, a], [, b]) => a.name.localeCompare(b.name)).map(([id, room]) => {
    const b = document.createElement("button");
    b.dataset.destination = id;
    b.textContent = room.name;
    b.onclick = () => { desk.close(); openRoom(id); };
    get("nav").append(b);
    return () => b.classList.toggle("lit", room.lights.some(on));
  });
  function update() {
    stamp.hidden = !on(override);
    if (!desk.open) return;
    const count = lights().filter(on).length, open = unsecured();
    off.parentElement.hidden = !count || document.body.classList.contains("focused");
    off.previousElementSibling.textContent = `${count} ${count === 1 ? "light" : "lights"} on`;
    secure.parentElement.hidden = !open.length;
    secure.previousElementSibling.textContent = open.map((r) => r.mapNote ?? r.name).join(" · ");
    policy.disabled = !ready(override);
    policy.textContent = policy.disabled ? "Unavailable" : on(override) ? "Resume" : "Pause";
    for (const show of [...showLamps, ...list]) show();
  }
  update();
  return { update };
}
