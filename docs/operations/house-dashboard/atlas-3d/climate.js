/** What a thermostat's numbers mean, and how a simulated one answers. Real ones report `action` themselves. */
export const GAP = 3; // the Nests keep heating and cooling targets this far apart
export const MODES = { off: "Off", heat: "Heat", cool: "Cool", heat_cool: "Auto" };
const TARGETS = { off: [], heat: [["temperature", "heat"]], cool: [["temperature", "cool"]], heat_cool: [["target_temp_low", "heat"], ["target_temp_high", "cool"]] };

export function targets(s) {
  const fields = TARGETS[s.state];
  if (!fields || s.available === false || !fields.every(([key]) => Number.isFinite(s[key]))) return [];
  return fields.map(([key, kind]) => ({ key, kind, value: s[key] }));
}

export function limits(key, min, max) {
  return [key === "target_temp_high" ? min + GAP : min, key === "target_temp_low" ? max - GAP : max];
}

/** Moves one target inside the thermostat's range, pushing the other along when they would come too close. */
export function aim(s, key, value) {
  if (!Number.isFinite(value) || !targets(s).some((t) => t.key === key)) return;
  const [lo, hi] = limits(key, s.min_temp, s.max_temp);
  if (!(lo <= hi)) return;
  s[key] = Math.min(hi, Math.max(lo, value));
  if (key === "target_temp_low") s.target_temp_high = Math.max(s.target_temp_high, s[key] + GAP);
  if (key === "target_temp_high") s.target_temp_low = Math.min(s.target_temp_low, s[key] - GAP);
  respond(s);
}

/** Drop the live draft unless it already held steps waiting to commit. A simulation edits in place. */
export function cancelClimate(act, id, from, staged = false) {
  const reported = !staged && act.cancel?.(id);
  if (reported) return reported;
  let restored;
  for (const { key, value } of from) restored = act.aim(id, key, value);
  return restored;
}

/** Compare a preview with the last report, never the locally pushed pair. */
export async function commitClimate(send, id, current, edited) {
  if (current.state !== edited.state) return;
  const before = targets(current), after = targets(edited);
  if (!before.length || !after.some(({ key, value }) => value !== current[key])) return;
  if (after.some(({ value }) => value < current.min_temp || value > current.max_temp)) return;
  const write = (values) => send("climate", "set_temperature", { entity_id: id, ...values });
  if (after.length === 1) return write({ temperature: edited.temperature });
  const { target_temp_low: low, target_temp_high: high } = edited;
  if (high - low < GAP - 1e-6) return;
  // Matter applies heat first. Make room for it before crossing the old cooling limit.
  if (high > current.target_temp_high && low > current.target_temp_high - GAP + 1e-6) {
    await write({ target_temp_low: current.target_temp_low, target_temp_high: high });
  }
  return write({ target_temp_low: low, target_temp_high: high });
}
export function respond(s) {
  const calls = targets(s).find(({ kind, value }) => (kind === "heat" ? value > s.current_temperature : value < s.current_temperature));
  s.action = calls ? `${calls.kind}ing` : "idle";
}
