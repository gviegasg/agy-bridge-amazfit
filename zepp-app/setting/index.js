import {
  APP_DEVELOPER,
  APP_NAME,
  APP_VERSION,
  DEFAULT_SERVER_URL,
  DEFAULT_TIMEOUT_MS,
  DEFAULT_TOKEN,
  SETTINGS_KEYS,
  isHttpsUrl,
  isValidServerUrl,
  isWeakToken,
  normalizeServerUrl,
  normalizeToken,
  parseBooleanSetting,
  parseTimeoutMs,
} from "../shared/protocol.js";

AppSettingsPage({
  state: {
    serverUrl: DEFAULT_SERVER_URL,
    token: DEFAULT_TOKEN,
    timeoutMs: String(DEFAULT_TIMEOUT_MS),
    hapticsEnabled: true,
    autoPollEnabled: true,
    props: {},
  },

  loadFromStorage(props) {
    this.state.props = props;
    const storage = props.settingsStorage;
    this.state.serverUrl = normalizeServerUrl(storage.getItem(SETTINGS_KEYS.SERVER_URL));
    this.state.token = normalizeToken(storage.getItem(SETTINGS_KEYS.TOKEN));
    this.state.timeoutMs = String(parseTimeoutMs(storage.getItem(SETTINGS_KEYS.TIMEOUT_MS)));
    this.state.hapticsEnabled = parseBooleanSetting(
      storage.getItem(SETTINGS_KEYS.HAPTICS_ENABLED),
      true
    );
    this.state.autoPollEnabled = parseBooleanSetting(
      storage.getItem(SETTINGS_KEYS.AUTO_POLL_ENABLED),
      true
    );
  },

  build(props) {
    this.loadFromStorage(props);
    const urlValid = isValidServerUrl(this.state.serverUrl);
    const httpsActive = urlValid && isHttpsUrl(this.state.serverUrl);
    const weakToken = isWeakToken(this.state.token);

    return Section(
      {
        style: {
          padding: "16px",
        },
      },
      [
        View(
          {
            style: {
              marginBottom: "14px",
              padding: "14px",
              borderRadius: "12px",
              backgroundColor: "#1e293b",
            },
          },
          [
            Text(
              {
                bold: true,
                style: {
                  fontSize: "18px",
                  color: "#f8fafc",
                  marginBottom: "6px",
                  display: "block",
                },
              },
              ["AGY Bridge — Zepp OS"]
            ),
            Text(
              {
                paragraph: true,
                style: {
                  fontSize: "13px",
                  color: "#94a3b8",
                },
              },
              [
                "Informe o endereco do bridge_server.py (ex.: http://100.102.89.19:8765 via Tailscale ou IP local) e o Bearer Token do .env.",
              ]
            ),
          ]
        ),

        View(
          {
            style: {
              marginBottom: "14px",
              padding: "14px",
              borderRadius: "12px",
              backgroundColor: "#1e293b",
            },
          },
          [
            TextInput({
              label: "URL do Servidor Bridge",
              subStyle: {
                color: urlValid ? "#38bdf8" : "#f59e0b",
                fontSize: "14px",
              },
              value: this.state.serverUrl,
              placeholder: DEFAULT_SERVER_URL,
              onChange: (val) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.SERVER_URL,
                  normalizeServerUrl(val)
                );
              },
            }),
            Text(
              {
                style: {
                  fontSize: "12px",
                  color: !urlValid ? "#f87171" : httpsActive ? "#4ade80" : "#fbbf24",
                  marginBottom: "10px",
                  display: "block",
                },
              },
              [
                !urlValid
                  ? "Formato esperado: http://100.x.y.z:8765 ou https://..."
                  : httpsActive
                  ? `HTTPS criptografado ativo: ${this.state.serverUrl}`
                  : `Destino ativo: ${this.state.serverUrl} (use via Tailscale ou Wi-Fi privado)`,
              ]
            ),
            TextInput({
              label: "Bearer Token (AGY_BRIDGE_TOKEN)",
              subStyle: {
                color: weakToken ? "#fbbf24" : "#4ade80",
                fontSize: "14px",
              },
              value: this.state.token,
              placeholder: DEFAULT_TOKEN,
              onChange: (val) => {
                props.settingsStorage.setItem(SETTINGS_KEYS.TOKEN, normalizeToken(val));
              },
            }),
            Text(
              {
                style: {
                  fontSize: "12px",
                  color: weakToken ? "#fbbf24" : "#4ade80",
                  marginBottom: "10px",
                  display: "block",
                },
              },
              [
                weakToken
                  ? "Aviso: gere um token forte (>=16 chars) com python3 scripts/init_env.py"
                  : "Token forte configurado",
              ]
            ),
            TextInput({
              label: "Timeout de Rede (ms — 2000 a 30000)",
              subStyle: {
                color: "#e2e8f0",
                fontSize: "14px",
              },
              value: this.state.timeoutMs,
              placeholder: String(DEFAULT_TIMEOUT_MS),
              onChange: (val) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.TIMEOUT_MS,
                  String(parseTimeoutMs(val))
                );
              },
            }),
          ]
        ),

        View(
          {
            style: {
              marginBottom: "14px",
              padding: "14px",
              borderRadius: "12px",
              backgroundColor: "#1e293b",
            },
          },
          [
            Toggle({
              label: "Vibracao no relogio ao receber resposta",
              value: this.state.hapticsEnabled,
              onChange: (checked) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.HAPTICS_ENABLED,
                  checked ? "true" : "false"
                );
              },
            }),
            Toggle({
              label: "Auto-atualizar status no relogio (a cada 5s)",
              value: this.state.autoPollEnabled,
              onChange: (checked) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.AUTO_POLL_ENABLED,
                  checked ? "true" : "false"
                );
              },
            }),
          ]
        ),

        View(
          {
            style: {
              padding: "10px 0",
            },
          },
          [
            Button({
              label: "Restaurar configuracoes padrao",
              style: {
                width: "100%",
                backgroundColor: "#334155",
                color: "#f8fafc",
                borderRadius: "10px",
                padding: "12px",
              },
              onClick: () => {
                props.settingsStorage.setItem(SETTINGS_KEYS.SERVER_URL, DEFAULT_SERVER_URL);
                props.settingsStorage.setItem(SETTINGS_KEYS.TOKEN, DEFAULT_TOKEN);
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.TIMEOUT_MS,
                  String(DEFAULT_TIMEOUT_MS)
                );
                props.settingsStorage.setItem(SETTINGS_KEYS.HAPTICS_ENABLED, "true");
                props.settingsStorage.setItem(SETTINGS_KEYS.AUTO_POLL_ENABLED, "true");
              },
            }),
          ]
        ),

        View(
          {
            style: {
              marginTop: "6px",
              padding: "14px",
              borderRadius: "12px",
              backgroundColor: "#1e293b",
            },
          },
          [
            Text(
              {
                bold: true,
                style: {
                  fontSize: "15px",
                  color: "#f8fafc",
                  marginBottom: "6px",
                  display: "block",
                },
              },
              ["Sobre"]
            ),
            Text(
              {
                style: {
                  fontSize: "13px",
                  color: "#cbd5e1",
                  marginBottom: "4px",
                  display: "block",
                },
              },
              [`${APP_NAME} — Versao ${APP_VERSION}`]
            ),
            Text(
              {
                style: {
                  fontSize: "12px",
                  color: "#94a3b8",
                  display: "block",
                },
              },
              [`Desenvolvido por ${APP_DEVELOPER}`]
            ),
          ]
        ),
      ]
    );
  },
});
