export default async ({ open, shot, run, settle }) => {
  for (const [name, q] of [["y-winter", "date=12-25&hour=13.5"], ["y-spring", "date=3-20&hour=13.5"], ["y-summer", "date=6-21&hour=13.5"], ["y-cloud", "date=12-25&hour=13.5&sky=cloudy&cloud=100"], ["y-evening", "date=6-21&hour=18.5"]]) {
    await open(`still=1&view=main&room=living_room&${q}`, 1280, 800);
    await run(`for (const k in atlas.states) if (k.startsWith("light.")) atlas.states[k].state = "off"; document.querySelector("#panel").style.opacity=0; atlas.refresh()`); await settle(); await shot(name);
    console.log(name, await run("JSON.stringify([atlas.sky.elevation, atlas.sky.declination, atlas.sky.hour, atlas.sky.sun].map(String))"));
  }
};
