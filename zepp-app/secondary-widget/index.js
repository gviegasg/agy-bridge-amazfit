import { createWidget, widget, align, text_style, event } from "@zos/ui";
import { launchApp, push } from "@zos/router";
import { APP_ID, APP_NAME, APP_VERSION } from "../shared/protocol.js";
import { getWidgetLayout } from "../utils/device.js";

function openMainApp(url = "page/index") {
  try {
    push({ url });
  } catch (_err) {
    try {
      launchApp({
        appId: APP_ID,
        url,
        native: false,
      });
    } catch (err2) {
      console.log("Falha ao abrir AGY Bridge pelo widget:", err2);
    }
  }
}

SecondaryWidget({
  state: {
    layout: null,
  },

  onInit() {
    this.state.layout = getWidgetLayout();
  },

  build() {
    const L = this.state.layout || getWidgetLayout();
    this.state.layout = L;

    createWidget(widget.TEXT, {
      ...L.title,
      color: 0x94a3b8,
      text_size: L.fonts.title,
      align_h: align.CENTER_H,
      align_v: align.CENTER_V,
      text_style: text_style.ELLIPSIS,
      text: `${APP_NAME} v${APP_VERSION}`,
    });

    const card = createWidget(widget.FILL_RECT, {
      ...L.card,
      radius: L.radius,
      color: 0x111827,
    });

    const badge = createWidget(widget.TEXT, {
      ...L.badgeText,
      color: 0x38bdf8,
      text_size: L.fonts.badge,
      align_h: align.CENTER_H,
      align_v: align.CENTER_V,
      text_style: text_style.ELLIPSIS,
      text: "● Acesso Rapido",
    });

    const sub = createWidget(widget.TEXT, {
      ...L.subText,
      color: 0xcbd5e1,
      text_size: L.fonts.sub,
      align_h: align.CENTER_H,
      align_v: align.CENTER_V,
      text_style: text_style.WRAP,
      text: "Toque para ver status ao vivo",
    });

    [card, badge, sub].forEach((el) => {
      if (el && typeof el.addEventListener === "function") {
        el.addEventListener(event.CLICK_UP, () => openMainApp("page/index"));
      }
    });

    createWidget(widget.BUTTON, {
      ...L.openBtn,
      radius: Math.max(12, L.radius - 2),
      normal_color: 0x2563eb,
      press_color: 0x1d4ed8,
      color: 0xf8fafc,
      text_size: L.fonts.primaryBtn,
      text: "Abrir Status",
      click_func: () => openMainApp("page/index"),
    });

    createWidget(widget.BUTTON, {
      ...L.actionsBtn,
      radius: Math.max(10, L.radius - 4),
      normal_color: 0x1e293b,
      press_color: 0x334155,
      color: 0xe2e8f0,
      text_size: L.fonts.secondaryBtn,
      text: "Acoes Rapidas",
      click_func: () => openMainApp("page/actions"),
    });
  },

  onResume() {},
  onPause() {},
  onDestroy() {},
});
