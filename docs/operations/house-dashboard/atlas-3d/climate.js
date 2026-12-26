/** What a thermostat's numbers mean, and how a simulated one answers. Real ones report `action` themselves. */
export const GAP = 3; // the Nests keep heating and cooling targets this far apart
export const MODES = { off: "Off", heat: "Heat", cool: "Cool", heat_cool: "Auto" };
const TARGETS = { off: [], heat: [["temperature", "heat"]], cool: [["temperature", "cool"]], heat_cool: [["target_temp_low", "heat"], ["target_temp_high", "cool"]] };

export const targets = (s) => TARGETS[s.state].map(([key, kind]) => ({ key, kind, value: s[key] }));

/** Moves one target inside the thermostat's range, pushing the other along when they would come too close. */
export function aim(s, key, value) {
  const within = (lo, hi) => Math.min(hi, Math.max(lo, value));
  if (key === "temperature") s.temperature = within(s.min_temp, s.max_temp);
  else if (key === "target_temp_low") {
    s.target_temp_low = within(s.min_temp, s.max_temp - GAP);
    s.target_temp_high = Math.max(s.target_temp_high, s.target_temp_low + GAP);
  } else {
    s.target_temp_high = within(s.min_temp + GAP, s.max_temp);
    s.target_temp_low = Math.min(s.target_temp_low, s.target_temp_high - GAP);
  }
  respond(s);
}
export function respond(s) {
  const calls = targets(s).find(({ kind, value }) => (kind === "heat" ? value > s.current_temperature : value < s.current_temperature));
  s.action = calls ? `${calls.kind}ing` : "idle";
}
