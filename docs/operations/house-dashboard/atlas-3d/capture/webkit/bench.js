// run by page.swift inside the page
// Identify this visit even when other devices are reporting the same build.
let session, batches = 0;
const beacon = navigator.sendBeacon.bind(navigator);
navigator.sendBeacon = (url, body) => {
  if (url === "metrics") {
    const report = JSON.parse(body);
    if (report.session !== "start") { session = report.session; batches++; }
  }
  return beacon(url, body);
};
const say = (m) => webkit.messageHandlers.out.postMessage(m), again = setInterval(() => {
  const done = /^Done · (\d+) views timed/.exec(document.querySelector("#bench")?.textContent);
  if (done) { clearInterval(again); setTimeout(() => say(`END ${session} ${batches} ${done[1]}`), 500); }
}, 300);
addEventListener("unhandledrejection", (e) => say(`rejected: ${e.reason}`)); addEventListener("error", (e) => say(`error: ${e.message}`));
