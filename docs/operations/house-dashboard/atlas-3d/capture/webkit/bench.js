// run by page.swift inside the page
const say = (m) => webkit.messageHandlers.out.postMessage(m), again = setInterval(() => { const b = document.querySelector("#bench"); if (b && !b.textContent.startsWith("Measuring")) { clearInterval(again); setTimeout(() => say(`END ${b.textContent}`), 500); } }, 300);
addEventListener("unhandledrejection", (e) => say(`rejected: ${e.reason}`)); addEventListener("error", (e) => say(`error: ${e.message}`));
