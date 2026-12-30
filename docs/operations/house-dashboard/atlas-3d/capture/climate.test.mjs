import assert from "node:assert/strict";
import test from "node:test";
import { aim, cancelClimate, commitClimate, targets } from "../climate.js";

const id = "climate.hall", current = { state: "heat_cool", min_temp: 66, max_temp: 77, current_temperature: 71, target_temp_low: 68, target_temp_high: 74 };

test("cancel uses the latest live report unless steps were waiting before the drag", () => {
  const draft = { ...current }, canceled = [];
  const act = {
    cancel(entity) { canceled.push(entity); return { mode: "off", targets: [] }; },
    aim(entity, key, value) { aim(draft, key, value); return targets(draft).map((t) => t.value); },
  };
  assert.deepEqual(cancelClimate(act, id, targets(current)), { mode: "off", targets: [] });
  aim(draft, "target_temp_low", 69);
  const staged = targets(draft);
  aim(draft, "target_temp_high", 69);
  assert.deepEqual(cancelClimate(act, id, staged, true), [69, 74]);
  assert.deepEqual(canceled, [id]);
  aim(draft, "target_temp_low", 74);
  assert.deepEqual(cancelClimate({ aim: act.aim }, id, targets(current)), [68, 74]);
});

test("heating past the old cooling limit waits for Matter to accept cooling first", async () => {
  const edited = { ...current }, writes = [], ready = Promise.withResolvers();
  aim(edited, "target_temp_low", 80);
  assert.equal(edited.action, "heating");
  const done = commitClimate((...args) => { writes.push(args); return ready.promise; }, id, current, edited);
  assert.deepEqual(writes, [["climate", "set_temperature", { entity_id: id, target_temp_low: 68, target_temp_high: 77 }]]);
  ready.resolve();
  await done;
  assert.deepEqual(writes.slice(1), [["climate", "set_temperature", { entity_id: id, target_temp_low: 74, target_temp_high: 77 }]]);
});

test("lowering cooling pushes heat down, but only sends once", async () => {
  const edited = { ...current }, writes = [];
  aim(edited, "target_temp_high", 65);
  assert.equal(edited.action, "cooling");
  await commitClimate((...args) => writes.push(args), id, current, edited);
  assert.deepEqual(writes, [["climate", "set_temperature", { entity_id: id, target_temp_low: 66, target_temp_high: 69 }]]);
});

test("stale, invalid, incomplete and unavailable previews never turn into writes", async () => {
  const writes = [], send = (...args) => writes.push(args);
  for (const patch of [{}, { target_temp_low: 72 }, { target_temp_high: null }, { state: "off" }, { available: false, target_temp_low: 70 }]) {
    await commitClimate(send, id, current, { ...current, ...patch });
  }
  assert.deepEqual(targets({ state: "unavailable" }), []);
  const heat = { ...current, state: "heat", temperature: 70 };
  await commitClimate(send, id, heat, { ...heat, temperature: 71 });
  assert.deepEqual(writes, [["climate", "set_temperature", { entity_id: id, temperature: 71 }]]);
});
