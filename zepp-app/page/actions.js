import { BasePage } from "@zeppos/zml/base-page";
import { createWidget, widget, align, text_style, prop } from "@zos/ui";
import { back, push } from "@zos/router";
import { ACTIONS, RPC_METHODS, truncateWatchText } from "../shared/protocol.js";
import { getActionsLayout } from "../utils/device.js";
import { playHaptic, stopHaptics } from "../utils/haptics.js";
import { getDeviceLang, t } from "../utils/i18n.js";

function getGlobalStore() {
  try {
    const app = getApp();
    if (app && app._options && app._options.globalData) {
      return app._options.globalData;
    }
    if (app && app.globalData) {
      return app.globalData;
    }
  } catch (_err) {
    // fallback
  }
  return { lastStatus: null, hapticsEnabled: true };
}

Page(
  BasePage({
    state: {
      busy: false,
      paused: false,
      hapticsEnabled: true,
      layout: null,
      feedbackWidget: null,
      pauseBtn: null,
    },

    onInit() {
      const store = getGlobalStore();
      this.state.hapticsEnabled = store.hapticsEnabled !== false;
      this.state.paused = Boolean(store.lastStatus && store.lastStatus.paused);
      this.state.layout = getActionsLayout();
    },

    build() {
      const L = this.state.layout || getActionsLayout();
      this.state.layout = L;

      createWidget(widget.TEXT, {
        ...L.title,
        color: 0xf8fafc,
        text_size: L.fonts.title,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("quick_actions"),
      });

      createWidget(widget.FILL_RECT, {
        ...L.feedbackCard,
        radius: L.radius,
        color: 0x111827,
      });

      this.state.feedbackWidget = createWidget(widget.TEXT, {
        ...L.feedbackText,
        color: 0x38bdf8,
        text_size: L.fonts.feedback,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.WRAP,
        text: t("select_command"),
      });

      createWidget(widget.BUTTON, {
        ...L.pingBtn,
        radius: L.radius,
        normal_color: 0x2563eb,
        press_color: 0x1d4ed8,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: t("ping_btn"),
        click_func: () => this.runPing(),
      });

      this.state.pauseBtn = createWidget(widget.BUTTON, {
        ...L.pauseBtn,
        radius: L.radius,
        normal_color: 0xb45309,
        press_color: 0x92400e,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: this.state.paused ? t("resume_btn") : t("pause_btn"),
        click_func: () => this.togglePause(),
      });

      createWidget(widget.BUTTON, {
        ...L.agyBtn,
        radius: L.radius,
        normal_color: 0x0f766e,
        press_color: 0x115e59,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: t("agy_status_btn"),
        click_func: () => this.runAction(ACTIONS.AGY_STATUS),
      });

      createWidget(widget.BUTTON, {
        ...L.aboutBtn,
        radius: Math.max(10, L.radius - 2),
        normal_color: 0x334155,
        press_color: 0x475569,
        color: 0xe2e8f0,
        text_size: L.fonts.back,
        text: t("about"),
        click_func: () => {
          playHaptic("tap", this.state.hapticsEnabled);
          push({ url: "page/about" });
        },
      });

      createWidget(widget.BUTTON, {
        ...L.backBtn,
        radius: Math.max(10, L.radius - 2),
        normal_color: 0x1e293b,
        press_color: 0x334155,
        color: 0xe2e8f0,
        text_size: L.fonts.back,
        text: t("back"),
        click_func: () => back(),
      });
    },

    setFeedback(text, color = 0x38bdf8) {
      const compact = this.state.layout && this.state.layout.feedbackCard.w < 260;
      if (this.state.feedbackWidget) {
        this.state.feedbackWidget.setProperty(
          prop.TEXT,
          truncateWatchText(text, compact ? 32 : 48)
        );
        this.state.feedbackWidget.setProperty(prop.COLOR, color);
      }
    },

    runPing() {
      if (this.state.busy) return;
      this.state.busy = true;
      this.setFeedback(t("testing_conn"), 0x38bdf8);

      this.request({ method: RPC_METHODS.TEST_CONNECTION, params: { lang: getDeviceLang() } })
        .then((res) => {
          this.state.busy = false;
          if (res && res.ok) {
            this.setFeedback(res.message || t("conn_ok"), 0x4ade80);
            playHaptic("sync", this.state.hapticsEnabled);
          } else {
            this.setFeedback((res && res.message) || t("no_response"), 0xf87171);
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setFeedback(t("comm_error"), 0xf87171);
          playHaptic("error", this.state.hapticsEnabled);
        });
    },

    togglePause() {
      const nextAction = this.state.paused ? ACTIONS.RESUME : ACTIONS.PAUSE;
      this.runAction(nextAction);
    },

    runAction(action) {
      if (this.state.busy) return;
      this.state.busy = true;
      this.setFeedback(t("sending_cmd"), 0x38bdf8);

      this.request({
        method: RPC_METHODS.SEND_COMMAND,
        params: { action, lang: getDeviceLang() },
      })
        .then((res) => {
          this.state.busy = false;
          if (res && res.ok) {
            if (action === ACTIONS.PAUSE || action === ACTIONS.RESUME) {
              this.state.paused = action === ACTIONS.PAUSE;
              const store = getGlobalStore();
              if (res.refreshedStatus) {
                store.lastStatus = res.refreshedStatus;
              }
              if (this.state.pauseBtn) {
                this.state.pauseBtn.setProperty(
                  prop.TEXT,
                  this.state.paused ? t("resume_btn") : t("pause_btn")
                );
              }
            }
            this.setFeedback(res.message || t("executed"), 0x4ade80);
            playHaptic("confirm", this.state.hapticsEnabled);
          } else {
            this.setFeedback((res && res.message) || t("exec_failed"), 0xf87171);
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setFeedback(t("bt_zepp_error"), 0xf87171);
          playHaptic("error", this.state.hapticsEnabled);
        });
    },

    onDestroy() {
      stopHaptics();
    },
  })
);
