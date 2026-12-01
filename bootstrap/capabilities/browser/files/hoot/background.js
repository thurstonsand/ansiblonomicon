"use strict";

if (typeof importScripts === "function") {
  importScripts("client.js");
}

const ext = globalThis.browser ?? globalThis.chrome;
const { fetchStatus, postPause, postResume, iconPaths, toolbarVisual } =
  globalThis.HootClient;

const ALARM_POLL = "hoot-poll-status";
const ALARM_EXPIRY = "hoot-bypass-expiry";
const STORAGE_PENDING = "hootPendingWait";
const MISSED_RELOAD_WINDOW_MS = 60_000;

let ttlTimer = null;
let finishingTtl = false;
let transientPopupState = null;

async function applyToolbar(state, remainingSeconds) {
  const visual = toolbarVisual(state, remainingSeconds);
  try {
    await ext.action.setIcon({ path: iconPaths(visual.mode) });
  } catch {
    // Dynamic setIcon is optional in some mobile Safari builds.
  }
  try {
    await ext.action.setTitle({ title: visual.title });
  } catch {
    // Dynamic title is optional on iOS Safari.
  }
  try {
    await ext.action.setBadgeText({ text: visual.badgeText });
    if (visual.badgeBg) {
      await ext.action.setBadgeBackgroundColor({ color: visual.badgeBg });
    }
    if (visual.badgeFg && typeof ext.action.setBadgeTextColor === "function") {
      await ext.action.setBadgeTextColor({ color: visual.badgeFg });
    }
  } catch {
    // Badge APIs are partially optional on iOS Safari.
  }
}

async function readPendingWait() {
  const data = await ext.storage.local.get(STORAGE_PENDING);
  const pending = data && data[STORAGE_PENDING];
  if (!pending || typeof pending.ttlReadyAt !== "number") return null;
  return pending;
}

async function clearPendingWait() {
  if (ttlTimer !== null) {
    clearTimeout(ttlTimer);
    ttlTimer = null;
  }
  await ext.storage.local.remove(STORAGE_PENDING);
}

async function scheduleExpiryAlarm(resumeAtMs) {
  await ext.alarms.clear(ALARM_EXPIRY);
  if (typeof resumeAtMs === "number" && resumeAtMs > Date.now()) {
    await ext.alarms.create(ALARM_EXPIRY, { when: resumeAtMs + 1000 });
  }
}

async function ensurePollAlarm() {
  const existing = await ext.alarms.get(ALARM_POLL);
  if (existing) return;
  try {
    await ext.alarms.create(ALARM_POLL, { periodInMinutes: 0.5 });
  } catch {
    await ext.alarms.create(ALARM_POLL, { periodInMinutes: 1 });
  }
}

async function completeTtlWait() {
  if (finishingTtl) return;
  finishingTtl = true;
  try {
    const pending = await readPendingWait();
    if (!pending) return;
    await clearPendingWait();

    const overdueMs = Date.now() - pending.ttlReadyAt;
    if (typeof pending.tabId === "number" && overdueMs < MISSED_RELOAD_WINDOW_MS) {
      try {
        await ext.tabs.reload(pending.tabId, { bypassCache: true });
      } catch {
        // Tab may have closed or navigated away during the TTL wait.
      }
    }

    const remaining = Math.max(0, (pending.resumeAtMs - Date.now()) / 1000);
    if (remaining > 0) {
      await applyToolbar("bypassed", remaining);
    } else {
      await syncStatus();
    }
  } finally {
    finishingTtl = false;
  }
}

async function syncStatus() {
  await ensurePollAlarm();
  const pending = await readPendingWait();
  if (pending && Date.now() >= pending.ttlReadyAt) {
    await completeTtlWait();
  }

  const status = await fetchStatus(fetch);
  const activePending = await readPendingWait();

  if (status.kind === "bypassed") {
    await scheduleExpiryAlarm(status.resumeAtMs);
    if (activePending) {
      await applyToolbar("waiting", status.remainingSeconds);
      return {
        ...status,
        kind: "waiting",
        ttlReadyAt: activePending.ttlReadyAt,
        waitDurationMs: activePending.waitDurationMs,
      };
    }
    await applyToolbar("bypassed", status.remainingSeconds);
    return status;
  }

  await clearPendingWait();
  await scheduleExpiryAlarm(null);
  await applyToolbar(status.kind, 0);
  return status;
}

async function handleCommitPause(tabId) {
  transientPopupState = null;
  await applyToolbar("waiting", 0);
  const result = await postPause(fetch);
  if (result.kind !== "bypassed") {
    await clearPendingWait();
    await applyToolbar(result.kind, 0);
    return result;
  }

  const waitDurationMs = result.ttlWaitSeconds * 1000;
  const ttlReadyAt = Date.now() + waitDurationMs;
  await ext.storage.local.set({
    [STORAGE_PENDING]: {
      ttlReadyAt,
      waitDurationMs,
      tabId: typeof tabId === "number" ? tabId : null,
      resumeAtMs: result.resumeAtMs,
    },
  });
  await scheduleExpiryAlarm(result.resumeAtMs);

  if (ttlTimer !== null) clearTimeout(ttlTimer);
  ttlTimer = setTimeout(() => {
    ttlTimer = null;
    void completeTtlWait();
  }, waitDurationMs);

  return {
    ...result,
    kind: "waiting",
    ttlReadyAt,
    waitDurationMs,
  };
}

async function handleCommitResume() {
  await clearPendingWait();
  transientPopupState = "returning";
  await applyToolbar("returning", 0);
  const result = await postResume(fetch);
  if (result.kind === "active") {
    await scheduleExpiryAlarm(null);
  } else {
    transientPopupState = null;
    await applyToolbar(result.kind, result.remainingSeconds || 0);
  }
  return result;
}

ext.runtime.onInstalled.addListener(() => {
  void syncStatus();
});

ext.runtime.onStartup.addListener(() => {
  void syncStatus();
});

ext.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_POLL || alarm.name === ALARM_EXPIRY) {
    void syncStatus();
  }
});

// Popup holds a port open so closing during the 1s cancel window or returning animation
// reliably resets the toolbar icon even if pagehide messages are dropped on teardown.
ext.runtime.onConnect.addListener((port) => {
  if (port.name !== "hoot-popup") return;
  port.onDisconnect.addListener(() => {
    if (transientPopupState === "grace" || transientPopupState === "returning") {
      transientPopupState = null;
      void applyToolbar("active", 0);
    }
  });
});

ext.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (!message || typeof message.type !== "string") return false;

  const dispatch = async () => {
    switch (message.type) {
      case "SYNC_STATUS":
        return syncStatus();
      case "COMMIT_PAUSE":
        return handleCommitPause(message.tabId);
      case "COMPLETE_TTL_WAIT":
        await completeTtlWait();
        return { ok: true };
      case "COMMIT_RESUME":
        return handleCommitResume();
      case "SET_TOOLBAR":
        transientPopupState =
          message.state === "grace" || message.state === "returning"
            ? message.state
            : null;
        await applyToolbar(message.state, message.remainingSeconds || 0);
        return { ok: true };
      default:
        return { ok: false };
    }
  };

  dispatch()
    .then(sendResponse)
    .catch(() => sendResponse({ kind: "error" }));
  return true;
});
