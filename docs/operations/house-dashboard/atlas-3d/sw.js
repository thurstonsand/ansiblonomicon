// Opens the preview from the phone itself. Home Assistant lets browsers keep what it serves, but the preview's portal forbids it, so this keeps the page and every file named by its contents.
const SHELL = "shell", FILES = "files", NAMED = /\/([0-9a-f]{12}\.\w+)$/;
/** Asks for the page again. A changed one replaces the kept one, and takes with it the files it no longer names. `again` has the visit that was shown the kept one start over. */
async function refresh(request, kept, again) {
  const answer = await fetch(request), shell = await caches.open(SHELL);
  if (!answer.ok) { await shell.delete("page"); if (kept) await again(); return answer; } // signed out: the portal refuses every file until the page has been through it
  const page = await answer.clone().text();
  if (page === kept) return answer;
  await shell.put("page", answer.clone());
  const bundle = await (await named(new URL(/src="([^"]+)"/.exec(page)[1], request.url).href)).text(), files = await caches.open(FILES);
  for (const r of await files.keys()) { const [, name] = NAMED.exec(r.url); if (!page.includes(name) && !bundle.includes(name)) await files.delete(r); }
  if (kept) await again();
  return answer;
}
async function named(url) {
  const files = await caches.open(FILES), kept = await files.match(url);
  if (kept) return kept;
  const answer = await fetch(url);
  if (answer.ok) await files.put(url, answer.clone());
  return answer;
}
/** The page, its scripts and its font, so that the very next visit has them. */
async function begin() {
  const page = await (await refresh(new Request("./", { redirect: "manual" }))).text(), names = (text) => text.match(/[0-9a-f]{12}\.(js|woff2)/g) ?? [], here = (name) => new URL(name, location.href).href;
  const inPage = names(page), bundle = await (await named(here(/src="([^"]+)"/.exec(page)[1]))).text();
  await Promise.all([...new Set([...inPage, ...names(bundle)])].map((name) => named(here(name))));
}
self.oninstall = (e) => { skipWaiting(); e.waitUntil(begin().catch(() => {})); };
self.onactivate = (e) => e.waitUntil(clients.claim());
self.onfetch = (e) => {
  const { request } = e, { pathname, origin } = new URL(request.url);
  if (request.method !== "GET" || origin !== location.origin) return;
  // The page already checked these and streams its own copy to storage. Don't block delivery on a second write.
  if (!request.destination && pathname.startsWith("/packed/")) return;
  if (NAMED.test(pathname)) return e.respondWith(named(request));
  if (request.mode !== "navigate" || !["/", "/index.html"].includes(pathname)) return;
  e.respondWith((async () => {
    const kept = await (await caches.open(SHELL)).match("page"), text = kept && (await kept.clone().text()), again = async () => (await clients.get(e.resultingClientId))?.postMessage("again"), coming = refresh(new Request(request.url, { redirect: "manual" }), text, again);
    if (!kept) return coming;
    e.waitUntil(coming.catch(() => {})); // no connection: what is kept will do
    return kept;
  })());
};
