/**
 * Contratos de comunicacao e utilitarios compartilhados entre
 * Device App (GTS 4), Side Service e Settings App.
 * Mantido sem dependencias especificas do Zepp OS para ser testavel no Node.js.
 */

export const APP_ID = 1009999;
export const APP_NAME = "AGY Bridge";
export const APP_VERSION = "1.3.3";
export const APP_DEVELOPER = "gviegasg";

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
