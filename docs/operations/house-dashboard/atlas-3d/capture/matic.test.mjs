import assert from "node:assert/strict";
import test from "node:test";
import { between, current, recording } from "../matic-track.js";
import { contacts, obstacles } from "../tools/matic-clearance.mjs";

const map = { key: "a", x: 12, z: 30, angle: Math.PI / 2 };
test("live coordinates and nose rotate together; stale and foreign fixes disappear", () => {
  const pose = { position: [0.254, 0.508], heading: Math.PI, observed_at: 99, pose_age_seconds: 1, map_session_key: "a", map_floor_coherent: true };
  const data = { pose, map_session_verified: true, map_floor_coherent: true, map_session_key: "a" };
  const p = current(map, data, 100);
  assert.deepEqual([Math.round(p.x), Math.round(p.z), p.yaw], [32, 40, 0]);
  assert.equal(current(map, data, 105), undefined);
  assert.equal(current(map, { ...data, map_session_verified: false }, 100), undefined);
  assert.equal(current(map, { ...data, pose: { ...pose, map_session_key: "b" } }, 100), undefined);
});

test("live and replay blend local drift in plan inches, leaving distant rooms and headings alone", () => {
  const fit = { ...map, regions: [{ start: 22, end: 42, top: 20, bottom: 35, margin: 10, dx: -8, dz: 4 }] };
  const pose = { position: [0.254, 0.508], heading: Math.PI / 2, observed_at: 99, pose_age_seconds: 1, map_session_key: "a", map_floor_coherent: true };
  const data = { pose, map_session_verified: true, map_floor_coherent: true, map_session_key: "a" };
  const live = current(fit, data, 100);
  const replay = recording(fit, { ...data, segments: [[[0.254, 0.508, 99], [0, 0.8128, 100]]], headings: [[Math.PI / 2, Math.PI]] });
  assert.deepEqual([live, ...replay].map((p) => [Math.round(p.x), Math.round(p.z), p.yaw]), [[30, 41, -Math.PI / 2], [30, 41, -Math.PI / 2], [44, 30, 0]]);
  assert.equal(replay[1].cut, false);
});

test("replay keeps segment breaks, lost headings and long jumps out of the sweep", () => {
  const data = { map_session_key: "a", segments: [[[0, 0, 1], [0, 0.1, 1], [0, 0.2, 2], [0, 0.3, 3]], [[0, 0.4, 4], [1, 0.4, 5], [1, 0.5, 12]]], headings: [[3, -3, null, 0], [0, 0, 1]] };
  const points = recording(map, data);
  assert.deepEqual(points.map((p) => p.cut), [true, false, true, true, true, true]);
  assert.ok(points[1].t > points[0].t);
  assert.ok(Math.abs(between(points[0], points[1], 0.5).yaw) < 1e-6);
  assert.throws(() => recording(map, { ...data, map_session_key: "b" }), /different map/);
});

test("a low roller enters the toe recess, a body hits the front, and a rotated roller hits the plinth", () => {
  const kitchen = [["front", 6, -12, 20, 24, 4, 34], ["foot", 10, -12, 16, 24, 0, 4], ["ledge", -5, -12, 31, 24, 34, 36]];
  const hit = (x) => contacts({ x, z: 0, yaw: -Math.PI / 2 }, kitchen).map(({ name, part }) => [name, part]);
  assert.deepEqual(hit(0), []);
  assert.deepEqual(hit(1).sort(), [["foot", "head"], ["front", "body"]]);
  const solids = obstacles({ id: "main", walls: [], windows: [] });
  const at = (x, z, yaw) => contacts({ x, z, yaw }, solids).map((h) => [h.name, h.part]);
  assert.deepEqual(at(900, 490, 0), []);
  assert.deepEqual(at(937, 550, -Math.PI / 2), [["uncertain toe zone", "head"]]);
  assert.ok(at(939, 550, -Math.PI / 2).some(([name, part]) => name.startsWith("plinth") && part === "head"));
  assert.ok(at(938, 550, -Math.PI / 4).some(([name, part]) => name === "cabinet" && part === "body"));
  assert.deepEqual(at(937, 592, -Math.PI / 2), [["dishwasher", "head"]]);
});

test("the head fits under the vanity between posts, but the crown and desk feet do not clear", () => {
  const main = obstacles({ id: "main", walls: [], windows: [] });
  const bath = (x, z) => contacts({ x, z, yaw: Math.PI }, main);
  assert.deepEqual(bath(460, 466), []);
  assert.ok(bath(460, 469).some((h) => h.name === "vanity" && h.part === "body"));
  assert.ok(bath(430, 466).some((h) => h.name === "vanity post" && h.part === "head"));
  const second = obstacles({ id: "second", walls: [], windows: [] });
  assert.deepEqual(contacts({ x: 498, z: 609, yaw: 0 }, second), []);
  assert.ok(contacts({ x: 461, z: 631, yaw: 0 }, second).some((h) => h.name === "Thurston desk foot" && h.part === "head"));
});

test("clear under the dining slab, blocked at the steel leg and at a doorway jamb", () => {
  const solids = obstacles({ id: "main", walls: [[0, 0, 5, 20], [0, 32, 5, 20]], windows: [] });
  assert.deepEqual(contacts({ x: 875, z: 277, yaw: 0 }, solids), []);
  assert.deepEqual(contacts({ x: 875, z: 258, yaw: 0 }, solids).map((h) => h.name), ["table foot"]);
  assert.ok(contacts({ x: 863, z: 258, yaw: 0 }, solids).some((h) => h.name === "table leg" && h.part === "head"));
  assert.deepEqual(contacts({ x: 2, z: 26, yaw: Math.PI / 2 }, solids), []);
  assert.ok(contacts({ x: 2, z: 26, yaw: Math.PI / 4 }, solids).some((h) => h.name === "wall"));
});
