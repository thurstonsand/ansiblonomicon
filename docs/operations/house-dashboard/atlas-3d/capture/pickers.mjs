// Exercise each style against a recording transport on the capture tab's blank page. No house assets or HA needed.
import { build } from "esbuild";
import { fileURLToPath } from "node:url";

export default async ({ run, send, expect }) => {
  const { outputFiles } = await build({ entryPoints: [fileURLToPath(new URL("../controls/index.js", import.meta.url))], bundle: true, globalName: "controls", outdir: "out", write: false });
  const source = (ext) => outputFiles.find((f) => f.path.endsWith(ext)).text;
  await run(`${source(".js")}\ndocument.head.append(Object.assign(document.createElement("style"), {textContent:${JSON.stringify(source(".css"))}}))`);
  for (const style of ["cards", "sliders"]) {
    await run(`{
      document.body.innerHTML = '<div style="position:relative;width:300px;padding:8px;border-radius:20px"><div data-controls="${style}"></div></div>';
      const lamp = {id:"light.desk",kind:"light",name:"Desk",picked:true,dims:true,available:true,level:120,on:true,palette:[[0,255,0]],shows:()=>[[255,0,0]],minKelvin:2000,maxKelvin:6500,kelvin:3000};
      const zone = {id:"climate.hall",kind:"climate",name:"Hall",mode:"heat",modes:["off","heat"],min:66,max:77,now:70,available:true,targets:[{key:"temperature",kind:"heat",value:70}]};
      window.calls = [];
      const act = {previewLight:(...a)=>calls.push(a),cancelLight:id=>calls.push(id),color:(...a)=>calls.push(a),kelvin:(...a)=>calls.push(a),more:id=>calls.push(id)};
      act.aim = (id,key,value) => { zone.targets[0].value=value; return zone; };
      act.commit = id => calls.push([id,zone.targets[0].value]);
      const host = document.querySelector("[data-controls]"), room = {items:[lamp,zone],scenes:[]};
      const panel = controls.SETS.${style}.render(host, room, act);
      window.online = available => panel.update({...room,items:room.items.map(i=>({...i,available}))});
      window.white = host.querySelector(".white input");
    }`);
    expect(`${style} reports Kelvin`, await run("white.value"), "3000");
    await run(`white.value=4100; white.dispatchEvent(new Event("input")); online(true)`);
    expect(`${style} keeps a preview across reports`, await run("white.value"), "4100");
    expect(`${style} sends white during drag`, await run('JSON.stringify(calls.splice(0))'), '[["light.desk",{"color_temp_kelvin":4100}]]');
    const [x, y] = await run(`(({left,top,width})=>[left+width/2,top+width/2])(document.querySelector('.wheel').getBoundingClientRect())`);
    const mouse = (type, y) => send("Input.dispatchMouseEvent", { type, button: "left", x, y, clickCount: 1 });
    await mouse("mousePressed", y - 30);
    await mouse("mouseMoved", y);
    expect(`${style} sends color during drag`, await run('JSON.stringify(calls.splice(0))'), '[["light.desk",{"rgb_color":[255,255,255]}]]');
    await mouse("mouseReleased", y);
    await mouse("mousePressed", y);
    await mouse("mouseReleased", y + 100);
    expect(`${style} chooses neutral at center and saturated cyan at bottom`, await run("JSON.stringify(calls.splice(0))"), '[["light.desk",[255,255,255]],["light.desk",[0,255,255]]]');
    await run(`white.dispatchEvent(new Event("change")); document.querySelector("[data-c]").click(); document.querySelectorAll(".more-info").forEach(b=>b.click())`);
    expect(`${style} commits white, swatch and details`, await run("JSON.stringify(calls)"), '[["light.desk",4100],["light.desk",[0,255,0]],"light.desk","climate.hall"]');
    await run("online(false)");
    expect(`${style} shows both outages`, await run(`document.querySelectorAll('.unavailable').length`), 2);
    expect(`${style} leaves only details`, await run(`document.querySelectorAll('input,button:not(.more-info),.wheel').length`), 0);
    await run("online(true)");
    expect(`${style} recovers`, await run(`document.querySelector('button[data-mode=heat]').disabled`), false);
    if (style === "cards") {
      await run(`calls.length=0; document.querySelector('[aria-label=Warmer]').click(); document.querySelector('[aria-label=Warmer]').click()`);
      expect("steps preview immediately without a write", await run("calls.length"), 0);
      expect("two taps produce one write", await run(`new Promise(done=>setTimeout(()=>done(JSON.stringify(calls)),800))`), '[["climate.hall",72]]');
    }
  }
};
