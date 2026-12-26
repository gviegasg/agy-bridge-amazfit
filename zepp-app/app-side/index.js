import { BaseSideService } from "@zeppos/zml/base-side";
import {
  ACTIONS,
  RPC_METHODS,
  SETTINGS_KEYS,
  normalizeServerUrl,
  normalizeToken,
  parseBooleanSetting,
  parseTimeoutMs,
} from "../shared/protocol.js";

function readSetting(key) {
  try {
    if (typeof settings !== "undefined" && settings && settings.settingsStorage) {
      return settings.settingsStorage.getItem(key);
    }
  } catch (err) {
    console.log("Falha ao ler settingsStorage:", err);
  }
  return null;
}

function getBridgeConfig() {
  return {
    serverUrl: normalizeServerUrl(readSetting(SETTINGS_KEYS.SERVER_URL)),
    token: normalizeToken(readSetting(SETTINGS_KEYS.TOKEN)),
    timeoutMs: parseTimeoutMs(readSetting(SETTINGS_KEYS.TIMEOUT_MS)),
    hapticsEnabled: parseBooleanSetting(readSetting(SETTINGS_KEYS.HAPTICS_ENABLED), true),
    autoPollEnabled: parseBooleanSetting(readSetting(SETTINGS_KEYS.AUTO_POLL_ENABLED), true),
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
      return { ok: false, message: res.body.slice(0, 80) || "Resposta invalida" };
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

async function callBridgeApi(sideService, path, method = "GET", payload = null) {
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
        message: "Token invalido (ajuste no Zepp)",
      };
    }

    if (statusCode >= 400) {
      return {
        ok: false,
        statusCode,
        latencyMs,
        message: body.message || `Erro HTTP ${statusCode}`,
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
      },
    };
  } catch (err) {
    const isTimeout = err && err.message === "TIMEOUT";
    return {
      ok: false,
      statusCode: 0,
      latencyMs: Date.now() - startedAt,
      message: isTimeout ? "Tempo esgotado (LAN/PC)" : "Erro de rede (verifique IP)",
    };
  }
}

AppSideService(
  BaseSideService({
    onInit() {
      console.log("AGY Bridge Side Service inicializado");
    },

    async onRequest(req, res) {
      const method = req && req.method ? req.method : "";
      const params = (req && req.params) || {};

      try {
        if (method === RPC_METHODS.GET_CONFIG) {
          const cfg = getBridgeConfig();
          res(null, {
            ok: true,
            config: {
              serverUrl: cfg.serverUrl,
              timeoutMs: cfg.timeoutMs,
              hapticsEnabled: cfg.hapticsEnabled,
              autoPollEnabled: cfg.autoPollEnabled,
            },
          });
          return;
        }

        if (method === RPC_METHODS.GET_STATUS) {
          const result = await callBridgeApi(this, "/status?source=watch", "GET");
          res(null, result);
          return;
        }

        if (method === RPC_METHODS.GET_HISTORY) {
          const limit = Math.max(1, Math.min(20, Number(params.limit) || 10));
          const result = await callBridgeApi(this, `/history?limit=${limit}`, "GET");
          res(null, result);
          return;
        }

        if (method === RPC_METHODS.TEST_CONNECTION) {
          const result = await callBridgeApi(this, "/command", "POST", {
            action: ACTIONS.PING,
            source: "watch",
          });
          if (result.ok) {
            result.message = `Conexao OK (${result.latencyMs}ms)`;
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

          const result = await callBridgeApi(this, "/command", "POST", body);

          // Apos mutacao de estado, busca status atualizado para sincronizar o card no relogio
          if (
            result.ok &&
            (action === ACTIONS.CONFIRM ||
              action === ACTIONS.CANCEL ||
              action === ACTIONS.PAUSE ||
              action === ACTIONS.RESUME)
          ) {
            const refreshed = await callBridgeApi(this, "/status?source=watch", "GET");
            if (refreshed.ok) {
              result.refreshedStatus = refreshed.data;
            }
          }

          res(null, result);
          return;
        }

        res(null, { ok: false, message: `Metodo desconhecido: ${method}` });
      } catch (err) {
        console.log("Erro inesperado em onRequest:", err);
        res(null, { ok: false, message: "Falha interna no Side Service" });
      }
    },

    onSettingsChange({ key, newValue }) {
      console.log(`Configuracao atualizada: ${key} -> ${newValue}`);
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
            },
          });
        }
      } catch (_err) {
        // Relogio pode nao estar com o app aberto no momento da edicao
      }
    },

    onRun() {},
    onDestroy() {},
  })
);
