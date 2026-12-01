(function (root) {
  "use strict";

  const API_BASE = "https://unblock.thurstons.house";
  const REQUEST_HEADER = "X-Requested-With";
  const REQUEST_HEADER_VALUE = "nextdns-pause";
  const STATUS_TIMEOUT_MS = 3500;
  const MUTATION_TIMEOUT_MS = 10000;
  const DEFAULT_TTL_WAIT_SECONDS = 5;
  const DEFAULT_PAUSE_MINUTES = 5;

  function formatCountdown(seconds) {
    const clamped = Math.max(0, Math.ceil(Number(seconds) || 0));
    const mins = Math.floor(clamped / 60);
    const secs = String(clamped % 60).padStart(2, "0");
    return `${mins}:${secs}`;
  }

  function iconPaths(mode) {
    return {
      16: `icons/${mode}-16.png`,
      32: `icons/${mode}-32.png`,
      48: `icons/${mode}-48.png`,
      128: `icons/${mode}-128.png`,
    };
  }

  function toolbarVisual(state, remainingSeconds) {
    switch (state) {
      case "away":
        return {
          mode: "away",
          badgeText: "",
          badgeBg: "",
          badgeFg: "",
          title: "Hoot — Away from home",
        };
      case "error":
        return {
          mode: "err",
          badgeText: "!",
          badgeBg: "#d9363e",
          badgeFg: "#ffffff",
          title: "Hoot — Can\u2019t reach adblock",
        };
      case "bypassed": {
        const clock = formatCountdown(remainingSeconds);
        return {
          mode: "sleep",
          badgeText: clock,
          badgeBg: "#f2b01e",
          badgeFg: "#1a1200",
          title: `Hoot — Adblock off (${clock})`,
        };
      }
      case "grace":
      case "waiting":
      case "returning":
        return {
          mode: "drowsy",
          badgeText: "",
          badgeBg: "",
          badgeFg: "",
          title: "Hoot",
        };
      case "active":
      default:
        return {
          mode: "open",
          badgeText: "",
          badgeBg: "",
          badgeFg: "",
          title: "Hoot — Adblock on",
        };
    }
  }

  function parseServerStatus(payload, nowMs) {
    const ttlWaitSeconds =
      typeof payload.ttlWaitSeconds === "number" && payload.ttlWaitSeconds > 0
        ? payload.ttlWaitSeconds
        : DEFAULT_TTL_WAIT_SECONDS;
    const defaultMinutes =
      typeof payload.defaultMinutes === "number" && payload.defaultMinutes > 0
        ? payload.defaultMinutes
        : DEFAULT_PAUSE_MINUTES;

    if (!payload.paused) {
      return {
        kind: "active",
        pausedAtMs: null,
        resumeAtMs: null,
        remainingSeconds: 0,
        totalSeconds: defaultMinutes * 60,
        defaultMinutes,
        ttlWaitSeconds,
      };
    }

    const pausedAtMs = payload.pausedAt ? Date.parse(payload.pausedAt) : nowMs;
    const resumeAtMs = payload.resumeAt
      ? Date.parse(payload.resumeAt)
      : nowMs + (Number(payload.remainingSeconds) || defaultMinutes * 60) * 1000;
    const remainingSeconds = Math.max(0, (resumeAtMs - nowMs) / 1000);
    const totalSeconds = Math.max(
      1,
      Math.round((resumeAtMs - pausedAtMs) / 1000) || defaultMinutes * 60,
    );

    return {
      kind: "bypassed",
      pausedAtMs,
      resumeAtMs,
      remainingSeconds,
      totalSeconds,
      defaultMinutes,
      ttlWaitSeconds,
    };
  }

  async function requestJson(fetchFn, path, options) {
    const controller = new AbortController();
    const timeoutMs = (options && options.timeoutMs) || STATUS_TIMEOUT_MS;
    const isMutation = options && options.method === "POST";
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    let response;
    try {
      response = await fetchFn(`${API_BASE}${path}`, {
        method: (options && options.method) || "GET",
        headers: (options && options.headers) || undefined,
        body: (options && options.body) || undefined,
        cache: "no-store",
        signal: controller.signal,
      });
    } catch (err) {
      if (isMutation && err && err.name === "AbortError") {
        return { kind: "error", status: 504 };
      }
      return { kind: "away" };
    } finally {
      clearTimeout(timer);
    }

    if (response.status === 403) {
      return { kind: "away" };
    }
    if (!response.ok) {
      return { kind: "error", status: response.status };
    }

    try {
      const data = await response.json();
      return parseServerStatus(data, Date.now());
    } catch {
      return { kind: "error", status: response.status };
    }
  }

  function fetchStatus(fetchFn, options) {
    return requestJson(fetchFn, "/status", {
      method: "GET",
      timeoutMs: (options && options.timeoutMs) || STATUS_TIMEOUT_MS,
    });
  }

  function postPause(fetchFn, options) {
    return requestJson(fetchFn, "/pause", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        [REQUEST_HEADER]: REQUEST_HEADER_VALUE,
      },
      body: "{}",
      timeoutMs: (options && options.timeoutMs) || MUTATION_TIMEOUT_MS,
    });
  }

  function postResume(fetchFn, options) {
    return requestJson(fetchFn, "/resume", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        [REQUEST_HEADER]: REQUEST_HEADER_VALUE,
      },
      body: "{}",
      timeoutMs: (options && options.timeoutMs) || MUTATION_TIMEOUT_MS,
    });
  }

  const HootClient = {
    API_BASE,
    REQUEST_HEADER,
    REQUEST_HEADER_VALUE,
    DEFAULT_TTL_WAIT_SECONDS,
    DEFAULT_PAUSE_MINUTES,
    formatCountdown,
    iconPaths,
    toolbarVisual,
    parseServerStatus,
    fetchStatus,
    postPause,
    postResume,
  };

  root.HootClient = HootClient;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = HootClient;
  }
})(globalThis);
