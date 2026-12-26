/**
 * Contratos de comunicacao e utilitarios compartilhados entre
 * Device App (GTS 4), Side Service e Settings App.
 * Mantido sem dependencias especificas do Zepp OS para ser testavel no Node.js.
 */

import { translate } from "./i18n.js";

export const APP_ID = 1144205;
export const APP_NAME = "AGY Bridge";
export const APP_VERSION = "1.4.0";
export const APP_DEVELOPER = "gviegasg";
export const APP_REPO_URL = "https://github.com/gviegasg/agy-bridge-amazfit";

export const DEFAULT_SERVER_URL = "http://192.168.1.100:8765";
export const DEFAULT_TOKEN = "dev-token-123";
export const DEFAULT_TIMEOUT_MS = 8000;
export const DEFAULT_POLL_INTERVAL_MS = 5000;
export const CRITICAL_CONFIRM_WINDOW_MS = 4000;

export const SETTINGS_KEYS = {
  SERVER_URL: "agy_server_url",
  TOKEN: "agy_bridge_token",
  TIMEOUT_MS: "agy_timeout_ms",
  HAPTICS_ENABLED: "agy_haptics_enabled",
  AUTO_POLL_ENABLED: "agy_auto_poll_enabled",
  DEMO_MODE: "agy_demo_mode",
};

export const RPC_METHODS = {
  GET_STATUS: "GET_STATUS",
  SEND_COMMAND: "SEND_COMMAND",
  GET_HISTORY: "GET_HISTORY",
  GET_CONFIG: "GET_CONFIG",
  TEST_CONNECTION: "TEST_CONNECTION",
};

export const ACTIONS = {
  PING: "ping",
  STATUS: "status",
  CONFIRM: "confirm",
  CANCEL: "cancel",
  PAUSE: "pause",
  RESUME: "resume",
  AGY_STATUS: "agy_status",
};

export function normalizeServerUrl(raw) {
  if (typeof raw !== "string") {
    return DEFAULT_SERVER_URL;
  }
  const trimmed = raw.trim();
  if (!trimmed) {
    return DEFAULT_SERVER_URL;
  }
  const withScheme = /^https?:\/\//i.test(trimmed) ? trimmed : `http://${trimmed}`;
  return withScheme.replace(/\/+$/, "");
}

export function isValidServerUrl(raw) {
  if (typeof raw !== "string") return false;
  const normalized = normalizeServerUrl(raw);
  return /^https?:\/\/[a-zA-Z0-9._-]+(:\d{1,5})?(\/[^\s]*)?$/.test(normalized);
}

export function isHttpsUrl(raw) {
  return normalizeServerUrl(raw).toLowerCase().startsWith("https://");
}

export function isWeakToken(raw) {
  const token = normalizeToken(raw);
  return token === DEFAULT_TOKEN || token.length < 16;
}

export function normalizeToken(raw) {
  if (typeof raw !== "string") {
    return DEFAULT_TOKEN;
  }
  const trimmed = raw.trim();
  return trimmed || DEFAULT_TOKEN;
}

export function parseTimeoutMs(raw) {
  const num = Number(raw);
  if (!Number.isFinite(num)) {
    return DEFAULT_TIMEOUT_MS;
  }
  return Math.max(2000, Math.min(30000, Math.round(num)));
}

export function parseBooleanSetting(raw, defaultValue = true) {
  if (typeof raw === "boolean") return raw;
  if (typeof raw === "string") {
    const clean = raw.trim().toLowerCase();
    if (clean === "true" || clean === "1" || clean === "yes") return true;
    if (clean === "false" || clean === "0" || clean === "no") return false;
  }
  return defaultValue;
}

export function parseOptionalBooleanSetting(raw) {
  if (raw === null || raw === undefined || raw === "") return null;
  if (typeof raw === "boolean") return raw;
  if (typeof raw === "string") {
    const clean = raw.trim().toLowerCase();
    if (clean === "true" || clean === "1" || clean === "yes") return true;
    if (clean === "false" || clean === "0" || clean === "no") return false;
  }
  return null;
}

export function shouldUseDemoMode(cfg = {}) {
  if (cfg.demoMode === true) return true;
  if (cfg.demoMode === false) return false;
  const url = normalizeServerUrl(cfg.serverUrl);
  const token = normalizeToken(cfg.token);
  return url === DEFAULT_SERVER_URL && token === DEFAULT_TOKEN;
}

export function createDemoBridge(initialLang = "en") {
  let lang = initialLang === "pt" ? "pt" : "en";
  let paused = false;
  let confirmedTotal = 0;
  let cancelledTotal = 0;
  const approvals = [
    {
      id: "demo_apr_1",
      titleKey: "demo_title_1",
      detailKey: "demo_detail_1",
      critical: false,
      status: "pending",
      remaining_seconds: 180,
    },
    {
      id: "demo_apr_2",
      titleKey: "demo_title_2",
      detailKey: "demo_detail_2",
      critical: true,
      status: "pending",
      remaining_seconds: 240,
    },
  ];
  const history = [
    {
      timestamp: new Date().toISOString(),
      action: "demo_ready",
      ok: true,
      status: "ok",
      source: "demo",
      message: translate(lang, "demo_hist_ready"),
    },
  ];

  function setLang(nextLang) {
    if (nextLang === "pt" || nextLang === "en") {
      lang = nextLang;
    }
  }

  function formatApproval(item) {
    return {
      id: item.id,
      title: translate(lang, item.titleKey),
      detail: translate(lang, item.detailKey),
      critical: item.critical,
      status: item.status,
      remaining_seconds: item.remaining_seconds,
    };
  }

  function getPending() {
    return approvals.filter((item) => item.status === "pending");
  }

  function pushHistory(action, ok, message) {
    history.unshift({
      timestamp: new Date().toISOString(),
      action,
      ok: Boolean(ok),
      status: ok ? "ok" : "error",
      source: "watch",
      message,
    });
    if (history.length > 20) {
      history.length = 20;
    }
  }

  function getStatusData() {
    const pending = getPending();
    const active = pending.length ? formatApproval(pending[0]) : null;
    return {
      ok: true,
      demo_mode: true,
      paused,
      message: paused ? translate(lang, "demo_paused_msg") : translate(lang, "demo_ready_msg"),
      server_time: new Date().toISOString(),
      pending_count: pending.length,
      active_approval: active,
      stats: {
        confirmed_total: confirmedTotal,
        cancelled_total: cancelledTotal,
      },
    };
  }

  return {
    setLang,
    getStatus(reqLang = null) {
      setLang(reqLang);
      return { ok: true, statusCode: 200, latencyMs: 12, message: "OK", data: getStatusData() };
    },
    getHistory(limit = 10, reqLang = null) {
      setLang(reqLang);
      const cap = Math.max(1, Math.min(20, Number(limit) || 10));
      return {
        ok: true,
        statusCode: 200,
        latencyMs: 10,
        message: "OK",
        data: { ok: true, items: history.slice(0, cap) },
      };
    },
    testConnection(reqLang = null) {
      setLang(reqLang);
      const msg = translate(lang, "demo_ping_msg");
      pushHistory(ACTIONS.PING, true, msg);
      return {
        ok: true,
        statusCode: 200,
        latencyMs: 12,
        message: msg,
        data: { ok: true, message: msg },
      };
    },
    sendCommand(action, approvalId = null, reqLang = null) {
      setLang(reqLang);
      if (action === ACTIONS.PAUSE) {
        paused = true;
        const msg = translate(lang, "demo_paused_ok");
        pushHistory(ACTIONS.PAUSE, true, msg);
        return {
          ok: true,
          statusCode: 200,
          latencyMs: 12,
          message: msg,
          refreshedStatus: getStatusData(),
        };
      }
      if (action === ACTIONS.RESUME) {
        paused = false;
        const msg = translate(lang, "demo_resumed_ok");
        pushHistory(ACTIONS.RESUME, true, msg);
        return {
          ok: true,
          statusCode: 200,
          latencyMs: 12,
          message: msg,
          refreshedStatus: getStatusData(),
        };
      }
      if (action === ACTIONS.AGY_STATUS) {
        const msg = translate(lang, "demo_status_ok");
        pushHistory(ACTIONS.AGY_STATUS, true, msg);
        return {
          ok: true,
          statusCode: 200,
          latencyMs: 12,
          message: msg,
          data: { ok: true, message: msg },
        };
      }
      if (action === ACTIONS.CONFIRM || action === ACTIONS.CANCEL) {
        const pending = getPending();
        const target = approvalId
          ? pending.find((a) => a.id === approvalId)
          : pending[0];
        if (target) {
          target.status = action === ACTIONS.CONFIRM ? "confirmed" : "cancelled";
          if (action === ACTIONS.CONFIRM) {
            confirmedTotal += 1;
          } else {
            cancelledTotal += 1;
          }
          const title = translate(lang, target.titleKey);
          const histMsg = translate(
            lang,
            action === ACTIONS.CONFIRM ? "demo_confirmed_hist" : "demo_cancelled_hist",
            { title }
          );
          pushHistory(action, true, histMsg);
          return {
            ok: true,
            statusCode: 200,
            latencyMs: 14,
            message: translate(lang, action === ACTIONS.CONFIRM ? "demo_confirmed" : "demo_cancelled"),
            refreshedStatus: getStatusData(),
          };
        }
        return {
          ok: true,
          statusCode: 200,
          latencyMs: 10,
          message: translate(lang, "no_pending"),
          refreshedStatus: getStatusData(),
        };
      }
      return {
        ok: true,
        statusCode: 200,
        latencyMs: 10,
        message: "OK",
        data: getStatusData(),
      };
    },
  };
}

export function truncateWatchText(text, maxLen = 42) {
  const normalized = String(text ?? "").replace(/\s+/g, " ").trim();
  if (normalized.length <= maxLen) {
    return normalized;
  }
  return `${normalized.slice(0, Math.max(1, maxLen - 1)).trimEnd()}…`;
}

export function formatClockTime(isoString) {
  if (!isoString || typeof isoString !== "string") {
    return "--:--";
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return "--:--";
  }
  const hh = String(date.getHours()).padStart(2, "0");
  const mm = String(date.getMinutes()).padStart(2, "0");
  return `${hh}:${mm}`;
}

export function formatRemainingTime(seconds) {
  const sec = Math.max(0, Math.floor(Number(seconds) || 0));
  if (sec < 60) {
    return `${sec}s`;
  }
  const mins = Math.floor(sec / 60);
  const rem = sec % 60;
  return rem > 0 ? `${mins}m ${rem}s` : `${mins}m`;
}

export function shouldNotifyNewApproval(previousApprovalId, nextStatusData) {
  const nextId =
    nextStatusData && nextStatusData.active_approval && nextStatusData.active_approval.id
      ? String(nextStatusData.active_approval.id)
      : null;
  return Boolean(nextId && nextId !== previousApprovalId);
}

export function evaluateCriticalConfirmTap(approval, armedState, nowMs = Date.now()) {
  if (!approval || !approval.critical) {
    return { shouldSend: true, armedState: null };
  }
  if (
    armedState &&
    armedState.approvalId === approval.id &&
    typeof armedState.expiresAt === "number" &&
    nowMs <= armedState.expiresAt
  ) {
    return { shouldSend: true, armedState: null };
  }
  return {
    shouldSend: false,
    armedState: {
      approvalId: approval.id,
      expiresAt: nowMs + CRITICAL_CONFIRM_WINDOW_MS,
    },
  };
}
