import { BasePage } from "@zeppos/zml/base-page";
import { createWidget, widget, align, text_style, prop } from "@zos/ui";
import { back } from "@zos/router";
import { RPC_METHODS, formatClockTime, truncateWatchText } from "../shared/protocol.js";
import { getHistoryLayout } from "../utils/device.js";
import { playHaptic, stopHaptics } from "../utils/haptics.js";
import { getDeviceLang, t } from "../utils/i18n.js";

function getHapticsEnabled() {
  try {
    const app = getApp();
    const store = (app && app._options && app._options.globalData) || (app && app.globalData);
    return !store || store.hapticsEnabled !== false;
  } catch (_err) {
    return true;
  }
}

Page(
  BasePage({
    state: {
      busy: false,
      hapticsEnabled: true,
      layout: null,
      statusLabel: null,
      rows: [],
    },

    onInit() {
      this.state.hapticsEnabled = getHapticsEnabled();
      this.state.layout = getHistoryLayout();
    },

    build() {
      const L = this.state.layout || getHistoryLayout();
      this.state.layout = L;
      const isRound = L.profile.isRound;

      createWidget(widget.TEXT, {
        ...L.title,
        color: 0xf8fafc,
        text_size: L.fonts.title,
        align_h: isRound ? align.CENTER_H : align.LEFT,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("history"),
      });

      this.state.statusLabel = createWidget(widget.TEXT, {
        ...L.statusLabel,
        color: 0x38bdf8,
        text_size: L.fonts.status,
        align_h: isRound ? align.CENTER_H : align.RIGHT,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("loading"),
      });

      this.state.rows = L.rows.map((slot, i) => {
        const card = createWidget(widget.FILL_RECT, {
          ...slot.card,
          radius: L.radius,
          color: 0x111827,
        });
        const bar = createWidget(widget.FILL_RECT, {
          ...slot.bar,
          radius: 3,
          color: 0x334155,
        });
        const title = createWidget(widget.TEXT, {
          ...slot.title,
          color: 0xf8fafc,
          text_size: L.fonts.rowTitle,
          align_h: align.LEFT,
          align_v: align.CENTER_V,
          text_style: text_style.ELLIPSIS,
          text: i === 0 ? t("loading") : "",
        });
        const meta = createWidget(widget.TEXT, {
          ...slot.meta,
          color: 0x94a3b8,
          text_size: L.fonts.rowMeta,
          align_h: align.LEFT,
          align_v: align.CENTER_V,
          text_style: text_style.ELLIPSIS,
          text: "",
        });
        return { card, bar, title, meta };
      });

      const refreshText = L.refreshBtn.w < 118 ? "Sync" : t("refresh");

      createWidget(widget.BUTTON, {
        ...L.refreshBtn,
        radius: L.radius,
        normal_color: 0x2563eb,
        press_color: 0x1d4ed8,
        color: 0xf8fafc,
        text_size: L.fonts.btn,
        text: refreshText,
        click_func: () => this.loadHistory(true),
      });

      createWidget(widget.BUTTON, {
        ...L.backBtn,
        radius: L.radius,
        normal_color: 0x1e293b,
        press_color: 0x334155,
        color: 0xe2e8f0,
        text_size: L.fonts.btn,
        text: t("back"),
        click_func: () => back(),
      });

      this.loadHistory(false);
    },

    renderItems(items) {
      const L = this.state.layout;
      const maxRows = this.state.rows.length;
      const compact = L && L.profile.width <= 360;

      if (!items.length) {
        for (let i = 0; i < maxRows; i += 1) {
          const row = this.state.rows[i];
          row.bar.setProperty(prop.COLOR, 0x334155);
          row.title.setProperty(prop.TEXT, i === 0 ? t("no_events") : "");
          row.meta.setProperty(prop.TEXT, i === 0 ? t("history_placeholder") : "");
        }
        return;
      }

      for (let i = 0; i < maxRows; i += 1) {
        const row = this.state.rows[i];
        const item = items[i];
        if (!item) {
          row.bar.setProperty(prop.COLOR, 0x1e293b);
          row.title.setProperty(prop.TEXT, "");
          row.meta.setProperty(prop.TEXT, "");
          continue;
        }
        row.bar.setProperty(prop.COLOR, item.ok !== false ? 0x22c55e : 0xef4444);
        row.title.setProperty(
          prop.TEXT,
          truncateWatchText(item.message || item.action, compact ? 22 : 28)
        );
        const clock = formatClockTime(item.timestamp);
        row.meta.setProperty(
          prop.TEXT,
          truncateWatchText(
            `${clock} • ${item.action || "cmd"} (${item.source || "pc"})`,
            compact ? 26 : 34
          )
        );
      }
    },

    loadHistory(withHaptic = false) {
      if (this.state.busy) return;
      this.state.busy = true;
      const limit = this.state.rows.length || 3;
      if (this.state.statusLabel) {
        this.state.statusLabel.setProperty(prop.TEXT, t("loading"));
      }

      this.request({
        method: RPC_METHODS.GET_HISTORY,
        params: { limit, lang: getDeviceLang() },
      })
        .then((res) => {
          this.state.busy = false;
          if (res && res.ok && res.data && Array.isArray(res.data.items)) {
            this.renderItems(res.data.items);
            if (this.state.statusLabel) {
              this.state.statusLabel.setProperty(
                prop.TEXT,
                res.data.items.length ? t("events_count", { n: res.data.items.length }) : t("empty")
              );
            }
            if (withHaptic) {
              playHaptic("sync", this.state.hapticsEnabled);
            }
          } else {
            if (this.state.statusLabel) {
              this.state.statusLabel.setProperty(prop.TEXT, t("offline"));
            }
            this.renderItems([
              {
                ok: false,
                action: "error",
                source: "net",
                message: (res && res.message) || t("load_failed"),
                timestamp: "",
              },
            ]);
            playHaptic("error", this.state.hapticsEnabled);
          }
        })
        .catch(() => {
          this.state.busy = false;
          if (this.state.statusLabel) {
            this.state.statusLabel.setProperty(prop.TEXT, t("bt_short"));
          }
          playHaptic("error", this.state.hapticsEnabled);
        });
    },

    onDestroy() {
      stopHaptics();
    },
  })
);
