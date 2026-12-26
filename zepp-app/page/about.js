import { BasePage } from "@zeppos/zml/base-page";
import { createWidget, widget, align, text_style } from "@zos/ui";
import { back } from "@zos/router";
import { APP_DEVELOPER, APP_NAME, APP_VERSION } from "../shared/protocol.js";
import { getAboutLayout } from "../utils/device.js";
import { t } from "../utils/i18n.js";

Page(
  BasePage({
    state: {
      layout: null,
    },

    onInit() {
      this.state.layout = getAboutLayout();
    },

    build() {
      const L = this.state.layout || getAboutLayout();
      this.state.layout = L;

      createWidget(widget.TEXT, {
        ...L.title,
        color: 0xf8fafc,
        text_size: L.fonts.title,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("about"),
      });

      createWidget(widget.FILL_RECT, {
        ...L.card,
        radius: L.radius,
        color: 0x111827,
      });

      createWidget(widget.TEXT, {
        ...L.appName,
        color: 0x38bdf8,
        text_size: L.fonts.appName,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: APP_NAME,
      });

      createWidget(widget.TEXT, {
        ...L.version,
        color: 0x4ade80,
        text_size: L.fonts.version,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("version_label", { ver: APP_VERSION }),
      });

      createWidget(widget.TEXT, {
        ...L.devLabel,
        color: 0x94a3b8,
        text_size: L.fonts.label,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.ELLIPSIS,
        text: t("developed_by"),
      });

      createWidget(widget.TEXT, {
        ...L.devValue,
        color: 0xf8fafc,
        text_size: L.fonts.value,
        align_h: align.CENTER_H,
        align_v: align.CENTER_V,
        text_style: text_style.WRAP,
        text: APP_DEVELOPER,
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
  })
);
