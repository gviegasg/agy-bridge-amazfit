import { getDeviceInfo, SCREEN_SHAPE_ROUND, SCREEN_SHAPE_SQUARE } from "@zos/device";
import {
  SHAPE_ROUND,
  SHAPE_SQUARE,
  computeAboutLayout,
  computeActionsLayout,
  computeHistoryLayout,
  computeHomeLayout,
  computeWidgetLayout,
  normalizeDeviceProfile,
} from "../shared/layout.js";

let cachedProfile = null;

export function getWatchProfile() {
  if (cachedProfile) {
    return cachedProfile;
  }
  try {
    const info = getDeviceInfo() || {};
    const isRound =
      info.screenShape === SCREEN_SHAPE_ROUND ||
      (info.screenShape !== SCREEN_SHAPE_SQUARE && info.width === info.height);
    cachedProfile = normalizeDeviceProfile({
      width: info.width,
      height: info.height,
      screenShape: isRound ? SHAPE_ROUND : SHAPE_SQUARE,
      isRound,
      deviceName: info.deviceName || "",
    });
  } catch (_err) {
    cachedProfile = normalizeDeviceProfile({
      width: 390,
      height: 450,
      screenShape: SHAPE_SQUARE,
      isRound: false,
      deviceName: "Amazfit GTS 4",
    });
  }
  return cachedProfile;
}

export function getHomeLayout() {
  return computeHomeLayout(getWatchProfile());
}

export function getActionsLayout() {
  return computeActionsLayout(getWatchProfile());
}

export function getHistoryLayout() {
  return computeHistoryLayout(getWatchProfile());
}

export function getAboutLayout() {
  return computeAboutLayout(getWatchProfile());
}

export function getWidgetLayout() {
  return computeWidgetLayout(getWatchProfile());
}
