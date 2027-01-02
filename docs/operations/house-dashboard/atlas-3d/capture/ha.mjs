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
    if (!process.env.ATLAS_STATES) {
      await run(`window.normal = testCard.hass;
        const dark = Object.fromEntries(Object.entries(normal.states).filter(([id]) => !id.startsWith('light.')));
        testCard.hass = {...normal, states: dark}`);
      await click('#house-tools');
      assert.equal(await run(`q('#all-off').parentElement.hidden`), true);
      await run(`testCard.hass = {...normal, states: {...dark, [openerLight.entity_id]: {...openerLight, state:'on'}}}`);
      assert.equal(await run(`q('#all-off').parentElement.hidden`), false);
      await click('#all-off');
      assert.deepEqual(await run('calls.pop()'), {domain:'light', service:'turn_off', data:{entity_id:['light.garage_opener_light']}});
      await run(`q('dialog[open]').close(); testCard.hass = {...normal, states:{...normal.states, [openerLight.entity_id]:openerLight}}`);
      await run(`window.clearDoor = testCard.hass; testCard.hass = {...clearDoor, states:{...clearDoor.states, 'lock.foyer_front_door': {...normal.states['lock.foyer_front_door'], state:'unlocked'}}}`);
      assert.equal(await run(`q('[data-topic=doors] small').textContent`), '1 unlocked');
      await run(`testCard.hass = {...testCard.hass, states:{...testCard.hass.states, 'binary_sensor.front_door_contact': {...normal.states['binary_sensor.front_door_contact'], state:'on'}}}`);
      assert.equal(await run(`q('[data-topic=doors] small').textContent`), '1 open');
      await run(`testCard.hass = {...clearDoor, states:{...clearDoor.states,
        'event.front_door_doorbell_motion': {state:new Date().toISOString(), attributes:{event_type:'camera_person'}},
        'binary_sensor.front_door_contact': {state:'off', last_changed:new Date(Date.now()-60000).toISOString()},
        'input_button.front_door_package': {state:new Date().toISOString()}}}`);
      for (const room of [null, 'foyer']) {
        if (room) await run(`w.atlas.setView('main','foyer')`);
        const selector = room ? '.speech.show[aria-label=Package]' : '.tag.show:not(.speech)[aria-label=Package]';
        for (let i = 0; i < 80 && !await run(`!!q('${selector}')`); i++) await sleep(100);
        assert.ok(await run(`!!q('${selector}') && q('#porch').hidden`), selector);
      }
      await click('.speech.show');
      assert.equal(await run(`q('#porch').hidden`), false);
      await click('#porch header button');
      await run(`testCard.hass = {...clearDoor, states:{...testCard.hass.states, 'binary_sensor.front_door_contact':{state:'on',last_changed:new Date().toISOString()}}}`);
      assert.equal(await run(`!!q('.speech')`), false);
      await run(`testCard.hass = clearDoor; w.atlas.setView('main')`);
      for (let i = 0; i < 80 && await run('w.atlas.busy'); i++) await sleep(100);
      await sleep(350);
    }
    await shot("ha-main");
    const marker = await run(`(() => {
      const el = q('.tag.room.show[aria-label="Living Room lights"]');
      if (!el) return null;
      const b = el.getBoundingClientRect();
      return { x: b.x + b.width / 2, y: b.y + b.height / 2, id: 1 };
    })()`);
    assert.ok(marker);
    const touch = async (type, ...touchPoints) => {
      const { error } = await send('Input.dispatchTouchEvent', { type, touchPoints });
      assert.ifError(error);
    };
    await touch('touchStart', marker);
    assert.ok(await run(`q('.tag.held') !== null`));
    await touch('touchCancel');
    assert.equal(await run('calls.filter(c=>c.domain).length'), 0);
    const edge = { x: 4, y: 300, id: 2 };
    for (const pair of [[marker, edge], [edge, marker]]) {
      await touch('touchStart', ...pair);
      await touch('touchEnd');
      await sleep(500);
      assert.equal(await run('calls.filter(c=>c.domain).length'), 0);
      assert.equal(await run(`q('#sheet').hidden && !q('.tag.held')`), true);
    }
    await click("[data-topic=devices]");
    if (!process.env.ATLAS_STATES) {
      const id = 'media_player.main_bedroom_homepod';
      await run(`window.beforePod = testCard.hass; window.podState = state => {
        testCard.hass = {...beforePod, states:{...beforePod.states, ['${id}']:{entity_id:'${id}', state, attributes:{volume_level:0.314, media_title:'Daylight', media_artist:'Aesop Rock'}}}};
      }; podState('playing')`);
      await run(`q('[data-open="${id}"]').focus()`);
      await click(`[data-open="${id}"]`);
      assert.equal(await run(`calls.some(c=>c.type==='hass-more-info' && c.entityId==='${id}')`), false);
      assert.equal(await run(`q('#homepod[open]:not(:modal) strong').textContent`), 'Daylight');
      assert.equal(await run(`q('#homepod output').value`), '31%');
      await shot('ha-pod');
      await click('#homepod [aria-label="Next track"]');
      assert.deepEqual(await run('calls.pop()'), {domain:'media_player', service:'media_next_track', data:{entity_id:id}});
      await click('#homepod div button:nth-child(2)');
      assert.deepEqual(await run('calls.pop()'), {domain:'media_player', service:'media_play_pause', data:{entity_id:id}});
      const point = await run(`(() => { const b = q('#homepod input').getBoundingClientRect(); return {x:b.x+b.width/2,y:b.y+b.height/2,id:1}; })()`);
      await touch('touchStart', point);
      await touch('touchEnd');
      assert.deepEqual(await run('calls.pop()'), {domain:'media_player', service:'volume_set', data:{entity_id:id, volume_level:0.5}});
      await touch('touchStart', {...point, x:point.x+72});
      await touch('touchStart', {...point, x:point.x+72}, edge);
      await touch('touchEnd');
      assert.equal(await run(`q('#homepod output').value`), '31%');
      await run(`podState('unavailable')`);
      assert.equal(await run(`q('#homepod strong').textContent`), 'Unavailable');
      assert.equal(await run(`!!q('#homepod div button:enabled, #homepod input:enabled')`), false);
      await click('#homepod header button');
      await sleep(150);
      assert.equal(await run(`w.document.activeElement.dataset.open`), id);
      await run(`testCard.hass = beforePod`);
      assert.equal(await run(`q('#sheet').checkVisibility({visibilityProperty:true})`), true);
    }
    await click('[data-open="vacuum.main_floor_matic"]');
    assert.equal(await run('!!q("dialog[data-matic][open]:not(:modal)")'), true);
    assert.equal(await run("calls.filter(c=>c.domain).length"), 0);
    await sleep(350); await shot("ha-matic");
    await touch('touchStart', { x: 84, y: 220, id: 1 });
    await touch('touchMove', { x: 152, y: 240, id: 1 });
    await touch('touchEnd');
    assert.equal(await run('!!q("dialog[data-matic][open]")'), true);
    await click('dialog[data-matic] [aria-label="Back"]');
    assert.equal(await run(`(() => {
      const row = q('[data-open="vacuum.main_floor_matic"]'), b = row.getBoundingClientRect();
      return !q('dialog[open]') && row.contains(w.document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2));
    })()`), true);
    if (!process.env.ATLAS_STATES) {
      const until = async condition => {
        for (let i = 0; i < 80; i++) {
          if (await run(condition)) return;
          await sleep(100);
        }
        assert.fail(condition);
      };
      await run(`{
        const hass = testCard.hass, id = 'vacuum.main_floor_matic', row = hass.states[id], fetchAsset = hass.fetchWithAuth;
        const map = { map_session_verified: true, map_floor_coherent: true, map_session_key: 'fixture' };
        let distance = 0;
        hass.fetchWithAuth = async (path, init) => {
          if (!path.startsWith('/api/matic_robot/')) return fetchAsset(path, init);
          if (path.includes('coverage=live')) return new Response('', {status:403});
          if (path.includes('household_map') && hass.states[id].state === 'cleaning') {
            return Response.json({...map, pose:{...map, position:[distance += 0.25,0], heading:0, observed_at:Date.now()/1000, pose_age_seconds:0, map_floor_coherent:!window.lostFix}});
          }
          if (path.includes('household_map')) return Response.json(map);
          if (path.includes('trail=')) return Response.json({...map, segments:[[[0,0,1],[0.1,0,3]]], headings:[[0,0]]});
          return Response.json({...map, runs:[{trails:[{...map,id:'archive',started_at:'2026-01-01'}]}]});
        };
        window.robotState = state => {
          hass.states = {...hass.states,[id]:{...row,state,attributes:{...row.attributes,matic_entry_id:'test'}}};
          testCard.hass = hass;
        };
        robotState('cleaning');
      } 0`);
      await click('[data-open="vacuum.main_floor_matic"]');
      await sleep(350); await shot("ha-matic-tracking");
      await click('dialog[data-matic] input[type=checkbox]');
      const trail = `w.atlas.floors.main.group.children.some(o => o.isLineSegments && o.visible && o.geometry.drawRange.count >= 2)`;
      await until(`w.atlas.floors.main.group.getObjectByName('matic').position.x * 12 > 718 && ${trail}`);
      await run('window.lostFix = true');
      await until(`!${trail}`);
      await run(`robotState('docked')`);
      await click('[data-history]');
      await until(`q('dialog[open] [data-replay]:enabled:not([hidden])') !== null`);
      await click('dialog[open] [data-replay]:enabled:not([hidden])');
      await until(`!q('.matic-replay').hidden && w.atlas.floors.main.group.getObjectByName('matic').position.x * 12 >= 700`);
      await shot("ha-matic-replay");
      await click('[data-topic=devices]');
      await click('[data-open="vacuum.main_floor_matic"]');
      assert.equal(await run('!!q("dialog[data-matic][open]")'), false);
      await until(`q('.matic-replay').hidden && w.atlas.floors.main.group.getObjectByName('matic').position.x * 12 === 656`);
      assert.equal(await run("calls.filter(c=>c.domain).length"), 0);
    }
    await click("[data-topic=lights]");
    await sleep(350); await shot("ha-lights");
    for (const [width, height] of [[466, 541], [951, 571], [669, 951], [385, 571], [375, 812], [412, 865]]) {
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
    assert.equal(await run('q("[data-expand=garage] span").firstChild.textContent'), "Opener light");
    const on = await run('w.atlas.lit("garage")');
    await click('[aria-label="Opener light"].tag');
    assert.deepEqual(await run('calls.at(-1)'), { domain: "light", service: on ? "turn_off" : "turn_on", data: { entity_id: ["light.garage_opener_light"] } });
    await click('[data-expand=living_room]');
    await click('[data-scene="script.living_room_tokyo"]');
    assert.deepEqual(await run('calls.at(-1)'), { domain: "script", service: "turn_on", data: { entity_id: "script.living_room_tokyo" } });
    await click("[data-topic=doors]");
    const hold = async selector => {
      await run(`q('${selector}').focus()`);
      for (const type of ["keyDown", "keyUp"]) {
        await send("Input.dispatchKeyEvent", { type, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13 });
        if (type === "keyDown") await sleep(650);
      }
    };
    if (!process.env.ATLAS_STATES) {
      const lock = '[data-flip="lock.basement_door"]';
      const report = state => run(`testCard.hass = {...testCard.hass, states: {...testCard.hass.states, 'lock.basement_door': {...normal.states['lock.basement_door'], state:'${state}'}}}; 0`);
      await click(lock);
      assert.equal(await run('calls.filter(c=>c.domain).length'), 2);
      await hold(lock);
      assert.deepEqual(await run('calls.pop()'), {domain:'lock',service:'unlock',data:{entity_id:'lock.basement_door'}});
      assert.match(await run(`q('${lock}').innerText`), /Unlocking…/);
      const rebound = () => run(`q('${lock}').firstElementChild.getAnimations().find(a=>a.effect.getKeyframes().some(k=>k.transform?.includes('scale')))?.currentTime ?? -1`);
      assert.ok(await rebound() >= 0);
      await report('unlocking');
      assert.equal(await run(`q('${lock}').getAttribute('aria-busy')`), 'true');
      assert.equal(await run(`q('[data-topic=doors] small').textContent`), 'Pending');
      await click(lock);
      assert.equal(await run('calls.filter(c=>c.domain).length'), 2);
      await report('unavailable');
      assert.equal(await run(`!!q('${lock}') || !!q('.complete')`), false);
      assert.match(await run(`q('#sheet').innerText`), /Basement Door\s+Unavailable · Last: Locked · Not confirmed/);
      await report('locked');
      assert.equal(await run(`q('[data-topic=doors] small').textContent`), 'Check');
      await run(`window.sendService = testCard.hass.callService; testCard.hass.callService = async () => { throw Error('Rejected'); }; 0`);
      await hold(lock);
      assert.match(await run(`q('${lock}').innerText`), /Locked · Command failed/);
      assert.ok(await run(`q('${lock}').getAnimations({subtree:true}).some(a=>a.effect.getTiming().iterations===2)`));
      await run(`testCard.hass.callService = sendService; 0`);
      await hold(lock);
      assert.equal(await run('calls.pop().service'), 'unlock');
      const elapsed = await rebound();
      await report('unlocked');
      assert.ok(elapsed >= 0 && await rebound() >= elapsed);
      assert.equal(await run(`q('${lock}').getAttribute('aria-label')`), 'Lock Basement Door');
      const press = async () => {
        const point = await run(`(() => {const r=q('${lock}').getBoundingClientRect();return {x:r.x+50,y:r.y+24,id:1}})()`);
        await touch('touchStart', point);
        await sleep(100);
        assert.ok(await run(`q('${lock} .fill').offsetWidth > 0`));
      };
      await press();
      await run(`testCard.hass = {...testCard.hass, states:{...testCard.hass.states,'binary_sensor.front_door_contact':{...normal.states['binary_sensor.front_door_contact'],state:'on'}}};0`);
      await touch('touchEnd');
      assert.deepEqual(await run('calls.pop()'), {domain:'lock',service:'lock',data:{entity_id:'lock.basement_door'}});
      await report('locked');
      assert.match(await run(`q('#sheet').innerText`), /Door open · Locked/);
      await press();
      await report('unlocked');
      await sleep(550);
      await touch('touchEnd');
      assert.deepEqual(await run('calls.filter(c=>c.domain==="lock")'), []);
      await run(`testCard.hass = {...testCard.hass,states:{...testCard.hass.states,'binary_sensor.front_door_contact':normal.states['binary_sensor.front_door_contact']}};0`);
      await report('locked');
    }
    await click('[data-shut]');
    await click("#house-tools");
    await sleep(350); await shot("ha-house");
    assert.equal(await run('!!q("#compare") || !!q("#tune")?.offsetWidth'), false);
    await run('q("dialog[open]").close()');
    if (!process.env.ATLAS_STATES) {
      for (const connected of [true, false]) {
        await run(`testCard.hass = {...testCard.hass, connected:${connected}}; w.atlas.setView('main','garage'); w.atlas.aimed().then(()=>0)`);
        const [x, y] = await run(`w.atlas.project('light.garage_opener_light')`);
        assert.equal(await run(`w.document.elementFromPoint(${x},${y})?.tagName`), 'CANVAS');
        const before = await run('calls.filter(c=>c.domain).length');
        await touch('touchStart', {x, y, id:1});
        await sleep(650);
        await touch('touchEnd');
        await sleep(250);
        assert.equal(await run('calls.filter(c=>c.domain).length'), before, 'Holding the opener light never operates the garage');
        if (connected) assert.equal(await run('q("#panel [data-lamp]")?.dataset.lamp'), 'light.garage_opener_light');
      }
      await run('testCard.hass = {...testCard.hass, connected:true}');
    }
    for (const [room, entity, service] of [["foyer", "lock.foyer_front_door", "unlock"], ["garage", "cover.garage_door", "open_cover"], ["kitchen", "switch.espresso_machine_power", "toggle"]]) {
      await run(`w.atlas.setView('main', '${room}'); w.atlas.aimed().then(()=>0)`);
      await click('#handle');
      await sleep(900);
      if (room === "foyer") assert.equal(await run('q("[data-details]").dataset.details'), "camera.front_porch");
      await shot(`ha-${room}`);
      await (room === "kitchen" ? click : hold)(`[data-command="${entity}"]`);
      assert.deepEqual(await run('calls.at(-1)'), { domain: entity.split(".")[0], service, data: { entity_id: entity } });
      if (room === 'garage') {
        const garage = '[data-command="cover.garage_door"]';
        const report = state => run(`testCard.hass = {...testCard.hass, states:{...testCard.hass.states,'cover.garage_door':{...testCard.hass.states['cover.garage_door'],state:'${state}'}}};0`);
        await report('opening');
        assert.match(await run(`q('${garage}').innerText`), /Opening.*Stop/s);
        assert.equal(await run(`!!q('.complete')`), false);
        await click(garage);
        assert.deepEqual(await run('calls.pop()'), {domain:'cover',service:'stop_cover',data:{entity_id:entity}});
        await report('open');
        assert.ok(await run(`q('${garage}').firstElementChild.getAnimations().some(a=>a.effect.getKeyframes().some(k=>k.transform?.includes('scale')))`));
        await click(garage);
        assert.equal(await run('calls.pop().service'), 'close_cover');
        await report('closing');
        assert.match(await run(`q('${garage}').innerText`), /Closing.*Stop/s);
      }
    }
    await run('w.atlas.setView("main"); testCard.hass = {...testCard.hass, connected:false}');
    await click("[data-topic=doors]");
    assert.equal(await run('w.document.querySelectorAll("[data-flip]").length'), 0);
    assert.equal(await run('calls.filter(c=>c.domain).length'), 5);
    for (const topic of ["lights", "doors", "devices"]) assert.equal(await run(`q("[data-topic=${topic}] small").textContent`), "Unknown", topic);
    await click("[data-topic=lights]");
    assert.equal(await run('q("[data-expand=garage] small").textContent'), "Unavailable");
    await run('testCard.hass = {...testCard.hass, connected:true}');
    assert.equal(await run('q("[data-expand=garage] small").textContent'), on ? "On" : "Off");
    if (!process.env.ATLAS_STATES) {
      await run(`q('[data-home=thurston_office]').dispatchEvent(new w.MouseEvent('contextmenu',{bubbles:true}))`);
      await sleep(350);
      const lamp = 'light.thurston_office_iris';
      const [left, width, y] = await run(`(() => { const b = q('#sheet [data-lamp="${lamp}"] .card').getBoundingClientRect(); return [b.left,b.width,b.top+b.height/2]; })()`);
      const point = fraction => ({x:left + width * fraction, y, id:3});
      await run(`window.fast = testCard.hass; testCard.hass = {...fast,callService(...args) { fast.callService(...args); return new Promise(done => {window.reply = done}); }}`);
      await touch('touchStart', point(.1));
      await touch('touchMove', point(.4));
      await sleep(300);
      assert.deepEqual(await run('calls.at(-1).data'), {entity_id:lamp, brightness:102});
      await touch('touchMove', point(.8));
      await touch('touchEnd');
      await run('testCard.hass = fast');
      await touch('touchStart', point(.4));
      await touch('touchMove', point(.2));
      await touch('touchEnd');
      await run('reply()');
      await sleep(250);
      assert.deepEqual(await run(`calls.filter(c=>c.data?.entity_id==='${lamp}').map(c=>c.data.brightness)`), [102,204,51]);
      await run(`{ const s = fast.states['${lamp}']; testCard.hass = {...fast, states:{...fast.states,'${lamp}':{...s,state:'on',attributes:{...s.attributes,brightness:51}}}}; }`);
      await touch('touchStart', point(.2));
      await touch('touchMove', point(.6));
      await sleep(300);
      assert.deepEqual(await run('calls.at(-1).data'), {entity_id:lamp, brightness:153});
      await touch('touchCancel');
      assert.deepEqual(await run('calls.at(-1)'), {domain:'light',service:'turn_on',data:{entity_id:lamp,brightness:51}});
    }
    console.log("Authenticated asset requests:", await run("requests.length"), logs);
    await run(`window.first = testCard.firstFrame; testCard.setConfig(testCard.config)`);
    for (let i = 0; i < 120 && !await run(`!!testCard.firstFrame && testCard.firstFrame !== first`); i++) await sleep(100);
    assert.equal(await run('!!testCard.firstFrame && testCard.firstFrame !== first'), true, 'a second picture arrived');
    assert.equal(await run('testCard.firstFrame?.fetched'), 0, 'reopening reuses the overview');
    assert.equal(await run('testCard.firstFrame?.totalInflateMs'), 0, 'reopening does not decompress the overview again');
    const recovery = await run(`(async () => {
      const cache = await caches.open('house-atlas:atlas-test');
      const key = (await cache.keys()).find(k => k.url.endsWith('.json.png'));
      await cache.put(key, new Response(new Blob(['{']).stream().pipeThrough(new CompressionStream('gzip'))));
      const start = requests.length;
      const url = await testCard.loadApp();
      URL.revokeObjectURL(url);
      return { damaged: new URL(key.url).pathname, fetched: requests.slice(start).filter(path => path.endsWith('.json.png')) };
    })()`);
    assert.deepEqual(recovery.fetched, [recovery.damaged]);
    assert.deepEqual(await run(`(async () => {
      const cache = await caches.open('house-atlas:atlas-test');
      for (const key of await cache.keys()) if (key.url.endsWith('.json.png')) await cache.delete(key);
      const fetchAsset = testCard.hass.fetchWithAuth, modes = [];
      testCard.hass.fetchWithAuth = (path, init) => {
        if (!path.endsWith('.json.png')) return fetchAsset(path, init);
        modes.push(init.cache);
        return init.cache === 'reload' ? fetchAsset(path, init) : new Response('corrupt');
      };
      await (await testCard.media('house.json')).json();
      testCard.hass.fetchWithAuth = fetchAsset;
      return modes;
    })()`), ['force-cache', 'reload']);
    await run(`customElements.define('house-atlas-card', class extends HTMLElement { setConfig() {} });
      testCard.hass.fetchWithAuth = () => new Promise(() => {});
      testCard.setConfig(testCard.config)`);
    for (let i = 0; i < 68 && !await run(`!!testCard.shadowRoot.querySelector('house-atlas-card')`); i++) await sleep(250);
    assert.equal(await run(`!!testCard.shadowRoot.querySelector('house-atlas-card')`), true, 'stalled startup falls back to classic');
  } finally { server.close(); }
};
