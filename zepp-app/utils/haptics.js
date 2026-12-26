import {
  Vibrator,
  VIBRATOR_SCENE_SHORT_LIGHT,
  VIBRATOR_SCENE_SHORT_MIDDLE,
} from "@zos/sensor";

let vibratorInstance = null;

function getVibrator() {
  if (!vibratorInstance) {
    try {
      vibratorInstance = new Vibrator();
    } catch (_err) {
      vibratorInstance = null;
    }
  }
  return vibratorInstance;
}

export function playHaptic(kind = "sync", enabled = true) {
  if (!enabled) return;
  const vib = getVibrator();
  if (!vib) return;

  try {
    vib.stop();
    // 1 unico pulso curto leve (VIBRATOR_SCENE_SHORT_LIGHT, 20ms) — intensidade minima
    // suportada pelo motor haptico do GTS 4 (mais suave que SHORT_MIDDLE).
    const sceneMap = {
      tap: VIBRATOR_SCENE_SHORT_LIGHT,
      sync: VIBRATOR_SCENE_SHORT_LIGHT,
      confirm: VIBRATOR_SCENE_SHORT_LIGHT,
      cancel: VIBRATOR_SCENE_SHORT_LIGHT,
      error: VIBRATOR_SCENE_SHORT_MIDDLE,
    };
    const mode = sceneMap[kind] !== undefined ? sceneMap[kind] : VIBRATOR_SCENE_SHORT_LIGHT;
    vib.start({ mode });
  } catch (err) {
    console.log("Falha no motor haptico:", err);
  }
}

export function stopHaptics() {
  const vib = getVibrator();
  if (!vib) return;
  try {
    vib.stop();
  } catch (_err) {
    // Ignora erro de encerramento
  }
}
