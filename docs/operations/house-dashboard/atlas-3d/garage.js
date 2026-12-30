// What moves in the garage: the overhead door, the two cars, the charger's cable, and the light that says which cart goes out. The shapes, and the light on them, come from model/garage.py.
import * as THREE from "three";

const FT = 1 / 12, FLOOR = -9.4;
const DOOR = "cover.garage_door", LAMPS = { openerColor: "light.garage_opener_light", bulbsColor: "light.garage_bare_bulbs" }, TRASH = "sensor.trash_pickup_reminder";
const CARS = { beetle: "binary_sensor.garage_beetle_parked", tesla: "binary_sensor.garage_tesla_parked" };
/** Seconds for the whole way, from the two numbers Home Assistant keeps for it. */
const OPENS = 13, CLOSES = 14.3;
/** The colors of the strip of light under the lid of a cart to take out. */
const HUES = { Garbage: [255, 178, 92], Recycling: [128, 255, 150] };

export function garage(floor) {
  const room = floor.modeled.get("garage"), outside = floor.modeled.get("front_yard"), { moves, motion, uniforms: u } = room, { face, turn, bend, lift, seams, bracket, arm, rail } = motion;
  // the door's outside is cut away with the garage it runs up into, whichever of the two is open. It keeps the light it has when shut: once up, it is seen only from above, where the ceiling that would darken it is not drawn
  for (const m of Object.values(outside.moves)) { for (const name of ["edges", "roof", "ridge", "ridgeFrom", "crown", "well", "sides", "inFocus"]) m.material.uniforms[name] = u[name]; m.material.uniforms.ajar = { value: 0 }; }
  const inch = (x, y) => new THREE.Matrix4().makeTranslation(x * FT, y * FT, 0), about = (from, to, lean) => inch(...to).multiply(new THREE.Matrix4().makeRotationZ(-lean)).multiply(inch(-from[0], -from[1]));
  /** Where a point of the door is, once it has run s inches up its track from the floor. */
  const track = (s) => {
    const y = s + FLOOR, a = (y - turn) / bend;
    if (a <= 0) return [face, y];
    if (a < Math.PI / 2) return [face + bend * (1 - Math.cos(a)), turn + bend * Math.sin(a)];
    return [face + bend + (a - Math.PI / 2) * bend, turn + bend];
  };
  const section = (i, ajar) => { const [a, b] = [seams[i], seams[i + 1]].map((y) => track(y - FLOOR + lift * ajar)); return about([face, seams[i]], a, Math.atan2(b[0] - a[0], b[1] - a[1])); };
  const reach = (ajar) => { const p = new THREE.Vector3(bracket[0] * FT, bracket[1] * FT, 0).applyMatrix4(section(3, ajar)).divideScalar(FT), far = p.x + Math.sqrt(arm ** 2 - (rail - p.y) ** 2); return { at: [p.x, p.y], far, lean: Math.atan2(far - p.x, rail - p.y) }; };
  const shut = reach(0);
  const lean = (ajar) => {
    for (let i = 0; i < 4; i++) for (const side of [moves, outside.moves]) side[`door${i}`].matrix.copy(section(i, ajar));
    const now = reach(ajar);
    moves.arm.matrix.copy(about(shut.at, now.at, now.lean - shut.lean));
    moves.trolley.matrix.copy(inch(now.far - shut.far, 0));
    for (const m of [...Object.values(moves), ...Object.values(outside.moves)]) m.matrixWorldNeedsUpdate = true;
    u.ajar.value = outside.uniforms.ajar.value = ajar;
  };

  let ajar, told;
  floor.ajar = () => Math.round(100 * ajar);
  floor.updates.push((states, time, dt) => {
    const { state, current_position: at } = states[DOOR], going = { opening: 1, closing: 0 }[state], goal = going ?? (at ?? (state === "open" ? 100 : 0)) / 100, was = ajar;
    // between reports it runs on at its own speed; a new report it has drifted from puts it right
    if (going !== undefined && at !== undefined && at !== told && !(Math.abs(at / 100 - ajar) <= 0.12)) ajar = at / 100;
    told = at;
    const gap = goal - (ajar ?? goal), step = dt / (gap > 0 ? OPENS : CLOSES);
    ajar = ajar === undefined || dt >= 1 || Math.abs(gap) <= step ? goal : ajar + Math.sign(gap) * step;
    if (ajar !== was) lean(ajar);
    return { live: ajar !== goal, recast: ajar !== was };
  });

  const there = {};
  floor.updates.push((states, time, dt) => {
    let live = false, recast = false;
    const { x, y, z, w } = floor.uniforms.sides.value;
    const from = outside.uniforms.inFocus.value;
    u.sides.value.set(...(from ? [y, y, z, z] : [x, y, z, w])); // from the yard its near walls stay up, as floor.raise says
    u.indoors.value = from ? 1 : floor.uniforms.indoors.value; // and it is seen by an eye used to daylight
    const plugged = states["binary_sensor.nausea_charge_cable"].state === "on" && states[CARS.tesla].state === "on";
    const port = states[CARS.tesla].state === "on" && (plugged || states["cover.nausea_charge_port_door"].state === "open");
    const goals = { beetle: states[CARS.beetle].state === "on", tesla: states[CARS.tesla].state === "on", cable_across: plugged, cable_away: !plugged, port };
    for (const name of Object.keys(moves)) {
      const goal = +(goals[name] ?? true), was = there[name] ?? goal, gap = goal - was, quick = name.startsWith("cable") || name === "port";
      there[name] = dt >= 1 || quick ? goal : was + Math.sign(gap) * Math.min(Math.abs(gap), dt * 1.4);
      const m = moves[name];
      m.material.uniforms.opacity.value = u.opacity.value * there[name];
      recast ||= m.visible !== there[name] > 0;
      m.visible = there[name] > 0;
      live ||= there[name] !== goal;
    }
    for (const m of Object.values(outside.moves)) m.material.uniforms.opacity.value = outside.uniforms.opacity.value;
    u.parked.value.set(there.beetle, there.tesla);
    return { live, recast };
  });

  // the light on the charger's face, and the one in the car's port: blue at rest, green while it charges
  const glow = (geometry, [x, y, z]) => { const m = floor.emissive(geometry, 0xffffff); m.position.set(x * FT, y * FT, z * FT); return m; };
  const lamp = glow(new THREE.PlaneGeometry(0.42 * FT, 1.5 * FT), [motion.charger[0], motion.charger[2] - 4.4, motion.charger[1] + 5.32]);
  const ring = glow(new THREE.TorusGeometry(1.9 * FT, 0.13 * FT, 6, 32), [motion.port[0], motion.port[2], motion.port[1] - 0.72]);
  floor.updates.push((states, time) => {
    const charging = states["sensor.nausea_charging"].state === "charging" && moves.cable_across.visible, beat = charging ? 0.6 + 0.4 * Math.sin(time * 2.4) : 1;
    // it goes down with the wall it hangs on
    const open = floor.uniforms.focus.value > 0.5;
    lamp.visible = open ? u.inFocus.value * u.sides.value.z > 0.5 : true;
    ring.visible = moves.port.visible && (!open || u.inFocus.value > 0.5);
    for (const m of [lamp, ring]) m.material.color.set(charging ? 0x43e07a : 0x4f7dff).multiplyScalar(beat);
    return { live: charging };
  });

  // which cart goes out: today at full strength, tomorrow at under half
  const types = Object.keys(motion.carts);
  const strips = types.map((type) => { const strip = floor.emissive(room.far.shade(`trash:${type}`), 0xffffff); strip.visible = false; return strip; }), color = new THREE.Color();
  const tint = (type) => color.setRGB(...HUES[type].map((v) => v / 255), THREE.SRGBColorSpace);
  floor.extras.push((states, count, used) => {
    const { state, pickup_types: due = [] } = states[TRASH], strength = { today: 1, tomorrow: 0.42 }[state] ?? 0;
    // an eye used to daylight needs more light to notice any
    const day = 0.55 + 0.75 * (u.indoors.value - 1);
    types.forEach((type, i) => {
      const power = due.includes(type) ? strength * day : 0;
      strips[i].visible = power > 0 && (floor.uniforms.focus.value < 0.5 || u.inFocus.value > 0.5);
      if (strips[i].visible) { strips[i].geometry = room.shown.shade(`trash:${type}`); strips[i].material.color.copy(tint(type)).lerp(new THREE.Color(1, 1, 1), 0.15).multiplyScalar(0.75 + 0.25 * strength).convertLinearToSRGB(); }
      if (!power) return;
      const { r, g, b } = tint(type);
      const [x, z] = motion.carts[type];
      floor.uniforms.lightPos.value[count].set(x * FT, 1, z * FT);
      floor.uniforms.lightColor.value[count].set(r, g, b).multiplyScalar(power);
      floor.uniforms.beam.value[count].set(0, 0, 0, 0);
      floor.uniforms.layer.value[count] = -1;
      floor.pour(count++, `trash:${type}`, used);
    });
    for (const [name, entity] of Object.entries(LAMPS)) { const { color, level } = floor.glows.find((g) => g.fixture.entity === entity); u[name].value.set(color.r, color.g, color.b).multiplyScalar(level); }
    return count;
  });
}
