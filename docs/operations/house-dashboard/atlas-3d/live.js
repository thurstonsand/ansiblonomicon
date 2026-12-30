import { scenesOf, swatch, tint } from "./scenes.js";

export function weather({ config, states }) {
  const { state, attributes: a } = states["weather.forecast_home"] ?? { attributes: {} };
  return { lat: config.latitude, lon: config.longitude, condition: state, cloud: a.cloud_coverage ?? 0, temperature: a.temperature, dewPoint: a.dew_point, humidity: a.humidity, wind: a.wind_speed ?? 0, from: a.wind_bearing ?? 0 };
}

export function connect(host, house, states) {
  const { config } = host;
  const rooms = new Map(config.floors.flatMap((f) => f.rooms.map((r) => [r.id, r])));
  const thermostats = new Map(config.thermostats.map((t) => [t.entity, t.statusEntity]));
  const ids = new Set([...Object.keys(house.entities), ...(JSON.stringify(config).match(/[a-z_]+\.[a-z_][a-z0-9_]+/g) ?? [])]);
  // A state, even an unavailable one, distinguishes a smart fixture from a plain bulb.
  const seen = new Set(), fixtures = Object.values(house.rooms).map((room) => ({ room, lights: room.lights, controls: room.controls, lightName: room.lightName }));
  const scenes = new Map(), selectors = new Map();
  let registry, devices, previous, connected;
  function catalog(hass) {
    registry = hass.entities;
    devices = hass.devices;
    selectors.clear();
    scenes.clear();
    for (const r of rooms.values()) if (r.scenes) scenes.set(r.id, [...r.scenes]);
    for (const [id, entry] of Object.entries(registry ?? {})) {
      if (entry.platform !== "hue" || entry.hidden) continue;
      if (id.startsWith("select.") && id.endsWith("_scene")) selectors.set(entry.device_id, id);
      if (!id.startsWith("scene.")) continue;
      const area = entry.area_id || devices?.[entry.device_id]?.area_id;
      if (!rooms.get(area)?.hueScenes || rooms.get(area).scenes) continue;
      if (!scenes.has(area)) scenes.set(area, []);
      scenes.get(area).push({ entity: id });
    }
    for (const id of Object.keys(hass.states)) {
      if (/^(scene\.|select\..+_scene$|(?:binary_sensor|sensor)\.(?:main|second)_floor_matic_|light\..+_segment_\d+$)/.test(id)) ids.add(id);
    }
  }
  function sync(force = false) {
    const hass = host.hass, current = hass.states;
    if (!previous || registry !== hass.entities || devices !== hass.devices) { catalog(hass); force = true; }
    if (connected !== hass.connected) { connected = hass.connected; force = true; }
    if (!force && !Array.from(ids).some((id) => previous[id] !== current[id])) return false;
    previous = current;
    for (const id of ids) {
      const row = current[id], a = row?.attributes ?? {}, model = house.entities[id];
      const s = { ...a, state: connected === false ? "unavailable" : row?.state ?? "unavailable", name: model?.name ?? a.friendly_name ?? id, last_changed: row?.last_changed, last_updated: row?.last_updated };
      if (id.startsWith("light.")) {
        const modes = a.supported_color_modes ?? [];
        s.dims = modes.some((m) => m !== "onoff" && m !== "unknown");
        s.colors = modes.some((m) => ["xy", "hs", "rgb", "rgbw", "rgbww"].includes(m));
        s.rgb = a.rgb_color;
        if (Array.isArray(a.entity_id) && a.entity_id.length) {
          s.members = a.entity_id;
          for (const member of s.members) ids.add(member);
        }
        const segments = a.group_entities?.map((key) => current[key]?.attributes.rgb_color);
        if (segments?.length && segments.every(Boolean)) s.segments = segments;
      }
      if (thermostats.has(id)) {
        const companion = current[thermostats.get(id)]?.attributes;
        s.action = a.hvac_action ?? companion?.hvac_action ?? "idle";
        s.humidity = a.current_humidity ?? companion?.current_humidity;
        s.hvac_modes = a.hvac_modes ?? [];
        [s.min_temp, s.max_temp] = config.thermostatScale;
      }
      states[id] = s;
      if (row) seen.add(id);
    }
    for (const { room, lights, controls, lightName } of fixtures) {
      room.lights = lights.filter((id) => seen.has(id));
      room.controls = controls.filter((c) => seen.has(c.entity));
      room.lightName = room.lights.length === 1 && room.lights[0] === "light.garage_opener_light" ? states[room.lights[0]].name : lightName;
    }
    return true;
  }
  sync();
  const available = (id) => !!states[id] && !["unknown", "unavailable"].includes(states[id].state);
  async function send(domain, service, data) {
    const hass = host.hass;
    if (hass.connected === false) throw new Error("Home Assistant disconnected");
    for (const id of [data.entity_id].flat()) {
      const state = hass.states[id]?.state;
      if (!state || state === "unavailable" || (state === "unknown" && !id.startsWith("scene."))) throw new Error(`${states[id]?.name ?? id} unavailable`);
    }
    await hass.callService(domain, service, data);
  }
  function activate(entity) {
    return registry?.[entity]?.platform === "hue" ? send("hue", "activate_scene", { entity_id: entity, dynamic: true }) : send(entity.split(".")[0], "turn_on", { entity_id: entity });
  }
  function selected({ entity, activeWhen: rule }) {
    const scene = rule ? rule.scene : entity;
    if (scene) {
      const name = host.hass.states[scene]?.attributes.name;
      if (!name || states[selectors.get(registry?.[scene]?.device_id)]?.state !== name) return false;
    }
    if (!rule) return true;
    const members = rule.group ? states[rule.group]?.members : rule.lights;
    return !!members?.length && members.every((id) => {
      const s = states[id];
      return s?.state === rule.state && (!rule.colorTempKelvin || (s.brightness === rule.brightness && s.color_mode === "color_temp" && Math.round(1e6 / s.color_temp_kelvin) === Math.round(1e6 / rule.colorTempKelvin)));
    });
  }
  function choices(id) {
    const options = [];
    for (const spec of scenes.get(id) ?? []) {
      const key = spec.entity, row = host.hass.states[key];
      if (!row || row.state === "unavailable") continue;
      const name = spec.name ?? row.attributes.name ?? host.hass.formatEntityName(row, { type: "entity" });
      const preset = scenesOf(id).find(([, s]) => s.name === name || (name === "Nutcracker" && s.name === "Christmas tree"))?.[1];
      const color = "rgb(255,214,160)";
      options.push({ key, name, on: selected(spec), swatch: preset ? swatch(preset) : color, tint: preset ? tint(preset) : color });
    }
    return options;
  }
  function group(id, room) {
    const r = rooms.get(room);
    return r?.controls?.find((c) => c.entity === id || states[c.entity]?.members?.includes(id))?.entity ?? r?.group ?? id;
  }
  function targets(id) {
    const whole = rooms.get(id)?.group;
    if (whole && available(whole)) return [whole];
    return [...new Set(house.rooms[id].lights.map((l) => {
      const target = group(l, id);
      return available(target) ? target : l;
    }))].filter(available);
  }
  function power(id, on) {
    const r = rooms.get(id), schedule = r?.hold?.scenes;
    if (!on && schedule?.length) {
      const now = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: host.hass.config.time_zone }).format(new Date());
      const sorted = schedule.toSorted((a,b) => a.from.localeCompare(b.from));
      return activate((sorted.findLast((s) => s.from <= now) ?? sorted.at(-1)).entity);
    }
    const lights = targets(id);
    if (lights.length) return send("light", on ? "turn_off" : "turn_on", { entity_id: lights });
  }
  return { sync, send, activate, choices, group, power, targets, available, hold: (id) => rooms.get(id)?.hold };
}
