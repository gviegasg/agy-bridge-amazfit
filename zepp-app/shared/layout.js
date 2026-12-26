/**
 * Motor de layout responsivo puro (sem imports especificos do Zepp OS)
 * para telas quadradas (390x450, 320x380) e redondas (360x360 ate 480x480).
 *
 * Em telas redondas, toda faixa horizontal e restringida a corda geometrica
 * segura do circulo inscrito, garantindo que nenhum botao ou card sofra corte
 * pela moldura circular.
 */

export const SHAPE_SQUARE = 0;
export const SHAPE_ROUND = 1;

export function normalizeDeviceProfile(raw = {}) {
  const width = Math.max(240, Math.round(Number(raw.width) || 390));
  const height = Math.max(240, Math.round(Number(raw.height) || 450));
  const isRound =
    typeof raw.isRound === "boolean"
      ? raw.isRound
      : raw.screenShape === SHAPE_ROUND || (raw.screenShape !== SHAPE_SQUARE && width === height);
  return {
    width,
    height,
    isRound,
    screenShape: isRound ? SHAPE_ROUND : SHAPE_SQUARE,
    deviceName: String(raw.deviceName || (isRound ? `Round ${width}x${height}` : `Square ${width}x${height}`)),
  };
}

export function scaleFont(baseSize, minSide, refSide = 390, minFont = 14) {
  return Math.max(minFont, Math.round((baseSize * minSide) / refSide));
}

export function safeBand(profile, y, h, extraHorizontalInset = 0) {
  const { width, height, isRound } = profile;
  const yi = Math.round(y);
  const hi = Math.max(16, Math.round(h));

  if (!isRound) {
    const baseMargin = Math.round(width * 0.052);
    const cornerBoost = yi < height * 0.08 || yi + hi > height * 0.9 ? Math.round(width * 0.016) : 0;
    const mx = baseMargin + cornerBoost + Math.round(extraHorizontalInset);
    return {
      x: mx,
      y: yi,
      w: Math.max(40, width - 2 * mx),
      h: hi,
    };
  }

  const diameter = Math.min(width, height);
  const radius = diameter / 2;
  const pad = Math.max(8, Math.round(diameter * 0.032));
  const effRadius = radius - pad;
  const dy = Math.max(Math.abs(yi - radius), Math.abs(yi + hi - radius));
  const halfW = Math.floor(Math.sqrt(Math.max(0, effRadius * effRadius - dy * dy))) - Math.round(extraHorizontalInset);
  const safeHalf = Math.max(20, halfW);
  const left = Math.ceil(radius - safeHalf);
  const right = Math.floor(radius + safeHalf);
  return {
    x: left,
    y: yi,
    w: Math.max(40, right - left),
    h: hi,
  };
}

export function splitRow(band, gap) {
  const g = Math.max(6, Math.round(gap));
  const itemW = Math.floor((band.w - g) / 2);
  return {
    left: { x: band.x, y: band.y, w: itemW, h: band.h },
    right: { x: band.x + band.w - itemW, y: band.y, w: itemW, h: band.h },
  };
}

export function computeHomeLayout(rawDevice) {
  const p = normalizeDeviceProfile(rawDevice);
  const { width: W, height: H, isRound } = p;
  const minSide = Math.min(W, H);
  const gap = Math.round(minSide * 0.03);

  if (isRound) {
    const D = minSide;
    const topBand = safeBand(p, D * 0.072, D * 0.074);
    const card = safeBand(p, D * 0.166, D * 0.252);
    const cardPadX = Math.max(10, Math.round(D * 0.028));
    const cardPadY = Math.max(6, Math.round(D * 0.018));
    const headlineH = Math.round((card.h - cardPadY * 2) * 0.52);
    const detailH = card.h - cardPadY * 2 - headlineH;

    const decisionBand = safeBand(p, D * 0.438, D * 0.148);
    const { left: confirmBtn, right: cancelBtn } = splitRow(decisionBand, gap);
    const refreshBtn = safeBand(p, D * 0.606, D * 0.122);
    const navBand = safeBand(p, D * 0.748, D * 0.114);
    const { left: actionsBtn, right: historyBtn } = splitRow(navBand, Math.max(8, Math.round(gap * 0.85)));

    return {
      profile: p,
      mergedHeader: true,
      radius: {
        card: Math.round(D * 0.044),
        primary: Math.round(D * 0.038),
        nav: Math.round(D * 0.032),
      },
      fonts: {
        header: scaleFont(17, D, 466, 14),
        headline: scaleFont(23, D, 466, 17),
        detail: scaleFont(17, D, 466, 14),
        primaryBtn: scaleFont(22, D, 466, 16),
        secondaryBtn: scaleFont(20, D, 466, 15),
        navBtn: scaleFont(18, D, 466, 14),
      },
      connBadge: topBand,
      syncClock: null,
      card,
      headline: {
        x: card.x + cardPadX,
        y: card.y + cardPadY,
        w: card.w - cardPadX * 2,
        h: headlineH,
      },
      detail: {
        x: card.x + cardPadX,
        y: card.y + cardPadY + headlineH,
        w: card.w - cardPadX * 2,
        h: detailH,
      },
      confirmBtn,
      cancelBtn,
      decisionBand,
      refreshBtn,
      actionsBtn,
      historyBtn,
    };
  }

  // Quadrado (390x450, 320x380, etc.)
  const topBand = safeBand(p, H * 0.036, H * 0.068);
  const badgeW = Math.round(topBand.w * 0.56);
  const clockW = topBand.w - badgeW - 6;

  const card = safeBand(p, H * 0.122, H * 0.28);
  const cardPadX = Math.max(10, Math.round(W * 0.035));
  const cardPadY = Math.max(6, Math.round(H * 0.02));
  const headlineH = Math.round((card.h - cardPadY * 2) * 0.52);
  const detailH = card.h - cardPadY * 2 - headlineH;

  const decisionBand = safeBand(p, H * 0.432, H * 0.158);
  const { left: confirmBtn, right: cancelBtn } = splitRow(decisionBand, gap);
  const refreshBtn = safeBand(p, H * 0.618, H * 0.138);
  const navBand = safeBand(p, H * 0.786, H * 0.128);
  const { left: actionsBtn, right: historyBtn } = splitRow(navBand, gap);

  return {
    profile: p,
    mergedHeader: false,
    radius: {
      card: Math.round(W * 0.05),
      primary: Math.round(W * 0.046),
      nav: Math.round(W * 0.04),
    },
    fonts: {
      header: scaleFont(19, W, 390, 15),
      headline: scaleFont(24, W, 390, 18),
      detail: scaleFont(18, W, 390, 14),
      primaryBtn: scaleFont(23, W, 390, 17),
      secondaryBtn: scaleFont(22, W, 390, 16),
      navBtn: scaleFont(20, W, 390, 15),
    },
    connBadge: { x: topBand.x, y: topBand.y, w: badgeW, h: topBand.h },
    syncClock: { x: topBand.x + topBand.w - clockW, y: topBand.y, w: clockW, h: topBand.h },
    card,
    headline: {
      x: card.x + cardPadX,
      y: card.y + cardPadY,
      w: card.w - cardPadX * 2,
      h: headlineH,
    },
    detail: {
      x: card.x + cardPadX,
      y: card.y + cardPadY + headlineH,
      w: card.w - cardPadX * 2,
      h: detailH,
    },
    confirmBtn,
    cancelBtn,
    decisionBand,
    refreshBtn,
    actionsBtn,
    historyBtn,
  };
}

export function computeActionsLayout(rawDevice) {
  const p = normalizeDeviceProfile(rawDevice);
  const { width: W, height: H, isRound } = p;

  if (isRound) {
    const D = Math.min(W, H);
    const title = safeBand(p, D * 0.068, D * 0.076);
    const feedbackCard = safeBand(p, D * 0.16, D * 0.142);
    const padX = Math.max(10, Math.round(D * 0.025));
    const pingBtn = safeBand(p, D * 0.324, D * 0.122);
    const pauseBtn = safeBand(p, D * 0.466, D * 0.122);
    const agyBtn = safeBand(p, D * 0.608, D * 0.122);
    const bottomBand = safeBand(p, D * 0.752, D * 0.112);
    const { left: aboutBtn, right: backBtn } = splitRow(bottomBand, Math.max(8, Math.round(D * 0.024)));

    return {
      profile: p,
      radius: Math.round(D * 0.036),
      fonts: {
        title: scaleFont(22, D, 466, 16),
        feedback: scaleFont(19, D, 466, 14),
        btn: scaleFont(21, D, 466, 15),
        back: scaleFont(18, D, 466, 14),
      },
      title,
      feedbackCard,
      feedbackText: {
        x: feedbackCard.x + padX,
        y: feedbackCard.y + 4,
        w: feedbackCard.w - padX * 2,
        h: feedbackCard.h - 8,
      },
      pingBtn,
      pauseBtn,
      agyBtn,
      aboutBtn,
      backBtn,
    };
  }

  const title = safeBand(p, H * 0.036, H * 0.074);
  const feedbackCard = safeBand(p, H * 0.128, H * 0.158);
  const padX = Math.max(10, Math.round(W * 0.03));
  const pingBtn = safeBand(p, H * 0.316, H * 0.136);
  const pauseBtn = safeBand(p, H * 0.478, H * 0.136);
  const agyBtn = safeBand(p, H * 0.64, H * 0.136);
  const bottomBand = safeBand(p, H * 0.812, H * 0.116);
  const { left: aboutBtn, right: backBtn } = splitRow(bottomBand, Math.round(W * 0.032));

  return {
    profile: p,
    radius: Math.round(W * 0.042),
    fonts: {
      title: scaleFont(24, W, 390, 18),
      feedback: scaleFont(20, W, 390, 15),
      btn: scaleFont(22, W, 390, 16),
      back: scaleFont(20, W, 390, 15),
    },
    title,
    feedbackCard,
    feedbackText: {
      x: feedbackCard.x + padX,
      y: feedbackCard.y + 4,
      w: feedbackCard.w - padX * 2,
      h: feedbackCard.h - 8,
    },
    pingBtn,
    pauseBtn,
    agyBtn,
    aboutBtn,
    backBtn,
  };
}

export function computeAboutLayout(rawDevice) {
  const p = normalizeDeviceProfile(rawDevice);
  const { width: W, height: H, isRound } = p;

  if (isRound) {
    const D = Math.min(W, H);
    const title = safeBand(p, D * 0.078, D * 0.082);
    const card = safeBand(p, D * 0.19, D * 0.50);
    const padX = Math.max(12, Math.round(D * 0.032));
    const padY = Math.max(10, Math.round(D * 0.024));
    const innerW = card.w - padX * 2;
    const innerH = card.h - padY * 2;
    const appNameH = Math.round(innerH * 0.24);
    const versionH = Math.round(innerH * 0.22);
    const devLabelH = Math.round(innerH * 0.20);
    const devValueH = innerH - appNameH - versionH - devLabelH;
    const backBtn = safeBand(p, D * 0.74, D * 0.122);

    return {
      profile: p,
      radius: Math.round(D * 0.044),
      fonts: {
        title: scaleFont(24, D, 466, 17),
        appName: scaleFont(28, D, 466, 20),
        version: scaleFont(22, D, 466, 16),
        label: scaleFont(17, D, 466, 13),
        value: scaleFont(20, D, 466, 15),
        back: scaleFont(20, D, 466, 15),
      },
      title,
      card,
      appName: { x: card.x + padX, y: card.y + padY, w: innerW, h: appNameH },
      version: { x: card.x + padX, y: card.y + padY + appNameH, w: innerW, h: versionH },
      devLabel: { x: card.x + padX, y: card.y + padY + appNameH + versionH, w: innerW, h: devLabelH },
      devValue: {
        x: card.x + padX,
        y: card.y + padY + appNameH + versionH + devLabelH,
        w: innerW,
        h: devValueH,
      },
      backBtn,
    };
  }

  const title = safeBand(p, H * 0.048, H * 0.082);
  const card = safeBand(p, H * 0.16, H * 0.56);
  const padX = Math.max(12, Math.round(W * 0.04));
  const padY = Math.max(12, Math.round(H * 0.028));
  const innerW = card.w - padX * 2;
  const innerH = card.h - padY * 2;
  const appNameH = Math.round(innerH * 0.24);
  const versionH = Math.round(innerH * 0.22);
  const devLabelH = Math.round(innerH * 0.20);
  const devValueH = innerH - appNameH - versionH - devLabelH;
  const backW = Math.round(W * 0.62);
  const backBtn = {
    x: Math.round((W - backW) / 2),
    y: Math.round(H * 0.77),
    w: backW,
    h: Math.round(H * 0.128),
  };

  return {
    profile: p,
    radius: Math.round(W * 0.05),
    fonts: {
      title: scaleFont(26, W, 390, 19),
      appName: scaleFont(30, W, 390, 22),
      version: scaleFont(22, W, 390, 16),
      label: scaleFont(18, W, 390, 14),
      value: scaleFont(22, W, 390, 16),
      back: scaleFont(21, W, 390, 15),
    },
    title,
    card,
    appName: { x: card.x + padX, y: card.y + padY, w: innerW, h: appNameH },
    version: { x: card.x + padX, y: card.y + padY + appNameH, w: innerW, h: versionH },
    devLabel: { x: card.x + padX, y: card.y + padY + appNameH + versionH, w: innerW, h: devLabelH },
    devValue: {
      x: card.x + padX,
      y: card.y + padY + appNameH + versionH + devLabelH,
      w: innerW,
      h: devValueH,
    },
    backBtn,
  };
}

export function computeWidgetLayout(rawDevice) {
  const p = normalizeDeviceProfile(rawDevice);
  const { width: W, height: H, isRound } = p;

  if (isRound) {
    const D = Math.min(W, H);
    const title = safeBand(p, D * 0.11, D * 0.09);
    const card = safeBand(p, D * 0.225, D * 0.285);
    const padX = Math.max(12, Math.round(D * 0.032));
    const padY = Math.max(8, Math.round(D * 0.024));
    const innerW = card.w - padX * 2;
    const innerH = card.h - padY * 2;
    const badgeH = Math.round(innerH * 0.44);
    const openBtn = safeBand(p, D * 0.545, D * 0.145);
    const actionsBtn = safeBand(p, D * 0.715, D * 0.125);

    return {
      profile: p,
      radius: Math.round(D * 0.044),
      fonts: {
        title: scaleFont(24, D, 466, 17),
        badge: scaleFont(26, D, 466, 19),
        sub: scaleFont(18, D, 466, 14),
        primaryBtn: scaleFont(22, D, 466, 16),
        secondaryBtn: scaleFont(19, D, 466, 14),
      },
      title,
      card,
      badgeText: { x: card.x + padX, y: card.y + padY, w: innerW, h: badgeH },
      subText: { x: card.x + padX, y: card.y + padY + badgeH, w: innerW, h: innerH - badgeH },
      openBtn,
      actionsBtn,
    };
  }

  const title = safeBand(p, H * 0.08, H * 0.095);
  const card = safeBand(p, H * 0.21, H * 0.30);
  const padX = Math.max(12, Math.round(W * 0.04));
  const padY = Math.max(10, Math.round(H * 0.026));
  const innerW = card.w - padX * 2;
  const innerH = card.h - padY * 2;
  const badgeH = Math.round(innerH * 0.46);
  const openBtn = safeBand(p, H * 0.555, H * 0.16);
  const actionsBtn = safeBand(p, H * 0.745, H * 0.135);

  return {
    profile: p,
    radius: Math.round(W * 0.05),
    fonts: {
      title: scaleFont(24, W, 390, 18),
      badge: scaleFont(26, W, 390, 20),
      sub: scaleFont(19, W, 390, 14),
      primaryBtn: scaleFont(23, W, 390, 17),
      secondaryBtn: scaleFont(20, W, 390, 15),
    },
    title,
    card,
    badgeText: { x: card.x + padX, y: card.y + padY, w: innerW, h: badgeH },
    subText: { x: card.x + padX, y: card.y + padY + badgeH, w: innerW, h: innerH - badgeH },
    openBtn,
    actionsBtn,
  };
}

export function computeHistoryLayout(rawDevice) {
  const p = normalizeDeviceProfile(rawDevice);
  const { width: W, height: H, isRound } = p;
  const maxRows = !isRound && H >= 430 ? 4 : 3;

  if (isRound) {
    const D = Math.min(W, H);
    const title = safeBand(p, D * 0.066, D * 0.068);
    const statusLabel = safeBand(p, D * 0.136, D * 0.052);
    const startY = D * 0.204;
    const endY = D * 0.734;
    const rowGap = Math.max(6, Math.round(D * 0.018));
    const rowH = Math.floor((endY - startY - rowGap * (maxRows - 1)) / maxRows);

    const rows = [];
    for (let i = 0; i < maxRows; i += 1) {
      const y = Math.round(startY + i * (rowH + rowGap));
      const card = safeBand(p, y, rowH);
      const barW = Math.max(5, Math.round(D * 0.014));
      const padLeft = barW + Math.max(8, Math.round(D * 0.02));
      const titleH = Math.round(rowH * 0.5);
      rows.push({
        card,
        bar: { x: card.x, y: card.y + Math.round(rowH * 0.14), w: barW, h: Math.round(rowH * 0.72) },
        title: { x: card.x + padLeft, y: card.y + 4, w: card.w - padLeft - 10, h: titleH },
        meta: { x: card.x + padLeft, y: card.y + titleH + 2, w: card.w - padLeft - 10, h: rowH - titleH - 6 },
      });
    }

    const bottomBand = safeBand(p, D * 0.754, D * 0.112);
    const { left: refreshBtn, right: backBtn } = splitRow(bottomBand, Math.max(8, Math.round(D * 0.024)));

    return {
      profile: p,
      maxRows,
      radius: Math.round(D * 0.03),
      fonts: {
        title: scaleFont(22, D, 466, 16),
        status: scaleFont(16, D, 466, 13),
        rowTitle: scaleFont(19, D, 466, 14),
        rowMeta: scaleFont(15, D, 466, 12),
        btn: scaleFont(18, D, 466, 14),
      },
      title,
      statusLabel,
      rows,
      refreshBtn,
      backBtn,
    };
  }

  const topBand = safeBand(p, H * 0.034, H * 0.074);
  const titleW = Math.round(topBand.w * 0.56);
  const statusW = topBand.w - titleW - 6;

  const startY = H * 0.126;
  const endY = H * 0.786;
  const rowGap = Math.max(6, Math.round(H * 0.018));
  const rowH = Math.floor((endY - startY - rowGap * (maxRows - 1)) / maxRows);

  const rows = [];
  for (let i = 0; i < maxRows; i += 1) {
    const y = Math.round(startY + i * (rowH + rowGap));
    const card = safeBand(p, y, rowH);
    const barW = Math.max(5, Math.round(W * 0.015));
    const padLeft = barW + Math.max(8, Math.round(W * 0.025));
    const titleH = Math.round(rowH * 0.5);
    rows.push({
      card,
      bar: { x: card.x, y: card.y + Math.round(rowH * 0.15), w: barW, h: Math.round(rowH * 0.7) },
      title: { x: card.x + padLeft, y: card.y + 4, w: card.w - padLeft - 8, h: titleH },
      meta: { x: card.x + padLeft, y: card.y + titleH + 2, w: card.w - padLeft - 8, h: rowH - titleH - 6 },
    });
  }

  const bottomBand = safeBand(p, H * 0.806, H * 0.12);
  const { left: refreshBtn, right: backBtn } = splitRow(bottomBand, Math.round(W * 0.032));

  return {
    profile: p,
    maxRows,
    radius: Math.round(W * 0.036),
    fonts: {
      title: scaleFont(24, W, 390, 18),
      status: scaleFont(17, W, 390, 14),
      rowTitle: scaleFont(20, W, 390, 15),
      rowMeta: scaleFont(16, W, 390, 13),
      btn: scaleFont(20, W, 390, 15),
    },
    title: { x: topBand.x, y: topBand.y, w: titleW, h: topBand.h },
    statusLabel: { x: topBand.x + topBand.w - statusW, y: topBand.y, w: statusW, h: topBand.h },
    rows,
    refreshBtn,
    backBtn,
  };
}
