export default async ({ open, shot }) => {
  const views = (process.env.VIEWS ?? "").split(" ");
  for (const v of views) { const [name, query, w = 1280, h = 800, m] = v.split("|"); await open(`still=1&${query}`, +w, +h, !!m); await shot(name); }
};
