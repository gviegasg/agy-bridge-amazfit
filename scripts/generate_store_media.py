#!/usr/bin/env python3
"""Generates official English Zepp App Store screenshots (390x450 square & 480x480 round)
and the 1280x720 H.264 demo video (store-assets/agy-bridge-demo.mp4) for AGY Bridge."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
STORE_DIR = ROOT / "store-assets"
SHOTS_DIR = STORE_DIR / "screenshots"
LOGO_PATH = STORE_DIR / "agy-bridge-logo-1024.png"
VIDEO_PATH = STORE_DIR / "agy-bridge-demo.mp4"

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

FPS = 30
VIDEO_W = 1280
VIDEO_H = 720


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(10, int(size)))


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    align_h: str = "center",
) -> None:
    x, y, w, h = box
    lines = text.split("\n")
    line_heights = []
    line_widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])
    spacing = 5
    total_h = sum(line_heights) + spacing * max(0, len(lines) - 1)
    cy = y + (h - total_h) // 2
    for idx, line in enumerate(lines):
        lw = line_widths[idx]
        if align_h == "left":
            cx = x
        elif align_h == "right":
            cx = x + w - lw
        else:
            cx = x + (w - lw) // 2
        draw.text((cx, cy), line, font=font, fill=fill)
        cy += line_heights[idx] + spacing


def draw_rounded_box(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    radius: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    width: int = 1,
) -> None:
    x, y, w, h = box
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=width)


def render_gts4_screen(mode: str, ripple: tuple[int, int, float] | None = None, push_slide: float = 0.0) -> Image.Image:
    """Renders the 390x450 Amazfit GTS 4 UI in English matching layout.js proportions."""
    W, H = 390, 450
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)

    f_hdr = load_font(FONT_BOLD, 17)
    f_head = load_font(FONT_BOLD, 22)
    f_det = load_font(FONT_REG, 16)
    f_btn = load_font(FONT_BOLD, 20)
    f_subbtn = load_font(FONT_BOLD, 19)
    f_nav = load_font(FONT_BOLD, 18)

    if mode == "widget":
        draw_rounded_box(d, (20, 120, 350, 190), 26, (17, 24, 39), outline=(30, 41, 59), width=2)
        draw_centered_text(d, (38, 134, 314, 38), "● AGY Bridge v1.4.0", f_btn, (56, 189, 248), "left")
        draw_centered_text(d, (38, 174, 314, 34), "Live status & approvals", f_det, (203, 213, 225), "left")
        draw_rounded_box(d, (38, 226, 184, 62), 18, (37, 99, 235))
        draw_centered_text(d, (38, 226, 184, 62), "Open Status", f_subbtn, (248, 250, 252))
        draw_rounded_box(d, (232, 226, 120, 62), 18, (30, 41, 59))
        draw_centered_text(d, (232, 226, 120, 62), "Actions", f_subbtn, (226, 232, 240))
        draw_centered_text(d, (20, 36, 350, 40), "Shortcut Cards", f_hdr, (148, 163, 184))
        draw_centered_text(d, (20, 340, 350, 40), "Swipe right from watch face", f_det, (100, 116, 139))
    elif mode == "about":
        draw_centered_text(d, (20, 22, 350, 38), "About", f_head, (248, 250, 252))
        draw_rounded_box(d, (20, 72, 350, 252), 20, (17, 24, 39))
        draw_centered_text(d, (36, 94, 318, 52), "AGY Bridge", load_font(FONT_BOLD, 28), (56, 189, 248))
        draw_centered_text(d, (36, 148, 318, 44), "Version 1.4.0", f_head, (74, 222, 128))
        draw_centered_text(d, (36, 200, 318, 36), "Developed by", f_det, (148, 163, 184))
        draw_centered_text(d, (36, 236, 318, 48), "gviegasg", f_head, (248, 250, 252))
        draw_rounded_box(d, (74, 348, 242, 58), 16, (30, 41, 59))
        draw_centered_text(d, (74, 348, 242, 58), "Back", f_subbtn, (226, 232, 240))
    else:
        badge_map = {
            "idle": ("● ONLINE", (74, 222, 128)),
            "pending": ("● PENDING", (251, 191, 36)),
            "confirmed": ("● ONLINE", (74, 222, 128)),
            "critical": ("● CRITICAL", (248, 113, 113)),
            "critical_armed": ("● CRITICAL", (248, 113, 113)),
            "critical_done": ("● ONLINE", (74, 222, 128)),
        }
        badge_txt, badge_col = badge_map[mode]
        draw_centered_text(d, (26, 16, 196, 30), badge_txt, f_hdr, badge_col, "left")
        draw_centered_text(d, (226, 16, 138, 30), "Sync 23:18", f_hdr, (148, 163, 184), "right")

        draw_rounded_box(d, (20, 55, 350, 126), 20, (17, 24, 39))
        card_map = {
            "idle": ("Antigravity ready", "Waiting for requests", (56, 189, 248)),
            "pending": ("Approve deploy v1.4?", "CI pipeline verified (2m 50s)", (251, 191, 36)),
            "confirmed": ("Confirmed!", "Waiting for requests", (74, 222, 128)),
            "critical": ("[!] Restart prod?", "Critical action (3m 45s)", (248, 113, 113)),
            "critical_armed": ("[!] Restart prod?", "Critical: tap again (4s)", (251, 191, 36)),
            "critical_done": ("Confirmed!", "Waiting for requests", (74, 222, 128)),
        }
        head_txt, det_txt, head_col = card_map[mode]
        draw_centered_text(d, (34, 65, 322, 56), head_txt, f_head, head_col)
        draw_centered_text(d, (34, 122, 322, 48), det_txt, f_det, (203, 213, 225))

        if mode in ("idle", "confirmed", "critical_done"):
            draw_rounded_box(d, (20, 194, 350, 71), 18, (15, 23, 42), outline=(30, 41, 59), width=2)
            draw_centered_text(d, (20, 194, 350, 71), "No pending actions", f_subbtn, (148, 163, 184))
        else:
            confirm_bg = (180, 83, 9) if mode == "critical_armed" else (22, 163, 74)
            confirm_lbl = "Confirm?" if mode == "critical_armed" else "Confirm"
            draw_rounded_box(d, (20, 194, 169, 71), 18, confirm_bg)
            draw_centered_text(d, (20, 194, 169, 71), confirm_lbl, f_btn, (248, 250, 252))
            draw_rounded_box(d, (201, 194, 169, 71), 18, (220, 38, 38))
            draw_centered_text(d, (201, 194, 169, 71), "Cancel", f_btn, (248, 250, 252))

        draw_rounded_box(d, (20, 278, 350, 62), 18, (37, 99, 235))
        draw_centered_text(d, (20, 278, 350, 62), "Refresh Status", f_subbtn, (248, 250, 252))

        draw_rounded_box(d, (20, 354, 169, 58), 16, (30, 41, 59))
        draw_centered_text(d, (20, 354, 169, 58), "Actions", f_nav, (248, 250, 252))
        draw_rounded_box(d, (201, 354, 169, 58), 16, (30, 41, 59))
        draw_centered_text(d, (201, 354, 169, 58), "History", f_nav, (248, 250, 252))

    if push_slide > 0.01:
        y_off = int(-110 + 124 * push_slide)
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rounded_rectangle(
            [14, y_off, W - 14, y_off + 96],
            radius=20,
            fill=(15, 23, 42, 245),
            outline=(56, 189, 248, 230),
            width=2,
        )
        draw_centered_text(od, (28, y_off + 10, W - 56, 26), "ntfy • AGY Bridge", load_font(FONT_BOLD, 15), (56, 189, 248), "left")
        draw_centered_text(od, (28, y_off + 38, W - 56, 26), "Approve deploy v1.4?", load_font(FONT_BOLD, 18), (248, 250, 252), "left")
        draw_centered_text(od, (28, y_off + 64, W - 56, 22), "Open AGY Bridge to respond", load_font(FONT_REG, 14), (148, 163, 184), "left")
        img = Image.alpha_composite(img, overlay)

    if ripple is not None:
        rx, ry, prog = ripple
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        rad = int(12 + 34 * prog)
        alpha = int(220 * (1.0 - prog))
        od.ellipse(
            [rx - rad, ry - rad, rx + rad, ry + rad],
            fill=(56, 189, 248, alpha // 2),
            outline=(255, 255, 255, alpha),
            width=3,
        )
        img = Image.alpha_composite(img, overlay)

    return img


def render_round_balance_screen() -> Image.Image:
    """Renders the 480x480 round watch UI (Amazfit Balance / GTR 4) in English."""
    D = 480
    img = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, D - 1, D - 1], fill=(0, 0, 0, 255))

    f_hdr = load_font(FONT_BOLD, 17)
    f_head = load_font(FONT_BOLD, 22)
    f_det = load_font(FONT_REG, 16)
    f_btn = load_font(FONT_BOLD, 20)
    f_nav = load_font(FONT_BOLD, 18)

    draw_centered_text(d, (115, 36, 250, 34), "● PENDING • 23:18", f_hdr, (251, 191, 36))
    draw_rounded_box(d, (64, 80, 352, 120), 22, (17, 24, 39))
    draw_centered_text(d, (80, 92, 320, 52), "Approve deploy v1.4?", f_head, (251, 191, 36))
    draw_centered_text(d, (80, 146, 320, 40), "CI pipeline verified (2m)", f_det, (203, 213, 225))

    draw_rounded_box(d, (32, 212, 200, 70), 18, (22, 163, 74))
    draw_centered_text(d, (32, 212, 200, 70), "Confirm", f_btn, (248, 250, 252))
    draw_rounded_box(d, (248, 212, 200, 70), 18, (220, 38, 38))
    draw_centered_text(d, (248, 212, 200, 70), "Cancel", f_btn, (248, 250, 252))

    draw_rounded_box(d, (56, 294, 368, 58), 18, (37, 99, 235))
    draw_centered_text(d, (56, 294, 368, 58), "Refresh Status", f_btn, (248, 250, 252))

    draw_rounded_box(d, (96, 364, 138, 52), 16, (30, 41, 59))
    draw_centered_text(d, (96, 364, 138, 52), "Actions", f_nav, (248, 250, 252))
    draw_rounded_box(d, (246, 364, 138, 52), 16, (30, 41, 59))
    draw_centered_text(d, (246, 364, 138, 52), "History", f_nav, (248, 250, 252))
    return img


def compose_watch_hardware(screen: Image.Image, scale: float = 1.0, haptic_pulse: float = 0.0) -> Image.Image:
    sw, sh = screen.size
    pad = 44
    bw, bh = sw + 28, sh + 28
    cw, ch = bw + pad * 2, bh + pad * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas, "RGBA")

    if haptic_pulse > 0.01:
        glow_r = int(14 + 26 * haptic_pulse)
        alpha = int(160 * (1.0 - haptic_pulse))
        d.rounded_rectangle(
            [pad - glow_r, pad - glow_r, pad + bw + glow_r, pad + bh + glow_r],
            radius=80 + glow_r,
            outline=(56, 189, 248, alpha),
            width=4,
        )

    strap_w = int(bw * 0.54)
    sx = (cw - strap_w) // 2
    d.rounded_rectangle([sx, 2, sx + strap_w, pad + 30], radius=16, fill=(15, 23, 42, 230))
    d.rounded_rectangle([sx, ch - pad - 30, sx + strap_w, ch - 2], radius=16, fill=(15, 23, 42, 230))

    crown_y = ch // 2 - 26
    d.rounded_rectangle([pad + bw - 4, crown_y, pad + bw + 14, crown_y + 52], radius=6, fill=(100, 116, 139, 255))

    d.rounded_rectangle(
        [pad, pad, pad + bw, pad + bh],
        radius=74,
        fill=(15, 23, 42, 255),
        outline=(71, 85, 105, 255),
        width=4,
    )

    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=60, fill=255)
    canvas.paste(screen, (pad + 14, pad + 14), mask)

    if abs(scale - 1.0) > 1e-3:
        nw, nh = int(cw * scale), int(ch * scale)
        canvas = canvas.resize((nw, nh), Image.Resampling.LANCZOS)
    return canvas


def compose_round_hardware(screen: Image.Image, scale: float = 0.78) -> Image.Image:
    D = screen.size[0]
    pad = 36
    bw = D + 28
    cw = bw + pad * 2
    canvas = Image.new("RGBA", (cw, cw), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas, "RGBA")
    strap_w = int(bw * 0.48)
    sx = (cw - strap_w) // 2
    d.rounded_rectangle([sx, 2, sx + strap_w, pad + 40], radius=16, fill=(15, 23, 42, 230))
    d.rounded_rectangle([sx, cw - pad - 40, sx + strap_w, cw - 2], radius=16, fill=(15, 23, 42, 230))
    d.ellipse([pad, pad, pad + bw, pad + bw], fill=(15, 23, 42, 255), outline=(71, 85, 105, 255), width=4)
    mask = Image.new("L", (D, D), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, D - 1, D - 1], fill=255)
    canvas.paste(screen, (pad + 14, pad + 14), mask)
    nw = int(cw * scale)
    return canvas.resize((nw, nw), Image.Resampling.LANCZOS)


def make_backdrop() -> Image.Image:
    bg = Image.new("RGBA", (VIDEO_W, VIDEO_H), (7, 11, 22, 255))
    for cx, cy, max_r, rgb, peak_a in [
        (300, 360, 420, (37, 99, 235), 24),
        (980, 220, 380, (56, 189, 248), 18),
    ]:
        glow = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        for r in range(max_r, 30, -25):
            a = max(1, int(peak_a * (1 - r / (max_r + 30)) / 3))
            gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(rgb[0], rgb[1], rgb[2], a))
            bg = Image.alpha_composite(bg, glow)
            glow = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
    grid = Image.new("RGBA", (VIDEO_W, VIDEO_H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(0, VIDEO_W, 80):
        gd.line([(gx, 0), (gx, VIDEO_H)], fill=(30, 41, 59, 28), width=1)
    for gy in range(0, VIDEO_H, 80):
        gd.line([(0, gy), (VIDEO_W, gy)], fill=(30, 41, 59, 28), width=1)
    bg = Image.alpha_composite(bg, grid)
    return bg


def render_video_frame(
    frame_idx: int,
    total_frames: int,
    backdrop: Image.Image,
    logo_small: Image.Image,
    logo_big: Image.Image,
) -> Image.Image:
    t = frame_idx / FPS
    img = backdrop.copy()
    d = ImageDraw.Draw(img)

    f_pill = load_font(FONT_BOLD, 16)
    f_title = load_font(FONT_BOLD, 44)
    f_sub = load_font(FONT_REG, 23)
    f_foot = load_font(FONT_MONO, 18)

    prog_w = int((VIDEO_W - 120) * (frame_idx / max(1, total_frames - 1)))
    d.rounded_rectangle([60, VIDEO_H - 26, VIDEO_W - 60, VIDEO_H - 18], radius=4, fill=(30, 41, 59, 255))
    if prog_w > 4:
        d.rounded_rectangle([60, VIDEO_H - 26, 60 + prog_w, VIDEO_H - 18], radius=4, fill=(56, 189, 248, 255))

    # Scene 1 (0.0 - 3.5s): Intro
    if t < 3.5:
        p = min(1.0, t / 0.8)
        scale = 0.86 + 0.14 * (1 - (1 - p) ** 3)
        ls = int(280 * scale)
        lg = logo_big.resize((ls, ls), Image.Resampling.LANCZOS)
        mask = Image.new("L", (ls, ls), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, ls - 1, ls - 1], radius=int(ls * 0.24), fill=255)
        img.paste(lg, ((VIDEO_W - ls) // 2, 110 + (280 - ls) // 2), mask)

        draw_centered_text(d, (100, 418, VIDEO_W - 200, 62), "AGY Bridge", load_font(FONT_BOLD, 56), (248, 250, 252))
        draw_centered_text(
            d,
            (100, 488, VIDEO_W - 200, 42),
            "Zepp OS Companion for Antigravity  •  v1.4.0",
            load_font(FONT_REG, 26),
            (56, 189, 248),
        )
        draw_centered_text(
            d,
            (100, 542, VIDEO_W - 200, 36),
            "21 Amazfit Models (Square & Round)  •  Open Source",
            load_font(FONT_REG, 20),
            (148, 163, 184),
        )
        return img.convert("RGB")

    # Scene 6 (19.5 - 24.0s): Multi-Device + About + GitHub Outro
    if t >= 19.5:
        gts_about = compose_watch_hardware(render_gts4_screen("about"), scale=0.82)
        bal_round = compose_round_hardware(render_round_balance_screen(), scale=0.78)
        img.paste(gts_about, (95, 115), gts_about)
        img.paste(bal_round, (470, 145), bal_round)

        rx = 890
        img.paste(logo_small, (rx, 110), logo_small)
        draw_centered_text(d, (rx + 84, 114, 280, 34), "AGY Bridge", load_font(FONT_BOLD, 28), (248, 250, 252), "left")
        draw_centered_text(d, (rx + 84, 150, 280, 26), "v1.4.0 • gviegasg", f_pill, (74, 222, 128), "left")

        draw_rounded_box(d, (rx, 214, 330, 38), 19, (15, 23, 42), outline=(56, 189, 248), width=2)
        draw_centered_text(d, (rx, 214, 330, 38), "MULTI-DEVICE READY", f_pill, (56, 189, 248))

        draw_centered_text(d, (rx, 276, 340, 120), "21 Amazfit\nmodels\nsupported", load_font(FONT_BOLD, 38), (248, 250, 252), "left")
        draw_centered_text(
            d,
            (rx, 412, 340, 110),
            "Square & round displays,\nbuilt-in offline Demo Mode,\nand zero data collection.",
            load_font(FONT_REG, 20),
            (148, 163, 184),
            "left",
        )
        draw_rounded_box(d, (rx, 540, 340, 56), 14, (17, 24, 39), outline=(51, 65, 85), width=2)
        draw_centered_text(d, (rx + 12, 540, 316, 56), "github.com/gviegasg/\nagy-bridge-amazfit", load_font(FONT_MONO, 15), (56, 189, 248), "left")
        return img.convert("RGB")

    # Scenes 2-5: GTS 4 live demo + English feature callouts
    ripple = None
    push_slide = 0.0
    haptic_pulse = 0.0

    if t < 7.5:
        lt = t - 3.5
        screen_mode = "widget" if lt < 3.2 else "idle"
        if 2.1 <= lt < 3.1:
            ripple = (130, 257, (lt - 2.1) / 1.0)
        pill = "1 • QUICK TILE SHORTCUT"
        headline = "Instant access from\nyour watch face"
        body = (
            "Native Shortcut Card (AppWidget) and\n"
            "dedicated Widget open live status or\n"
            "quick actions in a single tap."
        )
        foot = "Native AppWidget + SecondaryWidget"
    elif t < 11.5:
        lt = t - 7.5
        if lt < 2.2:
            screen_mode = "idle"
            if lt >= 0.8:
                push_slide = min(1.0, (lt - 0.8) / 0.55)
        else:
            screen_mode = "pending"
            push_slide = max(0.0, 1.0 - (lt - 2.2) / 0.4)
        pill = "2 • CLEAN IDLE UI & PUSH"
        headline = "Instant alerts\neven in standby"
        body = (
            "Hides action buttons when idle for a\n"
            "clutter-free screen. Push alerts wake\n"
            "your watch as soon as requests arrive."
        )
        foot = "Push via ntfy / Telegram / Webhook"
    elif t < 15.5:
        lt = t - 11.5
        screen_mode = "pending" if lt < 1.9 else "confirmed"
        if 1.0 <= lt < 1.9:
            ripple = (104, 229, (lt - 1.0) / 0.9)
        if 1.9 <= lt < 3.0:
            haptic_pulse = (lt - 1.9) / 1.1
        pill = "3 • ONE-TAP APPROVALS"
        headline = "Fast wrist control\nwith light haptics"
        body = (
            "Tap Confirm or Cancel to approve\n"
            "deployments and local scripts with a\n"
            "crisp single-pulse haptic confirmation."
        )
        foot = "VIBRATOR_SCENE_SHORT_LIGHT (1 pulse)"
    else:
        lt = t - 15.5
        if lt < 1.3:
            screen_mode = "critical"
            if lt >= 0.6:
                ripple = (104, 229, (lt - 0.6) / 0.7)
        elif lt < 2.8:
            screen_mode = "critical_armed"
            if lt >= 2.1:
                ripple = (104, 229, (lt - 2.1) / 0.7)
        else:
            screen_mode = "critical_done"
            haptic_pulse = min(1.0, (lt - 2.8) / 0.9)
        pill = "4 • 2-TAP CRITICAL SAFETY"
        headline = "Protection against\naccidental taps"
        body = (
            "Critical actions (--critical) arm the\n"
            "button in amber on tap 1 and require a\n"
            "second tap within 4 seconds to execute."
        )
        foot = "Bearer Token + Rate Limit + 2-Tap"

    watch_img = compose_watch_hardware(
        render_gts4_screen(screen_mode, ripple=ripple, push_slide=push_slide),
        scale=0.98,
        haptic_pulse=haptic_pulse,
    )
    img.paste(watch_img, (105, (VIDEO_H - watch_img.height) // 2 - 8), watch_img)

    rx = 650
    img.paste(logo_small, (rx, 78), logo_small)
    draw_centered_text(d, (rx + 84, 82, 320, 34), "AGY Bridge", load_font(FONT_BOLD, 28), (248, 250, 252), "left")
    draw_centered_text(d, (rx + 84, 118, 320, 24), "Amazfit / Zepp OS  •  v1.4.0", f_pill, (148, 163, 184), "left")

    draw_rounded_box(d, (rx, 178, 380, 38), 19, (15, 23, 42), outline=(56, 189, 248), width=2)
    draw_centered_text(d, (rx, 178, 380, 38), pill, f_pill, (56, 189, 248))

    draw_centered_text(d, (rx, 242, 560, 122), headline, f_title, (248, 250, 252), "left")
    draw_centered_text(d, (rx, 382, 560, 126), body, f_sub, (203, 213, 225), "left")

    draw_rounded_box(d, (rx, 540, 520, 48), 12, (17, 24, 39), outline=(51, 65, 85), width=2)
    draw_centered_text(d, (rx + 16, 540, 488, 48), foot, f_foot, (74, 222, 128), "left")

    return img.convert("RGB")


def generate_screenshots() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    render_gts4_screen("pending").save(SHOTS_DIR / "01_gts4_pending.png")
    render_gts4_screen("critical_armed").save(SHOTS_DIR / "02_gts4_critical_2tap.png")
    render_gts4_screen("idle").save(SHOTS_DIR / "03_gts4_idle.png")
    render_gts4_screen("widget").save(SHOTS_DIR / "04_gts4_widget.png")
    render_gts4_screen("about").save(SHOTS_DIR / "05_gts4_about.png")
    render_round_balance_screen().save(SHOTS_DIR / "06_balance_round_pending.png")
    print(f"✔ 6 English store screenshots saved to {SHOTS_DIR}")


def generate_video() -> None:
    logo_raw = Image.open(LOGO_PATH).convert("RGBA")
    logo_small = logo_raw.resize((68, 68), Image.Resampling.LANCZOS)
    mask_s = Image.new("L", (68, 68), 0)
    ImageDraw.Draw(mask_s).rounded_rectangle([0, 0, 67, 67], radius=16, fill=255)
    logo_small_rounded = Image.new("RGBA", (68, 68), (0, 0, 0, 0))
    logo_small_rounded.paste(logo_small, (0, 0), mask_s)

    backdrop = make_backdrop()
    duration_sec = 24
    total_frames = duration_sec * FPS

    tmp_dir = Path(tempfile.mkdtemp(prefix="agy-demo-frames-en-"))
    try:
        for i in range(total_frames):
            frame = render_video_frame(i, total_frames, backdrop, logo_small_rounded, logo_raw)
            frame.save(tmp_dir / f"frame_{i:04d}.png", format="PNG", compress_level=1)

        cmd = [
            "gst-launch-1.0",
            "-q",
            "multifilesrc",
            f"location={tmp_dir}/frame_%04d.png",
            f"caps=image/png,framerate={FPS}/1",
            "!",
            "pngdec",
            "!",
            "videoconvert",
            "!",
            "video/x-raw,format=I420",
            "!",
            "x264enc",
            "tune=zerolatency",
            "bitrate=2500",
            "speed-preset=medium",
            "key-int-max=60",
            "!",
            "h264parse",
            "!",
            "mp4mux",
            "faststart=true",
            "!",
            "filesink",
            f"location={VIDEO_PATH}",
        ]
        subprocess.run(cmd, check=True)
        size_mb = VIDEO_PATH.stat().st_size / (1024 * 1024)
        print(f"✔ English demo video generated: {VIDEO_PATH} ({size_mb:.2f} MB, {duration_sec}s @ {FPS}fps, 1280x720 H.264)")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def main() -> None:
    STORE_DIR.mkdir(parents=True, exist_ok=True)
    generate_screenshots()
    generate_video()


if __name__ == "__main__":
    main()
