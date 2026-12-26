import { BasePage } from "@zeppos/zml/base-page";
import { createWidget, widget, align, text_style, prop } from "@zos/ui";
import { push } from "@zos/router";
import { pauseDropWristScreenOff, resetDropWristScreenOff } from "@zos/display";
import {
  ACTIONS,
  CRITICAL_CONFIRM_WINDOW_MS,
  DEFAULT_POLL_INTERVAL_MS,
  RPC_METHODS,
  evaluateCriticalConfirmTap,
  formatClockTime,
  formatRemainingTime,
  shouldNotifyNewApproval,
  truncateWatchText,
} from "../shared/protocol.js";
import { getHomeLayout } from "../utils/device.js";
import { playHaptic, stopHaptics } from "../utils/haptics.js";

const COLORS = {
  BG_CARD: 0x111827,
  TEXT_PRIMARY: 0xf8fafc,
  TEXT_SUBTLE: 0x94a3b8,
  TEXT_BODY: 0xcbd5e1,
  CYAN: 0x38bdf8,
  GREEN: 0x16a34a,
  GREEN_LIGHT: 0x4ade80,
  GREEN_PRESS: 0x15803d,
  RED: 0xdc2626,
  RED_LIGHT: 0xf87171,
  RED_PRESS: 0xb91c1c,
  BLUE: 0x2563eb,
  BLUE_PRESS: 0x1d4ed8,
  AMBER: 0xfbbf24,
  AMBER_DARK: 0xb45309,
  AMBER_PRESS: 0x92400e,
  SLATE: 0x1e293b,
  SLATE_PRESS: 0x334155,
};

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
    // fallback local
  }
  return { lastStatus: null, lastSyncAt: null, hapticsEnabled: true, autoPollEnabled: true };
}

Page(
  BasePage({
    state: {
      busy: false,
      hapticsEnabled: true,
      autoPollEnabled: true,
      pollTimer: null,
      activeApprovalId: null,
      activeApproval: null,
      armedConfirm: null,
      armResetTimer: null,
      layout: null,
      lastClockText: "",
      widgets: {},
    },

    onInit() {
      const store = getGlobalStore();
      this.state.hapticsEnabled = store.hapticsEnabled !== false;
      this.state.autoPollEnabled = store.autoPollEnabled !== false;
      this.state.layout = getHomeLayout();
      try {
        pauseDropWristScreenOff({ duration: 45000 });
      } catch (_err) {
        // API disponivel a partir do Zepp OS 2.1
      }
    },

    build() {
      const L = this.state.layout || getHomeLayout();
      this.state.layout = L;

      // Cabecalho responsivo (duas colunas no quadrado, pilula centralizada no redondo)
      this.state.widgets.connBadge = createWidget(widget.TEXT, {
        ...L.connBadge,
        color: COLORS.CYAN,
        text_size: L.fonts.header,
        align_h: L.mergedHeader ? align.CENTER_H : align.LEFT,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: "● CONECTANDO",
      });

      if (L.syncClock) {
        this.state.widgets.syncClock = createWidget(widget.TEXT, {
          ...L.syncClock,
          color: COLORS.TEXT_SUBTLE,
          text_size: L.fonts.header,
          align_h: align.RIGHT,
          align_v: align.CENTER_V,
          text_style: text_style.ELLIPSIS,
          text: "AGY Bridge",
        });
      }

      // Card central de status / solicitacao pendente
      createWidget(widget.FILL_RECT, {
        ...L.card,
        radius: L.radius.card,
        color: COLORS.BG_CARD,
      });

      this.state.widgets.headline = createWidget(widget.TEXT, {
        ...L.headline,
        color: COLORS.CYAN,
        text_size: L.fonts.headline,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.WRAP,
        text: "Sincronizando...",
      });

      this.state.widgets.detail = createWidget(widget.TEXT, {
        ...L.detail,
        color: COLORS.TEXT_BODY,
        text_size: L.fonts.detail,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.WRAP,
        text: "Conectando ao PC via Zepp",
      });

      // Linha de decisao rapida (Confirmar / Cancelar) — exibida apenas quando ha pendencia
      this.state.widgets.noPendingBg = createWidget(widget.FILL_RECT, {
        ...L.decisionBand,
        radius: L.radius.primary,
        color: 0x0f172a,
      });

      this.state.widgets.noPendingLabel = createWidget(widget.TEXT, {
        ...L.decisionBand,
        color: COLORS.TEXT_SUBTLE,
        text_size: L.fonts.secondaryBtn,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: "Não há pendências",
      });

      this.state.widgets.confirmBtn = createWidget(widget.BUTTON, {
        ...L.confirmBtn,
        radius: L.radius.primary,
        normal_color: COLORS.GREEN,
        press_color: COLORS.GREEN_PRESS,
        color: COLORS.TEXT_PRIMARY,
        text_size: L.fonts.primaryBtn,
        text: "Confirmar",
        click_func: () => this.sendCommand(ACTIONS.CONFIRM),
      });

      this.state.widgets.cancelBtn = createWidget(widget.BUTTON, {
        ...L.cancelBtn,
        radius: L.radius.primary,
        normal_color: COLORS.RED,
        press_color: COLORS.RED_PRESS,
        color: COLORS.TEXT_PRIMARY,
        text_size: L.fonts.primaryBtn,
        text: "Cancelar",
        click_func: () => this.sendCommand(ACTIONS.CANCEL),
      });

      this.setDecisionButtonsVisible(false);

      // Botao de atualizacao manual
      createWidget(widget.BUTTON, {
        ...L.refreshBtn,
        radius: L.radius.primary,
        normal_color: COLORS.BLUE,
        press_color: COLORS.BLUE_PRESS,
        color: COLORS.TEXT_PRIMARY,
        text_size: L.fonts.secondaryBtn,
        text: L.refreshBtn.w < 240 ? "Atualizar" : "Atualizar Status",
        click_func: () => this.fetchStatus(true),
      });

      // Navegacao inferior (Acoes Rapidas / Historico)
      const histLabel = L.historyBtn.w < 126 ? "Hist." : "Historico";

      createWidget(widget.BUTTON, {
        ...L.actionsBtn,
        radius: L.radius.nav,
        normal_color: COLORS.SLATE,
        press_color: COLORS.SLATE_PRESS,
        color: COLORS.TEXT_PRIMARY,
        text_size: L.fonts.navBtn,
        text: "Acoes",
        click_func: () => {
          playHaptic("tap", this.state.hapticsEnabled);
          push({ url: "page/actions" });
        },
      });

      createWidget(widget.BUTTON, {
        ...L.historyBtn,
        radius: L.radius.nav,
        normal_color: COLORS.SLATE,
        press_color: COLORS.SLATE_PRESS,
        color: COLORS.TEXT_PRIMARY,
        text_size: L.fonts.navBtn,
        text: histLabel,
        click_func: () => {
          playHaptic("tap", this.state.hapticsEnabled);
          push({ url: "page/history" });
        },
      });

      this.fetchStatus(false, false);
      this.syncAutoPollTimer();
    },

    resetConfirmArm() {
      this.state.armedConfirm = null;
      if (this.state.armResetTimer !== null) {
        clearTimeout(this.state.armResetTimer);
        this.state.armResetTimer = null;
      }
      if (this.state.widgets.confirmBtn) {
        this.state.widgets.confirmBtn.setProperty(prop.MORE, {
          text: "Confirmar",
          normal_color: COLORS.GREEN,
          press_color: COLORS.GREEN_PRESS,
        });
      }
    },

    stopAutoPollTimer() {
      if (this.state.pollTimer !== null) {
        clearInterval(this.state.pollTimer);
        this.state.pollTimer = null;
      }
    },

    syncAutoPollTimer() {
      this.stopAutoPollTimer();
      if (!this.state.autoPollEnabled) return;
      this.state.pollTimer = setInterval(() => {
        if (!this.state.busy) {
          this.fetchStatus(false, true);
        }
      }, DEFAULT_POLL_INTERVAL_MS);
    },

    onCall(req) {
      if (req && req.method === "CONFIG_UPDATED" && req.params) {
        const store = getGlobalStore();
        this.state.hapticsEnabled = req.params.hapticsEnabled !== false;
        this.state.autoPollEnabled = req.params.autoPollEnabled !== false;
        store.hapticsEnabled = this.state.hapticsEnabled;
        store.autoPollEnabled = this.state.autoPollEnabled;
        this.syncAutoPollTimer();
      }
    },

    setCard(headline, detail, headlineColor = COLORS.CYAN) {
      const compact = this.state.layout && this.state.layout.card.w < 280;
      if (this.state.widgets.headline) {
        this.state.widgets.headline.setProperty(
          prop.TEXT,
          truncateWatchText(headline, compact ? 30 : 44)
        );
        this.state.widgets.headline.setProperty(prop.COLOR, headlineColor);
      }
      if (this.state.widgets.detail) {
        this.state.widgets.detail.setProperty(
          prop.TEXT,
          truncateWatchText(detail, compact ? 40 : 58)
        );
      }
    },

    setDecisionButtonsVisible(hasPending) {
      const showButtons = Boolean(hasPending);
      if (this.state.widgets.confirmBtn) {
        this.state.widgets.confirmBtn.setProperty(prop.VISIBLE, showButtons);
      }
      if (this.state.widgets.cancelBtn) {
        this.state.widgets.cancelBtn.setProperty(prop.VISIBLE, showButtons);
      }
      if (this.state.widgets.noPendingBg) {
        this.state.widgets.noPendingBg.setProperty(prop.VISIBLE, !showButtons);
      }
      if (this.state.widgets.noPendingLabel) {
        this.state.widgets.noPendingLabel.setProperty(prop.VISIBLE, !showButtons);
      }
    },

    setBadge(text, color) {
      const L = this.state.layout;
      if (!this.state.widgets.connBadge) return;
      const merged =
        L && L.mergedHeader && this.state.lastClockText
          ? `${text} • ${this.state.lastClockText}`
          : text;
      this.state.widgets.connBadge.setProperty(prop.TEXT, merged);
      this.state.widgets.connBadge.setProperty(prop.COLOR, color);
    },

    renderStatusData(statusData, overrideHeadline = null, overrideColor = null) {
      const store = getGlobalStore();
      store.lastStatus = statusData;
      store.lastSyncAt = statusData.server_time || null;

      if (statusData.server_time) {
        const hhmm = formatClockTime(statusData.server_time);
        this.state.lastClockText = hhmm;
        if (this.state.widgets.syncClock) {
          this.state.widgets.syncClock.setProperty(prop.TEXT, `Sync ${hhmm}`);
        }
      }

      const active = statusData.active_approval || null;
      const nextId = active ? active.id : null;
      if (this.state.armedConfirm && this.state.armedConfirm.approvalId !== nextId) {
        this.resetConfirmArm();
      }
      this.state.activeApproval = active;
      this.state.activeApprovalId = nextId;
      this.setDecisionButtonsVisible(Boolean(active));

      if (statusData.paused) {
        this.setBadge("● PAUSADO", COLORS.AMBER);
      } else if (active && active.critical) {
        this.setBadge("● CRITICO", COLORS.RED_LIGHT);
      } else if (active) {
        const count = Number(statusData.pending_count || 1);
        this.setBadge(count > 1 ? `● ${count} PEND.` : "● PENDENTE", COLORS.AMBER);
      } else {
        this.setBadge("● ONLINE", COLORS.GREEN_LIGHT);
      }

      if (overrideHeadline) {
        const sub = active
          ? `Proximo: ${active.title}`
          : statusData.paused
          ? "Bridge em pausa"
          : "Aguardando solicitacoes";
        this.setCard(overrideHeadline, sub, overrideColor || COLORS.GREEN_LIGHT);
        return;
      }

      if (active) {
        const ttl = formatRemainingTime(active.remaining_seconds);
        const titlePrefix = active.critical ? "[!] " : "";
        const detail = active.detail ? `${active.detail} (${ttl})` : `Expira em ${ttl}`;
        this.setCard(
          `${titlePrefix}${active.title}`,
          detail,
          active.critical ? COLORS.RED_LIGHT : COLORS.AMBER
        );
        return;
      }

      const subText = statusData.paused ? "Bridge em pausa" : "Aguardando solicitacoes";
      this.setCard(
        statusData.message || "Antigravity pronto",
        subText,
        statusData.paused ? COLORS.AMBER : COLORS.CYAN
      );
    },

    fetchStatus(withHaptic = false, silent = false) {
      if (this.state.busy) return;
      this.state.busy = true;
      if (!silent) {
        this.setCard("Sincronizando...", "Consultando Bridge no PC", COLORS.CYAN);
      }

      const previousApprovalId = this.state.activeApprovalId;

      this.request({ method: RPC_METHODS.GET_STATUS })
        .then((res) => {
          this.state.busy = false;
          if (res && res.config) {
            const store = getGlobalStore();
            const prevAutoPoll = this.state.autoPollEnabled;
            this.state.hapticsEnabled = res.config.hapticsEnabled !== false;
            this.state.autoPollEnabled = res.config.autoPollEnabled !== false;
            store.hapticsEnabled = this.state.hapticsEnabled;
            store.autoPollEnabled = this.state.autoPollEnabled;
            if (prevAutoPoll !== this.state.autoPollEnabled) {
              this.syncAutoPollTimer();
            }
          }
          if (res && res.ok && res.data) {
            const hasNewApproval = shouldNotifyNewApproval(previousApprovalId, res.data);
            this.renderStatusData(res.data);
            if (hasNewApproval) {
              playHaptic("confirm", this.state.hapticsEnabled);
            } else if (withHaptic) {
              playHaptic("sync", this.state.hapticsEnabled);
            }
          } else {
            this.setBadge("● OFFLINE", COLORS.RED_LIGHT);
            if (!silent) {
              this.setCard(
                "Sem conexao",
                (res && res.message) || "Verifique IP no App Zepp",
                COLORS.RED_LIGHT
              );
              playHaptic("error", this.state.hapticsEnabled);
            }
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setBadge("● OFFLINE", COLORS.RED_LIGHT);
          if (!silent) {
            this.setCard("Erro Bluetooth", "Abra o app Zepp no celular", COLORS.RED_LIGHT);
            playHaptic("error", this.state.hapticsEnabled);
          }
        });
    },

    sendCommand(action) {
      if (this.state.busy) return;
      if (
        (action === ACTIONS.CONFIRM || action === ACTIONS.CANCEL) &&
        !this.state.activeApprovalId
      ) {
        return;
      }

      // Protecao contra toque acidental: acoes criticas exigem 2 toques em ate 4s
      if (action === ACTIONS.CONFIRM && this.state.activeApproval && this.state.activeApproval.critical) {
        const check = evaluateCriticalConfirmTap(
          this.state.activeApproval,
          this.state.armedConfirm,
          Date.now()
        );
        if (!check.shouldSend) {
          this.state.armedConfirm = check.armedState;
          if (this.state.widgets.confirmBtn) {
            this.state.widgets.confirmBtn.setProperty(prop.MORE, {
              text: "Confirmar?",
              normal_color: COLORS.AMBER_DARK,
              press_color: COLORS.AMBER_PRESS,
            });
          }
          this.setCard(
            `[!] ${this.state.activeApproval.title}`,
            "Critico: toque novamente (4s)",
            COLORS.AMBER
          );
          playHaptic("tap", this.state.hapticsEnabled);
          if (this.state.armResetTimer !== null) {
            clearTimeout(this.state.armResetTimer);
          }
          this.state.armResetTimer = setTimeout(() => {
            this.resetConfirmArm();
            const store = getGlobalStore();
            if (store.lastStatus) {
              this.renderStatusData(store.lastStatus);
            }
          }, CRITICAL_CONFIRM_WINDOW_MS);
          return;
        }
      }

      this.resetConfirmArm();
      this.state.busy = true;
      const sendingLabel = action === ACTIONS.CONFIRM ? "Confirmando..." : "Cancelando...";
      this.setCard(sendingLabel, "Enviando para o Bridge...", COLORS.CYAN);

      const params = { action };
      if (this.state.activeApprovalId) {
        params.approvalId = this.state.activeApprovalId;
      }

      this.request({ method: RPC_METHODS.SEND_COMMAND, params })
        .then((res) => {
          this.state.busy = false;
          if (res && res.ok) {
            const color = action === ACTIONS.CONFIRM ? COLORS.GREEN_LIGHT : COLORS.AMBER;
            playHaptic(
              action === ACTIONS.CONFIRM ? "confirm" : "cancel",
              this.state.hapticsEnabled
            );
            if (res.refreshedStatus) {
              this.renderStatusData(res.refreshedStatus, res.message, color);
            } else {
              this.setCard(res.message || "Comando enviado", "Sincronizado com PC", color);
            }
          } else {
            this.setBadge("● ERRO", COLORS.RED_LIGHT);
            this.setCard(
              "Falha ao enviar",
              (res && res.message) || "Tente novamente",
              COLORS.RED_LIGHT
            );
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          this.setBadge("● OFFLINE", COLORS.RED_LIGHT);
          this.setCard("Erro Bluetooth", "Verifique conexao com o celular", COLORS.RED_LIGHT);
          playHaptic("error", this.state.hapticsEnabled);
        });
    },

    onDestroy() {
      this.resetConfirmArm();
      this.stopAutoPollTimer();
      stopHaptics();
      try {
        resetDropWristScreenOff();
      } catch (_err) {
        // Ignora em firmwares sem suporte
      }
    },
  })
);
