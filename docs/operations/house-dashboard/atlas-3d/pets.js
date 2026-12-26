import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const AWAY = "away", MINUTE = 60000;

/** Random numbers that come out the same on every device for the same words. */
function seeded(words) {
  let h = 2166136261;
  for (const c of words) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Where a pet is at `ms`: one of its `spots`, or "away". A day is a string of naps drawn from its date, so every screen in the house agrees.
 * Each move takes it somewhere new. It settles in a spot for one to three hours, and is out of sight for 20 to 50 minutes.
 */
export function whereabouts(pet, spots, ms) {
  const day = new Date(ms), random = seeded(`${pet} ${day.toDateString()}`), places = [...spots].sort().concat(AWAY);
  let from = day.setHours(0, 0, 0, 0), at;
  for (;;) {
    const open = places.filter((p) => p !== at);
    at = open[Math.floor(random() * open.length)];
    from += (at === AWAY ? 20 + 30 * random() : 60 + 120 * random()) * MINUTE;
    if (from > ms) return at;
  }
}

const coats = {};
/** The one picture an animal wears in every pose. */
export const petCoat = (who) => (coats[who] ??= new THREE.TextureLoader().loadAsync(`pets/${who}.webp`).then((t) => Object.assign(t, { flipY: false, anisotropy: 4 })));

/** A posed pet and the shadow under it, already in their place in the house. */
export async function loadPet(name) {
  const { scene } = await new GLTFLoader().loadAsync(`pets/${name}.glb`), part = (kind) => scene.getObjectByName(`${kind}-${name}`).geometry.scale(1 / 0.3048, 1 / 0.3048, 1 / 0.3048);
  const body = part("pet");
  body.setAttribute("kind", new THREE.BufferAttribute(new Float32Array(body.attributes.position.count), 1));
  return { body, shade: part("shade") };
}
