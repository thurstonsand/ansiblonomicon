import { svg } from "./icons.js";
import "./matics.css";

// Open floor in plan inches. The card's coordinates are on a different, schematic map.
const spots = {
  living_room: [768, 352], kitchen: [880, 562], laundry: [790, 435], main_floor_w_i_c: [542, 447],
  main_bedroom: [553, 290], main_bath: [451, 427], main_floor_hall_bath: [768, 587], foyer: [708, 573],
  landing: [706, 456], guest_bath: [847, 412], guest_bedroom: [815, 480],
  second_floor_hall_bath: [580, 569], thurston_office: [500, 558], yanie_office: [512, 408],
};
const known = (value) => value != null && value !== "" && !["unknown", "unavailable"].includes(value);

export function matics({ states, config, house, anchors, send, live, refresh }) {
  const robots = anchors.filter((a) => a.key.startsWith("vacuum.")).map((anchor) => {
    const id = anchor.key, key = id.split(".")[1];
    const fixture = house.floors.find((f) => f.id === anchor.floor).fixtures.find((f) => f.entity === id);
    return { id, key, anchor, fixture };
  });
  const missing = document.createElement("button"), dialog = document.createElement("dialog");
  missing.className = "matic-missing";
  missing.hidden = true;
  dialog.setAttribute("aria-labelledby", "matic-name");
  dialog.innerHTML = `<header>${svg("robot")}<h2 id="matic-name"></h2><button aria-label="Close">${svg("close")}</button></header>
    <div aria-live="polite"><b data-status></b><small></small></div>
    <button data-start>Start clean</button><button data-stop></button><button data-sink>Summon to sink</button>
    <p role="alert"></p>`;
  document.querySelector("#stage").append(missing, dialog);
  const get = (selector) => dialog.querySelector(selector);
  const start = get("[data-start]"), stop = get("[data-stop]"), sink = get("[data-sink]"), error = get("p");
  get("header button").onclick = () => dialog.close();
  dialog.setAttribute("closedby", "any");
  const pending = new Set();

  function locate({ id, key, anchor, fixture }) {
    const s = states[id], sensor = states[`sensor.${key}_current_area`];
    const demo = !live && !sensor && ["cleaning", "docked"].includes(s?.state);
    const area = (sensor?.state ?? "").trim().toLowerCase().replace(/^the\s+/, "");
    const docked = s?.state === "docked";
    const room = docked || demo ? fixture.room : config?.matics?.[id]?.rooms[area]?.[0];
    const point = known(s?.state) && (docked || demo ? [fixture.x, fixture.y] : spots[room]);
    fixture.reported = !point ? null : demo ? undefined : point;
    anchor.el.hidden = !point;
    anchor.el.classList.toggle("matic-cleaning", s?.state === "cleaning");
    anchor.el.classList.toggle("matic-problem", states[`binary_sensor.${key}_problem`]?.state === "on");
    anchor.room = point ? room : undefined;
    if (point) [anchor.x, anchor.z] = point;
  }

  function update() {
    robots.forEach(locate);
    const floor = document.querySelector('#nav [aria-current="true"]')?.dataset.view;
    const lost = robots.find(({ anchor }) => anchor.floor === floor && anchor.el.hidden);
    missing.hidden = !lost;
    if (lost) {
      missing.textContent = `${house.entities[lost.id].name} · ${states[lost.id]?.state || "unavailable"} · Location unknown`;
      missing.onclick = () => open(lost.id);
    }
    if (!dialog.open) return;
    const { id, key, anchor } = robots.find((r) => r.id === dialog.dataset.matic);
    const s = states[id] ?? {}, state = s.state || "unavailable", battery = states[`sensor.${key}_battery`]?.state;
    const problem = states[`binary_sensor.${key}_problem`]?.state === "on", low = states[`binary_sensor.${key}_low_charge`]?.state === "on";
    const trip = s.water_refill === "waiting_for_refill" ? "Waiting for a refill" : s.water_refill === "heading_to_sink" || s.going_to === "sink" ? "Heading to the sink" : s.going_to ? "On its way" : "";
    const room = house.rooms[anchor.room]?.name || "Location unknown";
    get("[data-status]").textContent = [state[0].toUpperCase() + state.slice(1), room, trip, problem && "Needs attention", low && "Low charge", s.recharge_and_resume && "Task on hold"].filter(Boolean).join(" · ");
    get("small").textContent = known(battery) ? `Battery ${battery}%` : "Battery unknown";
    const active = ["cleaning", "paused", "returning"].includes(state), toDock = state === "idle" || !!s.going_to;
    const busy = pending.has(id) || !known(state);
    start.hidden = active;
    start.disabled = busy || state !== "docked" || problem || low || !!s.recharge_and_resume;
    stop.hidden = !active && !toDock;
    stop.disabled = busy || stop.hidden;
    stop.textContent = toDock ? "Send to dock" : "Stop clean & dock";
    sink.disabled = busy || !["docked", "idle"].includes(state) || !!s.recharge_and_resume;
  }

  function open(id) {
    dialog.dataset.matic = id;
    get("h2").textContent = house.entities[id].name;
    error.textContent = "";
    dialog.showModal();
    update();
  }

  for (const button of [start, stop, sink]) button.onclick = async () => {
    const id = dialog.dataset.matic, label = button.textContent;
    update();
    if (button.disabled || button.hidden || label !== button.textContent) return;
    const s = states[id];
    pending.add(id);
    error.textContent = "";
    update();
    try {
      if (!live) {
        Object.assign(s, { state: button === start ? "cleaning" : button === sink ? "idle" : "docked", going_to: null, water_refill: button === sink ? "waiting_for_refill" : null });
        refresh();
      } else if (button === start) await send("matic_robot", "run_selected_plan", { entity_id: id, run_behavior: "intelligent" });
      else if (button === sink) await send("vacuum", "send_command", { entity_id: id, command: "sink_summon" });
      else if (s.state === "idle" || s.going_to) await send("vacuum", "return_to_base", { entity_id: id });
      else await send("matic_robot", "stop_intelligent_cleaning", { entity_id: id, include_unmanaged: true });
      if (dialog.dataset.matic === id) dialog.close();
    } catch (e) {
      if (dialog.dataset.matic === id) error.textContent = e.message || String(e);
    } finally {
      pending.delete(id);
      update();
    }
  };
  update();
  return { open, update };
}
