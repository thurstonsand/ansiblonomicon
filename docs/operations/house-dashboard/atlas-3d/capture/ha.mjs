// node build-ha.mjs ../dashboard.json && node capture/shot.mjs shots ./ha.mjs
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { once } from "node:events";
import assert from "node:assert/strict";

export default async ({ send, run, sleep, shot, logs }) => {
  const server = createServer(async (req, res) => {
    const path = new URL(req.url, "http://localhost").pathname;
    if (path.startsWith("/media/") && req.headers.authorization !== "Bearer local-test") return res.writeHead(401).end();
    try {
      let data = await readFile(`ha-stage${path}`);
      if (path === "/test.html" && process.env.ATLAS_STATES) data = data.toString().replace("card.setConfig(config);", "hass.states = await (await fetch('/states.json')).json(); card.setConfig(config);");
      res.setHeader("Content-Type", path.endsWith(".js") ? "text/javascript" : path.endsWith(".html") ? "text/html" : "application/octet-stream");
      res.end(data);
    } catch { res.writeHead(404).end(); }
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  try {
    await send("Emulation.setDeviceMetricsOverride", { width: 412, height: 865, deviceScaleFactor: 1, mobile: true });
    if (process.env.ATLAS_STATES) {
      const data = JSON.parse(await readFile(process.env.ATLAS_STATES));
      await send("Page.addScriptToEvaluateOnNewDocument", { source: `const originalFetch = window.fetch; window.fetch = (p,...args) => p === '/states.json' ? Promise.resolve(Response.json(${JSON.stringify(data)})) : originalFetch(p,...args);` });
    }
    await send("Page.navigate", { url: `http://127.0.0.1:${server.address().port}/test.html` });
    for (let i = 0; i < 120; i++) {
      await sleep(250);
      if (await run(`window.testCard?.shadowRoot.querySelector('iframe').contentWindow.atlas?.draws > 0`)) break;
    }
    console.log(logs);
    assert.equal(await run(`window.w = testCard.shadowRoot.querySelector('iframe').contentWindow; window.q = s => w.document.querySelector(s); !!w.atlas`), true);
    await run("w.atlas.aimed().then(()=>0)");
    const click = async selector => assert.equal(await run(`(() => { const el = q('${selector}'); el?.click(); return !!el; })()`), true, selector);
    await shot("ha-main");
    await click("[data-topic=devices]");
    await click('[data-open="vacuum.main_floor_matic"]');
    assert.equal(await run('!!q("dialog[data-matic][open]")'), true);
    assert.equal(await run("calls.filter(c=>c.domain).length"), 0);
    await sleep(350); await shot("ha-matic");
    await run('q("dialog[open]").close()');
    await click("[data-topic=lights]");
    await sleep(350); await shot("ha-lights");
    for (const [width, height] of [[466, 541], [951, 571], [669, 951], [375, 812], [412, 865]]) {
      await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: true });
      await run("new Promise(resolve => w.requestAnimationFrame(() => w.requestAnimationFrame(() => resolve(true))))");
      assert.equal(await run(`(() => {
        const sheet = q('#sheet'), bounds = sheet.getBoundingClientRect();
        return bounds.height > 0 && [...sheet.querySelectorAll('button')].every(button => {
          const b = button.getBoundingClientRect();
          return b.top >= bounds.top && b.bottom <= bounds.bottom && b.left >= bounds.left && b.right <= bounds.right;
        });
      })()`), true, `Lights fits without scrolling at ${width}×${height}`);
    }
    assert.equal(await run('q("[data-home=garage] span").firstChild.textContent'), "Opener light");
    const on = await run('w.atlas.lit("garage")');
    await click('[aria-label="Opener light"].tag');
    assert.deepEqual(await run('calls.at(-1)'), { domain: "light", service: on ? "turn_off" : "turn_on", data: { entity_id: ["light.garage_opener_light"] } });
    await click('[data-scene="script.living_room_tokyo"]');
    assert.deepEqual(await run('calls.at(-1)'), { domain: "script", service: "turn_on", data: { entity_id: "script.living_room_tokyo" } });
    await click("[data-topic=doors]");
    await click('[data-open="lock.foyer_front_door"]');
    assert.equal(await run("calls.at(-1).type"), "hass-more-info");
    await click("#house-tools");
    await sleep(350); await shot("ha-house");
    await run('q("dialog[open]").close()');
    for (const [room, entity, service] of [["foyer", "lock.foyer_front_door", "unlock"], ["garage", "cover.garage_door", "toggle"], ["kitchen", "switch.espresso_machine_power", "toggle"]]) {
      await run(`w.atlas.setView('main', '${room}'); w.atlas.aimed().then(()=>0)`);
      await sleep(900);
      if (room === "foyer") assert.equal(await run('q("[data-details]").dataset.details'), "camera.front_porch");
      await shot(`ha-${room}`);
      await click(`[data-command="${entity}"]`);
      assert.deepEqual(await run('calls.at(-1)'), { domain: entity.split(".")[0], service, data: { entity_id: entity } });
    }
    await run('w.atlas.setView("main"); testCard.hass = {...testCard.hass, connected:false}');
    await click("[data-topic=doors]");
    assert.equal(await run('w.document.querySelectorAll("[data-flip]").length'), 0);
    assert.equal(await run('calls.filter(c=>c.domain).length'), 5);
    assert.equal(await run('q("[data-topic=doors] small").textContent'), "Unknown");
    console.log("Authenticated asset requests:", await run("requests.length"), logs);
  } finally { server.close(); }
};
