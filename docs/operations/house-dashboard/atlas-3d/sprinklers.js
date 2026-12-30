import * as THREE from "three";
import "./sprinklers.css";

// Grounds is schematic. Head and aim in survey inches, on the lawn and mulch polygons in the two yard models.
const throws = {
  roadside: [-279, 965, -279, 764],
  front_lawn: [471, 956, 740, 941],
  front_plants: [344, 788, 548, 824],
  back_lawn: [830, -165, 573, -101],
  side_lawn: [-227, 149, -214, 397],
};

function spray(yard, [x, z, tx, tz]) {
  const origin = new THREE.Vector3(x / 12, yard.heightAt(x / 12, z / 12) + 0.32, z / 12);
  const angle = Math.atan2(tz - z, tx - x), range = Math.hypot(tx - x, tz - z) / 12;
  const ends = [], drops = [];
  // Each streak follows one parabola. The jet breaks up into a wider, shorter fringe of fine drops.
  for (let i = 0; i < 1100; i++) {
    const fringe = Math.random() ** 3, length = range * (1 - 0.56 * fringe + 0.1 * (Math.random() - 0.5));
    const a = angle + (Math.random() - 0.5) * (0.031 + 0.56 * fringe);
    const dx = length * Math.cos(a), dz = length * Math.sin(a), dy = yard.heightAt(origin.x + dx, origin.z + dz) - origin.y;
    const rise = length * (0.19 + (Math.random() - 0.5) * (0.015 + 0.2 * fringe));
    const phase = Math.random(), speed = Math.sqrt(32.2 / (8 * rise));
    for (const tail of [0, 0.004 + 0.014 * Math.random()]) {
      ends.push(dx, dy, dz);
      drops.push(phase, speed, rise, tail);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(ends, 3));
  geometry.setAttribute("drop", new THREE.Float32BufferAttribute(drops, 4));
  geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), range * 1.5);
  const water = new THREE.LineSegments(geometry, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { time: { value: 0 } },
    vertexShader: `attribute vec4 drop; uniform float time; varying float alpha;
      void main() {
        float t = max(0., fract(drop.x + time * drop.y) - drop.w);
        vec3 p = position * t;
        p.y += 4. * drop.z * t * (1. - t);
        alpha = (.24 + .55 * t) * (.5 + .5 * drop.x);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
      }`,
    fragmentShader: `varying float alpha; void main() { gl_FragColor = vec4(.76, .91, 1., alpha); }`,
  }));
  water.position.copy(origin);
  const head = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.08, 0.4, 10), new THREE.MeshBasicMaterial({ color: 0x161a1a }));
  head.position.y = -0.18;
  water.add(head);
  water.renderOrder = 5; // Like rain, draw after the yard's fading ground and trees.
  water.visible = false;
  return water;
}

export function sprinklers({ scene, camera, renderer, yard, config, states, send, redraw, live }) {
  const { markers, zones, controller, history, lastRun } = config.irrigation;
  const stage = renderer.domElement.parentElement, panel = document.createElement("dialog");
  panel.className = "irrigation";
  panel.setAttribute("aria-labelledby", "irrigation-title");
  panel.innerHTML = `<header><h2 id="irrigation-title"></h2><button aria-label="Close">×</button></header>
    <div role="status"></div><label>Auto-stop <output></output><input aria-label="Manual run duration" type="range" min="1" max="15" value="15">
    <small>Manual runs bypass rain and weather protection.</small></label>
    <button class="command"></button><dl><dt>Last stopped</dt><dt>Runtime</dt><dd></dd><dd></dd></dl>
    <small>History offline · showing last known completion</small><div role="alert"></div>`;
  stage.append(panel);
  const get = (q) => panel.querySelector(q), duration = get("input"), command = get(".command");
  get("header button").onclick = () => panel.close();
  panel.setAttribute("closedby", "any");
  duration.oninput = () => { get("output").textContent = `${duration.value} min`; };
  const pending = new Set(), timers = new Map();
  let selected;
  if (!live) {
    states[controller] ??= { state: "on" };
    for (const zone of Object.values(zones)) {
      states[zone.enabled] ??= { state: "on" };
      states[zone.running] ??= { state: "off" };
      states[zone.entity] ??= { state: "idle" };
    }
  }
  function simulate(zone, seconds) {
    const timer = timers.get(zone);
    if (timer) {
      clearTimeout(timer.id);
      timers.delete(zone);
      states[lastRun] = { state: new Date().toISOString(), last_run_station: zone.station, last_run_duration: Math.round((Date.now() - timer.start) / 1000) };
      const log = states[history] ??= { runs: {} };
      log.state = states[lastRun].state;
      log.log_available = true;
      (log.runs ??= {})[zone.station] = { ended_at: log.state, duration_seconds: states[lastRun].last_run_duration };
    }
    states[zone.running].state = seconds ? "on" : "off";
    states[zone.entity].state = seconds ? "running" : "idle";
    if (seconds) timers.set(zone, { start: Date.now(), id: setTimeout(() => simulate(zone, 0), seconds * 1000) });
    refresh();
  }
  const heads = Object.entries(markers).map(([id, point]) => {
    const button = document.createElement("button"), water = spray(yard, throws[id]);
    button.className = "sprinkler";
    button.dataset.sprinkler = id;
    button.hidden = true;
    button.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 20h10M6 19v-4h4v4M5 15h6M8 12Q11 2 19 7M11 12q5-5 10 0"/></svg><span></span>`;
    stage.append(button);
    scene.add(water);
    const zone = zones[point.zone];
    button.onclick = () => {
      selected = zone;
      get("h2").textContent = Object.values(markers).filter((m) => m.zone === point.zone).map((m) => m.name).join(" + ");
      get("[role=alert]").textContent = "";
      duration.value = 15;
      duration.oninput();
      panel.showModal();
      refresh();
    };
    return { button, water, point, zone };
  });
  function info(zone) {
    const running = states[zone.running]?.state, status = states[zone.entity]?.state;
    const available = ["on", "off"].includes(running) && status && !["unknown", "unavailable"].includes(status);
    const active = available && running === "on", stop = active || status === "waiting";
    const blocked = !available ? "Offline" : stop ? "" : states[controller]?.state !== "on" ? "Controller disabled" : states[zone.enabled]?.state !== "on" ? "Zone disabled" : "";
    return { active, stop, blocked, status: !available ? "Offline" : active ? "Watering" : status.replaceAll("_", " ") };
  }
  command.onclick = async () => {
    const zone = selected, { stop, blocked } = info(zone), minutes = duration.valueAsNumber;
    if (blocked || pending.has(zone) || (!stop && (!Number.isInteger(minutes) || minutes < 1 || minutes > 15))) return;
    if (!live) return simulate(zone, stop ? 0 : minutes * 60);
    pending.add(zone);
    get("[role=alert]").textContent = "";
    refresh();
    try {
      await send("opensprinkler", stop ? "stop" : "run_station", { entity_id: zone.entity, ...(!stop && { run_seconds: minutes * 60, queue_option: "append" }) });
    } catch (error) {
      if (selected === zone) get("[role=alert]").textContent = error.message;
    } finally {
      pending.delete(zone);
      refresh();
    }
  };
  function updateLabels() {
    const log = states[history], latest = states[lastRun];
    for (const { button, zone, point } of heads) {
      const { active, stop, blocked, status } = info(zone);
      let run = log?.runs?.[zone.station];
      if (latest?.last_run_station === zone.station && Date.parse(latest.state) > (run ? Date.parse(run.ended_at) : -Infinity))
        run = { ended_at: latest.state, duration_seconds: latest.last_run_duration };
      const age = Math.floor((Date.now() - Date.parse(run?.ended_at)) / 60000);
      const elapsed = !run ? "No runs" : age < 1 ? "Just stopped" : age < 60 ? `${age}m ago` : age < 1440 ? `${Math.floor(age / 60)}h ago` : `${Math.floor(age / 1440)}d ago`;
      button.classList.toggle("watering", !!active);
      button.title = `${point.name} · ${status} · ${elapsed}`;
      button.setAttribute("aria-label", button.title);
      button.lastElementChild.textContent = stop || status === "Offline" ? status : elapsed;
      if (!panel.open || zone !== selected) continue;
      get("[role=status]").textContent = live ? status : `Preview · ${status}`;
      get("label").hidden = stop;
      duration.disabled = !!blocked || stop || pending.has(zone);
      command.disabled = !!blocked || pending.has(zone);
      command.textContent = pending.has(zone) ? "Sending…" : blocked || (stop ? "Stop" : "Run");
      get("dd").textContent = run ? new Date(run.ended_at).toLocaleString(undefined, { timeZone: "America/New_York", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "Not recorded";
      const s = run?.duration_seconds;
      get("dd:last-child").textContent = Number.isFinite(s) ? `${Math.floor(s / 60)}m ${s % 60}s` : "Unknown";
      get("dl + small").hidden = (!live && !log) || (log?.log_available && Date.now() - Date.parse(log.state) < 180000);
    }
  }
  function refresh() { updateLabels(); redraw(); }
  updateLabels();
  setInterval(updateLabels, 15000);
  const p = new THREE.Vector3();
  return { refresh, frame(time, view, room) {
    const { clientWidth: w, clientHeight: h } = renderer.domElement;
    const placed = [], edge = w <= 800 ? 22 : 56;
    let moving = false;
    for (const { button, water, point, zone } of heads) {
      const show = room ? room === (point.room === "backyard" ? "back_yard" : point.room) : view === "yard";
      p.copy(water.position).project(camera);
      button.hidden = !show || Math.abs(p.x) > 1 + (view === "yard" ? 80 / w : 0) || Math.max(Math.abs(p.y), Math.abs(p.z)) > 1;
      if (!button.hidden) {
        const x = THREE.MathUtils.clamp((1 + p.x) * w / 2, edge, w - edge);
        let y = Math.min((1 - p.y) * h / 2, h - 44);
        for (const other of placed) if (Math.abs(x - other.x) < edge * 2 && Math.abs(y - other.y) < 46) y = other.y < 46 ? other.y + 46 : other.y - 46;
        placed.push({ x, y });
        button.style.transform = `translate(${x}px,${y}px)`;
      }
      water.visible = show && !!info(zone).active;
      if (water.visible) { water.material.uniforms.time.value = time; moving = true; }
    }
    return moving;
  } };
}
