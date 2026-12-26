import { BasePage } from "@zeppos/zml/base-page";
import { createWidget, widget, align, text_style, prop } from "@zos/ui";
import { back, push } from "@zos/router";
import { ACTIONS, RPC_METHODS, truncateWatchText } from "../shared/protocol.js";
import { getActionsLayout } from "../utils/device.js";
import { playHaptic, stopHaptics } from "../utils/haptics.js";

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
        text: "Acoes Rapidas",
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
        text: "Selecione um comando",
      });

      createWidget(widget.BUTTON, {
        ...L.pingBtn,
        radius: L.radius,
        normal_color: 0x2563eb,
        press_color: 0x1d4ed8,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: "Testar Ping (LAN)",
        click_func: () => this.runPing(),
      });

      this.state.pauseBtn = createWidget(widget.BUTTON, {
        ...L.pauseBtn,
        radius: L.radius,
        normal_color: 0xb45309,
        press_color: 0x92400e,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: this.state.paused ? "Retomar Bridge" : "Pausar Bridge",
        click_func: () => this.togglePause(),
      });

      createWidget(widget.BUTTON, {
        ...L.agyBtn,
        radius: L.radius,
        normal_color: 0x0f766e,
        press_color: 0x115e59,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: "Status Antigravity",
        click_func: () => this.runAction(ACTIONS.AGY_STATUS),
      });

      createWidget(widget.BUTTON, {
        ...L.aboutBtn,
        radius: Math.max(10, L.radius - 2),
        normal_color: 0x334155,
        press_color: 0x475569,
        color: 0xe2e8f0,
        text_size: L.fonts.back,
        text: "Sobre",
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
        text: "Voltar",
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
      this.setFeedback("Testando conexao...", 0x38bdf8);

      this.request({ method: RPC_METHODS.TEST_CONNECTION })
        .then((res) => {
          this.state.busy = false;
          if (res && res.ok) {
            this.setFeedback(res.message || "Conexao OK", 0x4ade80);
            playHaptic("sync", this.state.hapticsEnabled);
          } else {
            this.setFeedback((res && res.message) || "Sem resposta", 0xf87171);
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setFeedback("Erro de comunicacao", 0xf87171);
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
      this.setFeedback("Enviando comando...", 0x38bdf8);

      this.request({ method: RPC_METHODS.SEND_COMMAND, params: { action } })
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
                  this.state.paused ? "Retomar Bridge" : "Pausar Bridge"
                );
              }
            }
            this.setFeedback(res.message || "Executado", 0x4ade80);
            playHaptic("confirm", this.state.hapticsEnabled);
          } else {
            this.setFeedback((res && res.message) || "Falha ao executar", 0xf87171);
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setFeedback("Erro Bluetooth/Zepp", 0xf87171);
          playHaptic("error", this.state.hapticsEnabled);
        });
    },

    onDestroy() {
      stopHaptics();
    },
  })
);
