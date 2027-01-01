import * as THREE from "three";
import { Reflector } from "three/addons/objects/Reflector.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Floor, CUT, FULL, OUTLINE, PORCH } from "./house.js";
import { loadFans, loadRoom } from "./room.js";
import oak from "./white-oak.webp";
import { MODES, aim, respond, targets, commitClimate } from "./climate.js";
import { connect, weather as homeWeather } from "./live.js";
import { globals } from "./global.js";
import { matics } from "./matics.js";
import { sprinklers } from "./sprinklers.js";
import dashboard from "../dashboard.json";
import { SETS } from "./controls/index.js";
import { whereabouts } from "./pets.js";
import chance from "./pets/poses/chance-door.json";
import { Porch } from "./porch.js";
import house from "./dist/house.json";
import packed from "./dist/packed/rooms.json";
import yardData from "./dist/yard.json";
import { attach, expected, fetched, pace, stash, streaming } from "./stream.js";
import { loadTree, putAway, treeStands } from "./tree.js";
import { svg } from "./icons.js";
import * as meter from "./meter.js";
import { overlay } from "./ui.js";
import { pointers, single } from "./pointers.js";
import { EASE, appear } from "./motion.js";
import { redraw as redrawGlass } from "./controls/light.js";
import { SCENES, drift, drifts, join, plays, scenesOf, swatch, tint as hue, usual } from "./scenes.js";
import { REACH, Yard, contains } from "./yard.js";
import { Weather, bearing, sky, sunAt, CONDITIONS } from "./sky.js";

const $ = (s) => document.querySelector(s);
const json = (url) => fetch(url).then((r) => { if (!r.ok) throw new Error(`${url}: ${r.status}`); return r.json(); });
const renderer = new THREE.WebGLRenderer({ canvas: $("#scene"), antialias: true, alpha: true });
let dirty = true;
attach(renderer, () => { dirty = true; });
meter.begin(renderer.getContext());
renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
/** The weather now, kept for the next visit so that one can start from it without waiting. */
const host = window.atlasHost, config = host?.config ?? dashboard.views[0].cards[0];
const remembered = JSON.parse(localStorage.getItem("weather"));
let lastRain = remembered?.lastRain;
const forecast = async () => {
  const r = host ? homeWeather(host.hass) : await json("weather.json");
  if (CONDITIONS[r.condition]?.rain) lastRain = Date.now();
  localStorage.setItem("weather", JSON.stringify({ ...r, lastRain }));
  return r;
};
const params = new URLSearchParams(host ? "ui" : location.search);
const today = new Date(), [month, day] = (params.get("date") ?? `${today.getMonth() + 1}-${today.getDate()}`).split("-").map(Number);
const midnight = new Date(today.getFullYear(), month - 1, day).getTime(), festive = treeStands(new Date(midnight));
if (!festive) putAway(house);
// a closet that is only a view into its room has a bake of its own, and is otherwise part of that room
const within = Object.fromEntries(Object.entries(house.rooms).flatMap(([id, r]) => (r.within ? [[id, r.within]] : []))), home = (id) => within[id] ?? id;
for (const { slabs } of house.floors) for (const s of slabs) s.room = home(s.room);
for (const id of Object.keys(within)) delete house.rooms[id];
const roomsOn = (floor) => Promise.all(Object.keys(house.modeled).filter((id) => house.rooms[home(id)].floor === floor).map((id) => loadRoom(packed.rooms[id], id, home(id), festive && id === "breakfast_nook" ? (version, options) => loadTree(house, packed.plain.tree[version], options) : undefined)));
// the page opens on the main floor; `finish` adds each other floor once its rooms arrive
const plain = fetched(packed.plain.light, "arrayBuffer"), wanted = Promise.all([loadFans(packed.plain.fan), roomsOn("main"), remembered ?? forecast(), new THREE.TextureLoader().loadAsync(oak)]);
await plain;
const { front } = house.floors.find((d) => d.id === "main"), { back } = house.floors.find((d) => d.id === "basement");
const yard = new Yard(yardData, month - 1, { ...front, ...Object.fromEntries(["plants", "trees", "lawn", "mulch"].map((k) => [k, [...front[k], ...back[k]]])) });
const [buildFan, modeled, report, grain] = await wanted, lightmap = new Uint8Array(await plain);
grain.wrapS = grain.wrapT = THREE.RepeatWrapping;
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const STILL = params.has("still");

// ---- standalone preview data never supplies device state to the HA card
const states = {};
for (const [id, e] of Object.entries(house.entities)) states[id] = { ...e, state: id.startsWith("light.") ? "off" : e.state };
const set = (id, patch) => Object.assign(states[id], patch);
const light = (id, rgb, brightness = 200) => set(id, { state: "on", rgb, brightness });
/** Puts a room in a scene. */
function play(id, scene) {
  for (const l of house.rooms[id].lights) join(states[l], l, scene);
}
const TV = "media_player.living_room_living_room", DOOR = "lock.foyer_front_door", OPEN = "binary_sensor.front_door_contact", GARAGE = "cover.garage_door";
const POD = "media_player.main_bedroom_homepod", MATIC = "vacuum.main_floor_matic", CHARGE = "sensor.nausea_charging";
const THERMOSTATS = config.thermostats.map((t) => t.entity);
// Keep the fixture index independent of which HA states have arrived so far.
const roomOf = Object.fromEntries(Object.entries(house.rooms).flatMap(([id, r]) => r.lights.map((l) => [l, id])));
const ha = host && connect(host, house, states);
if (!ha) {
play("living_room", "tokyo");
play("main_bedroom", "pensive");
play("breakfast_nook", "evening");
light("light.screened_porch_string_lights", [255, 184, 104], 200);
light("light.thurston_office_wall_wash_left", [90, 150, 255]);
light("light.thurston_office_wall_wash_right", [255, 90, 170]);
light("light.thurston_office_iris", [255, 140, 90]);
for (const id of Object.keys(states)) {
  if (id.startsWith("media_player.")) states[id].state = "idle";
  if (id.startsWith("vacuum.")) states[id].state = "docked";
}
for (const id of THERMOSTATS) set(id, { state: "heat", hvac_modes: Object.keys(MODES), min_temp: 50, max_temp: 90, current_temperature: 71, humidity: 30, temperature: 71, target_temp_low: 68, target_temp_high: 75, action: "idle" });
set(OPEN, { state: "off" });
set(POD, { volume_level: 0.31 });
set(TV, { state: "off" });
set("binary_sensor.basement_door_contact", { state: "off" });
}
states[PORCH.entity] = { name: "Front door camera", state: "clear", parcel: false };

// some devices drop the 3D view, one of them when the doorbell's video starts, and the browser may refuse a new one for a while; the page starts over as soon as it can have one
renderer.domElement.addEventListener("webglcontextlost", () => {
  meter.note("lost", { held: Math.round(held() / 1e6) }); meter.send();
  if (porch.stop) sessionStorage.setItem("stills", "1");
  porch.still();
  const again = setInterval(() => { if (document.createElement("canvas").getContext("webgl2")) { clearInterval(again); location.reload(); } }, 2000);
}, { once: true });
// At one pixel to a point, twigs, leaves and rooflines crawl as the camera turns. A desktop draws finer than its screen and lets the browser shrink it, unless its frames prove too slow.
const desktop = matchMedia("(hover: hover) and (pointer: fine)").matches;
let strained = false;
const finest = () => (desktop && !strained ? 2 : Math.min(devicePixelRatio, 2));
let SHARP = finest();
renderer.setPixelRatio(SHARP);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, 1, 4, 1600);
const controls = new OrbitControls(camera, renderer.domElement);
Object.assign(controls, { enableDamping: !reduced.matches, dampingFactor: 0.12, minPolarAngle: 0.02, maxPolarAngle: 1.2, minDistance: 18, maxDistance: 760, zoomToCursor: true });

// ---- the sun's view of the whole house, redrawn only when the sun moves
const STOREY = { basement: -9.6, main: 0, second: 107 / 12 };
const depthMap = (size) => {
  const target = new THREE.WebGLRenderTarget(size, size, { format: THREE.RedFormat, depthTexture: new THREE.DepthTexture(size, size, THREE.UnsignedIntType) });
  Object.assign(target.depthTexture, { compareFunction: THREE.LessEqualCompare, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  return target;
};
// one map covers the lot; a second frames just the open room, fine enough for chair legs and window bars
const shadow = depthMap(1), roomShadow = depthMap(3072);
const shared = {
  oakGrain: { value: grain },
  shadowMap: { value: shadow.depthTexture }, shadowMatrix: { value: new THREE.Matrix4() }, sunDir: { value: new THREE.Vector3(0, 1, 0) },
  sunColor: { value: new THREE.Vector3() }, skyColor: { value: new THREE.Vector3() }, snow: { value: 0 }, wet: { value: 0 }, indoors: { value: 1 },
  net: { value: new THREE.Vector4() }, mesh: { value: new THREE.Vector2(0, 1) }, // the screened porch's
  backlight: { value: 0 }, cloudBreaks: { value: 0 }, cloudCover: { value: 0 }, drying: { value: 0 }, pollen: { value: 0 }, focusDistance: { value: 0 },
  ...yard.cover, sides: { value: new THREE.Vector4(1, 1, 1, 1) }, // the open room's west, east, north and south walls: 1 up, 0 lowered
};
const floors = {}, planOf = (id) => house.floors.find((d) => d.id === id);
planOf("second").wellsBelow = planOf("main").wells;
function stand(id, rooms) {
  const f = (floors[id] = new Floor(planOf(id), house.rooms, lightmap, shared, buildFan, rooms));
  scene.add(f.group);
  f.uniforms.storey.value = f.group.position.y = STOREY[id];
  return f;
}
for (const { inside, head, sheer } of planOf("main").porches ?? []) { shared.net.value.fromArray(inside).divideScalar(12); shared.mesh.value.set(head / 12, sheer); }
stand("main", modeled);
const caster = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), casting = new THREE.Scene(), roomCasting = new THREE.Scene();
const roomCaster = new THREE.Mesh(undefined, caster), treeCaster = new THREE.Mesh(undefined, caster), roomShadowMatrix = new THREE.Matrix4();
roomCasting.add(roomCaster, treeCaster);
const strays = [];
function shade(f) {
  const add = (to, geometry) => { const mesh = new THREE.Mesh(geometry, caster); mesh.position.y = STOREY[f.id]; to.add(mesh); }, walls = f.casters();
  for (const to of [casting, roomCasting]) add(to, walls);
  for (const leaf of f.walkout ?? []) for (const to of [casting, roomCasting]) {
    const own = new THREE.Mesh(leaf.geometry, caster);
    own.position.copy(leaf.position);
    own.position.y += STOREY[f.id];
    to.add(own);
    strays.push(() => { own.rotation.y = leaf.rotation.y; });
  }
  for (const m of f.modeled.values()) {
    for (const g of [m.far.surface, m.far.loose.tree]) if (g) add(casting, g);
    // what comes and goes casts from wherever it is now; seen from close by, its shadow needs the shape that is drawn
    for (const [name, body] of Object.entries(m.moves)) for (const to of [casting, roomCasting]) {
      const own = new THREE.Mesh(m.far.moves[name].surface, caster), base = new THREE.Matrix4().makeTranslation(0, STOREY[f.id], 0);
      own.matrixAutoUpdate = false;
      to.add(own);
      strays.push(() => { own.visible = body.visible; own.matrix.multiplyMatrices(base, body.matrix); own.matrixWorldNeedsUpdate = true; if (to === roomCasting) { own.visible &&= dressed === m; own.geometry = m.shown.moves[name].surface; } });
    }
  }
}
shade(floors.main);
let dressed = null; // the modeled room drawn in full
function cast(target, scene, matrix, center, half, direction) {
  const eye = new THREE.OrthographicCamera(-half, half, half, -half, 10, 290);
  eye.position.copy(center).addScaledVector(direction, 120);
  eye.lookAt(center);
  eye.updateMatrixWorld();
  matrix.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, eye);
  renderer.setRenderTarget(null);
}
/** `closer` redraws only what the open room sees; by night there is nothing to redraw. */
const castShadow = (direction, closer) => meter.timed("shadows", () => castAll(direction, closer));
function castAll(direction, closer) {
  const sunny = now.sun[0] > 0.002;
  if (sunny && shadow.width === 1) {
    shadow.setSize(roomShadow.width, roomShadow.height);
    for (const plant of yard.planting.casters(caster)) {
      casting.add(plant);
      roomCasting.add(plant.clone());
    }
  }
  if (sunny) for (const place of strays) place();
  if (sunny && !closer) cast(shadow, casting, shared.shadowMatrix.value, new THREE.Vector3(38, 4, 40), 78, direction);
  else if (!sunny && !applySky.cast) renderer.initRenderTarget(shadow);
  if (dressed) {
    const { floor } = house.rooms[dressed.room], box = floors[floor].roomBox(dressed.room), size = box.getSize(new THREE.Vector3());
    roomCaster.geometry = dressed.shown.surface;
    treeCaster.visible = !!dressed.shown.loose.tree;
    if (treeCaster.visible) treeCaster.geometry = dressed.shown.loose.tree;
    roomCaster.position.y = treeCaster.position.y = STOREY[floor];
    if (sunny) cast(roomShadow, roomCasting, roomShadowMatrix, box.getCenter(new THREE.Vector3()).setY(STOREY[floor] + 4), Math.hypot(size.x, size.z) / 2 + 2.5, direction);
  }
  for (const m of modeled) {
    const fine = sunny && m === dressed, u = m.uniforms; // by night the finer map may never have been drawn
    u.roomShadow.value = (fine ? roomShadow : shadow).depthTexture;
    u.roomShadowMatrix.value = fine ? roomShadowMatrix : shared.shadowMatrix.value;
    u.shadowEase.value.set(...(fine ? [0.05, 0.0001] : [0.2, 0.0005]));
  }
}

// ---- time and weather: the real ones unless the testing drawer overrides them
const real = { condition: report.condition, cloud: report.cloud, temperature: report.temperature, dewPoint: report.dewPoint, humidity: report.humidity, wind: report.wind, from: report.from };
const preview = { live: true, hour: 0, ...real };
if (params.has("hour")) Object.assign(preview, { live: false, hour: +params.get("hour"), condition: params.get("sky") ?? "sunny", cloud: +(params.get("cloud") ?? 0) });
const clock = () => (preview.live ? Date.now() : midnight + preview.hour * 3600000);
// the spots each pet has, as { "mochi-armchair": room }; ?pets shows them all at once
const { haunts } = packed, spots = (who) => Object.keys(haunts).filter((n) => n.startsWith(`${who}-`)).map((n) => n.split("-")[1]);
// when someone was last at the front door and when a package came, for the real time or as pretended; ?caller puts someone there
const porch = new Porch($("#porch"), !!sessionStorage.getItem("stills")), pretend = { seen: params.has("caller") ? Date.now() : 0, parcel: 0 };
let door = { seen: 0, parcel: 0 };
const since = (what, ms) => { const at = pretend[what] || (preview.live ? door[what] : 0); return Date.now() - at < ms ? at : 0; };
const parcelled = () => since("parcel", 7200000), visited = () => since("seen", 120000);
/** A visitor holds a pet's interest for ten minutes, a package until it is brought in or for two hours. */
const caller = () => since("seen", 600000) || parcelled();
function answer() {
  const seen = visited(), parcel = parcelled(), kind = seen ? "person" : parcel ? "package" : undefined, state = kind ?? "clear", s = states[PORCH.entity];
  porch.update(kind, seen || parcel);
  if (s.state !== state || s.parcel !== !!parcel) { set(PORCH.entity, { state, parcel: !!parcel }); refresh(); }
  dirty = true;
}
const letIn = (f) => f.pets(packed, (who, where) => params.has("pets") || whereabouts(who, spots(who), clock(), caller()) === where, () => (dirty = true));
letIn(floors.main);
Object.assign(yard.uniforms, shared);
yard.footprint(floors.main, false);
const roof = new THREE.Mesh(floors.main.exterior(), yard.roofMaterial);
roof.visible = false;
yard.group.add(roof);
scene.add(yard.group);
const sheltered = planOf("main").slabs.filter((s) => s.room !== "wood_deck" && !s.open).map((s) => s.rect.map((v) => v / 12));
const decks = planOf("main").decks.flatMap((d) => d.parts.map((points) => points.map(([x, z]) => [x / 12, z / 12])));
const weather = new Weather((x, z) => (decks.some((d) => contains(d, x, z)) ? 0 : yard.heightAt(x, z)), (x, z) => sheltered.some(([a, b, w, d]) => x > a - 1.2 && z > b - 1.2 && x < a + w + 1.2 && z < b + d + 1.2));
scene.add(weather.group);
const windows = floors.main.modeled.get("front_yard").uniforms;
let now = null, aiming, dressing, reflectedSky;
/** Everything here can fade, but what stands whole is drawn without blending, nearest first, so the graphics card works out only the surface in front. It more than halves the time a picture takes. `sheer` marks what is see-through even then. */
const whole = (m) => m.blending === THREE.NoBlending;
renderer.setTransparentSort((a, b) => a.groupOrder - b.groupOrder || a.renderOrder - b.renderOrder || whole(b.material) - whole(a.material) || (whole(a.material) ? a.z - b.z : b.z - a.z) || a.id - b.id);
const settle = ({ material: m }) => { if (m?.transparent && m.depthWrite && !m.userData.sheer) m.blending = (m.uniforms?.opacity.value ?? m.opacity) > 0.999 ? THREE.NoBlending : THREE.NormalBlending; };
const LABEL = { sunny: "Sunny", "clear-night": "Clear", partlycloudy: "Partly cloudy", cloudy: "Cloudy", rainy: "Rain", pouring: "Heavy rain", snowy: "Snow", "snowy-rainy": "Sleet", fog: "Fog", lightning: "Lightning", "lightning-rainy": "Thunderstorm", windy: "Windy", "windy-variant": "Windy", hail: "Hail", exceptional: "Severe weather" };
const unlit = new THREE.Color();
function applySky() {
  const w = preview.live ? real : preview, ms = clock();
  now = sky(ms, report, w, preview.live ? lastRain : undefined);
  [now.low, now.middle, now.high].forEach((band, i) => windows.yardSky.value[i].fromArray(band).divideScalar(255));
  shared.cloudCover.value = now.cloud;
  shared.skyColor.value.set(...now.ambient);
  shared.sunColor.value.set(...now.sun);
  shared.sunDir.value.copy(now.direction);
  shared.indoors.value = 1 + 2.2 * now.day; // eyes adapt to a room by day; without this it reads as dusk
  shared.wet.value = now.rain ? 1 : 0;
  shared.snow.value = now.snow ? 0.92 : 0;
  if (now.sun[0] > 0.002 || !applySky.cast) castShadow(now.direction);
  applySky.cast = true;
  aiming = expected(Promise.all(modeled.map((m) => m.aim(now)))).then(() => { dirty = true; });
  const [bx, bz] = bearing(w.from + 180), speed = w.wind * 1.467 * 0.6;
  weather.uniforms.wind.value.set(bx * speed, bz * speed);
  weather.uniforms.amount.value = now.rain;
  weather.flakes.amount.value = now.snow;
  const tone = 0.35 + 0.6 * now.day;
  weather.uniforms.light.value.set(tone * 0.86, tone * 0.93, tone);
  const root = document.documentElement;
  root.style.setProperty("--sky-high", `rgb(${now.high.map(Math.round)})`);
  root.style.setProperty("--sky-low", `rgb(${now.low.map(Math.round)})`);
  root.style.setProperty("--sky-stops", now.clear ? `rgb(${now.middle.map(Math.round)}) 32%, var(--sky-low) ${100 - 42 * now.clear}%` : "var(--sky-low)");
  root.dataset.theme = now.day > 0.42 ? "light" : "dark";
  unlit.setRGB(...[0.12, 0.13, 0.14].map((v) => v + 0.45 * now.day));
  const d = new Date(ms);
  const zone = { timeZone: "America/New_York" };
  $("#clock").innerHTML = d.toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit", ...zone }).replace(/\s?([AP]M)/, "<small>$1</small>");
  $("#date").textContent = d.toLocaleDateString("en-US", { weekday: "long", day: "numeric", month: "long", ...zone });
  drawDay((ms - new Date(ms).setHours(0, 0, 0, 0)) / 3600000, ms);
  $("#weather").textContent = Number.isFinite(w.temperature) ? `${Math.round(w.temperature)}° ${LABEL[w.condition === "sunny" && now.elevation < 0 ? "clear-night" : w.condition] ?? w.condition}` : "Weather unavailable";
  dirty = true;
}
/** What closed rooms may keep of their full versions, in bytes: enough to go back to the last few at once. */
const KEEP = 160e6, held = () => modeled.reduce((sum, m) => sum + m.far.bytes + (m.whole?.bytes ?? 0), 0);
/** Lets go of the rooms closed longest ago until the rest fit. */
function spare() {
  let sum = 0;
  const kept = modeled.filter((m) => m.whole && m.shown === m.far).sort((a, b) => b.closed - a.closed);
  for (const m of kept) if ((sum += m.whole.bytes) > KEEP) m.release();
}
/** The picture as it stands, laid over the scene and faded out, so a change of detail under it does not jump. */
function veil() {
  if (!tween && !STILL && !reduced.matches && draws) meter.timed("snapshot", cover);
}
function cover() {
  const c = document.createElement("canvas"), { width, height } = renderer.domElement;
  draw(performance.now() / 1000, 0); // what is drawn can be read only until the browser shows it
  Object.assign(c, { width, height, className: "veil" });
  c.getContext("2d").drawImage(renderer.domElement, 0, 0);
  renderer.domElement.after(c);
  c.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 280, easing: "ease-out" }).finished.then(() => c.remove());
}
/** Draws one modeled room in full and the rest light, each once that version has the current sun and lamps on it. Fetching starts with the tap, so it is under way while the camera moves. */
async function dress(id) {
  const turn = dress.turn, asked = performance.now(), ready = modeled.some((m) => m.room === id && m.whole), next = [false, true].flatMap((itself) => modeled.filter((m) => m.room === id && (m.id === id) === itself)); // the room itself after its closet, since the last one dressed gets the fine shadows
  const wear = async (m, detail) => {
    for (let aimed, lit, open; turn === dress.turn && m.shown !== detail && (aimed !== now || open !== m.open || lit !== m.lit.join());) {
      aimed = now; lit = m.lit.join(); open = m.open;
      await Promise.all([m.aim(aimed, detail), detail.reach(m.lit, open)]);
    }
    if (turn !== dress.turn || m.shown === detail) return;
    veil();
    detail.light.tend(1); detail.shares.tend(1);
    floors[house.rooms[m.room].floor].show(m, detail);
    if (detail === m.far) m.closed = performance.now();
    dressed = detail === m.far ? null : m;
    castShadow(now.direction, true);
    dirty = true;
  };
  const details = await Promise.all(next.map((m) => m.full())).catch((error) => { if (turn === dress.turn || error.name !== "AbortError") throw error; });
  if (turn !== dress.turn) return;
  for (const m of modeled) if (m.shown !== m.far && !next.includes(m)) await wear(m, m.far);
  for (const [i, m] of next.entries()) await wear(m, details[i]);
  if (turn !== dress.turn) return;
  // a room that turns to full detail once the camera has stopped is seen popping in
  if (id && next.length) meter.note("open", { room: id, ms: Math.round(performance.now() - asked), late: tween ? 0 : Math.round(performance.now() - Math.max(landed, asked)), ready, held: Math.round(held() / 1e6) });
  spare();
  dress.idle?.();
}

/** Adds a floor to the house once its rooms, their light and this sun's bounce are ready. */
async function finish(id) {
  const started = performance.now(), rooms = await roomsOn(id);
  for (let aimed; aimed !== now;) { aimed = now; await Promise.all(rooms.map((m) => { m.sun = aimed; return m.far.bounce.aim(aimed); })); }
  const f = stand(id, rooms);
  modeled.push(...rooms);
  shade(f);
  letIn(f);
  // The main view includes the walkout. Link its programs alongside the main floor's if it arrives during startup.
  if (id === "basement" && !draws && cold) await build(f.group);
  meter.note("floor", { floor: id, ms: Math.round(performance.now() - started) });
  castShadow(now.direction);
  dirty = true;
}

/** The sun's arc in the preview panel. */
function drawDay(hour, ms) {
  const start = new Date(ms).setHours(0, 0, 0, 0), up = (h) => sunAt(start + h * 3600000, report.lat, report.lon).elevation;
  const W = 272, at = (h) => [13 + (h / 24) * (W - 26), 46 - up(h) * 0.5], path = Array.from({ length: 97 }, (_, i) => at(i / 4).map((v) => v.toFixed(1)).join()).join(" "), [x, y] = at(hour);
  $("#arc").innerHTML = `<clipPath id="above"><rect width="${W}" height="46"/></clipPath><path class="land" d="M0 46H${W}"/><polyline class="night" points="${path}"/><polyline class="sunlit" clip-path="url(#above)" points="${path}"/><circle class="${y < 46 ? "sunlit" : "night"}" cx="${x}" cy="${y}" r="7"/>`;
}

// ---- views
const ORDER = ["second", "main", "basement"];
const NAMES = { second: "Second", main: "Main", basement: "Basement" };
let view = "main", room = null, tween = null;
pace.flying = () => !!tween && draws > 0;
/** Where each floor sits and how much of it shows. Below the floor in view, storeys close up into a solid house. */
function arrange(view) {
  const hidden = (id) => ({ x: 0, y: STOREY[id], z: 0, opacity: 0, cut: CUT / 12, dim: 1 }), whole = (id, dim) => ({ ...hidden(id), opacity: 1, cut: FULL / 12, dim });
  const out = { second: hidden("second"), main: hidden("main"), basement: hidden("basement"), yard: { opacity: 1, dim: 1 } };
  if (view === "all") {
    const wide = !upright(), middle = floorBounds("main", 0).getCenter(new THREE.Vector3());
    ORDER.forEach((id, i) => {
      const c = floorBounds(id, 0).getCenter(new THREE.Vector3()), at = (i - 1) * (wide ? 64 : 66);
      out[id] = { x: middle.x - c.x + (wide ? at : 0), y: 0, z: middle.z - c.z + (wide ? 0 : at), opacity: 1, cut: CUT / 12, dim: 1 };
    });
    out.yard = { opacity: 0, dim: 1 };
  } else if (view === "yard" || (view === "basement" && room === "back_yard")) Object.assign(out, { main: whole("main", 1), basement: whole("basement", 1) });
  else if (view === "basement" && room === "covered_deck") out.basement = whole("basement", 1);
  else if (view === "basement") Object.assign(out, { basement: { ...hidden("basement"), opacity: 1 }, yard: { opacity: room === "basement" ? 1 : 0, dim: 1 } });
  else if (view === "second") Object.assign(out, { second: { ...hidden("second"), opacity: 1 }, main: whole("main", 0.42), basement: whole("basement", 0.42), yard: { opacity: 1, dim: 0.42 } });
  else Object.assign(out, { main: { ...hidden("main"), opacity: 1 }, basement: whole("basement", 1) });
  return out;
}
function floorBounds(id, y) {
  const b = new THREE.Box3(), { slabs, walls } = planOf(id);
  for (const [x, z, w, d] of [...slabs.filter((s) => !s.open).map((s) => s.rect), ...walls]) b.expandByPoint(new THREE.Vector3(x / 12, y, z / 12)).expandByPoint(new THREE.Vector3((x + w) / 12, y + CUT / 12, (z + d) / 12));
  return b;
}
let anim = arrange(view);

function groupOf(id) {
  const fixture = house.floors.flatMap((d) => d.fixtures).find((f) => f.entity === id);
  if (ha) return ha.group(id, fixture.room);
  return house.rooms[fixture.room].controls.find((c) => entityIds(c.entity).includes(id))?.entity ?? id;
}
const entityIds = (id) => states[id].members || [id];
const isOn = (id) => ha ? states[id]?.state === "on" : entityIds(id).some((m) => states[m].state === "on");
const more = (id) => id === POD && skin ? skin.speaker() : host ? host.more(id) : toast(states[id].name);
async function request(operation) {
  try { await operation; }
  catch (error) { ha.sync(true); refresh(); toast(error.message ?? String(error)); }
}
function call(service, id, data = {}) {
  if (ha) return request(ha.send(...service.split("."), { entity_id: id }));
  if (stress.late && /^(switch|media_player|fan)\./.test(id)) {
    toast(`Waiting for ${states[id].name}`);
    setTimeout(() => { set(id, data); refresh(); }, 2500);
    return;
  }
  for (const m of entityIds(id)) set(m, data);
  if (!skin || !/^(lock|cover)\./.test(id)) toast(`Simulated ${service} · ${states[id].name}`);
  refresh();
}
const toggle = (id) => call(`${id.split(".")[0]}.turn_${isOn(id) ? "off" : "on"}`, id, { state: isOn(id) ? "off" : "on" });
function toggleRoom(id) {
  const { lights, name } = house.rooms[id], on = lit(id), scene = !on && usual(id, moment());
  if (ha) {
    if (!ha.targets(id).length) return toast(`${name} · Unavailable`);
    feedback = { id, on: !on, until: performance.now() + 3500 };
    return request(ha.power(id, on).catch((error) => {
      if (feedback?.id === id) feedback = null;
      throw error;
    }));
  }
  if (scene) return act.scene(scene, id);
  for (const l of lights) states[l].state = on ? "off" : "on";
  toast(`Simulated ${on ? "off" : "on"} · ${name}`);
  refresh();
}
const moment = () => ({ hour: (clock() - midnight) / 3600000, tv: states[TV].state !== "off" }), playing = (id) => { const { lights } = house.rooms[id]; return lit(id) ? scenesOf(id).find(([key]) => lights.every((l) => plays(states[l], l, key)))?.[0] : undefined; };
const lit = (id) => house.rooms[id].lights.some((l) => states[l].state === "on");
let toastTimer, feedback;
function toast(text) {
  $("#toast").textContent = text;
  $("#toast").classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => $("#toast").classList.remove("show"), 1600);
}

// ---- camera
function frame(bounds, polar, azimuth) {
  const center = bounds.getCenter(new THREE.Vector3()), dir = new THREE.Vector3().setFromSphericalCoords(1, polar, azimuth), probe = camera.clone();
  const { width, height } = renderer.domElement.getBoundingClientRect(), pad = insets();
  const box = { l: (pad.left / width) * 2 - 1, r: 1 - (pad.right / width) * 2, b: (pad.bottom / height) * 2 - 1, t: 1 - (pad.top / height) * 2 };
  const corners = [];
  for (const x of [bounds.min.x, bounds.max.x]) for (const y of [bounds.min.y, bounds.max.y]) for (const z of [bounds.min.z, bounds.max.z]) corners.push(new THREE.Vector3(x, y, z));
  let lo = 12, hi = 760, target = center.clone(), ok = target;
  for (let i = 0; i < 26; i++) {
    const d = (lo + hi) / 2;
    target = center.clone();
    let span;
    for (let j = 0; j < 4; j++) {
      probe.position.copy(target).addScaledVector(dir, d);
      probe.lookAt(target);
      probe.updateMatrixWorld();
      const p = corners.map((c) => c.clone().project(probe));
      const x = [Math.min(...p.map((q) => q.x)), Math.max(...p.map((q) => q.x))], y = [Math.min(...p.map((q) => q.y)), Math.max(...p.map((q) => q.y))];
      span = [x[1] - x[0], y[1] - y[0]];
      const half = Math.tan((camera.fov * Math.PI) / 360) * d;
      const right = new THREE.Vector3().setFromMatrixColumn(probe.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(probe.matrixWorld, 1);
      target.addScaledVector(right, ((x[0] + x[1]) / 2 - (box.l + box.r) / 2) * half * camera.aspect).addScaledVector(up, ((y[0] + y[1]) / 2 - (box.b + box.t) / 2) * half);
    }
    if (span[0] <= box.r - box.l && span[1] <= box.t - box.b) { hi = d; ok = target.clone(); } else lo = d;
  }
  return { target: ok, position: ok.clone().addScaledVector(dir, hi) };
}
/** Taller than wide: the panel comes up from the bottom. Otherwise it stands at the side. index.html draws the same line. */
const upright = () => innerHeight > innerWidth;
/** The part of the screen that controls leave free. Offsets ignore the slide and fade the panel opens with. */
function insets() {
  if (skin && room) {
    const panel = $("#panel"), side = getComputedStyle(panel).getPropertyValue("--dock").trim() === "side";
    return { left: side ? Math.max(12, innerWidth - panel.offsetLeft - panel.offsetWidth) : 12, right: side ? innerWidth - panel.offsetLeft + 8 : 12, top: upright() ? $("#top").getBoundingClientRect().bottom + 8 : 16, bottom: side ? 12 : innerHeight - panel.offsetTop + 12 };
  }
  if (skin && !room) {
    const { bottom } = $("#top").getBoundingClientRect(), bar = $("#bar").getBoundingClientRect();
    if (bar.height > bar.width) {
      const left = bar.left < innerWidth / 2;
      return { left: left ? bar.right + 6 : 8, right: left ? 8 : innerWidth - bar.left + 6, top: upright() ? bottom + 8 : 16, bottom: innerHeight - bar.bottom + 8 };
    }
    return { left: 14, right: 14, top: upright() ? bottom + 14 : 16, bottom: innerHeight - bar.top + 12 };
  }
  const [panel, nav, top] = ["#panel", "#nav", "#top"].map($), short = innerHeight <= 640, weather = $("#weather").parentElement, rail = nav.offsetHeight > nav.offsetWidth;
  const sheet = getComputedStyle(panel).getPropertyValue("--dock") === "sheet", side = innerWidth - (room ? panel : nav).offsetLeft;
  if (!sheet) return { left: short ? 14 : 60, right: side + (short ? 10 : 34), top: short ? 34 : 56, bottom: short ? 14 : 36 };
  return { left: 12, right: rail && !room ? side + 6 : 12, top: top.offsetTop + weather.offsetTop + weather.offsetHeight + (short ? 8 : 40), bottom: innerHeight - (room ? panel : rail ? { offsetTop: innerHeight } : nav).offsetTop + 16 };
}
const ANGLE = { yard: [0.86, 0.36], all: [0.5, 0], second: [0.62, 0.16], main: [0.62, 0.16], basement: [0.6, 0.16] };
function go() {
  const layout = arrange(view);
  let b = new THREE.Box3(), [polar, azimuth] = ANGLE[view], high;
  if (upright() && view !== "yard") {
    azimuth = 0;
    if (skin && $("#bar").offsetHeight > $("#bar").offsetWidth) polar = 0.36;
  }
  if (view === "yard") b.set(new THREE.Vector3(-8, -8, -18), new THREE.Vector3(108, 10, 96));
  else for (const id of view === "all" ? ORDER : [view]) b.union(floorBounds(id, 0).translate(new THREE.Vector3(layout[id].x, layout[id].y, layout[id].z)));
  if (room) {
    floors[view].setFocus(room);
    b = floors[view].roomBox(room, true).translate(new THREE.Vector3(0, layout[view].y, 0));
    [polar, azimuth, high = CUT] = house.modeled[room] ?? [0.58, 0.12]; // modeled rooms open to the side that shows most of what is in them, and a tall one says how much of its height to fit
    b.max.y += high / 12;
  }
  const seen = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
  seen.radius ||= 1; // the first view starts from nowhere
  // walking on to the next room keeps the way the viewer faces, until they leave or recenter
  if (room !== go.room || view !== go.view) go.facing = room && go.room && go.view === view ? seen.theta : undefined;
  azimuth = go.facing ?? azimuth;
  const throughTrees = frontVisible() || go.room === "front_yard" || go.view === "yard";
  go.room = room; go.view = view;
  const to = frame(b, polar, azimuth), end = new THREE.Spherical().setFromVector3(to.position.clone().sub(to.target)), walk = to.target.distanceTo(controls.target);
  const path = { a: seen, b: end, turn: Math.atan2(Math.sin(end.theta - seen.theta), Math.cos(end.theta - seen.theta)), lift: Math.max(0, walk * 1.2 - Math.abs(end.radius - seen.radius)) };
  tween = {
    heavy: throughTrees || ORDER.some((id) => anim[id].opacity !== layout[id].opacity),
    start: performance.now(), duration: reduced.matches || STILL || !go.ran ? 1 : Math.min(1500, 700 + 14 * walk + 180 * Math.abs(path.turn)), to, path, layout, focus: ORDER.map((id) => (room && id === view ? 1 : 0)),
    from: { position: camera.position.clone(), target: controls.target.clone(), layout: structuredClone(anim), focus: ORDER.map((id) => floors[id]?.uniforms.focus.value ?? 0) },
  };
  go.rest = to;
  controls.enabled = false;
  dirty = true;
}
let asked = 0;
function setView(next, nextRoom = null, entry) {
  const turn = ++asked, missing = next === "yard" ? [] : (next === "all" ? ORDER : [next]).filter((id) => !floors[id]);
  dress.ahead?.abort();
  dress.turn = turn;
  for (const m of modeled) if (m.room !== nextRoom && m.shown === m.far && !m.whole) m.release();
  if (missing.length) {
    toast(next === "all" ? "Loading the other floors" : `Loading the ${NAMES[next].toLowerCase()} floor`);
    Promise.all(missing.map((id) => coming[id])).then(() => { if (turn === asked) setView(next, nextRoom, entry); });
    return;
  }
  skin?.enter(nextRoom, entry);
  view = next;
  room = nextRoom;
  if (host && room) localStorage.setItem(`atlas:last:${host.hass.user.id}:${view}`, room);
  if (!room) picked = null;
  if (modeled.some((m) => m.id === room)) dressing = dress(room);
  refresh();
  go();
}

// ---- what deserves attention, most urgent first; everything else stays quiet until someone touches the map
function news() {
  const list = [], say = (entity, rank, icon, text, alert) => list.push({ entity, rank, icon, text, alert });
  const door = (lock, contact, name) => { if (states[contact].state === "on") say(lock, 100, "door", `${name} open`, true); else if (states[lock].state !== "locked") say(lock, 90, "unlocked", `${name} ${states[lock].state}`, true); };
  door(DOOR, OPEN, "Front door");
  door("lock.basement_door", "binary_sensor.basement_door_contact", "Basement door");
  if (states[GARAGE].state !== "closed") say(GARAGE, 95, "cover", `Garage ${states[GARAGE].state}`, true);
  for (const f of house.floors.flatMap((d) => d.fixtures)) {
    const s = states[f.entity];
    if (f.entity.startsWith("vacuum.") && s.state === "cleaning") say(f.entity, 60, "robot", "Matic cleaning");
    if (f.entity.startsWith("media_player.") && s.state === "playing") say(f.entity, 50, f.entity === TV ? "tv" : "media", f.entity === TV ? "TV on" : `${s.name} playing`);
    if (f.entity.startsWith("switch.") && s.state === "on") say(f.entity, 40, "switch", "Espresso machine on");
    if (f.entity.startsWith("climate.") && ["heating", "cooling"].includes(s.action)) {
      const target = targets(s).find((t) => s.action.startsWith(t.kind));
      if (target) say(f.entity, 20, "heat", `${s.action === "heating" ? "Heating" : "Cooling"} to ${target.value}°`);
    }
  }
  const p = states[PORCH.entity];
  if (p.state !== "clear") say(PORCH.entity, 85, p.parcel ? "parcel" : "person", p.parcel ? "Package" : "At the door");
  if (states[CHARGE].state === "charging") say(CHARGE, 55, "charge", `Nausea ${Math.round(states["sensor.nausea_battery_level"].state)}%`);
  return list.filter((n) => !stress.missing || !missing(n.entity) || n.icon === "door").sort((a, b) => b.rank - a.rank);
}
let active = new Map(), awake = 0;
const tags = new Map(), anchors = [];
function tag(key, className, onTap, anchor) {
  const el = document.createElement("button");
  el.className = `tag ${className}`;
  el.addEventListener("click", onTap);
  $("#tags").append(el);
  tags.set(key, el);
  anchors.push({ el, key, ...anchor });
  return el;
}
for (const [id, r] of Object.entries(house.rooms)) {
  const [x, z, w, d] = planOf(r.floor).slabs.filter((s) => s.room === id).sort((a, b) => b.rect[2] * b.rect[3] - a.rect[2] * a.rect[3])[0].rect;
  tag(id, "room", (event) => ((skin && r.lights.length) || event.target.closest("i") ? toggleRoom(id) : openRoom(id)), { floor: r.floor, room: id, x: x + w / 2, z: z + d / 2, h: 4, area: w * d });
}
for (const f of house.floors)
  for (const { entity, room, x, y } of f.fixtures)
    if (!entity.startsWith("light.")) tag(entity, "device", () => (skin && entity === POD) || (ha && (entity === "lock.basement_door" || entity.startsWith("media_player."))) ? more(entity) : tapDevice(entity), { floor: f.id, room, also: entity === GARAGE ? "front_yard" : undefined, device: true, x, z: y, h: entity.startsWith("cover.") ? 40 : entity.startsWith("vacuum.") ? 18 : 52 });
tag(CHARGE, "device", () => setView("main", "garage"), { floor: "main", room: "garage", device: true, x: 474, z: 566, h: 60 });
tag(PORCH.entity, "device", () => porch.look(), { floor: "main", device: true, room: chance.room, x: PORCH.x, z: PORCH.z, h: 24 });
for (const id of ORDER) {
  const b = floorBounds(id, 0);
  tag(`floor-${id}`, "storey", () => setView(id), { floor: id, storey: true, x: b.getCenter(new THREE.Vector3()).x * 12, z: b.max.z * 12 + 40, h: 0 });
}
function tapDevice(id, confirmed = false) {
  const s = states[id], domain = id.split(".")[0];
  if (stress.missing && missing(id)) return toast("Unavailable");
  if (!confirmed && skin && (domain === "lock" || domain === "cover")) return skin.doors();
  if (domain === "camera") return porch.look();
  if (domain === "vacuum") return robots.open(id);
  if (confirmed && domain === "lock" && stress.rejectLock) return new Promise((_, reject) => setTimeout(() => reject(Error("Simulated rejection")), 1400));
  if (ha && (!ha.available(id) || (domain === "lock" && !["locked", "unlocked"].includes(s.state)))) return more(id);
  if (domain === "lock") call(s.state === "locked" ? "lock.unlock" : "lock.lock", id, { state: s.state === "locked" ? "unlocked" : "locked" });
  else if (domain === "cover") operate(id);
  else if (domain === "switch") call("switch.toggle", id, { state: s.state === "on" ? "off" : "on" });
  else if (domain === "media_player") call("media_player.media_play_pause", id, { state: s.state === "playing" ? (id === TV ? "off" : "idle") : "playing" });
  else if (domain === "sensor" && ha) more(id);
  else openRoom(anchors.find((a) => a.key === id).room);
}
/** The garage door as Home Assistant reports it: on its way for as long as it takes, then there. Tapping it while it moves stops it. */
let arriving;
function operate(id) {
  const s = states[id], moving = s.state.endsWith("ing"), opens = s.state === "closed";
  clearTimeout(arriving);
  if (moving) return call("cover.stop", id, { state: "open", current_position: floors.main.ajar() });
  call(`cover.${opens ? "open" : "close"}_cover`, id, { state: opens ? "opening" : "closing", current_position: undefined });
  arriving = setTimeout(() => { set(id, { state: opens ? "open" : "closed", current_position: opens ? 100 : 0 }); refresh(); }, STILL || reduced.matches ? 0 : opens ? 130 * (100 - floors.main.ajar()) : 143 * floors.main.ajar());
}
const rank = (a) => (active.has(a.key) ? 1e10 + active.get(a.key).rank : a.device ? 1e8 : (a.area || 0) + (a.room && lit(a.room) ? 1e9 : a.room && house.rooms[a.room].lights.length ? 5e8 : 0));
// WebGL clips outside this depth range even when the projection lands in the middle of the screen.
const inDepth = (p) => p.z >= -1 && p.z <= 1;
function placeTags() {
  const { width, height } = renderer.domElement.getBoundingClientRect(), taken = [], p = new THREE.Vector3(), open = performance.now() < awake;
  const blocks = [...document.querySelectorAll("#top, #nav, #tools")].filter((e) => getComputedStyle(e).visibility !== "hidden").map((e) => e.getBoundingClientRect());
  for (const r of blocks) taken.push([r.left, r.top, r.right, r.bottom]);
  document.body.classList.toggle("awake", open);
  for (const a of anchors.sort((m, n) => rank(n) - rank(m))) {
    const here = view === a.floor || (view === "yard" && a.floor === "main"), loud = active.has(a.key);
    let show = !tween && (a.storey ? view === "all" : room ? here && !!a.device && (room === a.also || (room === a.room && (loud || open))) : view === "all" ? loud && active.get(a.key).alert : here && (loud || (view !== "yard" && (open || (!a.device && lit(a.room))))));
    if (show) {
      const g = floors[a.floor].group.position;
      p.set(a.x / 12 + g.x, a.h / 12 + g.y, a.z / 12 + g.z).project(camera);
      const x = ((p.x + 1) / 2) * width, y = ((1 - p.y) / 2) * height, w = a.el.offsetWidth / 2, h = a.el.offsetHeight / 2;
      const shift = (a.storey ? [0] : [0, 28, -28, 46, -46]).find((s) => !taken.some((t) => x - w < t[2] && x + w > t[0] && y + s - h < t[3] && y + s + h > t[1])) ?? (a.storey || (loud && !a.key.startsWith("climate.")) ? 0 : undefined);
      if (!inDepth(p) || shift === undefined || x < w || y < 0 || x > width - w || y > height) show = false;
      else {
        taken.push([x - w, y + shift - h, x + w, y + shift + h]);
        a.el.style.transform = `translate(${Math.round(x - w)}px, ${Math.round(y + shift - h)}px)`;
      }
    }
    a.el.classList.toggle("show", show);
  }
}
const stress = { missing: false, late: false, rejectLock: false };
const missing = (id) => /^(lock|cover|switch|media_player|vacuum|sensor|fan)\./.test(id);
const available = (id) => ha ? ha.available(id) : !stress.missing || !missing(id);
const spotted = new THREE.Vector3(), skin = params.has("ui") ? overlay({
  available,
  pod: POD,
  states, rooms: house.rooms, anchors, stage: $("#stage"), lit, toggleRoom, openRoom, tapDevice, setView, still: STILL, get act() { return act; }, offers, lamps: (id) => house.rooms[id].lights.map((key) => lamp(key, states[key].name)), ha, more,
  fixtures: () => floors[view].glows.map(({ fixture }) => fixture), reframe: go,
  get active() { return active; }, get view() { return view; }, get room() { return room; }, get flying() { return !!tween; },
  redraw: () => (dirty = true), size: () => renderer.domElement.getBoundingClientRect(), eye: () => camera.matrixWorld.elements.map((v) => v.toFixed(3)).join() + `${view} ${room}`,
  project(a, width, height) {
    if (!floors[a.floor]) return null;
    const g = floors[a.floor].group.position, p = spotted.set(a.x / 12 + g.x, a.h / 12 + g.y, a.z / 12 + g.z).project(camera);
    return inDepth(p) ? [((p.x + 1) / 2) * width, ((1 - p.y) / 2) * height - (a.lift ?? 0)] : null;
  },
  strayed: () => !tween && !!go.rest && (camera.position.distanceTo(go.rest.position) > 0.06 * go.rest.position.distanceTo(go.rest.target) || controls.target.distanceTo(go.rest.target) > 1),
}) : undefined;
/** Touching the map names everything for a few seconds; a minute of nothing returns it to the main floor. */
let sleepTimer, homeTimer;
function wake() {
  if (params.has("bench")) return;
  awake = performance.now() + 7000;
  dirty = true;
  clearTimeout(sleepTimer);
  clearTimeout(homeTimer);
  sleepTimer = setTimeout(() => (dirty = true), 7050);
  if (!robots.replaying) homeTimer = setTimeout(() => { $("#preview").classList.remove("open"); setView("main"); }, 60000);
}
addEventListener("pointerdown", wake, { capture: true });

// ---- panel
let picked = null;
function openRoom(id, light = null) {
  picked = light;
  setView(house.rooms[id].floor, id);
}
const SWATCHES = [[255, 214, 160], [255, 176, 92], [255, 96, 90], [255, 96, 170], [150, 120, 255], [90, 150, 255], [90, 220, 190], [140, 220, 110]];
const edits = new Map(), pending = new Map();
function clearTarget(id) {
  clearTimeout(pending.get(id)?.timer);
  pending.delete(id);
  edits.delete(id);
}
const climate = (id) => { const s = edits.get(id) ?? states[id]; return { kind: "climate", id, available: !ha || ha.available(id), name: s.name, mode: s.state, modes: s.hvac_modes, now: s.current_temperature, humidity: s.humidity, action: s.action, min: s.min_temp, max: s.max_temp, targets: targets(s) }; };
function lamp(id, name) {
  const members = entityIds(id).map((m) => states[m]), { dims, colors, min_color_temp_kelvin, max_color_temp_kelvin, color_temp_kelvin } = states[id];
  return {
    available: !ha || ha.available(id), minKelvin: min_color_temp_kelvin, maxKelvin: max_color_temp_kelvin, kelvin: color_temp_kelvin,
    kind: "light", id, name, dims, on: isOn(id), level: (members.find((m) => m.state === "on") ?? members[0]).brightness ?? 255, palette: colors && SWATCHES, picked: id === picked,
    /** The colors its lamps show at this moment, one each, or one per zone for a single gradient light. */
    shows() {
      const lit = members.filter((s) => s.state === "on");
      return lit.length === 1 && lit[0].segments ? lit[0].segments : lit.map((s) => s.rgb || [255, 214, 160]);
    },
  };
}
/** What the open room offers, for whichever style of controls draws it. */
function offers(id) {
  const r = house.rooms[id], names = new Map(r.controls.map((c) => [c.entity, c.name])), covered = new Set(r.controls.flatMap((c) => entityIds(c.entity)));
  for (const l of r.lights) if (!covered.has(l)) names.set(l, states[l].name);
  const items = [...names].map(([entity, name]) => lamp(entity, name)), now = playing(id);
  if (picked && id === room && !names.has(picked)) items.unshift(lamp(picked, states[picked].name));
  return {
    items: [...THERMOSTATS.filter((t) => anchors.find((a) => a.key === t).room === id).map(climate), ...items],
    scenes: ha ? ha.choices(id) : scenesOf(id).map(([key, s]) => ({ key, name: s.name, swatch: swatch(s), tint: hue(s), on: key === now })),
  };
}
// Keep one request in flight per lamp. Only the latest finger position matters when the bridge catches up.
const drags = new Map(), writes = new Map();
function writeLight(id, levels) {
  const send = () => Promise.all(levels.map((data) => request(data.brightness === 0
    ? ha.send("light", "turn_off", { entity_id: data.entity_id })
    : ha.send("light", "turn_on", data))));
  const next = writes.has(id) ? writes.get(id).then(send) : send();
  writes.set(id, next);
  return next.finally(() => { if (writes.get(id) === next) writes.delete(id); });
}
function previewLight(id, data) {
  if (!ha) return;
  let drag = drags.get(id);
  if (!drag) {
    const before = entityIds(id).filter(ha.available).map((entity_id) => {
      const { state, attributes: attrs } = host.hass.states[entity_id];
      if (state === "off") return { entity_id, brightness: 0 };
      const color = "brightness" in data ? {} : attrs.color_mode === "color_temp" ? { color_temp_kelvin: attrs.color_temp_kelvin } : { rgb_color: attrs.rgb_color };
      return { entity_id, brightness: attrs.brightness, ...color };
    });
    drag = { before };
    drags.set(id, drag);
  }
  drag.latest = data;
  if (!drag.timer && !drag.busy) drag.timer = setTimeout(async () => {
    drag.timer = undefined;
    drag.busy = true;
    await writes.get(id);
    if (drags.get(id) !== drag) return;
    drag.sent = drag.latest;
    await writeLight(id, [{ entity_id: id, ...drag.sent }]);
    drag.busy = false;
    if (drags.get(id) === drag && drag.latest !== drag.sent) previewLight(id, drag.latest);
  }, 125);
}
function finishLight(id, data) {
  const drag = drags.get(id);
  drags.delete(id);
  clearTimeout(drag?.timer);
  if (data) return writeLight(id, [{ entity_id: id, ...data }]);
  if (drag?.sent) return writeLight(id, drag.before);
}
function showLevel(id, brightness) {
  for (const m of entityIds(id)) if (!ha || ha.available(m)) set(m, brightness ? { state: "on", brightness } : { state: "off" });
  dirty = true;
}
const act = {
  toggle, more: host && more,
  speaker(service, data = {}) {
    if (ha) return request(ha.send("media_player", service, { entity_id: POD, ...data }));
    call(`media_player.${service}`, POD, data);
  },
  dim(id, brightness) {
    previewLight(id, { brightness });
    showLevel(id, brightness);
  },
  settle(id, brightness) {
    if (ha) return finishLight(id, { brightness });
    return call(brightness ? "light.turn_on" : "light.turn_off", id, brightness ? { state: "on", brightness } : { state: "off" });
  },
  restore(id, { on, level }) {
    if (ha) { finishLight(id); ha.sync(true); }
    else for (const m of entityIds(id)) set(m, { state: on ? "on" : "off", brightness: level });
    refresh();
  },
  previewLight, cancelLight: (id) => finishLight(id),
  color: (id, rgb) => ha ? finishLight(id, { rgb_color: rgb }) : call("light.turn_on", id, { state: "on", rgb, segments: undefined, scene: undefined }),
  kelvin: (id, color_temp_kelvin) => finishLight(id, { color_temp_kelvin }),
  aim(id, key, value) {
    if (ha && (!edits.has(id) || pending.has(id))) {
      const start = edits.get(id) ?? states[id];
      clearTarget(id);
      edits.set(id, { ...start });
    }
    aim(edits.get(id) ?? states[id], key, value);
    dirty = true;
    return climate(id);
  },
  cancel: ha && ((id) => { clearTarget(id); return climate(id); }),
  mode(id, mode) {
    clearTarget(id);
    if (ha) return request(ha.send("climate", "set_hvac_mode", { entity_id: id, hvac_mode: mode }));
    states[id].state = mode; respond(states[id]); call("climate.set_hvac_mode", id);
  },
  commit(id) {
    if (!ha) return call("climate.set_temperature", id);
    const edited = edits.get(id);
    if (!edited || pending.has(id)) return;
    const current = () => edits.get(id) === edited && states[id].state === edited.state;
    const send = (...args) => current() && ha.send(...args);
    pending.set(id, { timer: setTimeout(() => { clearTarget(id); refresh(); }, 30000) });
    return request(commitClimate(send, id, states[id], edited).catch((error) => {
      if (current()) clearTarget(id);
      throw error;
    }));
  },
  scene(key, id = room) {
    if (ha) return request(ha.activate(key));
    play(id, key); easing = performance.now() + 900; toast(`Simulated scene · ${SCENES[key].name}`); refresh();
  },
};
let easing = 0; // a drifting scene draws sparingly, except while the room is changing over to it
let style = localStorage.controls in SETS ? localStorage.controls : Object.keys(SETS)[0], drawn = null;
const tint = () => drawn?.controls?.tint();
function renderPanel() {
  const panel = $("#panel"), key = `${room} ${picked}`;
  panel.classList.toggle("open", !!room);
  if (!room) return void (drawn = null);
  const offered = offers(room);
  if (drawn?.key === key && !!drawn.controls === !!offered.items.length) return drawn.controls?.update(offered);
  panel.innerHTML = `<header><button id="back" aria-label="Back to floor"><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button><h2>${house.rooms[room].name}</h2>${offered.items.length ? `<select id="style" aria-label="Control style">${Object.entries(SETS).map(([key, s]) => `<option value="${key}"${key === style ? " selected" : ""}>${s.name}</option>`).join("")}</select>` : ""}</header>${offered.items.length ? "<div></div>" : anchors.some((a) => a.also === room) ? "" : '<p class="empty">Nothing to control here yet.</p>'}${house.rooms[room].credit ? `<p class="credit">${house.rooms[room].credit}</p>` : ""}`;
  $("#back").onclick = () => setView(view);
  drawn = { key, controls: offered.items.length ? equip(offered) : null };
  if (offered.items.length) $("#style").onchange = (e) => {
    const before = panel.offsetHeight;
    style = localStorage.controls = e.target.value;
    drawn.controls = equip(offers(room));
    if (upright()) go();
    if (!reduced.matches) panel.animate([{ height: `${before}px` }, { height: `${panel.offsetHeight}px` }], { duration: 300, easing: EASE });
  };
}
/** Fills the open panel with the chosen style's controls, which rise into place one after another. */
function equip(offered) {
  const body = document.createElement("div");
  body.dataset.controls = style;
  $("#panel > div:not(.room-devices)").replaceWith(body);
  const made = SETS[style].render(body, offered, act);
  [...body.children].forEach((el, i) => appear(el, { opacity: 0, translate: "0 14px" }, { duration: 380, delay: 60 + 45 * i }));
  return made;
}
const refresh = () => meter.timed("interface", refreshAll);
const common = { states, config, house, anchors, send: ha?.send, targets: ha?.targets, live: !!ha, more, refresh, openRoom };
const robots = matics({ ...common, host, setView, wake, redraw: (floor) => { if (floors[floor]?.group.visible) dirty = true; } }), desk = globals({ ...common, available, openRoom: skin?.visit ?? openRoom, lights: act });
const irrigation = sprinklers({ ...common, scene, camera, renderer, yard, redraw: () => { dirty = true; } });
function refreshAll() {
  document.body.classList.toggle("focused", !!room);
  for (const b of document.querySelectorAll("[data-view]")) b.setAttribute("aria-current", b.dataset.view === view);
  robots.update();
  desk.update();
  irrigation.refresh();
  const list = news();
  active = new Map(list.map((n) => [n.entity, n]));
  for (const [id, r] of Object.entries(house.rooms)) {
    const el = tags.get(id), on = lit(id);
    if (el.childElementCount !== (r.lights.length ? 2 : 1)) {
      const toggle = skin && r.lights.length;
      if (toggle) el.setAttribute("aria-label", r.lightName ?? `${r.name} lights`);
      el.innerHTML = `<span>${toggle && r.lightName || r.name.replace(/^(Main|Second) Floor /, "")}</span>${r.lights.length ? `<i>${svg("power")}</i>` : ""}`;
      el.classList.toggle("bare", !r.lights.length);
    }
    el.classList.toggle("on", on);
    if (skin && r.lights.length) el.setAttribute("aria-pressed", on);
  }
  for (const a of anchors.filter((a) => a.device)) {
    const s = states[a.key], n = active.get(a.key), domain = a.key.split(".")[0];
    if (a.key === PORCH.entity) {
      const speaking = s.parcel && room === chance.room;
      const { x, z } = speaking ? chance.place : PORCH;
      Object.assign(a, { x, z, h: speaking ? 32 : 24, lift: speaking ? 24 : 0 });
      a.el.classList.toggle("speech", speaking);
    }
    const icon = { lock: "locked", cover: "cover", switch: "switch", media_player: a.key === TV ? "tv" : "media", vacuum: "robot", sensor: "charge", camera: "camera" }[domain];
    a.el.innerHTML = n ? `${svg(n.icon)}<span>${n.text}</span>` : icon ? svg(icon) : `${s.current_temperature}°`;
    a.el.setAttribute("aria-label", n?.text ?? `${s.name}: ${s.state}`);
    a.el.classList.toggle("alert", !!n?.alert);
    a.el.classList.toggle("loud", !!n);
  }
  for (const id of ORDER) {
    const count = Object.entries(house.rooms).filter(([r, q]) => q.floor === id && lit(r)).length;
    tags.get(`floor-${id}`).innerHTML = `${NAMES[id]}<small>${count ? `${count} lit` : "dark"}</small>`;
  }
  const rooms = Object.keys(house.rooms).filter(lit).length;
  $("#status").textContent = rooms ? `${rooms} ${rooms === 1 ? "room" : "rooms"} lit` : "All dark";
  $("#news").replaceChildren(...list.filter((n) => n.rank > 30).slice(0, 4).map((n) => {
    const b = document.createElement("button"), a = anchors.find((a) => a.key === n.entity);
    b.className = n.alert ? "alert" : "";
    b.innerHTML = `${svg(n.icon)}${n.text}`;
    b.onclick = () => (n.entity === PORCH.entity ? porch.look() : setView(a.floor, a.room));
    return b;
  }));
  for (const b of document.querySelectorAll("[data-sim]")) b.setAttribute("aria-pressed", SIMS[b.dataset.sim].on());
  if (skin) skin.refresh(); else renderPanel();
  if (feedback) {
    const { id, on, until } = feedback;
    if (performance.now() > until) feedback = null;
    else if (lit(id) === on) {
      const scene = on && ha.choices(id).find((s) => s.on);
      if (!feedback.shown || scene) toast(`${house.rooms[id].name} · ${scene?.name ?? (on ? "On" : "Off")}`);
      feedback.shown = true;
      if (!on || scene) feedback = null;
    }
  }
  dirty = true;
}

// ---- Test mode in the standalone House menu
const is = (id, state) => states[id].state === state;
const flip = (id, on, off) => set(id, { state: is(id, on) ? off : on });
const CABLE = "binary_sensor.nausea_charge_cable", TRASH = "sensor.trash_pickup_reminder", plug = (state) => { set(CABLE, { state }); set("cover.nausea_charge_port_door", { state: state === "on" ? "open" : "closed" }); };
const SIMS = {
  "Front door": { on: () => is(OPEN, "on"), go: () => { const open = is(OPEN, "on"); set(OPEN, { state: open ? "off" : "on" }); set(DOOR, { state: open ? "locked" : "unlocked" }); } },
  Visitor: { on: () => !!pretend.seen, go: () => { pretend.seen = pretend.seen ? 0 : Date.now(); answer(); } },
  Package: { on: () => !!pretend.parcel, go: () => { pretend.parcel = pretend.parcel ? 0 : Date.now(); answer(); } },
  Garage: { on: () => !is(GARAGE, "closed"), go: () => { clearTimeout(arriving); set(GARAGE, { current_position: undefined }); flip(GARAGE, "closed", "open"); } },
  TV: { on: () => is(TV, "playing"), go: () => flip(TV, "playing", "off") },
  Music: { on: () => is(POD, "playing"), go: () => { flip(POD, "playing", "idle"); states[POD].rgb = [255, 120, 70]; } },
  Matic: { on: () => is(MATIC, "cleaning"), go: () => flip(MATIC, "cleaning", "docked") },
  Charging: { on: () => is(CHARGE, "charging"), go: () => { flip(CHARGE, "charging", "complete"); if (is(CHARGE, "charging")) plug("on"); } },
  "Plugged in": { on: () => is(CABLE, "on"), go: () => { plug(is(CABLE, "on") ? "off" : "on"); if (is(CABLE, "off")) set(CHARGE, { state: "disconnected" }); } },
  Heating: { on: () => states[THERMOSTATS[0]].action === "heating", go: () => { const to = SIMS.Heating.on() ? 71 : 74; for (const t of THERMOSTATS) { states[t].state = "heat"; aim(states[t], "temperature", to); } } },
  "Beetle away": { on: () => is("binary_sensor.garage_beetle_parked", "off"), go: () => flip("binary_sensor.garage_beetle_parked", "off", "on") },
  ...Object.fromEntries([["Garbage today", "today", ["Garbage"]], ["Recycling today", "today", ["Recycling"]], ["Both tomorrow", "tomorrow", ["Garbage", "Recycling"]]].map(([name, state, types]) => [name, { on: () => is(TRASH, state) && states[TRASH].pickup_types.join() === types.join(), go: () => set(TRASH, SIMS[name].on() ? { state: "hidden", pickup_types: [] } : { state, pickup_types: types }) }])),
  "Tesla away": { on: () => is("binary_sensor.garage_tesla_parked", "off"), go: () => flip("binary_sensor.garage_tesla_parked", "off", "on") },
};
const SKIES = { Clear: ["sunny", 0], Broken: ["partlycloudy", 45], Overcast: ["cloudy", 100], Rain: ["pouring", 100], Snow: ["snowy", 100], Storm: ["lightning-rainy", 100] };
const chips = (cases) => Object.keys(cases).map((n) => `<button data-sim="${n}">${n}</button>`).join("");
$("#sims").innerHTML = chips(SIMS);
if (!host) {
  const name = states[TV].name;
  const cases = {
    "Unavailable": { on: () => stress.missing, go: () => { stress.missing = !stress.missing; } },
    "Reject lock commands": { on: () => stress.rejectLock, go: () => { stress.rejectLock = !stress.rejectLock; } },
    "Media & switches +2.5s": { on: () => stress.late, go: () => { stress.late = !stress.late; } },
    "Long name": { on: () => states[TV].name !== name, go: () => { states[TV].name = states[TV].name === name ? "Living Room · The exceptionally long name of the television above the fireplace" : name; } },
    "Alerts": { on: () => ["Front door", "Garage", "Package"].every((key) => SIMS[key].on()), go: () => {
      const on = cases.Alerts.on();
      for (const key of ["Front door", "Garage", "Package"]) if (SIMS[key].on() === on) SIMS[key].go();
    } },
  };
  $("#preview").insertAdjacentHTML("afterbegin", `<header><strong>Test mode</strong><button id="reset">Reset</button><button id="done">Done</button></header><h3>Device reports</h3><div class="chips">${chips(cases)}</div>`);
  const desk = $("#house-desk"), tune = $("#tune");
  desk.querySelector("section").after(tune);
  tune.hidden = false;
  tune.onclick = () => { desk.close(); $("#preview").classList.add("open"); $("#done").focus(); };
  $("#done").onclick = () => { $("#preview").classList.remove("open"); $("#house-tools").focus(); };
  $("#reset").onclick = () => location.reload();
  Object.assign(SIMS, cases);
}
$("#skies").innerHTML = Object.keys(SKIES).map((n) => `<button data-sky="${n}">${n}</button>`).join("");
for (const b of document.querySelectorAll("[data-sim]")) b.onclick = () => { SIMS[b.dataset.sim].go(); refresh(); };
function showPreview() {
  $("#live").setAttribute("aria-pressed", preview.live);
  $("#hour").value = preview.live ? (Date.now() - midnight) / 3600000 : preview.hour;
  for (const b of document.querySelectorAll("[data-sky]")) b.setAttribute("aria-pressed", !preview.live && preview.condition === SKIES[b.dataset.sky][0]);
  applySky();
}
const override = (patch) => { if (preview.live) Object.assign(preview, real, { hour: (Date.now() - midnight) / 3600000 }); Object.assign(preview, { live: false }, patch); showPreview(); };
$("#hour").oninput = () => override({ hour: +$("#hour").value });
for (const b of document.querySelectorAll("[data-sky]")) b.onclick = () => { const [condition, cloud] = SKIES[b.dataset.sky]; override({ condition, cloud }); };
$("#live").onclick = () => { preview.live = true; showPreview(); };
setInterval(() => {
  if (!params.has("date") && treeStands(new Date()) !== festive) location.reload(); // the tree went up or came down overnight
  if (preview.live) applySky();
}, 60000);
const lookOut = async () => { const r = await forecast(); if (Object.keys(real).every((k) => real[k] === r[k])) return; for (const k of Object.keys(real)) real[k] = r[k]; if (preview.live) applySky(); };
if (remembered) lookOut();
setInterval(lookOut, 300000);
if (host) {
  let weather;
  host.update = () => {
    const next = host.hass.states["weather.forecast_home"];
    if (weather !== next) { weather = next; lookOut(); }
    if (ha.sync()) {
      for (const [id, drag] of drags) {
        if (!ha.available(id)) {
          clearTimeout(drag.timer);
          drags.delete(id);
        } else if (drag.latest.brightness !== undefined) showLevel(id, drag.latest.brightness);
      }
      for (const id of THERMOSTATS) {
        const edit = edits.get(id);
        if (edit && (edit.state !== states[id].state || (pending.has(id) && targets(edit).every(({ key, value }) => states[id][key] === value)))) clearTarget(id);
      }
      refresh();
    }
    door = porch.refresh();
    answer();
  };
  host.update();
  setInterval(answer, 10000);
} else if (!params.has("bench")) {
  const watch = async () => { door = await json("door.json"); answer(); };
  watch();
  setInterval(watch, 10000);
}

// ---- pointer: in Atlas a hold only inspects, even if a light is unavailable or missed.
const ray = new THREE.Raycaster();
let press = null;
const HOLD = 450;
function hold() {
  const { target } = press;
  press = null;
  if (target?.light) chooseLamp(target, true);
  else if (target?.room && ORDER.includes(view) && house.rooms[target.room].lights.length) skin ? skin.lamps(target.room) : toggleRoom(target.room);
}
function chooseLamp({ light, nearby }, individual) {
  if (skin && room && !individual && !skin.individual) return toggleRoom(room);
  const operate = (id) => {
    if (skin && individual) return skin.inspect(roomOf[id], id);
    if (skin && room) return toggle(id);
    return individual ? openRoom(roomOf[id], id) : toggle(groupOf(id));
  };
  if (!nearby || (!individual && !(skin && room) && nearby.every((id) => groupOf(id) === groupOf(light)))) return operate(light);
  const dialog = document.createElement("dialog");
  dialog.id = "fixture-choice";
  dialog.setAttribute("aria-label", "Choose a light");
  for (const id of [...nearby, null]) {
    const b = document.createElement("button");
    b.textContent = id ? `${house.rooms[roomOf[id]].name} · ${states[id].name}` : "Cancel";
    b.onclick = () => { dialog.close(); if (id) operate(id); };
    dialog.append(b);
  }
  dialog.onclose = () => dialog.remove();
  dialog.onkeydown = (e) => e.stopPropagation();
  dialog.onclick = (e) => { if (e.target === dialog) dialog.close(); };
  document.body.append(dialog);
  dialog.showModal();
}
function hit(event) {
  const r = renderer.domElement.getBoundingClientRect(), px = event.clientX - r.left, py = event.clientY - r.top;
  const shown = view === "all" ? ORDER : [view === "yard" ? "main" : view];
  ray.setFromCamera(new THREE.Vector2((px / r.width) * 2 - 1, 1 - (py / r.height) * 2), camera);
  if (ORDER.includes(view)) {
    let best = null, direct;
    const nearby = new Set();
    for (const { fixture, mesh } of floors[view].glows) {
      if (room && fixture.room !== room) continue;
      if (ha && (!ha.available(fixture.entity) || !house.rooms[fixture.room]?.lights.includes(fixture.entity))) continue;
      if (skin && room && mesh.visible && mesh.geometry.attributes.position) {
        const [hit] = ray.intersectObject(mesh, false);
        if (hit && (!direct || hit.distance < direct.distance)) direct = { light: fixture.entity, distance: hit.distance };
      }
      for (const h of [fixture.height, fixture.height / 2]) {
        const v = floors[view].world(fixture.x, fixture.y, h).project(camera);
        if (!inDepth(v)) continue;
        const d = Math.hypot(((v.x + 1) / 2) * r.width - px, ((1 - v.y) / 2) * r.height - py);
        if (d >= (room ? 30 : 20)) continue;
        if (ha) nearby.add(fixture.entity);
        if (!best || d < best.d) best = { d, light: fixture.entity };
      }
    }
    if (direct) return direct;
    if (nearby.size > 1) best.nearby = [...nearby];
    if (best) return best;
  }
  const targets = shown.flatMap((id) => floors[id].targets.children).filter((t) => t.userData.room !== "back_yard" || anim.yard.opacity > 0.5);
  if (["main", "yard"].includes(view) && floors.basement) targets.push(...floors.basement.targets.children.filter((t) => t.userData.room === "back_yard"));
  const [first] = ray.intersectObjects(targets);
  return first ? { room: first.object.userData.room } : null;
}
const canvas = renderer.domElement;
function cancelPress() {
  clearTimeout(press?.timer);
  press = null;
}
addEventListener("pointerdown", cancelPress, true);
canvas.addEventListener("pointerdown", (e) => {
  if (!single(e) || e.button || $(".device-detail[open]")) return;
  const target = hit(e);
  press = { id: e.pointerId, x: e.clientX, y: e.clientY, target, since: e.timeStamp, timer: setTimeout(hold, HOLD) };
});
canvas.addEventListener("pointermove", (e) => {
  if (press?.id === e.pointerId && Math.hypot(e.clientX - press.x, e.clientY - press.y) > 8) cancelPress();
});
canvas.addEventListener("pointerup", (e) => {
  if (press?.id !== e.pointerId) return;
  meter.tap(e, "house");
  clearTimeout(press.timer);
  if (e.timeStamp - press.since >= HOLD) return hold(); // a busy page can run the timer late
  const { target } = press;
  press = null;
  if (!target) return void (room && (skin ? skin.back() : setView(view)));
  if (target.light && skin && !room) openRoom(roomOf[target.light]);
  else if (target.light) chooseLamp(target, false);
  else if (view === "yard" && target.room.endsWith("_yard")) openRoom(target.room);
  else if (!ORDER.includes(view)) setView(house.rooms[target.room].floor);
  else if (target.room !== room) openRoom(target.room);
});
for (const type of ["pointercancel", "lostpointercapture"]) canvas.addEventListener(type, (e) => {
  if (press?.id === e.pointerId) cancelPress();
});
canvas.addEventListener("contextmenu", (e) => {
  e.preventDefault();
  if (e.button !== 2 || e.pointerType === "touch" || press) return;
  const target = hit(e);
  if (skin && room && !skin.individual) return skin.reveal(room);
  if (skin && !room && target && ORDER.includes(view)) return skin.reveal(target.light ? roomOf[target.light] : target.room);
  if (target?.light) chooseLamp(target, true);
});
addEventListener("keydown", (e) => { if (e.key === "Escape") setView(room ? view : "main"); });
for (const b of document.querySelectorAll("[data-view]")) b.onclick = () => setView(b.dataset.view);
$("#recenter").onclick = () => { go.facing = undefined; go(); };
controls.addEventListener("change", () => (dirty = travelling = true));

// The miniature's soft edges belong to the last scene frame, below the controls.
// Fade the copy independently, but replace it on every new picture until it disappears.
const miniature = document.createElement("canvas"), small = document.createElement("canvas");
miniature.className = "veil";
const ctx = miniature.getContext("2d"), copy = small.getContext("2d");
let softness = 0, settleAt = 0;
function soften() {
  const { width: w, height: h } = miniature;
  if (!w || !h) return;
  copy.clearRect(0, 0, small.width, small.height);
  copy.drawImage(canvas, 0, 0, small.width, small.height);
  ctx.clearRect(0, 0, w, h);
  ctx.save();
  for (const [i, [x, y]] of [[-2, -2], [2, -2], [-2, 2], [2, 2]].entries()) {
    ctx.globalAlpha = 1 / (i + 1);
    ctx.drawImage(small, x, y, w, h);
  }
  ctx.globalAlpha = 1;
  ctx.globalCompositeOperation = "destination-in";
  ctx.fillRect(0, 0, w, h);
  ctx.restore();
}

// ---- loop: draws on change, and at up to 24 fps while something in the scene is alive.
// Budget for floor fades and flights through the front trees before the first slow frame.
let last = performance.now(), landed = 0, painted = 0, draws = 0, moving = SHARP, streak = 0, slow = 0, quick = 0, late = 0, live = false, calm = false, posed = 0, travelling = false;
const scened = Object.keys(roomOf).filter((l) => house.entities[l].colors);
const ratio = (value) => { if (renderer.getPixelRatio() !== value) renderer.setPixelRatio(value); };
const lerp = (a, b, k) => a + (b - a) * k;
const drew = {};
let orbiting = false;
const frontVisible = () => room === "front_yard" || view === "yard";
meter.describe(() => ({ view, room, sun: now.sun[0] > 0.002, lamps: Object.keys(roomOf).filter((l) => states[l].state === "on").length }));
function tick(t0) {
  requestAnimationFrame(tick);
  const gap = t0 - last, dt = Math.min(0.25, gap / 1000), time = STILL ? 4.2 : t0 / 1000;
  last = t0;
  if (document.hidden) return;
  robots.frame(t0);
  const density = finest(), finer = density > devicePixelRatio;
  if (density !== SHARP) {
    moving = SHARP = density;
    dirty = true;
    redrawGlass();
  }
  meter.frame(t0, drew.mode, drew);
  drew.mode = undefined;
  if (tween) {
    const t = Math.min(1, (t0 - tween.start) / tween.duration), k = t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
    controls.target.lerpVectors(tween.from.target, tween.to.target, k);
    const { a, b, turn, lift } = tween.path; // round the point looked at, so the house turns under the viewer instead of rushing past
    camera.position.setFromSphericalCoords(Math.exp(lerp(Math.log(a.radius), Math.log(b.radius), k)) + lift * Math.sin(Math.PI * k) ** 2, lerp(a.phi, b.phi, k), a.theta + turn * k).add(controls.target);
    camera.lookAt(controls.target);
    // Blend storeys only as we leave or approach them. Even a nearly invisible floor shades every overlapping surface.
    for (const [key, to] of Object.entries(tween.layout)) {
      const start = tween.from.layout[key].opacity;
      const begin = start > 0 && start < 1 ? 0 : to.opacity ? 0.55 : 0.2;
      const fade = THREE.MathUtils.smoothstep(t, begin, begin + 0.25);
      for (const p of Object.keys(to)) anim[key][p] = lerp(tween.from.layout[key][p], to[p], p === "opacity" ? fade : k);
    }
    ORDER.forEach((id, i) => { if (floors[id]) floors[id].uniforms.focus.value = lerp(tween.from.focus[i], tween.focus[i], k); });
    dirty = travelling = true;
    if (t >= 1) { tween = null; landed = t0; go.ran = controls.enabled = true; if (!modeled.some((m) => m.id === room)) dressing = dress(null); }
  }
  if (controls.enabled) controls.update();
  if (room && face()) dirty = true;
  if (t0 < easing) dirty = true;
  const instant = STILL || reduced.matches;
  if (travelling || (!instant && live && !calm)) settleAt = t0 + 140;
  const target = room && controls.enabled && (STILL || t0 >= settleAt) ? 1 : 0;
  if (softness !== target) {
    if (!softness) { canvas.after(miniature); dirty = true; }
    softness = instant ? target : THREE.MathUtils.clamp(softness + Math.min(gap, 32) / (target ? 280 : -100), 0, 1);
    miniature.style.opacity = softness;
    if (!softness) miniature.remove();
  }
  const alive = live && !STILL && !reduced.matches;
  if (frontVisible() && reflectedSky !== now && !pointers.size) dirty = true;
  if (!dirty && !(alive && t0 - painted > (calm ? 90 : 40))) {
    if (streak && renderer.getPixelRatio() !== SHARP) { ratio(SHARP); draw(time, 0); }
    streak = late = 0;
    return;
  }
  const mode = orbiting ? "orbit" : travelling ? "camera" : "alive";
  if (!travelling) { ratio(SHARP); streak = late = 0; }
  else if (finer) {
    ratio(SHARP);
    late = gap > 22 ? late + 1 : 0;
    if (late > (gap > 60 ? 3 : 8)) strained = true;
  } else if (tween?.heavy) { ratio(Math.min(0.75, SHARP)); streak = 1; }
  else if (++streak > 2) {
    slow = gap > 34 ? slow + 1 : 0;
    quick = gap < 22 ? quick + 1 : 0;
    if (slow > 3) { moving = Math.max(Math.min(1, SHARP), moving * 0.75); slow = 0; }
    if (quick > 45) { moving = Math.min(SHARP, moving / 0.75); quick = 0; }
    ratio(moving);
  }
  dirty = travelling = false;
  const start = performance.now(), { render, programs } = renderer.info, known = programs.length;
  meter.timed("draw", () => draw(time, Math.min(0.25, (t0 - painted) / 1000) || dt));
  if (programs.length > known) meter.note("shaders", { made: programs.length - known, ms: Math.round(performance.now() - start) });
  Object.assign(drew, { mode, cpu: performance.now() - start, ratio: +renderer.getPixelRatio().toFixed(2), triangles: render.triangles, calls: render.calls });
  painted = t0;
}
/** Folds down whichever walls of the open room the viewer looks over, by how far over they look. Returns whether any moved. */
let inside = false;
function face() {
  const sides = shared.sides.value, at = sides.toArray(), { x, z } = camera.position.clone().sub(controls.target), far = Math.hypot(x, z) || 1;
  sides.fromArray([-x, x, -z, z].map((d) => (inside ? 1 : 1 - THREE.MathUtils.smoothstep(d / far, 0.25, 0.5))));
  return sides.toArray().some((v, i) => v !== at[i]);
}
/** Puts everything where and how it is at this moment. */
function pose(time, dt) {
  shared.fineness.value = Math.max(1, SHARP / devicePixelRatio);
  live = anim.yard.opacity > 0 && (now.rain > 0 || now.snow > 0 || now.flash > 0);
  const flash = now.flash && !STILL && Math.sin(time * 0.9) + Math.sin(time * 0.37) > 1.8 ? 0.5 * Math.abs(Math.sin(time * 23)) : 0;
  shared.skyColor.value.set(...now.ambient.map((v) => v + flash));
  let drifting = false;
  scened.forEach((id, place) => {
    const s = states[id];
    if (!drifts(s, id)) return;
    drift(s, place, STILL ? posed : reduced.matches ? 0 : time);
    drifting ||= !!floors[house.rooms[roomOf[id]].floor]?.group.visible;
  });
  if (drifting) { if (room) tint(); skin?.tint(); }
  for (const [id, f] of Object.entries(floors)) {
    const a = anim[id];
    f.group.position.set(a.x, a.y, a.z);
    f.group.visible = a.opacity > 0.01;
    f.uniforms.opacity.value = a.opacity;
    f.uniforms.cut.value = a.cut;
    f.uniforms.dim.value = a.dim;
    f.uniforms.base.value = anim.yard.opacity > 0.5 ? -3.4 : -0.5;
    if (!f.group.visible) continue;
    // the second floor's view shows the well open to it, up to where its own walls are cut
    for (const m of modeled) if (m.rise && floors[house.rooms[m.room].floor] === f) { const { opacity, y, dim } = anim.second, up = floors.second?.uniforms.focus.value ?? 0, near = floors.second?.modeled.get("landing").uniforms.inFocus.value ?? 0; m.uniforms.well.value.set(m.rise / 12, (opacity * y) / STOREY.second, up * near, dim * lerp(1, lerp(0.3, 1, near), up)); }
    const s = f.step(states, reduced.matches || STILL ? 1 : dt, unlit, time);
    if (s.moving) dirty = true;
    live ||= s.live;
    if (s.recast && now.sun[0] > 0.002) castShadow(now.direction);
  }
  for (const m of modeled) if (m.grounds) {
    const f = floors[house.rooms[m.room].floor];
    m.uniforms.opacity.value = f.uniforms.opacity.value * anim.yard.opacity;
    f.group.getObjectByName(m.id).visible = m.uniforms.opacity.value > 0.01;
    // The side wall starts at the walkout but its upper half belongs to the kitchen.
    if (m.id === "back_yard") m.uniforms.cut.value = (room === "kitchen" ? lerp(OUTLINE, anim.main.cut, shared.sides.value.y) : anim.main.cut * anim.main.opacity) - STOREY.basement;
    else m.uniforms.cut.value = view === "yard" ? 21 : f.uniforms.cut.value;
  }
  roof.visible = view === "yard";
  if (irrigation.frame(time, view, room)) live = true;
  yard.group.visible = anim.yard.opacity > 0.01;
  // The garage has no basement. Keep earth beneath it as the main floor fades away.
  yard.footprint(anim.main.opacity < 1 && floors.basement ? floors.basement : floors.main, anim.main.opacity > 0 && anim.main.opacity < 1);
  yard.uniforms.opacity.value = anim.yard.opacity;
  yard.uniforms.dim.value = anim.yard.dim;
  const outside = view === "yard" || room === "front_yard" || room === "back_yard";
  yard.uniforms.reach.value = !outside && now.fog ? 120 : REACH;
  shared.backlight.value = outside ? now.backlight : 0;
  shared.cloudBreaks.value = outside ? now.cloudBreaks : 0;
  shared.drying.value = outside ? now.drying : 0;
  shared.pollen.value = outside ? now.pollen : 0;
  if (frontVisible() && reflectedSky !== now && anim.main.opacity === 1 && anim.yard.opacity === 1 && anim.yard.dim === 1 && !pointers.size && !flash) {
    shared.focusDistance.value = 0;
    yard.group.traverse(settle);
    if (yard.reflect(renderer, now)) {
      windows.yardMap.value = yard.reflection.texture;
      reflectedSky = now;
    }
  }
  windows.reflectFront.value = frontVisible() && !!reflectedSky;
  yard.look(camera, controls.target);
  shared.focusDistance.value = controls.getDistance();
  weather.group.visible = yard.group.visible && now.rain + now.snow > 0;
  weather.rain.visible = weather.splash.visible = now.rain > 0;
  weather.snow.visible = now.snow > 0;
  weather.uniforms.time.value = time;
  calm = drifting && !live;
  live ||= drifting;
  weather.uniforms.scale.value = renderer.domElement.height / 2 / Math.tan((camera.fov * Math.PI) / 360);
  scene.traverseVisible(settle);
}
const deck = floors.main.group.getObjectByName("wood_deck").material;
let puddles;
function reflectDeck() {
  const height = floors.main.group.position.y + 0.31 / 12; // clip just above the boards at 0.3 inches
  if (room !== "wood_deck" || !shared.wet.value || !floors.main.group.visible || camera.position.y <= height) {
    if (deck.defines.PUDDLES) {
      delete deck.defines.PUDDLES;
      deck.needsUpdate = true;
      deck.uniforms.reflectedDeck.value = null;
    }
    return;
  }
  if (!puddles) {
    puddles = new Reflector(new THREE.PlaneGeometry(), { textureWidth: 384, textureHeight: 256, multisample: 0 });
    puddles.rotation.x = -Math.PI / 2;
    puddles.getReflectionCamera(camera).layers.set(1);
    for (const name of ["wood_deck", "living_room"]) floors.main.group.getObjectByName(name).traverse((o) => o.layers.enable(1));
    Object.assign(puddles.getRenderTarget().texture, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    deck.defines = { ...deck.defines };
    Object.assign(deck.uniforms, { reflectedDeck: { value: null }, screenSize: { value: new THREE.Vector2() } });
  }
  if (!deck.defines.PUDDLES) {
    deck.defines.PUDDLES = 1;
    deck.needsUpdate = true;
  }
  // The deck itself is in the reflected view. Unbind its texture while writing it.
  const { reflectedDeck, screenSize } = deck.uniforms;
  reflectedDeck.value = null;
  screenSize.value.set(0, 0);
  camera.updateMatrixWorld();
  puddles.position.y = height;
  puddles.updateMatrixWorld();
  puddles.onBeforeRender(renderer, scene, camera);
  renderer.getDrawingBufferSize(screenSize.value);
  reflectedDeck.value = puddles.getRenderTarget().texture;
}
let pendingSize;
function draw(time, dt) {
  if (pendingSize) {
    const [w, h] = pendingSize;
    pendingSize = undefined;
    renderer.setSize(w, h, false);
    miniature.width = w; miniature.height = h;
    small.width = Math.ceil(w / 4); small.height = Math.ceil(h / 4);
    ctx.imageSmoothingQuality = copy.imageSmoothingQuality = "high";
    const mask = ctx.createLinearGradient(0, 0, 0, h);
    mask.addColorStop(0.04, "black"); mask.addColorStop(0.39, "transparent");
    mask.addColorStop(0.59, "transparent"); mask.addColorStop(0.96, "black");
    ctx.fillStyle = mask;
  }
  pose(time, dt);
  for (const m of modeled) if (m.probe && floors[house.rooms[m.room].floor].group.visible) m.probe(renderer, now.ambient);
  reflectDeck();
  renderer.render(scene, camera);
  if (softness) soften();
  if (skin) skin.place(); else placeTags();
  if (!draws++) {
    Object.assign(pace, { ms: 4, bytes: 8e6 });
    performance.mark("drawn");
    $("#wait").remove();
    // WebKit has no navigation entry for HA's srcdoc frame. The host measures its own requests.
    if (host) host.drawn();
    else {
      const { transferSize, responseEnd } = performance.getEntriesByType("navigation")[0];
      meter.note("start", { ms: Math.round(performance.now()), page: Math.round(responseEnd), fetched: Math.round(performance.getEntriesByType("resource").reduce((sum, r) => sum + r.transferSize, transferSize) / 1000), kept: !!navigator.serviceWorker?.controller });
    }
  }
}
function resize() {
  const { clientWidth: w, clientHeight: h } = $("#stage");
  pendingSize = [w, h];
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  go();
}
new ResizeObserver(resize).observe($("#stage"));
// Switching Split View sides changes the status inset without resizing the scene.
if (skin) new ResizeObserver(() => {
  const left = parseFloat(getComputedStyle($("#top")).paddingLeft) > 0;
  if (left === document.body.classList.contains("rail-left")) return;
  document.body.classList.toggle("rail-left", left);
  go();
}).observe($("#top"), { box: "border-box" });
for (const n of params.getAll("sim")) SIMS[n].go();
showPreview();
refresh();
const cold = !STILL && localStorage.getItem("shaders") !== meter.send.build;
const coming = Object.fromEntries(ORDER.filter((id) => id !== "main").map((id) => [id, finish(id)])), finished = Promise.all(Object.values(coming));
if (params.has("view")) setView(params.get("view"), params.get("room"));
if (params.has("awake")) awake = Infinity;
/** ?bench: a fixed tour, so two builds or two devices can be compared. For each view it times whole frames, the graphics card's part included, which says more than a frame rate held at the screen's own; then it orbits as a hand would and opens rooms, and `meter` counts what a viewer would have seen. */
async function bench(awake) {
  const box = document.createElement("pre"), frame = () => new Promise(requestAnimationFrame), found = [], gl = renderer.getContext(), pixel = new Uint8Array(4), pause = async (ms) => { for (const end = performance.now() + ms; performance.now() < end; ) await frame(); };
  const shine = (hour) => { Object.assign(preview, { live: false, hour, condition: "sunny", cloud: 0 }); applySky(); for (const id of Object.keys(roomOf)) states[id].state = hour > 18 ? "on" : "off"; refresh(); return aiming; };
  const original = [null, "living_room", "kitchen", "garage", "main_bedroom", "screened_porch"];
  const rest = Object.keys(house.modeled).filter((id) => home(id) === id && !original.includes(id)).sort((a, b) => house.rooms[a].floor.localeCompare(house.rooms[b].floor) || a.localeCompare(b));
  const flights = params.get("bench") === "flights";
  const routes = flights ? [["back_yard", "covered_deck", "breakfast_nook"]] : [original, rest];
  const stops = routes.flatMap((ids) => [14.5, 21].flatMap((hour) => ids.map((id) => ({ hour, id }))));
  if (params.get("bench") === "reverse") stops.reverse();
  const cache = window.roomCache, warmOpens = [0, 0];
  const visit = async (index, pass) => {
    const { hour, id } = stops[index], target = house.rooms[id];
    progress.textContent = `${pass ? "2/2 Repeat & frame timing" : "1/2 Walkthrough"} · ${index + 1} of ${stops.length}\n${target?.name ?? "Main floor"} · ${hour > 18 ? "Night" : "Day"}`;
    if (!index || stops[index - 1].hour !== hour) await shine(hour);
    const before = { ...cache };
    setView(target?.floor ?? "main", id);
    await dressing;
    while (tween || streaming()) await frame();
    if (id) {
      const hits = cache && cache.hits - before.hits, misses = cache && cache.misses - before.misses;
      if (misses === 0) warmOpens[pass]++;
      meter.note("visit", { room: id, hour, pass: pass + 1, hits, misses });
    }
    if (pass) await pause(500); // allow the in-focus view to sharpen before timing it
  };
  const progress = document.createTextNode(flights ? "Preparing the flights · About 30 seconds" : "Preparing the tour · About 3 minutes");
  box.id = "bench"; box.append(progress, awake); document.body.append(box);
  await warmed;
  for (const index of stops.keys()) {
    await visit(index, 0);
    const theta = controls.getAzimuthalAngle();
    const s = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    orbiting = true;
    for (const start = performance.now(); ;) {
      const t = Math.min(1, (performance.now() - start) / 800);
      s.theta = theta + 0.32 * Math.sin(Math.PI * t);
      camera.position.setFromSpherical(s).add(controls.target);
      camera.lookAt(controls.target);
      dirty = travelling = true;
      await frame();
      if (t === 1) break;
    }
    orbiting = false;
    await frame();
  }
  meter.send();
  for (const [index, stop] of stops.entries()) {
    await visit(index, 1);
    const { id, hour } = stop, times = [];
    meter.rest(true);
    ratio(SHARP);
    const once = () => { draw(performance.now() / 1000, 0.016); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel); };
    once(); once();
    for (let i = 0; i < 3; i++) {
      const start = performance.now();
      for (let k = 0; k < 10; k++) once(); // Safari's clock has steps of a millisecond
      times.push((performance.now() - start) / 10);
      await frame();
    }
    meter.rest(false);
    times.sort((a, b) => a - b);
    const { render } = renderer.info, one = { view: id ?? "floor", hour, order: params.get("bench") || "forward", ms: +times[1].toFixed(1), triangles: render.triangles, calls: render.calls };
    meter.note("cost", one); found.push(one);
  }
  const slowest = found.sort((a, b) => b.ms - a.ms)[0];
  box.textContent = `Done · ${found.length} views timed\nSlowest: ${house.rooms[slowest.view]?.name ?? "Main floor"} (${slowest.hour > 18 ? "night" : "day"}), ${slowest.ms} ms/frame`;
  const opens = stops.filter(({ id }) => id).length;
  box.append(cache ? `\nRoom opens without cache misses\nFirst: ${warmOpens[0]}/${opens} · Repeat: ${warmOpens[1]}/${opens}` : "\nRoom cache unavailable");
  meter.send();
}
// ---- shaders. Safari takes up to a second over each, twice: once to build it, and again when something is first drawn with it. It keeps them, but a new version of the page brings new ones.
const primed = new Set(), build = async (what) => { if (renderer.extensions.has("KHR_parallel_shader_compile")) await renderer.compileAsync(what, camera, scene); };
/** One thing to draw for each shader nothing has been drawn with yet: those of the picture as it stands, or all, blended and not, since those count as two. */
function kinds(all) {
  const found = new Map();
  scene[all ? "traverse" : "traverseVisible"]((o) => { if (!o.material) return; const m = o.material, { type, vertexShader, fragmentShader, defines, side } = m; for (const blending of all && m.transparent && m.depthWrite && !m.userData.sheer ? [THREE.NoBlending, THREE.NormalBlending] : [m.blending]) { const key = JSON.stringify([type, o.isInstancedMesh, vertexShader, fragmentShader, defines, side, blending]); if (!primed.has(key)) found.set(key, { key, o, blending }); } });
  return [...found.values()];
}
function prime({ key, o, blending = o.material?.blending, target, face }) {
  if (face) {
    renderer.setRenderTarget(target);
    renderer.render(o, face);
    renderer.setRenderTarget(null);
    return;
  }
  const one = Object.assign(o.clone(false), { visible: true, frustumCulled: false }), was = o.material.blending;
  one.layers.enableAll();
  o.material.blending = blending;
  if (target) renderer.setRenderTarget(target);
  renderer.render(one, camera);
  if (target) renderer.setRenderTarget(null);
  o.material.blending = was;
  if (key) primed.add(key);
}
/** Does so a few at a time while nothing moves, so that opening a room does not wait for them. */
async function warm() {
  const probes = [...modeled.flatMap((m) => m.probePasses ?? []), yard.probePass];
  await Promise.all([build(scene), ...probes.map(({ o }) => build(o))]);
  for (const kind of [...kinds(true), ...probes]) {
    do await new Promise((done) => setTimeout(done, 50)); while (tween || pointers.size);
    if (kind.room?.probe || (kind === yard.probePass && yard.sky)) continue; // Don't overwrite a face of a live reflection.
    meter.timed("warm up", () => { prime(kind); draw(performance.now() / 1000, 0); }); // the browser shows only the last of these
  }
}
/** The first visit to a new version: gets the main floor's ready behind a bar that fills, where the page would otherwise stand still on an empty sky. */
if (cold) {
  const began = performance.now(), gl = renderer.getContext(), bar = $("#wait i");
  resize(); anim = arrange(view);
  camera.position.copy(go.rest.position); camera.lookAt(go.rest.target);
  pose(began / 1000, 1);
  bar.style.scale = "0.2 1";
  await Promise.all([build(scene), ...modeled.flatMap((m) => m.probePasses ?? []).filter(({ room }) => room?.probe).map(({ o }) => build(o))]);
  const built = performance.now();
  bar.style.scale = "0.7 1";
  await new Promise((done) => requestAnimationFrame(() => setTimeout(done)));
  if (floors.basement) await coming.basement;
  pose(performance.now() / 1000, 0);
  const visible = kinds();
  // Keep the real framebuffer and blending modes, but only shade one CSS pixel and wait for the batch once.
  renderer.setScissorTest(true);
  renderer.setScissor(0, 0, 1, 1);
  for (const m of modeled) if (m.probe && floors[house.rooms[m.room].floor].group.visible) m.probe(renderer, now.ambient);
  for (const kind of visible) prime(kind);
  renderer.setScissorTest(false);
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  localStorage.setItem("shaders", meter.send.build);
  bar.style.scale = "1 1";
  meter.note("cold", { ms: Math.round(performance.now() - began), built: Math.round(built - began), kinds: visible.length });
}
requestAnimationFrame(tick);
const warmed = finished.then(warm);
/** In a room, predict its unlit lamps. On a floor, favor the last room and the one with the most light-map work to fit into a flight. */
warmed.then(() => {
  const seen = new Set();
  dress.idle = async () => {
    dress.ahead?.abort();
    if (navigator.connection?.saveData || document.hidden) return;
    const { signal } = (dress.ahead = new AbortController()), files = new Set();
    const floor = view === "yard" ? "main" : view, rooms = modeled.filter((m) => house.rooms[m.room].floor === floor);
    if (room) {
      for (const m of rooms) if (m.room === room && m.whole) for (const file of m.ahead(house.rooms[room].lights)) files.add(file);
      // Ambient and sky layers are needed in every scene, even if the lights change before the next tap.
      const center = (id) => floors[floor].roomBox(id, true).getCenter(new THREE.Vector3()), here = center(room);
      const neighbors = rooms.filter((m) => m.id === m.room && m.room !== room && !m.whole);
      neighbors.sort((a, b) => center(a.room).distanceToSquared(here) - center(b.room).distanceToSquared(here));
      for (const m of neighbors.slice(0, 2)) for (const file of m.ahead(["ao", "sky"])) files.add(file);
    } else {
      const last = host && localStorage.getItem(`atlas:last:${host.hass.user.id}:${floor}`);
      const cost = (m) => m.far.asked(m.lit, m.open).length * packed.rooms[m.id].full.size ** 2;
      const heavy = rooms.reduce((best, m) => !best || cost(m) > cost(best) ? m : best, null);
      for (const id of new Set([last, heavy?.room, festive && "breakfast_nook"])) {
        for (const m of rooms) if (m.room === id && !m.whole) {
          if (festive && m.id === "breakfast_nook") files.add(packed.plain.tree.full);
          for (const file of m.ahead()) files.add(file);
        }
      }
    }
    for (const file of files) {
      if (seen.has(file)) continue;
      while (!signal.aborted && (tween || streaming() || pointers.size)) await new Promise((done) => setTimeout(done, 200));
      if (signal.aborted || navigator.connection?.saveData) return;
      try { await stash(file, signal); seen.add(file); } catch { return; } // speculation never delays a real request or retries a broken link
    }
    meter.note("ahead", { ms: Math.round(performance.now()) });
  };
  document.addEventListener("visibilitychange", dress.idle);
  dress.idle();
});
if (params.has("bench")) {
  const awake = document.createElement("div"), retry = document.createElement("button");
  retry.textContent = "Keep screen awake";
  let lock, pending = false, done = false;
  const keepAwake = async () => {
    if (done || pending || document.hidden || (lock && !lock.released)) return;
    if (!navigator.wakeLock) {
      awake.textContent = "Screen lock unavailable. Keep the screen awake manually.";
      meter.note("wakeLock", { error: "unsupported" });
      return;
    }
    pending = true;
    awake.textContent = "Requesting screen lock…";
    const gesture = navigator.userActivation?.isActive;
    try {
      lock = await navigator.wakeLock.request("screen");
    } catch (error) {
      meter.note("wakeLock", { error: error.name, message: error.message, gesture });
      awake.replaceChildren("Screen may dim. ", retry);
      return;
    } finally {
      pending = false;
    }
    if (done) return lock.release();
    const released = () => {
      if (done || lock !== current) return;
      meter.note("wakeLock", { state: "released", hidden: document.hidden });
      awake.replaceChildren("Lock released. ", retry);
    };
    const current = lock;
    if (lock.released) return released();
    lock.addEventListener("release", released, { once: true });
    awake.textContent = "Keeping screen awake · Stay on this page";
    meter.note("wakeLock", { state: "active", gesture });
  };
  retry.onclick = keepAwake;
  document.addEventListener("visibilitychange", keepAwake);
  keepAwake();
  aiming.then(() => bench(awake)).finally(() => {
    done = true;
    document.removeEventListener("visibilitychange", keepAwake);
    awake.remove();
    return lock?.release();
  });
}
const screen = (v) => { const r = canvas.getBoundingClientRect(); v.project(camera); return [r.left + ((v.x + 1) / 2) * r.width, r.top + ((1 - v.y) / 2) * r.height]; };
window.atlas = {
  lab: { THREE, anchors, scene, camera, controls, renderer, shared, floors, modeled, yard, states, draw, ratio, get SHARP() { return SHARP; }, roomOf, shine(hour) { Object.assign(preview, { live: false, hour, condition: "sunny", cloud: 0 }); applySky(); for (const id of Object.keys(roomOf)) states[id].state = hour > 18 ? "on" : "off"; refresh(); return aiming; }, dressed: () => dressing, tween: () => tween },
  look(x, y, z, polar, azimuth, distance) { tween = null; controls.enabled = false; controls.target.set(x / 12, y / 12, z / 12); camera.position.setFromSphericalCoords(distance, polar, azimuth).add(controls.target); camera.lookAt(controls.target); dirty = true; },
  /** Looks from one spot in the room to another, in plan inches, the way a photo was taken. */
  stand(eye, target, fov) { tween = null; inside = true; controls.enabled = false; camera.fov = fov; camera.near = 0.3; camera.updateProjectionMatrix(); const [a, b] = [eye, target].map(([x, y, z]) => new THREE.Vector3(x / 12, y / 12, z / 12)); controls.target.copy(b); camera.position.copy(a); camera.lookAt(b); dirty = true; },
  /** With ?still, shows drifting scenes as they stand after `seconds`, so a film can be taken frame by frame. */
  pose(seconds) { posed = seconds; dirty = true; return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))); },
  heading: () => controls.getAzimuthalAngle(), scene: (id) => SCENES[playing(id)]?.name, states, setView, toggle, toggleRoom, sims: SIMS, refresh, floors, hit: (x, y) => hit({ clientX: x, clientY: y }), eye: () => camera.position.toArray().map((v) => v.toFixed(1)).join(),
  spot: (x, z) => screen(floors[view].world(x, z)), project: (id) => { const f = floors[view].data.fixtures.find((q) => q.entity === id); return screen(floors[view].world(f.x, f.y, f.height ?? 40)); },
  shown: () => [...document.querySelectorAll(".tag.show")].map((e) => e.textContent.trim() || e.getAttribute("aria-label")), named: skin?.named, lit, get sky() { return now; }, get draws() { return draws; }, get room() { return room; }, get view() { return view; }, get streaming() { return streaming(); }, get busy() { return !!tween || streaming(); }, get drifting() { return calm; }, aimed: () => finished.then(() => Promise.all([aiming, dressing])), full: () => dressed?.id ?? null, kept: () => modeled.reduce((sum, m) => sum + (m.whole && m.shown === m.far ? m.whole.bytes : 0), 0), sides: () => shared.sides.value.toArray(), info: renderer.info,
};
