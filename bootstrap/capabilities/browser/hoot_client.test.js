"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");

const {
  API_BASE,
  REQUEST_HEADER,
  REQUEST_HEADER_VALUE,
  formatCountdown,
  iconPaths,
  toolbarVisual,
  parseServerStatus,
  fetchStatus,
  postPause,
  postResume,
} = require("./files/hoot/client.js");

test("formatCountdown rounds up into M:SS slot", () => {
  assert.equal(formatCountdown(0), "0:00");
  assert.equal(formatCountdown(0.2), "0:01");
  assert.equal(formatCountdown(59.1), "1:00");
  assert.equal(formatCountdown(252), "4:12");
  assert.equal(formatCountdown(-5), "0:00");
});

test("toolbarVisual and iconPaths map every Hoot state to icon mode and badge", () => {
  assert.equal(toolbarVisual("active", 0).mode, "open");
  assert.equal(toolbarVisual("active", 0).badgeText, "");

  for (const transitional of ["grace", "waiting", "returning"]) {
    const v = toolbarVisual(transitional, 0);
    assert.equal(v.mode, "drowsy");
    assert.equal(v.badgeText, "");
  }

  const bypassed = toolbarVisual("bypassed", 252);
  assert.equal(bypassed.mode, "sleep");
  assert.equal(bypassed.badgeText, "4:12");

  const err = toolbarVisual("error", 0);
  assert.equal(err.mode, "err");
  assert.equal(err.badgeText, "!");

  const away = toolbarVisual("away", 0);
  assert.equal(away.mode, "away");
  assert.equal(away.badgeText, "");

  assert.deepEqual(iconPaths("away"), {
    16: "icons/away-16.png",
    32: "icons/away-32.png",
    48: "icons/away-48.png",
    128: "icons/away-128.png",
  });
});

test("parseServerStatus computes remaining and total seconds deterministically", () => {
  const fixedNow = Date.parse("2026-12-01T04:00:48Z");
  const active = parseServerStatus(
    {
      paused: false,
      pausedAt: null,
      resumeAt: null,
      remainingSeconds: 0,
      defaultMinutes: 5,
      ttlWaitSeconds: 5,
    },
    fixedNow,
  );
  assert.equal(active.kind, "active");
  assert.equal(active.ttlWaitSeconds, 5);
  assert.equal(active.remainingSeconds, 0);

  const bypassed = parseServerStatus(
    {
      paused: true,
      pausedAt: "2026-12-01T04:00:00Z",
      resumeAt: "2026-12-01T04:05:00Z",
      remainingSeconds: 252,
      defaultMinutes: 5,
      ttlWaitSeconds: 5,
    },
    fixedNow,
  );
  assert.equal(bypassed.kind, "bypassed");
  assert.equal(bypassed.totalSeconds, 300);
  assert.equal(bypassed.remainingSeconds, 252);
});

test("fetchStatus classifies network/abort/403 as away and 5xx/bad-JSON/400 as error", async () => {
  let seenInit;
  const networkFail = async (_url, init) => {
    seenInit = init;
    throw new TypeError("Failed to fetch");
  };
  assert.deepEqual(await fetchStatus(networkFail), { kind: "away" });
  assert.equal(seenInit.cache, "no-store");

  const abortErr = Object.assign(new Error("aborted"), { name: "AbortError" });
  assert.deepEqual(
    await fetchStatus(async () => {
      throw abortErr;
    }),
    { kind: "away" },
  );

  assert.deepEqual(await fetchStatus(async () => ({ status: 403, ok: false })), {
    kind: "away",
  });
  assert.deepEqual(await fetchStatus(async () => ({ status: 502, ok: false })), {
    kind: "error",
    status: 502,
  });
  assert.deepEqual(await fetchStatus(async () => ({ status: 400, ok: false })), {
    kind: "error",
    status: 400,
  });
  assert.deepEqual(
    await fetchStatus(async () => ({
      status: 200,
      ok: true,
      json: async () => {
        throw new SyntaxError("bad json");
      },
    })),
    { kind: "error", status: 200 },
  );
});

test("postPause and postResume send required CSRF header, JSON body, and treat timeout as error", async () => {
  const calls = [];
  const fakeFetch = async (url, init) => {
    calls.push({ url, init });
    return {
      status: 200,
      ok: true,
      json: async () => ({
        paused: url.endsWith("/pause"),
        pausedAt: "2026-12-01T04:00:00Z",
        resumeAt: "2026-12-01T04:05:00Z",
        remainingSeconds: 300,
        defaultMinutes: 5,
        ttlWaitSeconds: 5,
      }),
    };
  };

  const paused = await postPause(fakeFetch);
  assert.equal(paused.kind, "bypassed");
  assert.equal(calls[0].url, `${API_BASE}/pause`);
  assert.equal(calls[0].init.method, "POST");
  assert.equal(calls[0].init.headers["Content-Type"], "application/json");
  assert.equal(calls[0].init.headers[REQUEST_HEADER], REQUEST_HEADER_VALUE);
  assert.equal(calls[0].init.body, "{}");

  const resumed = await postResume(fakeFetch);
  assert.equal(resumed.kind, "active");
  assert.equal(calls[1].url, `${API_BASE}/resume`);
  assert.equal(calls[1].init.method, "POST");
  assert.equal(calls[1].init.headers["Content-Type"], "application/json");
  assert.equal(calls[1].init.headers[REQUEST_HEADER], REQUEST_HEADER_VALUE);
  assert.equal(calls[1].init.body, "{}");

  const abortErr = Object.assign(new Error("timed out"), { name: "AbortError" });
  const timedOut = await postPause(async () => {
    throw abortErr;
  });
  assert.deepEqual(timedOut, { kind: "error", status: 504 });
});
