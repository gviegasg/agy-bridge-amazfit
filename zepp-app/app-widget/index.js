import {
  createWidget,
  widget,
  align,
  text_style,
  event,
  setAppWidgetSize,
  getAppWidgetSize,
} from "@zos/ui";
import { launchApp, push } from "@zos/router";
import { APP_ID, APP_NAME, APP_VERSION } from "../shared/protocol.js";
import { getWatchProfile } from "../utils/device.js";
import { t } from "../utils/i18n.js";

function openMainApp(url = "page/index") {
  try {
    launchApp({
      appId: APP_ID,
      url,
      native: false,
    });
  } catch (_err) {
    try {
      push({ url });
    } catch (err2) {
      console.log("AppWidget launch error:", err2);
    }
  }
}

AppWidget({
  state: {},

  onInit() {},

  onDataRestore() {},

  build() {
    const profile = getWatchProfile();
    const targetH = Math.round(profile.height * 0.42);
    try {
      setAppWidgetSize({ h: targetH });
    } catch (_err) {
      // Fallback to firmware default height
    }

    let size;
    try {
      size = getAppWidgetSize();
    } catch (_err) {
      size = null;
    }

    const W = (size && size.w) || Math.round(profile.width * 0.88);
    const H = (size && size.h) || targetH;
    const radius = (size && size.radius) || 24;
    const padX = Math.max(14, Math.round(W * 0.05));
    const padY = Math.max(12, Math.round(H * 0.08));
    const innerW = W - padX * 2;
    const titleH = Math.round(H * 0.22);
    const subH = Math.round(H * 0.22);
    const btnGap = 10;
    const btnH = Math.max(42, H - padY * 2 - titleH - subH - 12);
    const btnY = H - padY - btnH;
    const leftBtnW = Math.floor((innerW - btnGap) * 0.58);
    const rightBtnW = innerW - btnGap - leftBtnW;

    const bg = createWidget(widget.FILL_RECT, {
      x: 0,
      y: 0,
      w: W,
      h: H,
      radius,
      color: 0x111827,
    });

    const title = createWidget(widget.TEXT, {
      x: padX,
      y: padY,
      w: innerW,
      h: titleH,
      color: 0x38bdf8,
      text_size: Math.max(18, Math.round(W * 0.072)),
      align_h: align.LEFT,
      align_v: align.CENTER_V,
      text_style: text_style.ELLIPSIS,
      text: `● ${APP_NAME} v${APP_VERSION}`,
    });

    const sub = createWidget(widget.TEXT, {
      x: padX,
      y: padY + titleH + 2,
      w: innerW,
      h: subH,
      color: 0xcbd5e1,
      text_size: Math.max(15, Math.round(W * 0.052)),
      align_h: align.LEFT,
      align_v: align.CENTER_V,
      text_style: text_style.ELLIPSIS,
      text: t("widget_card_sub"),
    });

    [bg, title, sub].forEach((el) => {
      if (el && typeof el.addEventListener === "function") {
        el.addEventListener(event.CLICK_UP, () => openMainApp("page/index"));
      }
    });

    createWidget(widget.BUTTON, {
      x: padX,
      y: btnY,
      w: leftBtnW,
      h: btnH,
      radius: Math.max(12, Math.round(btnH * 0.34)),
      normal_color: 0x2563eb,
      press_color: 0x1d4ed8,
      color: 0xf8fafc,
      text_size: Math.max(17, Math.round(W * 0.056)),
      text: t("widget_open_status"),
      click_func: () => openMainApp("page/index"),
    });

    createWidget(widget.BUTTON, {
      x: padX + leftBtnW + btnGap,
      y: btnY,
      w: rightBtnW,
      h: btnH,
      radius: Math.max(12, Math.round(btnH * 0.34)),
      normal_color: 0x1e293b,
      press_color: 0x334155,
      color: 0xe2e8f0,
      text_size: Math.max(17, Math.round(W * 0.056)),
      text: t("actions"),
      click_func: () => openMainApp("page/actions"),
    });
  },

  onResume() {},
  onPause() {},
  onDestroy() {},
});
