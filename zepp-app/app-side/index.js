import { BaseSideService } from "@zeppos/zml/base-side";
import { translate } from "../shared/i18n.js";
import {
  ACTIONS,
  RPC_METHODS,
  SETTINGS_KEYS,
  createDemoBridge,
  normalizeServerUrl,
  normalizeToken,
  parseBooleanSetting,
  parseOptionalBooleanSetting,
  parseTimeoutMs,
  shouldUseDemoMode,
} from "../shared/protocol.js";

let demoBridgeInstance = null;

function getDemoBridge(lang = "en") {
  if (!demoBridgeInstance) {
    demoBridgeInstance = createDemoBridge(lang);
  } else if (lang === "pt" || lang === "en") {
    demoBridgeInstance.setLang(lang);
  }
  return demoBridgeInstance;
}

function readSetting(key) {
  try {
    if (typeof settings !== "undefined" && settings && settings.settingsStorage) {
      return settings.settingsStorage.getItem(key);
    }
  } catch (err) {
    console.log("Failed to read settingsStorage:", err);
  }
  return null;
}

function getBridgeConfig() {
  const serverUrl = normalizeServerUrl(readSetting(SETTINGS_KEYS.SERVER_URL));
  const token = normalizeToken(readSetting(SETTINGS_KEYS.TOKEN));
  const demoModeRaw = parseOptionalBooleanSetting(readSetting(SETTINGS_KEYS.DEMO_MODE));
  return {
    serverUrl,
    token,
    timeoutMs: parseTimeoutMs(readSetting(SETTINGS_KEYS.TIMEOUT_MS)),
    hapticsEnabled: parseBooleanSetting(readSetting(SETTINGS_KEYS.HAPTICS_ENABLED), true),
    autoPollEnabled: parseBooleanSetting(readSetting(SETTINGS_KEYS.AUTO_POLL_ENABLED), true),
    demoMode: shouldUseDemoMode({ serverUrl, token, demoMode: demoModeRaw }),
  };
}

function parseResponseBody(res) {
  if (!res || res.body === undefined || res.body === null) {
    return {};
  }
  if (typeof res.body === "string") {
    try {
      return JSON.parse(res.body);
    } catch (_err) {
      return { ok: false, message: res.body.slice(0, 80) || "Invalid response" };
    }
  }
  return res.body;
}

async function fetchWithTimeout(fetcher, options, timeoutMs) {
  let timerId = null;
  const timeoutPromise = new Promise((_, reject) => {
    timerId = setTimeout(() => {
      reject(new Error("TIMEOUT"));
    }, timeoutMs);
  });

  try {
    return await Promise.race([fetcher(options), timeoutPromise]);
  } finally {
    if (timerId !== null) {
      clearTimeout(timerId);
    }
  }
}

async function callBridgeApi(sideService, path, method = "GET", payload = null, lang = "en") {
  const cfg = getBridgeConfig();
  const url = `${cfg.serverUrl}${path}`;
  const reqOptions = {
    url,
    method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${cfg.token}`,
      "X-AGY-Source": "watch",
    },
  };

  if (payload !== null && method !== "GET") {
    reqOptions.body = JSON.stringify(payload);
  }

  const fetcher =
    sideService && typeof sideService.fetch === "function"
      ? (opts) => sideService.fetch(opts)
      : (opts) => fetch(opts);

  const startedAt = Date.now();
  try {
    const res = await fetchWithTimeout(fetcher, reqOptions, cfg.timeoutMs);
    const latencyMs = Date.now() - startedAt;
    const statusCode = Number(res && res.status ? res.status : 200);
    const body = parseResponseBody(res);

    if (statusCode === 401) {
      return {
        ok: false,
        statusCode,
        latencyMs,
        message: translate(lang, "err_invalid_token"),
      };
    }

    if (statusCode >= 400) {
      return {
        ok: false,
        statusCode,
        latencyMs,
        message: body.message || translate(lang, "err_http", { code: statusCode }),
        data: body,
      };
    }

    return {
      ok: body.ok !== false,
      statusCode,
      latencyMs,
      message: body.message || "OK",
      data: body,
      config: {
        serverUrl: cfg.serverUrl,
        timeoutMs: cfg.timeoutMs,
        hapticsEnabled: cfg.hapticsEnabled,
        autoPollEnabled: cfg.autoPollEnabled,
        demoMode: cfg.demoMode,
      },
    };
  } catch (err) {
    const isTimeout = err && err.message === "TIMEOUT";
    return {
      ok: false,
      statusCode: 0,
      latencyMs: Date.now() - startedAt,
      message: isTimeout ? translate(lang, "err_timeout") : translate(lang, "err_network"),
    };
  }
}

AppSideService(
  BaseSideService({
    onInit() {
      console.log("AGY Bridge Side Service initialized");
    },

    async onRequest(req, res) {
      const method = req && req.method ? req.method : "";
      const params = (req && req.params) || {};
      const lang = params.lang === "pt" ? "pt" : "en";

      try {
        const cfg = getBridgeConfig();
        const cfgPayload = {
          serverUrl: cfg.serverUrl,
          timeoutMs: cfg.timeoutMs,
          hapticsEnabled: cfg.hapticsEnabled,
          autoPollEnabled: cfg.autoPollEnabled,
          demoMode: cfg.demoMode,
        };

        if (method === RPC_METHODS.GET_CONFIG) {
          res(null, { ok: true, config: cfgPayload });
          return;
        }

        if (cfg.demoMode) {
          const demo = getDemoBridge(lang);
          if (method === RPC_METHODS.GET_STATUS) {
            res(null, { ...demo.getStatus(lang), config: cfgPayload });
            return;
          }
          if (method === RPC_METHODS.GET_HISTORY) {
            res(null, { ...demo.getHistory(params.limit, lang), config: cfgPayload });
            return;
          }
          if (method === RPC_METHODS.TEST_CONNECTION) {
            res(null, { ...demo.testConnection(lang), config: cfgPayload });
            return;
          }
          if (method === RPC_METHODS.SEND_COMMAND) {
            const action = params.action || ACTIONS.STATUS;
            res(null, {
              ...demo.sendCommand(action, params.approvalId || null, lang),
              config: cfgPayload,
            });
            return;
          }
        }

        if (method === RPC_METHODS.GET_STATUS) {
          const result = await callBridgeApi(this, "/status?source=watch", "GET", null, lang);
          res(null, result);
          return;
        }

        if (method === RPC_METHODS.GET_HISTORY) {
          const limit = Math.max(1, Math.min(20, Number(params.limit) || 10));
          const result = await callBridgeApi(this, `/history?limit=${limit}`, "GET", null, lang);
          res(null, result);
          return;
        }

        if (method === RPC_METHODS.TEST_CONNECTION) {
          const result = await callBridgeApi(
            this,
            "/command",
            "POST",
            { action: ACTIONS.PING, source: "watch" },
            lang
          );
          if (result.ok) {
            result.message = translate(lang, "conn_ok_ms", { ms: result.latencyMs });
          }
          res(null, result);
          return;
        }

        if (method === RPC_METHODS.SEND_COMMAND) {
          const action = params.action || ACTIONS.STATUS;
          const body = {
            action,
            source: "watch",
          };
          if (params.approvalId) {
            body.approval_id = params.approvalId;
          }

          const result = await callBridgeApi(this, "/command", "POST", body, lang);

          if (
            result.ok &&
            (action === ACTIONS.CONFIRM ||
              action === ACTIONS.CANCEL ||
              action === ACTIONS.PAUSE ||
              action === ACTIONS.RESUME)
          ) {
            const refreshed = await callBridgeApi(this, "/status?source=watch", "GET", null, lang);
            if (refreshed.ok) {
              result.refreshedStatus = refreshed.data;
            }
          }

          res(null, result);
          return;
        }

        res(null, { ok: false, message: translate(lang, "err_unknown_method", { method }) });
      } catch (err) {
        console.log("Unexpected onRequest error:", err);
        res(null, { ok: false, message: translate(lang, "err_internal") });
      }
    },

    onSettingsChange({ key, newValue }) {
      console.log(`Setting updated: ${key} -> ${newValue}`);
      if (key === SETTINGS_KEYS.DEMO_MODE && newValue === "true") {
        demoBridgeInstance = createDemoBridge("en");
      }
      const cfg = getBridgeConfig();
      try {
        if (typeof this.call === "function") {
          this.call({
            method: "CONFIG_UPDATED",
            params: {
              serverUrl: cfg.serverUrl,
              timeoutMs: cfg.timeoutMs,
              hapticsEnabled: cfg.hapticsEnabled,
              autoPollEnabled: cfg.autoPollEnabled,
              demoMode: cfg.demoMode,
            },
          });
        }
      } catch (_err) {
        // Watch app may not be open while editing settings
      }
    },

    onRun() {},
    onDestroy() {},
  })
);
