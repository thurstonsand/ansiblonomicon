// Exercise the standalone page, never a connected card. No service buttons are pressed.
export default async ({ open, run, settle, shot, expect }) => {
  for (const [floor, area, room] of [["main", " The KITCHEN ", "kitchen"], ["second", "Thurston Office", "thurston_office"]]) {
    await open(`ui&view=${floor}&hour=14`, 1024, 768);
    const key = `${floor}_floor_matic`, id = `vacuum.${key}`;
    const anchor = `atlas.lab.anchors.find(a => a.key === '${id}')`, robot = `atlas.floors.${floor}.group.getObjectByName('matic')`;
    const change = async (patch) => { await run(`${patch}; atlas.refresh(); 0`); await settle(); };
    await change(`atlas.states['sensor.${key}_battery'] = {state:'57'}; atlas.states['sensor.${key}_current_area'] = {state:'${area}'}`);
    await run(`${anchor}.el.click()`);
    const dialog = `document.querySelector('dialog[data-matic="${id}"][open]')`;
    const read = (selector, prop) => run(`${dialog}.querySelector('${selector}').${prop}`);
    expect(`${floor}: tapping only opens controls`, await run(`atlas.states['${id}'].state`), "docked");
    expect(`${floor}: battery`, await read("small", "textContent"), "Battery 57%");
    expect(`${floor}: ready`, await read("[data-start]", "disabled"), false);
    await change(`atlas.states['binary_sensor.${key}_low_charge'] = {state:'on'}`);
    expect(`${floor}: low charge`, await read("[data-start]", "disabled"), true);
    await change(`atlas.states['${id}'].state = 'cleaning'; atlas.states['binary_sensor.${key}_low_charge'].state = 'off'`);
    expect(`${floor}: follows the area`, await run(`${anchor}.room`), room);
    expect(`${floor}: model follows pin`, await run(`${robot}.visible && Math.abs(${robot}.position.x*12-${anchor}.x)<.01 && Math.abs(${robot}.position.z*12-${anchor}.z)<.01`), true);
    expect(`${floor}: cleaning`, await read("[data-stop]", "textContent"), "Stop clean & dock");
    await change(`Object.assign(atlas.states['${id}'], {state:'idle', water_refill:'waiting_for_refill'})`);
    expect(`${floor}: refill`, (await read("[data-status]", "textContent"))?.includes("Waiting for a refill"), true);
    expect(`${floor}: dock`, await read("[data-stop]", "textContent"), "Send to dock");
    await shot(`matic-${floor}`);
    await change(`atlas.states['sensor.${key}_current_area'].state = 'unmapped'`);
    expect(`${floor}: no guessed location`, await run(`${anchor}.el.hidden && !${robot}.visible && !document.querySelector('.matic-missing').hidden`), true);
  }
};
