#!/usr/bin/env python3
"""Viral UI Studio (InfoReel Phone-Native SaaS/UI Explainer Engine).

100% phone-native Pillow + FFmpeg renderer designed for Apple/SaaS-style
interactive UI explainers:
- Bright sky-blue/white bokeh background + soft Gaussian drop-shadow white cards
- Smooth eased mouse cursor + click ripple + button state flips
- Live character-by-character typing with blinking caret
- Live count-up metrics + animated growth curve + toast popups
- Clean Roman Hinglish word-highlight captions rendered directly in Pillow
- Zero intermediate PNG disk I/O (pipes raw RGB24 frames directly to FFmpeg)
- Synthesizes subtle UI click & pop SFX aligned to interaction timestamps
"""

from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

VERSION = "1.0.0"
W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

# Palette — Apple / SaaS Light Aesthetic
BG_TOP = (232, 243, 255)
BG_MID = (246, 250, 255)
BG_BOT = (255, 255, 255)
TEXT_DARK = (15, 23, 42)      # Slate 900
TEXT_MUTED = (100, 116, 139)  # Slate 500
TEXT_LIGHT = (148, 163, 184)  # Slate 400
BORDER = (226, 232, 240)      # Slate 200
SURFACE_SUB = (248, 250, 252) # Slate 50
BLUE = (37, 99, 235)          # Blue 600
BLUE_SOFT = (219, 234, 254)   # Blue 100
GREEN = (16, 185, 129)        # Emerald 500
GREEN_SOFT = (209, 250, 229)  # Emerald 100
RED = (239, 68, 68)
AMBER = (245, 158, 11)
PURPLE = (124, 58, 237)
PURPLE_SOFT = (237, 233, 254)

# ---------------------------------------------------------------------------
# Easing helpers
# ---------------------------------------------------------------------------

def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else (hi if x > hi else x)

def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3

def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2

def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)

def prog(t: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / (end - start))

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

# ---------------------------------------------------------------------------
# Font discovery (Termux / Android / Linux)
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_FONT_PATHS: dict[str, str | None] | None = None

def _discover_fonts() -> dict[str, str | None]:
    global _FONT_PATHS
    if _FONT_PATHS is not None:
        return _FONT_PATHS

    home = Path.home()
    candidates_bold = [
        home / ".newsreel/fonts/Inter-Bold.ttf",
        home / ".newsreel/fonts/PlusJakartaSans-Bold.ttf",
        Path("/system/fonts/Roboto-Bold.ttf"),
        Path("/system/fonts/RobotoStatic-Bold.ttf"),
        Path("/system/fonts/NotoSans-Bold.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    candidates_med = [
        home / ".newsreel/fonts/Inter-SemiBold.ttf",
        home / ".newsreel/fonts/Inter-Medium.ttf",
        Path("/system/fonts/Roboto-Medium.ttf"),
        Path("/system/fonts/RobotoStatic-Medium.ttf"),
        Path("/system/fonts/Roboto-Bold.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    candidates_reg = [
        home / ".newsreel/fonts/Inter-Regular.ttf",
        home / ".newsreel/fonts/PlusJakartaSans-Regular.ttf",
        Path("/system/fonts/Roboto-Regular.ttf"),
        Path("/system/fonts/RobotoStatic-Regular.ttf"),
        Path("/system/fonts/NotoSans-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    ]

    def pick(lst: list[Path]) -> str | None:
        for p in lst:
            if p.is_file():
                return str(p)
        # Fallback: scan /system/fonts for any Roboto/Sans ttf
        sys_fonts = Path("/system/fonts")
        if sys_fonts.is_dir():
            for p in sorted(sys_fonts.glob("*Sans*.ttf")):
                return str(p)
            for p in sorted(sys_fonts.glob("Roboto*.ttf")):
                return str(p)
        return None

    reg = pick(candidates_reg)
    bold = pick(candidates_bold) or reg
    med = pick(candidates_med) or bold or reg
    _FONT_PATHS = {"reg": reg, "med": med, "bold": bold}
    return _FONT_PATHS

def get_font(weight: str = "reg", size: int = 26) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (weight, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = _discover_fonts().get(weight)
    try:
        f = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f

def text_size(draw: ImageDraw.ImageDraw, text: str, font: Any) -> tuple[int, int]:
    if not text:
        return 0, 0
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0], box[3] - box[1]

# ---------------------------------------------------------------------------
# Visual primitives (Bokeh BG, Soft Shadow Cards, Cursor, Ripple, Toast)
# ---------------------------------------------------------------------------

_BG_CACHE: Image.Image | None = None

def get_bokeh_bg() -> Image.Image:
    global _BG_CACHE
    if _BG_CACHE is not None:
        return _BG_CACHE

    bg = Image.new("RGBA", (W, H), (*BG_BOT, 255))
    draw = ImageDraw.Draw(bg)
    # Smooth vertical sky-blue to white gradient
    for y in range(H):
        f = y / (H - 1)
        if f < 0.55:
            k = f / 0.55
            col = tuple(int(lerp(BG_TOP[i], BG_MID[i], k)) for i in range(3))
        else:
            k = (f - 0.55) / 0.45
            col = tuple(int(lerp(BG_MID[i], BG_BOT[i], k)) for i in range(3))
        draw.line([(0, y), (W, y)], fill=(*col, 255))

    # Soft pastel bokeh orbs
    orbs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbs)
    od.ellipse((-120, -100, 380, 400), fill=(186, 230, 253, 120))   # soft sky
    od.ellipse((420, 60, 860, 500), fill=(199, 210, 254, 95))      # soft indigo
    od.ellipse((-80, 680, 340, 1100), fill=(167, 243, 208, 70))    # soft mint
    od.ellipse((380, 760, 840, 1220), fill=(191, 219, 254, 105))   # soft blue
    orbs = orbs.filter(ImageFilter.GaussianBlur(radius=65))

    bg = Image.alpha_composite(bg, orbs)

    # Subtle dot grid in background for modern SaaS texture
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(28, W, 36):
        for gy in range(28, H, 36):
            gd.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(148, 163, 184, 34))
    bg = Image.alpha_composite(bg, grid)
    _BG_CACHE = bg
    return bg

_CARD_SHADOW_CACHE: dict[tuple[int, int, int, int], Image.Image] = {}

def paste_card(
    canvas: Image.Image,
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int = 28,
    fill: tuple[int, int, int] = (255, 255, 255),
    border: tuple[int, int, int] | None = BORDER,
    shadow_alpha: int = 34,
) -> None:
    pad = 36
    key = (w, h, radius, shadow_alpha)
    sh = _CARD_SHADOW_CACHE.get(key)
    if sh is None:
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle(
            (pad, pad + 10, pad + w, pad + h + 10),
            radius=radius,
            fill=(15, 23, 42, shadow_alpha),
        )
        sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
        if len(_CARD_SHADOW_CACHE) > 48:
            _CARD_SHADOW_CACHE.clear()
        _CARD_SHADOW_CACHE[key] = sh

    canvas.alpha_composite(sh, (x - pad, y - pad))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (x, y, x + w, y + h),
        radius=radius,
        fill=(*fill, 255),
        outline=(*border, 255) if border else None,
        width=2 if border else 0,
    )

def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
    font_size: int = 20,
    pad_x: int = 18,
    pad_y: int = 9,
    dot: tuple[int, int, int] | None = None,
) -> tuple[int, int]:
    f = get_font("bold", font_size)
    tw, th = text_size(draw, text, f)
    dot_w = 18 if dot else 0
    pw = tw + pad_x * 2 + dot_w
    ph = th + pad_y * 2
    draw.rounded_rectangle((x, y, x + pw, y + ph), radius=ph // 2, fill=(*bg, 255))
    tx = x + pad_x
    if dot:
        cy = y + ph // 2
        draw.ellipse((tx, cy - 5, tx + 10, cy + 5), fill=(*dot, 255))
        tx += 18
    draw.text((tx, y + pad_y - 2), text, font=f, fill=(*fg, 255))
    return pw, ph

def draw_button(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    w: int,
    h: int,
    label: str,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int] = (255, 255, 255),
    scale: float = 1.0,
    radius: int = 16,
    font_size: int = 24,
) -> tuple[int, int, int, int]:
    sw, sh = int(w * scale), int(h * scale)
    x0, y0 = cx - sw // 2, cy - sh // 2
    x1, y1 = x0 + sw, y0 + sh
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=(*bg, 255))
    f = get_font("bold", max(14, int(font_size * scale)))
    tw, th = text_size(draw, label, f)
    draw.text((cx - tw // 2, cy - th // 2 - 2), label, font=f, fill=(*fg, 255))
    return x0, y0, x1, y1

def draw_cursor(
    canvas: Image.Image,
    x: float,
    y: float,
    click_t: float = -1.0,
) -> None:
    """Draws a crisp macOS-style pointer cursor + optional expanding click ripple."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    # Expanding click ripple
    if 0.0 <= click_t <= 1.0:
        r = int(lerp(8, 52, ease_out_cubic(click_t)))
        alpha = int(lerp(180, 0, click_t))
        od.ellipse((x - r, y - r, x + r, y + r), outline=(*BLUE, alpha), width=4)
        r2 = int(lerp(4, 28, ease_out_cubic(click_t)))
        od.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(*BLUE, alpha // 4))

    # Cursor press scale
    press = 0.84 if 0.0 <= click_t <= 0.25 else 1.0
    pts = [
        (0, 0),
        (0, 34),
        (9, 26),
        (16, 39),
        (21, 36),
        (14, 24),
        (26, 23),
    ]
    scaled = [(x + px * press, y + py * press) for px, py in pts]
    shadow_pts = [(px + 2, py + 4) for px, py in scaled]
    od.polygon(shadow_pts, fill=(15, 23, 42, 70))
    od.polygon(scaled, fill=(15, 23, 42, 255), outline=(255, 255, 255, 255))
    # Crisp white border around pointer
    for i in range(len(scaled)):
        p1 = scaled[i]
        p2 = scaled[(i + 1) % len(scaled)]
        od.line([p1, p2], fill=(255, 255, 255, 255), width=2)
    od.polygon(scaled, fill=(15, 23, 42, 255))
    canvas.alpha_composite(overlay)

def draw_toast(canvas: Image.Image, text: str, t_show: float) -> None:
    if t_show <= 0.0:
        return
    k = ease_out_back(clamp(t_show))
    w, h = 440, 68
    x = (W - w) // 2
    y = int(lerp(-90, 96, k))
    paste_card(canvas, x, y, w, h, radius=34, fill=(15, 23, 42), border=None, shadow_alpha=55)
    d = ImageDraw.Draw(canvas)
    # Green check circle
    cx, cy = x + 36, y + h // 2
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(*GREEN, 255))
    d.line([(cx - 7, cy), (cx - 2, cy + 6), (cx + 8, cy - 6)], fill=(255, 255, 255, 255), width=3)
    f = get_font("bold", 22)
    d.text((x + 68, y + 20), text[:34], font=f, fill=(255, 255, 255, 255))

def draw_window_chrome(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, title: str) -> None:
    draw.rounded_rectangle((x, y, x + w, y + 54), radius=26, fill=(248, 250, 252, 255))
    draw.rectangle((x, y + 28, x + w, y + 54), fill=(248, 250, 252, 255))
    draw.line([(x, y + 54), (x + w, y + 54)], fill=(*BORDER, 255), width=2)
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx = x + 28 + i * 24
        cy = y + 27
        draw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(*col, 255))
    f = get_font("med", 19)
    tw, th = text_size(draw, title, f)
    draw.text((x + (w - tw) // 2, y + (54 - th) // 2 - 2), title, font=f, fill=(*TEXT_MUTED, 255))

def draw_typing_text(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    full_text: str,
    t_type: float,
    font: Any,
    color: tuple[int, int, int] = TEXT_DARK,
    placeholder: str = "",
    show_caret: bool = True,
    frame_idx: int = 0,
) -> None:
    if t_type <= 0.0 and placeholder:
        draw.text((x, y), placeholder, font=font, fill=(*TEXT_LIGHT, 255))
        return
    n = int(round(len(full_text) * clamp(t_type)))
    shown = full_text[:n]
    draw.text((x, y), shown, font=font, fill=(*color, 255))
    if show_caret and 0.0 < t_type < 1.05 and (frame_idx // 7) % 2 == 0:
        tw, th = text_size(draw, shown, font)
        cx = x + tw + 3
        draw.line([(cx, y + 2), (cx, y + max(22, th + 2))], fill=(*BLUE, 255), width=3)

# ---------------------------------------------------------------------------
# Clean Roman Hinglish Word-Highlight Captions
# ---------------------------------------------------------------------------

def draw_captions(canvas: Image.Image, caption_text: str, t_norm: float) -> None:
    words = [w for w in str(caption_text or "").strip().split() if w]
    if not words:
        return

    # Group into crisp 2-line chunks (~5-6 words per chunk)
    chunk_size = 6
    chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
    total_w = len(words)
    active_global = min(total_w - 1, int(clamp(t_norm, 0.0, 0.999) * total_w))
    chunk_idx = active_global // chunk_size
    active_in_chunk = active_global % chunk_size
    chunk = chunks[chunk_idx]

    # Split chunk into up to 2 balanced lines
    if len(chunk) > 3:
        mid = (len(chunk) + 1) // 2
        lines = [chunk[:mid], chunk[mid:]]
        offsets = [0, mid]
    else:
        lines = [chunk]
        offsets = [0]

    f = get_font("bold", 38)
    d = ImageDraw.Draw(canvas)
    base_y = 1045 if len(lines) == 2 else 1072
    line_h = 52

    # Soft translucent white backing card behind caption for effortless readability
    max_lw = 0
    for ln in lines:
        lw, _ = text_size(d, " ".join(ln), f)
        max_lw = max(max_lw, lw)
    pad_x, pad_y = 28, 16
    bx0 = (W - max_lw) // 2 - pad_x
    by0 = base_y - pad_y
    bx1 = (W + max_lw) // 2 + pad_x
    by1 = base_y + len(lines) * line_h + pad_y - 10
    back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back)
    bd.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(255, 255, 255, 215))
    canvas.alpha_composite(back)

    d = ImageDraw.Draw(canvas)
    for li, ln in enumerate(lines):
        full_line = " ".join(ln)
        lw, _ = text_size(d, full_line, f)
        cx = (W - lw) // 2
        cy = base_y + li * line_h
        for wi, word in enumerate(ln):
            is_active = (offsets[li] + wi) == active_in_chunk
            col = BLUE if is_active else TEXT_DARK
            d.text((cx, cy), word, font=f, fill=(*col, 255))
            ww, _ = text_size(d, word + " ", f)
            cx += ww

# ---------------------------------------------------------------------------
# 7 Interactive UI Scene Renderers
# ---------------------------------------------------------------------------

def render_hero_metrics(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    enter = ease_out_back(prog(t, 0.0, 0.18))
    y_off = int(lerp(60, 0, enter))

    # Top dual badge connector (e.g., Gemini x YouTube)
    left_b = str(data.get("left_badge", "Gemini AI"))
    right_b = str(data.get("right_badge", "YouTube"))
    pill_y = 148 + y_off
    f_b = get_font("bold", 24)
    lw, _ = text_size(d, left_b, f_b)
    rw, _ = text_size(d, right_b, f_b)
    bw1, bw2 = lw + 52, rw + 52
    total_w = bw1 + 64 + bw2
    sx = (W - total_w) // 2

    paste_card(canvas, sx, pill_y, bw1, 64, radius=32, fill=(255, 255, 255), border=BORDER)
    paste_card(canvas, sx + bw1 + 64, pill_y, bw2, 64, radius=32, fill=(255, 255, 255), border=BORDER)
    d = ImageDraw.Draw(canvas)
    d.text((sx + 26, pill_y + 18), left_b, font=f_b, fill=(*BLUE, 255))
    d.text((sx + bw1 + 64 + 26, pill_y + 18), right_b, font=f_b, fill=(*RED, 255))
    # Connector X pill
    cx = sx + bw1 + 32
    cy = pill_y + 32
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(*BLUE_SOFT, 255))
    d.text((cx - 7, cy - 13), "×", font=get_font("bold", 24), fill=(*BLUE, 255))

    # Main Analytics Card
    card_x, card_y, card_w, card_h = 46, 250 + y_off, 628, 670
    paste_card(canvas, card_x, card_y, card_w, card_h, radius=32)
    d = ImageDraw.Draw(canvas)

    title = str(data.get("title", "Channel Analytics"))
    badge = str(data.get("badge", "LIVE GROWTH"))
    d.text((card_x + 34, card_y + 34), title, font=get_font("bold", 30), fill=(*TEXT_DARK, 255))
    draw_pill(d, card_x + card_w - 196, card_y + 32, badge, GREEN_SOFT, (5, 150, 105), font_size=16, dot=GREEN)

    # 2 Live Count-up Metric Tiles
    metrics = data.get("metrics") or [
        {"label": "Monthly Views", "start": 35.0, "end": 47.1, "prefix": "", "suffix": "K", "delta": "+34.6%"},
        {"label": "Est. Revenue", "start": 731, "end": 999, "prefix": "$", "suffix": "", "delta": "+36.7%"},
    ]
    cnt_p = ease_out_cubic(prog(t, 0.14, 0.78))
    tile_w = 266
    for i, m in enumerate(metrics[:2]):
        tx = card_x + 34 + i * (tile_w + 28)
        ty = card_y + 106
        d.rounded_rectangle((tx, ty, tx + tile_w, ty + 168), radius=22, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        d.text((tx + 22, ty + 20), str(m.get("label", "Metric")), font=get_font("med", 19), fill=(*TEXT_MUTED, 255))
        sv = float(m.get("start", 0))
        ev = float(m.get("end", 100))
        cur = lerp(sv, ev, cnt_p)
        val_str = f"{cur:.1f}" if (abs(sv % 1) > 1e-6 or abs(ev % 1) > 1e-6) else f"{int(round(cur)):,}"
        full_val = f"{m.get('prefix', '')}{val_str}{m.get('suffix', '')}"
        d.text((tx + 22, ty + 54), full_val, font=get_font("bold", 42), fill=(*TEXT_DARK, 255))
        draw_pill(d, tx + 22, ty + 114, str(m.get("delta", "+28%")), GREEN_SOFT, (5, 150, 105), font_size=16, pad_x=12, pad_y=5)

    # Animated Growth Curve
    gx0, gy0, gw, gh = card_x + 34, card_y + 314, card_w - 68, 290
    d.rounded_rectangle((gx0, gy0, gx0 + gw, gy0 + gh), radius=22, fill=(248, 252, 255, 255), outline=(*BORDER, 255), width=2)
    # Subtle horizontal grid lines
    for gi in range(1, 4):
        ly = gy0 + int(gh * gi / 4)
        d.line([(gx0 + 18, ly), (gx0 + gw - 18, ly)], fill=(226, 232, 240, 180), width=1)

    pts_norm = [(0.0, 0.78), (0.16, 0.70), (0.32, 0.64), (0.48, 0.50), (0.66, 0.36), (0.83, 0.22), (1.0, 0.12)]
    curve_p = ease_out_cubic(prog(t, 0.16, 0.82))
    # Sample dense points along piecewise curve
    dense: list[tuple[float, float]] = []
    steps = 60
    for s in range(steps + 1):
        u = (s / steps) * curve_p
        # Interpolate pts_norm
        seg_f = u * (len(pts_norm) - 1)
        idx = min(len(pts_norm) - 2, int(seg_f))
        frac = seg_f - idx
        nx = lerp(pts_norm[idx][0], pts_norm[idx + 1][0], frac)
        ny = lerp(pts_norm[idx][1], pts_norm[idx + 1][1], frac)
        px = gx0 + 26 + nx * (gw - 52)
        py = gy0 + 28 + ny * (gh - 56)
        dense.append((px, py))

    if len(dense) >= 2:
        # Soft green area fill under curve
        fill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fill_layer)
        poly = dense + [(dense[-1][0], gy0 + gh - 16), (dense[0][0], gy0 + gh - 16)]
        fd.polygon(poly, fill=(16, 185, 129, 36))
        canvas.alpha_composite(fill_layer)
        d = ImageDraw.Draw(canvas)
        d.line(dense, fill=(*GREEN, 255), width=6, joint="curve")
        # Glowing live endpoint dot
        ex, ey = dense[-1]
        d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=(16, 185, 129, 65))
        d.ellipse((ex - 8, ey - 8, ex + 8, ey + 8), fill=(*GREEN, 255), outline=(255, 255, 255, 255), width=3)

def render_app_search(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    wx, wy, ww, wh = 42, 185 + y_off, 636, 735
    paste_card(canvas, wx, wy, ww, wh, radius=28)
    d = ImageDraw.Draw(canvas)
    draw_window_chrome(d, wx, wy, ww, str(data.get("window_title", "console.cloud.google.com")))

    # Sidebar
    sw = 154
    d.rectangle((wx + 2, wy + 56, wx + sw, wy + wh - 26), fill=(*SURFACE_SUB, 255))
    d.line([(wx + sw, wy + 54), (wx + sw, wy + wh)], fill=(*BORDER, 255), width=2)
    nav = data.get("sidebar", ["Dashboard", "APIs & Tools", "Credentials", "Analytics"])
    for i, item in enumerate(nav[:5]):
        iy = wy + 82 + i * 52
        active = i == 1
        if active:
            d.rounded_rectangle((wx + 12, iy - 8, wx + sw - 12, iy + 34), radius=12, fill=(*BLUE_SOFT, 255))
        d.text((wx + 24, iy), str(item)[:13], font=get_font("bold" if active else "med", 18), fill=(*(BLUE if active else TEXT_MUTED), 255))

    # Main area — Search bar
    mx = wx + sw + 24
    mw = ww - sw - 48
    sy = wy + 84
    d.rounded_rectangle((mx, sy, mx + mw, sy + 56), radius=16, fill=(255, 255, 255, 255), outline=(*BLUE, 255), width=2)
    # Search icon circle
    d.ellipse((mx + 18, sy + 16, mx + 36, sy + 34), outline=(*TEXT_MUTED, 255), width=3)
    d.line([(mx + 34, sy + 32), (mx + 41, sy + 39)], fill=(*TEXT_MUTED, 255), width=3)

    query = str(data.get("query", "YouTube Data API v3"))
    t_type = prog(t, 0.12, 0.45)
    draw_typing_text(d, mx + 52, sy + 15, query, t_type, get_font("med", 21), TEXT_DARK, "Search APIs...", True, fidx)

    # Result card pops in once typing progresses
    res_p = ease_out_back(prog(t, 0.42, 0.56))
    if res_p > 0.02:
        ry = sy + 86 + int(lerp(24, 0, res_p))
        rh = 285
        d.rounded_rectangle((mx, ry, mx + mw, ry + rh), radius=22, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        draw_pill(d, mx + 22, ry + 22, str(data.get("result_tag", "OFFICIAL API")), BLUE_SOFT, BLUE, font_size=15, pad_x=12, pad_y=6)
        d.text((mx + 22, ry + 66), str(data.get("result_title", "YouTube Data API v3")), font=get_font("bold", 26), fill=(*TEXT_DARK, 255))
        d.text((mx + 22, ry + 106), str(data.get("result_sub", "Manage videos, analytics & uploads")), font=get_font("reg", 19), fill=(*TEXT_MUTED, 255))

        # Enable button
        btn_cx, btn_cy = mx + 122, ry + 214
        clicked = t >= 0.72
        btn_scale = 0.92 if 0.69 <= t <= 0.75 else (1.0 + 0.06 * math.sin(prog(t, 0.72, 0.84) * math.pi) if clicked else 1.0)
        lbl = str(data.get("btn_after", "✓ Enabled")) if clicked else str(data.get("btn_before", "ENABLE"))
        draw_button(d, btn_cx, btn_cy, 196, 56, lbl, GREEN if clicked else BLUE, scale=btn_scale, font_size=21)

        # Cursor glides to Enable button and clicks at t=0.72
        cur_p = ease_in_out_cubic(prog(t, 0.50, 0.69))
        cx = lerp(mx + mw - 40, btn_cx + 12, cur_p)
        cy = lerp(ry + rh + 70, btn_cy + 4, cur_p)
        click_t = prog(t, 0.70, 0.92) if t >= 0.70 else -1.0
        draw_cursor(canvas, cx, cy, click_t)

    if t >= 0.76:
        draw_toast(canvas, str(data.get("toast", "API Enabled Successfully!")), prog(t, 0.76, 0.88))

def render_form_create(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 200 + y_off, 608, 700
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)

    draw_pill(d, cx + 34, cy + 34, str(data.get("step", "STEP 2")), BLUE_SOFT, BLUE, font_size=16)
    d.text((cx + 34, cy + 84), str(data.get("title", "Create New Project")), font=get_font("bold", 32), fill=(*TEXT_DARK, 255))
    d.text((cx + 34, cy + 128), str(data.get("subtitle", "Set up your automation workspace")), font=get_font("reg", 20), fill=(*TEXT_MUTED, 255))

    fields = data.get("fields") or [
        {"label": "Project Name", "value": "YT-Auto-Studio"},
        {"label": "Target Channel", "value": "@TechWadhSocial"},
    ]
    for i, fld in enumerate(fields[:2]):
        fy = cy + 196 + i * 140
        d.text((cx + 34, fy), str(fld.get("label", "Field")), font=get_font("bold", 20), fill=(*TEXT_DARK, 255))
        t_start = 0.14 + i * 0.24
        t_end = t_start + 0.22
        is_typing = t_start <= t <= t_end
        d.rounded_rectangle(
            (cx + 34, fy + 34, cx + cw - 34, fy + 98),
            radius=16,
            fill=(255, 255, 255, 255),
            outline=(*(BLUE if is_typing else BORDER), 255),
            width=3 if is_typing else 2,
        )
        draw_typing_text(
            d,
            cx + 54,
            fy + 52,
            str(fld.get("value", "")),
            prog(t, t_start, t_end),
            get_font("med", 23),
            TEXT_DARK,
            "Type here...",
            True,
            fidx,
        )

    # Create button
    btn_cx, btn_cy = cx + cw // 2, cy + 568
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "✓ Created")) if clicked else str(data.get("btn_before", "Create Project"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, GREEN if clicked else BLUE, scale=btn_scale, radius=18, font_size=24)

    # Cursor
    cur_p = ease_in_out_cubic(prog(t, 0.56, 0.69))
    mx = lerp(cx + cw - 70, btn_cx + 30, cur_p)
    my = lerp(cy + 430, btn_cy + 4, cur_p)
    click_t = prog(t, 0.70, 0.92) if t >= 0.70 else -1.0
    draw_cursor(canvas, mx, my, click_t)

    if t >= 0.75:
        draw_toast(canvas, str(data.get("toast", "Project Created & Ready!")), prog(t, 0.75, 0.88))

def render_connect_modal(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 195 + y_off, 608, 720
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)

    d.text((cx + 34, cy + 36), str(data.get("title", "Connect & Grant Access")), font=get_font("bold", 30), fill=(*TEXT_DARK, 255))
    d.text((cx + 34, cy + 78), str(data.get("subtitle", "Select permissions for your AI agent")), font=get_font("reg", 20), fill=(*TEXT_MUTED, 255))

    items = data.get("items") or [
        "Read channel analytics & stats",
        "Draft titles, tags & descriptions",
        "Schedule weekly video uploads",
        "Auto-reply to top comments",
    ]
    for i, item in enumerate(items[:4]):
        iy = cy + 148 + i * 96
        checked = t >= (0.15 + i * 0.11)
        d.rounded_rectangle(
            (cx + 34, iy, cx + cw - 34, iy + 78),
            radius=18,
            fill=(*(BLUE_SOFT if checked else SURFACE_SUB), 255),
            outline=(*(BLUE if checked else BORDER), 255),
            width=2,
        )
        # Checkbox circle
        bx, by = cx + 68, iy + 39
        if checked:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), fill=(*BLUE, 255))
            d.line([(bx - 7, by), (bx - 2, by + 6), (bx + 8, by - 6)], fill=(255, 255, 255, 255), width=3)
        else:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), outline=(*TEXT_LIGHT, 255), width=3)
        d.text((cx + 102, iy + 25), str(item)[:34], font=get_font("med", 22), fill=(*TEXT_DARK, 255))

    # Allow button
    btn_cx, btn_cy = cx + cw // 2, cy + 602
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "✓ Connected")) if clicked else str(data.get("btn_before", "Allow Access"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, GREEN if clicked else BLUE, scale=btn_scale, radius=18, font_size=24)

    cur_p = ease_in_out_cubic(prog(t, 0.54, 0.69))
    mx = lerp(cx + 120, btn_cx + 10, cur_p)
    my = lerp(cy + 460, btn_cy + 4, cur_p)
    click_t = prog(t, 0.70, 0.92) if t >= 0.70 else -1.0
    draw_cursor(canvas, mx, my, click_t)

    if t >= 0.75:
        draw_toast(canvas, str(data.get("toast", "Account Linked Securely!")), prog(t, 0.75, 0.88))

def render_prompt_copy(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw = 52, 185 + y_off, 616

    # Top Prompt Card
    paste_card(canvas, cx, cy, cw, 330, radius=28)
    d = ImageDraw.Draw(canvas)
    d.text((cx + 30, cy + 28), str(data.get("card_title", "Automation Prompt")), font=get_font("bold", 25), fill=(*TEXT_DARK, 255))

    # Copy Button top-right
    copied = t >= 0.42
    cbtn_cx, cbtn_cy = cx + cw - 92, cy + 44
    c_scale = 0.92 if 0.39 <= t <= 0.44 else 1.0
    draw_button(d, cbtn_cx, cbtn_cy, 132, 42, "✓ Copied" if copied else "Copy", GREEN if copied else BLUE, scale=c_scale, radius=12, font_size=18)

    # Prompt code box
    prompt_lines = data.get("prompt_lines") or [
        "1. Analyze last 10 videos CTR & retention",
        "2. Generate 3 viral hooks + thumbnails",
        "3. Auto-schedule best performing slot",
    ]
    d.rounded_rectangle((cx + 28, cy + 84, cx + cw - 28, cy + 296), radius=18, fill=(241, 245, 249, 255))
    for i, ln in enumerate(prompt_lines[:4]):
        d.text((cx + 46, cy + 106 + i * 44), str(ln)[:40], font=get_font("med", 20), fill=(*TEXT_DARK, 255))

    # Bottom Chat Paste Card
    by = cy + 372
    paste_card(canvas, cx, by, cw, 320, radius=28)
    d = ImageDraw.Draw(canvas)
    d.text((cx + 30, by + 28), str(data.get("chat_title", "Gemini Agent")), font=get_font("bold", 25), fill=(*TEXT_DARK, 255))
    if t >= 0.72:
        draw_pill(d, cx + cw - 190, by + 24, "Connected", GREEN_SOFT, (5, 150, 105), font_size=16, dot=GREEN)

    # Chat input area
    d.rounded_rectangle((cx + 28, by + 84, cx + cw - 28, by + 220), radius=18, fill=(*SURFACE_SUB, 255), outline=(*(BLUE if t >= 0.52 else BORDER), 255), width=2)
    paste_text = str(data.get("paste_text", "Run YouTube Automation Workflow..."))
    if t >= 0.52:
        draw_typing_text(d, cx + 48, by + 112, paste_text, prog(t, 0.52, 0.74), get_font("med", 22), TEXT_DARK, "", True, fidx)
    else:
        d.text((cx + 48, by + 112), "Paste prompt here...", font=get_font("reg", 22), fill=(*TEXT_LIGHT, 255))

    draw_button(d, cx + cw - 104, by + 266, 152, 46, "✓ Running" if t >= 0.78 else "Send →", GREEN if t >= 0.78 else BLUE, radius=14, font_size=20)

    # Cursor moves to Copy -> clicks at 0.42 -> moves to Chat box
    if t < 0.50:
        p1 = ease_in_out_cubic(prog(t, 0.14, 0.39))
        mx = lerp(cx + 200, cbtn_cx, p1)
        my = lerp(cy + 260, cbtn_cy, p1)
        click_t = prog(t, 0.40, 0.60) if t >= 0.40 else -1.0
    else:
        p2 = ease_in_out_cubic(prog(t, 0.50, 0.75))
        mx = lerp(cbtn_cx, cx + cw - 104, p2)
        my = lerp(cbtn_cy, by + 266, p2)
        click_t = prog(t, 0.76, 0.96) if t >= 0.76 else -1.0
    draw_cursor(canvas, mx, my, click_t)

def render_feature_cards(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title = str(data.get("title", "Automated Weekly Workflow"))
    tw, _ = text_size(d, title, get_font("bold", 34))
    d.text(((W - tw) // 2, 165), title, font=get_font("bold", 34), fill=(*TEXT_DARK, 255))

    cards = data.get("cards") or [
        {"tag": "MON", "title": "Viral Script & Hook", "sub": "Auto-researched trending topic", "status": "Done", "color": "blue"},
        {"tag": "WED", "title": "Thumbnail + SEO Tags", "sub": "High-CTR title variations", "status": "Done", "color": "purple"},
        {"tag": "FRI", "title": "Auto Schedule & Post", "sub": "Peak audience time slot", "status": "Active", "color": "green"},
        {"tag": "SUN", "title": "Analytics Report", "sub": "Retention & growth insights", "status": "Ready", "color": "amber"},
    ]
    palette = {
        "blue": (BLUE, BLUE_SOFT),
        "green": (GREEN, GREEN_SOFT),
        "purple": (PURPLE, PURPLE_SOFT),
        "amber": (AMBER, (254, 243, 199)),
    }
    for i, c in enumerate(cards[:4]):
        p = ease_out_back(prog(t, 0.08 + i * 0.14, 0.28 + i * 0.14))
        if p <= 0.01:
            continue
        x = 52
        y = 246 + i * 172 + int(lerp(42, 0, p))
        cw, ch = 616, 146
        paste_card(canvas, x, y, cw, ch, radius=26)
        d = ImageDraw.Draw(canvas)
        fg, bg = palette.get(str(c.get("color", "blue")), (BLUE, BLUE_SOFT))
        # Left colored icon badge
        d.rounded_rectangle((x + 24, y + 28, x + 114, y + 118), radius=22, fill=(*bg, 255))
        tag = str(c.get("tag", f"0{i+1}"))[:4]
        ttw, tth = text_size(d, tag, get_font("bold", 24))
        d.text((x + 69 - ttw // 2, y + 73 - tth // 2 - 2), tag, font=get_font("bold", 24), fill=(*fg, 255))

        d.text((x + 136, y + 34), str(c.get("title", ""))[:26], font=get_font("bold", 25), fill=(*TEXT_DARK, 255))
        d.text((x + 136, y + 74), str(c.get("sub", ""))[:32], font=get_font("reg", 19), fill=(*TEXT_MUTED, 255))

        st = str(c.get("status", "Done"))
        draw_pill(d, x + cw - 126, y + 52, st, GREEN_SOFT, (5, 150, 105), font_size=16, pad_x=14, pad_y=7)

def render_viral_cta(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))

    # Top Creator Profile Card
    px, py, pw, ph = 56, 215 + y_off, 608, 176
    paste_card(canvas, px, py, pw, ph, radius=30)
    d = ImageDraw.Draw(canvas)
    # Avatar circle
    d.ellipse((px + 30, py + 40, px + 126, py + 136), fill=(*BLUE, 255))
    initials = str(data.get("initials", "TW"))[:2].upper()
    iw, ih = text_size(d, initials, get_font("bold", 36))
    d.text((px + 78 - iw // 2, py + 88 - ih // 2 - 2), initials, font=get_font("bold", 36), fill=(255, 255, 255, 255))

    d.text((px + 148, py + 48), str(data.get("handle", "@TechWadh")), font=get_font("bold", 28), fill=(*TEXT_DARK, 255))
    d.text((px + 148, py + 90), str(data.get("bio", "Daily AI & Automation Reels")), font=get_font("reg", 20), fill=(*TEXT_MUTED, 255))

    followed = t >= 0.34
    fbtn_cx, fbtn_cy = px + pw - 96, py + 88
    f_scale = 0.90 if 0.31 <= t <= 0.36 else 1.0
    draw_button(d, fbtn_cx, fbtn_cy, 146, 52, "Following" if followed else "Follow", (15, 23, 42) if followed else BLUE, scale=f_scale, radius=26, font_size=20)

    # Bottom Comment Box Card
    cx, cy, cw, ch = 56, 435 + y_off, 608, 360
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)
    d.text((cx + 34, cy + 34), str(data.get("cta_title", "Get Full Setup Link in DM")), font=get_font("bold", 28), fill=(*TEXT_DARK, 255))
    d.text((cx + 34, cy + 78), str(data.get("cta_sub", "Comment the keyword below:")), font=get_font("reg", 21), fill=(*TEXT_MUTED, 255))

    # Comment input field
    d.rounded_rectangle((cx + 34, cy + 138, cx + cw - 34, cy + 216), radius=20, fill=(*SURFACE_SUB, 255), outline=(*(BLUE if t >= 0.44 else BORDER), 255), width=3 if t >= 0.44 else 2)
    keyword = str(data.get("keyword", "YOUTUBE"))
    draw_typing_text(d, cx + 56, cy + 162, keyword, prog(t, 0.44, 0.66), get_font("bold", 28), BLUE, "Add a comment...", True, fidx)

    # Post button
    posted = t >= 0.78
    pbtn_cx, pbtn_cy = cx + cw // 2, cy + 286
    p_scale = 0.92 if 0.75 <= t <= 0.80 else 1.0
    draw_button(d, pbtn_cx, pbtn_cy, cw - 68, 62, "✓ Posted — Check DM!" if posted else "Post Comment", GREEN if posted else BLUE, scale=p_scale, radius=18, font_size=23)

    # Cursor: clicks Follow at 0.34, then clicks Post at 0.78
    if t < 0.46:
        p1 = ease_in_out_cubic(prog(t, 0.08, 0.31))
        mx = lerp(px + 200, fbtn_cx, p1)
        my = lerp(py + 220, fbtn_cy, p1)
        click_t = prog(t, 0.32, 0.46) if t >= 0.32 else -1.0
    else:
        p2 = ease_in_out_cubic(prog(t, 0.56, 0.75))
        mx = lerp(fbtn_cx, pbtn_cx + 20, p2)
        my = lerp(fbtn_cy, pbtn_cy + 4, p2)
        click_t = prog(t, 0.76, 0.96) if t >= 0.76 else -1.0
    draw_cursor(canvas, mx, my, click_t)

    if t >= 0.80:
        draw_toast(canvas, str(data.get("toast", "Link sent to your DM!")), prog(t, 0.80, 0.92))

SCENE_RENDERERS = {
    "hero_metrics": render_hero_metrics,
    "app_search": render_app_search,
    "form_create": render_form_create,
    "connect_modal": render_connect_modal,
    "prompt_copy": render_prompt_copy,
    "feature_cards": render_feature_cards,
    "viral_cta": render_viral_cta,
}

# Click SFX normalized timestamps per scene type
SCENE_CLICK_TIMES = {
    "hero_metrics": [0.04],
    "app_search": [0.71],
    "form_create": [0.71],
    "connect_modal": [0.15, 0.26, 0.37, 0.48, 0.71],
    "prompt_copy": [0.41, 0.77],
    "feature_cards": [0.10, 0.24, 0.38, 0.52],
    "viral_cta": [0.33, 0.77],
}

# ---------------------------------------------------------------------------
# Procedural UI Click / Pop SFX track synthesizer
# ---------------------------------------------------------------------------

def synthesize_sfx_wav(out_wav: Path, total_duration: float, click_timestamps: list[float]) -> None:
    sr = 44100
    n_samples = max(1, int(total_duration * sr))
    buf = [0.0] * n_samples

    # Add crisp, soft Apple-like UI click/pop at each interaction timestamp
    click_len = int(0.055 * sr)
    for ts in click_timestamps:
        start = int(ts * sr)
        for i in range(click_len):
            idx = start + i
            if 0 <= idx < n_samples:
                t = i / sr
                env = math.exp(-t * 85.0)
                # Dual-tone soft tactile pop (680Hz + 1320Hz)
                val = 0.28 * env * (math.sin(2 * math.pi * 680 * t) + 0.5 * math.sin(2 * math.pi * 1320 * t))
                buf[idx] = max(-0.95, min(0.95, buf[idx] + val))

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in buf:
            frames.extend(struct.pack("<h", int(s * 32767)))
        wf.writeframes(bytes(frames))

# ---------------------------------------------------------------------------
# Main Render Pipeline (Zero Temp PNGs — Pipes directly to FFmpeg)
# ---------------------------------------------------------------------------

def render_project(spec: dict[str, Any], out_mp4: Path, cover_jpg: Path | None = None, preview: bool = False) -> dict[str, Any]:
    scenes = spec.get("scenes", [])
    if not scenes:
        raise ValueError("No scenes provided in UI Studio spec")

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    bg_base = get_bokeh_bg()

    # Compute exact frame counts and interaction click timestamps
    plan = []
    cur_t = 0.0
    clicks: list[float] = []
    for idx, sc in enumerate(scenes):
        stype = str(sc.get("type", "hero_metrics"))
        if stype not in SCENE_RENDERERS:
            stype = "hero_metrics"
        dur = max(1.5, float(sc.get("duration", 4.0)))
        n_frames = max(1, int(round(dur * FPS)))
        actual_dur = n_frames / FPS
        for ct in SCENE_CLICK_TIMES.get(stype, []):
            clicks.append(cur_t + ct * actual_dur)
        plan.append((idx, stype, sc, n_frames, actual_dur))
        cur_t += actual_dur

    total_dur = cur_t
    rw, rh = (540, 960) if preview else (OUT_W, OUT_H)

    with tempfile.TemporaryDirectory(prefix="ui_studio_") as tmpdir:
        tmp = Path(tmpdir)
        sfx_wav = tmp / "ui_sfx.wav"
        synthesize_sfx_wav(sfx_wav, total_dur, clicks)

        # Optional narration audio track
        voice_path = spec.get("audio_path")
        has_voice = bool(voice_path and Path(voice_path).is_file())

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(sfx_wav),
        ]
        if has_voice:
            cmd += ["-i", str(voice_path)]
            cmd += [
                "-filter_complex", "[1:a]volume=0.85[sfx];[2:a]volume=1.0[vo];[vo][sfx]amix=inputs=2:duration=longest:normalize=0[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]

        cmd += [
            "-vf", f"scale={rw}:{rh}:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast" if preview else "medium",
            "-crf", "23" if preview else "19",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        cover_saved = False
        global_frame = 0

        try:
            for idx, stype, sc, n_frames, _ in plan:
                renderer = SCENE_RENDERERS[stype]
                caption = str(sc.get("caption", ""))
                data = sc.get("data", {})
                for fi in range(n_frames):
                    t_norm = fi / max(1, n_frames - 1)
                    canvas = bg_base.copy()
                    renderer(canvas, data, t_norm, global_frame)
                    if caption:
                        draw_captions(canvas, caption, t_norm)
                    rgb = canvas.convert("RGB")
                    if cover_jpg and not cover_saved and idx == 0 and fi == int(n_frames * 0.65):
                        rgb.resize((OUT_W, OUT_H), LANCZOS).save(cover_jpg, quality=92)
                        cover_saved = True
                    proc.stdin.write(rgb.tobytes())
                    global_frame += 1
        finally:
            proc.stdin.close()

        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")

    return {
        "version": VERSION,
        "output": str(out_mp4),
        "duration": round(total_dur, 2),
        "frames": global_frame,
        "resolution": f"{rw}x{rh}",
        "fps": FPS,
        "fonts": _discover_fonts(),
    }

def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python ui_studio.py <spec.json> <output.mp4> [--preview] [--cover cover.jpg]")
        sys.exit(1)
    spec_path = Path(sys.argv[1])
    out_mp4 = Path(sys.argv[2])
    preview = "--preview" in sys.argv[3:]
    cover = None
    if "--cover" in sys.argv[3:]:
        ci = sys.argv.index("--cover")
        if ci + 1 < len(sys.argv):
            cover = Path(sys.argv[ci + 1])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    info = render_project(spec, out_mp4, cover_jpg=cover, preview=preview)
    print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
