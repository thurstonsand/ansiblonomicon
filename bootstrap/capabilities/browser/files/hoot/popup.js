"use strict";

(function () {
  const ext = globalThis.browser ?? globalThis.chrome;
  const { formatCountdown, DEFAULT_TTL_WAIT_SECONDS, DEFAULT_PAUSE_MINUTES } =
    globalThis.HootClient;

  const GRACE_MS = 1000;
  const RETURNING_MS = 1800;
  const AUTO_CLOSE_MS = 1500;
  const STARTLE_MS = 700;
  const DEFAULT_TOTAL_SECONDS = DEFAULT_PAUSE_MINUTES * 60;

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const ease = (p) => 1 - Math.pow(1 - p, 3);

  const stars = [
    [30, 52],
    [96, 44],
    [160, 60],
    [206, 42],
    [232, 86],
    [74, 106],
    [196, 108],
    [18, 150],
    [266, 138],
    [124, 84],
    [150, 42],
    [40, 206],
    [262, 198],
    [178, 74],
  ];

  let spiralPath = "";
  for (let a = 0; a <= Math.PI * 5; a += 0.25) {
    const r = 1 + a * 0.75;
    spiralPath +=
      (a ? "L" : "M") +
      (Math.cos(a) * r).toFixed(1) +
      " " +
      (Math.sin(a) * r).toFixed(1);
  }

  const eyeSvg = (cx, i) =>
    `<clipPath id="pe${i}"><circle cx="${cx}" cy="182" r="14"/></clipPath>` +
    `<g clip-path="url(#pe${i})">` +
    `<circle class="iris" cx="${cx}" cy="182" r="14" fill="#f2b632"/>` +
    `<g class="pupil"><circle cx="${cx}" cy="182" r="7.5" fill="#151515"/><circle cx="${cx + 3}" cy="179" r="2.4" fill="#fff"/></g>` +
    `<rect class="lid" x="${cx - 15}" y="167" width="30" height="0" fill="#8b6a4c"/>` +
    `</g>` +
    `<path class="shut" d="M${cx - 12} 183 Q${cx} 192 ${cx + 12} 183" stroke="#3b2a1c" stroke-width="2.4" fill="none" stroke-linecap="round"/>` +
    `<path class="spiral" d="${spiralPath}" stroke="#3b2a1c" fill="none" stroke-width="1.5"/>`;

  const bellyMarks = [
    [113, 214],
    [131, 214],
    [104, 230],
    [122, 230],
    [140, 230],
    [113, 246],
    [131, 246],
  ];

  const scene = document.getElementById("scene");
  scene.insertAdjacentHTML(
    "afterbegin",
    `<svg viewBox="0 14 280 342" width="280" height="342">` +
      `<defs><radialGradient id="pg"><stop offset="0" stop-color="#ffd36b" stop-opacity=".55"/><stop offset="1" stop-color="#ffd36b" stop-opacity="0"/></radialGradient></defs>` +
      stars
        .map(
          ([x, y], i) =>
            `<circle cx="${x}" cy="${y}" r="${i % 3 ? 0.9 : 1.4}" fill="#fff" opacity="${0.35 + (i % 4) * 0.15}"/>`,
        )
        .join("") +
      `<circle cx="52" cy="76" r="17" fill="#f6ecc9"/><circle cx="61" cy="70" r="15" fill="#262c68"/>` +
      `<g class="home">` +
      `<path d="M-10 262 Q60 236 140 230 Q220 236 290 262 L290 400 L-10 400Z" fill="#080920"/>` +
      `<circle class="wglow" cx="140" cy="214" r="34" fill="url(#pg)"/>` +
      `<path d="M118 206 L140 188 L162 206Z" fill="#06071a"/>` +
      `<rect x="122" y="205" width="36" height="27" fill="#06071a"/>` +
      `<rect x="149" y="190" width="5" height="10" fill="#06071a"/>` +
      `<rect x="133" y="210" width="14" height="12" fill="#ffd36b"/>` +
      `<path d="M135.5 222 L135.5 216.5 L136.8 213.5 L138.4 215.6 Q140 215 141.6 215.6 L143.2 213.5 L144.5 216.5 L144.5 222Z" fill="#3a2716"/>` +
      `<g class="heyes"><circle cx="138.4" cy="218" r="1.1" fill="#ffe9a8"/><circle cx="141.6" cy="218" r="1.1" fill="#ffe9a8"/></g>` +
      `<line x1="140" y1="210" x2="140" y2="222" stroke="#06071a" stroke-width=".8"/>` +
      `</g>` +
      `<path class="feather" d="M0 0 q7 -3 14 0 q-7 3 -14 0Z M0 0 L-3 1" fill="#b89a74" stroke="#8b6a4c" stroke-width=".6"/>` +
      `<g class="candle">` +
      `<circle class="glow" cx="222" cy="214" r="46" fill="url(#pg)"/>` +
      `<rect class="wax" x="216" y="220" width="12" height="50" rx="2" fill="#f3ead8"/>` +
      `<line class="wick" x1="222" y1="220" x2="222" y2="214" stroke="#222" stroke-width="1.2"/>` +
      `<path class="flame" d="M222 200 Q228 210 222 216 Q216 210 222 200Z" fill="#ffcf4d"/>` +
      `<path class="smoke" d="M222 212 q-6 -10 0 -18 q6 -8 0 -18" stroke="#c9c3e6" stroke-width="2" fill="none" stroke-linecap="round"/>` +
      `</g>` +
      `<path d="M-10 284 Q90 268 160 277 T300 266" stroke="#4b3122" stroke-width="13" fill="none" stroke-linecap="round"/>` +
      `<ellipse cx="222" cy="272" rx="13" ry="3.5" fill="#b98a3e"/>` +
      `<path d="M30 280 q-6 -16 -22 -20" stroke="#4b3122" stroke-width="4" fill="none" stroke-linecap="round"/>` +
      `<ellipse cx="12" cy="258" rx="9" ry="4.5" fill="#3f6b3a" transform="rotate(25 12 258)"/>` +
      `<g class="owl">` +
      `<ellipse cx="78" cy="214" rx="15" ry="40" fill="#6d4f37" transform="rotate(12 78 214)"/>` +
      `<ellipse cx="172" cy="214" rx="15" ry="40" fill="#6d4f37" transform="rotate(-12 172 214)"/>` +
      `<path d="M84 170 L90 124 L114 152Z" fill="#6d4f37"/>` +
      `<path d="M166 170 L160 124 L136 152Z" fill="#6d4f37"/>` +
      `<ellipse cx="125" cy="207" rx="52" ry="64" fill="#8b6a4c"/>` +
      `<ellipse cx="125" cy="232" rx="33" ry="38" fill="#dcc79f"/>` +
      bellyMarks
        .map(
          ([x, y]) =>
            `<path d="M${x} ${y} l5 5 l5 -5" stroke="#a88a62" stroke-width="1.6" fill="none"/>`,
        )
        .join("") +
      `<circle cx="105" cy="182" r="23" fill="#f0e2c4"/>` +
      `<circle cx="145" cy="182" r="23" fill="#f0e2c4"/>` +
      eyeSvg(105, 0) +
      eyeSvg(145, 1) +
      `<path class="beak" d="M125 191 L119 199 L125 211 L131 199Z" fill="#e39a33"/>` +
      `<ellipse cx="110" cy="272" rx="8" ry="4" fill="#e39a33"/>` +
      `<ellipse cx="140" cy="272" rx="8" ry="4" fill="#e39a33"/>` +
      `</g>` +
      `<g class="cap">` +
      `<path d="M84 158 Q92 116 138 112 Q178 110 200 140 Q178 126 166 150 Z" fill="#3b57d6"/>` +
      `<path d="M118 116 Q130 136 128 152 M156 114 Q160 132 152 150" stroke="#7d94ff" stroke-width="5" fill="none"/>` +
      `<path d="M80 162 Q125 140 170 152 L170 160 Q125 150 80 170Z" fill="#eef0ff"/>` +
      `<circle cx="202" cy="142" r="8" fill="#fff"/>` +
      `</g>` +
      `<g class="zz" font-family="Fraunces,Georgia,serif" font-style="italic" fill="#d9d4ff"><text font-size="13">z</text><text font-size="17">z</text><text font-size="22">Z</text></g>` +
      `<text class="qm" x="176" y="132" font-size="34" font-family="Fraunces,Georgia,serif" fill="#f6ecc9">?</text>` +
      `<text class="bang" x="166" y="134" font-size="30" font-weight="700" font-family="Fraunces,Georgia,serif" fill="#ffd36b">!</text>` +
      `<ellipse class="ohit" cx="125" cy="200" rx="62" ry="80" fill="transparent"/>` +
      `<rect class="chit" x="198" y="170" width="48" height="108" fill="transparent"/>` +
      `</svg>`,
  );

  const q = (s) => scene.querySelector(s);
  const qa = (s) => [...scene.querySelectorAll(s)];

  const statusPill = q(".lbl");
  const pillDot = q(".lbl i");
  const pillText = q(".lbl .lt");
  const pillClock = q(".lbl .lc");
  const graceTrack = q(".grace");
  const graceBar = q(".grace i");
  const awayHouse = q(".home");
  const houseEyes = q(".heyes");
  const feather = q(".feather");
  const windowGlow = q(".wglow");
  const owlGroup = q(".owl");
  const eyelids = qa(".lid");
  const shutEyes = qa(".shut");
  const spiralEyes = qa(".spiral");
  const pupils = qa(".pupil");
  const irises = qa(".iris");
  const nightcap = q(".cap");
  const snoozeZ = qa(".zz text");
  const questionMark = q(".qm");
  const startleMark = q(".bang");
  const candleGroup = q(".candle");
  const waxRect = q(".wax");
  const wickLine = q(".wick");
  const flamePath = q(".flame");
  const flameGlow = q(".glow");
  const smokePath = q(".smoke");
  const owlHit = q(".ohit");
  const candleHit = q(".chit");

  const model = {
    state: "loading",
    stateAt: performance.now(),
    waitDurationMs: DEFAULT_TTL_WAIT_SECONDS * 1000,
    ttlReadyAt: 0,
    resumeAtMs: 0,
    totalSeconds: DEFAULT_TOTAL_SECONDS,
    startleAt: -1e9,
    closeAt: 0,
    lastWaxHeight: 54,
    pointerX: 0,
    pointerY: 0,
    activeTabId: null,
    commitInFlight: false,
    resumeInFlight: false,
    expiryCheckInFlight: false,
    lastBadgeSecond: -1,
  };

  // Hold a port to the service worker so popup teardown during grace/returning is detected reliably.
  if (typeof ext.runtime.connect === "function") {
    try {
      ext.runtime.connect({ name: "hoot-popup" });
    } catch {
      // Optional in standalone harnesses.
    }
  }

  function sendBackground(msg) {
    return ext.runtime.sendMessage(msg);
  }

  function setState(next) {
    model.state = next;
    model.stateAt = performance.now();
    if (next !== "active") {
      model.closeAt = 0;
    }
  }

  async function resolveActiveTabId() {
    try {
      const tabs = await ext.tabs.query({ active: true, currentWindow: true });
      if (tabs && tabs[0] && typeof tabs[0].id === "number") {
        model.activeTabId = tabs[0].id;
      }
    } catch {
      model.activeTabId = null;
    }
  }

  function applySyncedStatus(status, autoStartGrace) {
    if (!status || !status.kind) {
      setState("error");
      return;
    }
    if (status.ttlWaitSeconds) {
      model.waitDurationMs = status.ttlWaitSeconds * 1000;
    }
    if (status.totalSeconds) {
      model.totalSeconds = status.totalSeconds;
    }
    if (status.resumeAtMs) {
      model.resumeAtMs = status.resumeAtMs;
    }

    if (status.kind === "away") {
      setState("away");
      return;
    }
    if (status.kind === "error") {
      setState("error");
      return;
    }
    if (status.kind === "waiting") {
      model.ttlReadyAt = status.ttlReadyAt;
      model.waitDurationMs = status.waitDurationMs || model.waitDurationMs;
      const elapsed = Math.max(
        0,
        model.waitDurationMs - Math.max(0, model.ttlReadyAt - Date.now()),
      );
      model.state = "waiting";
      model.stateAt = performance.now() - elapsed;
      return;
    }
    if (status.kind === "bypassed") {
      setState("bypassed");
      return;
    }

    if (autoStartGrace) {
      setState("grace");
      void sendBackground({ type: "SET_TOOLBAR", state: "grace" });
    } else {
      setState("active");
    }
  }

  async function commitPause() {
    if (model.commitInFlight) return;
    model.commitInFlight = true;
    setState("waiting");
    model.ttlReadyAt = Date.now() + model.waitDurationMs;

    try {
      const result = await sendBackground({
        type: "COMMIT_PAUSE",
        tabId: model.activeTabId,
      });
      if (!result || result.kind === "error") {
        setState("error");
        return;
      }
      if (result.kind === "away") {
        setState("away");
        return;
      }
      model.resumeAtMs = result.resumeAtMs;
      model.totalSeconds = result.totalSeconds || DEFAULT_TOTAL_SECONDS;
      model.waitDurationMs = result.waitDurationMs || model.waitDurationMs;
      model.ttlReadyAt = result.ttlReadyAt;
    } catch {
      setState("error");
    } finally {
      model.commitInFlight = false;
    }
  }

  async function commitResume() {
    if (model.resumeInFlight) return;
    model.resumeInFlight = true;
    setState("returning");

    try {
      const result = await sendBackground({ type: "COMMIT_RESUME" });
      if (!result || result.kind === "error") {
        setState("error");
        return;
      }
      if (result.kind === "away") {
        setState("away");
        return;
      }
    } catch {
      setState("error");
    } finally {
      model.resumeInFlight = false;
    }
  }

  async function handleNaturalExpiry() {
    if (model.expiryCheckInFlight) return;
    model.expiryCheckInFlight = true;
    try {
      const status = await sendBackground({ type: "SYNC_STATUS" });
      if (!status || status.kind === "error") {
        setState("error");
        return;
      }
      if (status.kind === "away") {
        setState("away");
        return;
      }
      if (status.kind === "bypassed") {
        model.resumeAtMs = status.resumeAtMs;
        model.totalSeconds = status.totalSeconds || model.totalSeconds;
        return;
      }
      setState("returning");
      void sendBackground({ type: "SET_TOOLBAR", state: "returning" });
    } catch {
      setState("error");
    } finally {
      model.expiryCheckInFlight = false;
    }
  }

  owlHit.addEventListener("click", () => {
    if (model.state === "grace") {
      model.startleAt = performance.now();
      setState("active");
      void sendBackground({ type: "SET_TOOLBAR", state: "active" });
    } else if (model.state === "error") {
      void sendBackground({ type: "SYNC_STATUS" }).then((status) =>
        applySyncedStatus(status, true),
      );
    }
  });

  candleHit.addEventListener("click", () => {
    if (model.state === "bypassed") {
      void commitResume();
    }
  });

  scene.addEventListener("pointermove", (e) => {
    const r = scene.getBoundingClientRect();
    const k = 280 / r.width;
    model.pointerX = clamp(((e.clientX - r.left) * k - 125) / 30, -1, 1) * 4.5;
    model.pointerY = clamp(((e.clientY - r.top) * k + 14 - 182) / 40, -1, 1) * 4.5;
  });

  function stepStateMachine(now) {
    const elapsed = now - model.stateAt;

    if (model.state === "grace" && elapsed >= GRACE_MS) {
      void commitPause();
    } else if (
      model.state === "waiting" &&
      !model.commitInFlight &&
      Date.now() >= model.ttlReadyAt
    ) {
      setState("bypassed");
      void sendBackground({ type: "COMPLETE_TTL_WAIT" });
    } else if (model.state === "bypassed") {
      const rem = (model.resumeAtMs - Date.now()) / 1000;
      if (rem <= 0) {
        void handleNaturalExpiry();
      } else {
        const displaySec = Math.ceil(rem);
        if (displaySec !== model.lastBadgeSecond) {
          model.lastBadgeSecond = displaySec;
          void sendBackground({
            type: "SET_TOOLBAR",
            state: "bypassed",
            remainingSeconds: rem,
          });
        }
      }
    } else if (
      model.state === "returning" &&
      !model.resumeInFlight &&
      elapsed >= RETURNING_MS
    ) {
      setState("active");
      void sendBackground({ type: "SET_TOOLBAR", state: "active" });
      model.closeAt = now + AUTO_CLOSE_MS;
    } else if (model.state === "active" && model.closeAt && now >= model.closeAt) {
      model.closeAt = 0;
      window.close();
      return false;
    }
    return true;
  }

  function renderScene(now) {
    const t = now / 1000;
    const elapsed = now - model.stateAt;
    const st = model.state;
    const inGrace = st === "grace";
    const graceP = inGrace ? clamp(elapsed / GRACE_MS, 0, 1) : 0;
    const waitP =
      st === "waiting"
        ? clamp(elapsed / Math.max(1, model.waitDurationMs), 0, 1)
        : 0;
    const retP = st === "returning" ? clamp(elapsed / RETURNING_MS, 0, 1) : 0;
    const rem =
      st === "bypassed" ? Math.max(0, (model.resumeAtMs - Date.now()) / 1000) : 0;
    const startled = now - model.startleAt < STARTLE_MS;

    graceTrack.style.display = inGrace ? "block" : "none";
    if (inGrace) {
      graceBar.style.width = `${100 * (1 - graceP)}%`;
    }

    owlHit.style.cursor = inGrace || st === "error" ? "pointer" : "default";
    candleHit.style.cursor = st === "bypassed" ? "pointer" : "default";

    let lid = 0;
    if (inGrace) {
      lid = 0.55 * ease(graceP) + Math.sin(t * 3) * 0.05;
    } else if (st === "waiting") {
      lid = 0.55 + 0.45 * ease(waitP);
    } else if (st === "bypassed") {
      lid = 1;
    } else if (st === "returning") {
      lid = 1 - ease(clamp(retP * 1.6, 0, 1));
    } else if ((st === "active" || st === "loading") && !startled && t % 4.3 < 0.13) {
      lid = 1;
    }
    if (startled) lid = 0;

    eyelids.forEach((l) => l.setAttribute("height", String(30 * clamp(lid, 0, 1))));
    const isErr = st === "error";
    shutEyes.forEach((el) => {
      el.style.display = lid > 0.96 && !isErr ? "" : "none";
    });

    spiralEyes.forEach((el, i) => {
      el.style.display = isErr ? "" : "none";
      el.setAttribute(
        "transform",
        `translate(${i ? 145 : 105} 182) rotate(${t * 200})`,
      );
    });

    const track = st === "active" || st === "loading";
    pupils.forEach((el) => {
      el.style.display = isErr ? "none" : "";
      el.setAttribute(
        "transform",
        `translate(${track ? model.pointerX : 0} ${track ? model.pointerY : 0})`,
      );
    });
    irises.forEach((el) =>
      el.setAttribute("fill", isErr ? "#f0e2c4" : "#f2b632"),
    );

    questionMark.style.display = isErr ? "" : "none";
    startleMark.style.display = startled ? "" : "none";

    let owlTransform = "";
    if (isErr) {
      owlTransform = "rotate(-7 125 272)";
    } else if (startled) {
      owlTransform = `translate(0 ${-10 * Math.sin((Math.PI * (now - model.startleAt)) / STARTLE_MS)})`;
    } else if (st === "returning") {
      owlTransform = `translate(${Math.sin(retP * 45) * 2.5 * (1 - retP)} 0)`;
    } else if (st === "bypassed") {
      owlTransform = `translate(0 ${Math.sin(t * 1.6) * 1.3})`;
    }
    owlGroup.setAttribute("transform", owlTransform);

    const isAway = st === "away";
    owlGroup.style.display = isAway ? "none" : "";
    awayHouse.style.display = isAway ? "" : "none";
    feather.style.display = isAway ? "" : "none";
    if (isAway) {
      houseEyes.setAttribute(
        "transform",
        `translate(140 218) scale(1 ${t % 3.7 < 0.14 ? 0.15 : 1}) translate(-140 -218)`,
      );
      windowGlow.setAttribute("r", String(32 + Math.sin(t * 1.3) * 2));
      feather.setAttribute(
        "transform",
        `translate(118 ${268 + Math.sin(t * 1.1) * 1.2}) rotate(${-8 + Math.sin(t * 1.1) * 6})`,
      );
    }

    let capTransform = "translate(0 -300)";
    if (inGrace) {
      const fall = 0.35 * ease(graceP);
      capTransform = `translate(${-170 * (1 - fall)} ${-230 * (1 - fall)}) rotate(${-25 * (1 - fall)} 140 140)`;
    } else if (st === "waiting") {
      const fall = 0.35 + 0.65 * ease(waitP);
      capTransform = `translate(${-170 * (1 - fall)} ${-230 * (1 - fall)}) rotate(${-25 * (1 - fall)} 140 140)`;
    } else if (st === "bypassed") {
      capTransform = `translate(0 ${Math.sin(t * 1.6) * 1.3}) rotate(${Math.sin(t * 0.9) * 2} 125 150)`;
    } else if (st === "returning") {
      capTransform = `translate(${-170 * ease(retP)} ${-260 * ease(retP)}) rotate(${-40 * retP} 140 140)`;
    }
    nightcap.setAttribute("transform", capTransform);

    snoozeZ.forEach((el, i) => {
      const ph = (t * 0.45 + i / 3) % 1;
      el.style.display = st === "bypassed" ? "" : "none";
      el.setAttribute("x", String(170 + i * 10 + ph * 12));
      el.setAttribute("y", String(150 - ph * 44 - i * 4));
      el.setAttribute("opacity", String(Math.sin(ph * Math.PI)));
    });

    const lit = st === "bypassed" || (st === "waiting" && waitP > 0.08);
    const showCandle =
      st === "bypassed" || st === "waiting" || (st === "returning" && retP < 0.7);
    candleGroup.style.display = showCandle ? "" : "none";

    const h =
      st === "bypassed"
        ? 8 + 46 * clamp(rem / Math.max(1, model.totalSeconds), 0, 1)
        : st === "returning"
          ? model.lastWaxHeight
          : 54;
    if (st === "bypassed") model.lastWaxHeight = h;

    waxRect.setAttribute("y", String(270 - h));
    waxRect.setAttribute("height", String(h));
    wickLine.setAttribute("y1", String(270 - h));
    wickLine.setAttribute("y2", String(264 - h));

    const fl = 1 + Math.sin(t * 13) * 0.08 + Math.sin(t * 7.3) * 0.06;
    flamePath.style.display = lit ? "" : "none";
    flameGlow.style.display = lit ? "" : "none";
    flamePath.setAttribute(
      "transform",
      `translate(0 ${54 - h}) translate(222 216) scale(${fl} ${fl * 1.05}) translate(-222 -216)`,
    );
    flameGlow.setAttribute("cy", String(214 - h + 54));
    flameGlow.setAttribute("r", String(40 * fl));

    smokePath.style.display = st === "returning" ? "" : "none";
    smokePath.setAttribute("transform", `translate(0 ${54 - h - retP * 22})`);
    smokePath.setAttribute("opacity", String(clamp(1 - retP * 1.4, 0, 1)));

    if (st === "loading") {
      statusPill.style.display = "none";
      return;
    }
    statusPill.style.display = "";

    const pill =
      st === "away"
        ? ["Away from home", "#8a8aa0", false]
        : isErr
          ? ["Can\u2019t reach adblock", "#ff5a5a", false]
          : st === "bypassed"
            ? ["Adblock off", "#f2b01e", false]
            : st === "returning"
              ? ["Adblock on", "#3ad16b", true]
              : st === "waiting"
                ? ["Adblock off", "#f2b01e", true]
                : ["Adblock on", "#3ad16b", false];

    pillText.textContent = pill[0];
    pillClock.textContent = st === "bypassed" ? formatCountdown(rem) : "";
    pillDot.style.background = pill[1];
    pillDot.style.boxShadow = `0 0 6px ${pill[1]}`;
    pillDot.style.opacity = pill[2]
      ? String(0.25 + 0.75 * Math.abs(Math.sin(t * 3.2)))
      : "1";
  }

  function tick(now) {
    if (!stepStateMachine(now)) return;
    renderScene(now);
    requestAnimationFrame(tick);
  }

  requestAnimationFrame(tick);

  void (async () => {
    await resolveActiveTabId();
    try {
      const status = await sendBackground({ type: "SYNC_STATUS" });
      applySyncedStatus(status, true);
    } catch {
      setState("error");
    }
  })();
})();
