import { resolveLangFromLocale, translate } from "../shared/i18n.js";
import {
  APP_DEVELOPER,
  APP_NAME,
  APP_REPO_URL,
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
  parseOptionalBooleanSetting,
  parseTimeoutMs,
  shouldUseDemoMode,
} from "../shared/protocol.js";

function detectPhoneLang() {
  try {
    if (typeof navigator !== "undefined" && navigator && navigator.language) {
      return resolveLangFromLocale(navigator.language);
    }
  } catch (_err) {
    // fallback to English
  }
  return "en";
}

AppSettingsPage({
  state: {
    serverUrl: DEFAULT_SERVER_URL,
    token: DEFAULT_TOKEN,
    timeoutMs: String(DEFAULT_TIMEOUT_MS),
    hapticsEnabled: true,
    autoPollEnabled: true,
    demoMode: false,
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
    const demoRaw = parseOptionalBooleanSetting(storage.getItem(SETTINGS_KEYS.DEMO_MODE));
    this.state.demoMode = shouldUseDemoMode({
      serverUrl: this.state.serverUrl,
      token: this.state.token,
      demoMode: demoRaw,
    });
  },

  build(props) {
    this.loadFromStorage(props);
    const lang = detectPhoneLang();
    const tr = (key, vars = null) => translate(lang, key, vars);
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
              [tr("set_header_title")]
            ),
            Text(
              {
                paragraph: true,
                style: {
                  fontSize: "13px",
                  color: "#94a3b8",
                },
              },
              [tr("set_header_desc")]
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
              label: tr("set_url_label"),
              subStyle: {
                color: urlValid ? "#38bdf8" : "#f59e0b",
                fontSize: "14px",
              },
              value: this.state.serverUrl,
              placeholder: DEFAULT_SERVER_URL,
              onChange: (val) => {
                const nextUrl = normalizeServerUrl(val);
                props.settingsStorage.setItem(SETTINGS_KEYS.SERVER_URL, nextUrl);
                if (nextUrl !== DEFAULT_SERVER_URL) {
                  props.settingsStorage.setItem(SETTINGS_KEYS.DEMO_MODE, "false");
                }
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
                  ? tr("set_url_invalid")
                  : httpsActive
                  ? tr("set_url_https", { url: this.state.serverUrl })
                  : tr("set_url_http", { url: this.state.serverUrl }),
              ]
            ),
            TextInput({
              label: tr("set_token_label"),
              subStyle: {
                color: weakToken ? "#fbbf24" : "#4ade80",
                fontSize: "14px",
              },
              value: this.state.token,
              placeholder: DEFAULT_TOKEN,
              onChange: (val) => {
                const nextToken = normalizeToken(val);
                props.settingsStorage.setItem(SETTINGS_KEYS.TOKEN, nextToken);
                if (nextToken !== DEFAULT_TOKEN) {
                  props.settingsStorage.setItem(SETTINGS_KEYS.DEMO_MODE, "false");
                }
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
              [weakToken ? tr("set_token_weak") : tr("set_token_strong")]
            ),
            TextInput({
              label: tr("set_timeout_label"),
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
              label: tr("set_haptics_toggle"),
              value: this.state.hapticsEnabled,
              onChange: (checked) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.HAPTICS_ENABLED,
                  checked ? "true" : "false"
                );
              },
            }),
            Toggle({
              label: tr("set_autopoll_toggle"),
              value: this.state.autoPollEnabled,
              onChange: (checked) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.AUTO_POLL_ENABLED,
                  checked ? "true" : "false"
                );
              },
            }),
            Toggle({
              label: tr("set_demo_toggle"),
              value: this.state.demoMode,
              onChange: (checked) => {
                props.settingsStorage.setItem(
                  SETTINGS_KEYS.DEMO_MODE,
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
              label: tr("set_reset_btn"),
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
                props.settingsStorage.setItem(SETTINGS_KEYS.DEMO_MODE, "true");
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
              [tr("about")]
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
              [tr("set_about_ver", { name: APP_NAME, ver: APP_VERSION })]
            ),
            Text(
              {
                style: {
                  fontSize: "12px",
                  color: "#94a3b8",
                  marginBottom: "4px",
                  display: "block",
                },
              },
              [tr("set_about_dev", { dev: APP_DEVELOPER })]
            ),
            Text(
              {
                style: {
                  fontSize: "11px",
                  color: "#38bdf8",
                  display: "block",
                },
              },
              [APP_REPO_URL]
            ),
          ]
        ),
      ]
    );
  },
});
