import { getLanguage } from "@zos/settings";
import { resolveLangFromZeppCode, translate } from "../shared/i18n.js";

let cachedLang = null;

export function getDeviceLang() {
  if (cachedLang) {
    return cachedLang;
  }
  try {
    cachedLang = resolveLangFromZeppCode(getLanguage());
  } catch (_err) {
    cachedLang = "en";
  }
  return cachedLang;
}

export function t(key, vars = null) {
  return translate(getDeviceLang(), key, vars);
}
