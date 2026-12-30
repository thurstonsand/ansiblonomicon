// Lens full-width runs: the narrowest right edges on the cover and both inner orientations.
// Chromium emulates the viewport, but never applies Lens's per-row adjustments.
export default async ({ send, run, expect, on }) => {
  for (const [width, height, limit] of [[466, 678, 382], [951, 661, 879], [669, 943, 597], [393, 852, 393]]) {
    await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 3, mobile: true });
    const loaded = new Promise(resolve => on("Page.loadEventFired", resolve));
    await send("Page.navigate", { url: `http://127.0.0.1:${process.env.PORT}/glass.html` });
    await loaded;
    for (const scroll of [0, 0.5, 1]) {
      const { edges, button } = await run(`(async () => {
        const list = document.querySelector('main');
        list.scrollTop = (list.scrollHeight - list.clientHeight) * ${scroll};
        await new Promise(requestAnimationFrame);
        return { edges: [...list.querySelectorAll('article')].filter(row => row.offsetWidth).map(row => row.getBoundingClientRect().right),
          button: document.querySelector('button').getBoundingClientRect().right };
      })()`);
      const label = `${width}×${height} at ${scroll * 100}%`;
      expect(`${label} aligned rows`, new Set(edges).size, 1);
      expect(`${label} rows and action clear of browser controls`, Math.max(button, ...edges) <= limit, true);
    }
  }
  await run(`window.firstFrame = new Promise(resolve => {
    const canvas = document.querySelector('main canvas');
    const timer = setTimeout(() => resolve(false), 3000);
    const observer = new ResizeObserver(() => {
      if (innerWidth !== 466) return;
      observer.disconnect();
      clearTimeout(timer);
      const gl = canvas.getContext('webgl2'), pixel = new Uint8Array(4);
      const icon = document.querySelector('article i').getBoundingClientRect(), origin = canvas.getBoundingClientRect();
      gl.readPixels((icon.x + 20 - origin.x) * 2, canvas.height - (icon.y + 20 - origin.y) * 2, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
      resolve(canvas.width === document.querySelector('main').clientWidth * 2 && pixel[3] > 0);
    });
    observer.observe(document.querySelector('main'));
  }); void 0`);
  await send("Emulation.setDeviceMetricsOverride", { width: 466, height: 852, deviceScaleFactor: 2, mobile: true });
  expect("glass is lit at the new width before the next animation frame", await run("firstFrame"), true);
};
