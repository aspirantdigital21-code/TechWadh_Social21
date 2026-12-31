#!/usr/bin/env python3
"""Viral UI Studio 2.0 (InfoReel Phone-Native SaaS/UI Explainer Engine).

100% phone-native Pillow + FFmpeg renderer designed for Apple/SaaS-style
interactive UI explainers:
- Bright sky-blue/white drifting bokeh background + soft Gaussian drop-shadow white cards
- Smooth iOS-style slide-fade transitions between scenes + top progress bar + step pill
- Smooth eased mouse cursor + click ripple + button state flips
- Live character-by-character typing with blinking caret
- Live count-up metrics + animated growth curve + toast popups
- 9 interactive scene templates (hero_metrics, app_search, form_create,
  connect_modal, prompt_copy, chat_demo, comparison_split, feature_cards, viral_cta)
- Clean Roman Hinglish word-highlight captions rendered directly in Pillow
- Full InfoReel --job mode: syncs exact frame durations to per-scene TTS audio,
  mixes narration + synthesized tactile UI click/whoosh SFX + optional BGM ducking,
  writes progress/status/cover/social captions/audit JSON.
"""

from __future__ import annotations

import fcntl
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
import struct
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

VERSION = "2.0.0"
W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
TRANS_FRAMES = 6  # ~0.24s crisp slide-fade transition between scenes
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
RED_SOFT = (254, 226, 226)
AMBER = (245, 158, 11)
AMBER_SOFT = (254, 243, 199)
PURPLE = (124, 58, 237)
PURPLE_SOFT = (237, 233, 254)

# ---------------------------------------------------------------------------
# Easing & utility helpers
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

def atomic_write(path: Path, data: Any) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2)
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)

def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

# ---------------------------------------------------------------------------
# Font discovery (Termux / Android / Linux) + Word Wrapping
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
    candidates_hi = [
        home / ".newsreel/fonts/NotoSansDevanagari-Bold.ttf",
        Path("/system/fonts/NotoSansDevanagari-Bold.ttf"),
        Path("/system/fonts/NotoSansDevanagari-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/NotoSansDevanagari-Bold.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
    ]

    def pick(lst: list[Path]) -> str | None:
        for p in lst:
            if p.is_file():
                return str(p)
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
    hi = pick(candidates_hi) or bold
    _FONT_PATHS = {"reg": reg, "med": med, "bold": bold, "hi": hi}
    return _FONT_PATHS

def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)

def get_font(weight: str = "reg", size: int = 26, text: str = "") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if text and _has_devanagari(text):
        weight = "hi"
    key = (weight, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = _discover_fonts().get(weight) or _discover_fonts().get("bold")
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

def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: Any, max_w: int, max_lines: int = 2) -> list[str]:
    words = str(text or "").split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        cw, _ = text_size(draw, cand, font)
        if cur and cw > max_w:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
        else:
            cur = cand
    if cur and len(lines) < max_lines:
        lines.append(cur)
    # Ellipsize last line if still wider than max_w
    if lines:
        last = lines[-1]
        while len(last) > 3 and text_size(draw, last, font)[0] > max_w:
            last = last[:-2].rstrip() + "…"
        lines[-1] = last
    return lines

def fit_text(draw: ImageDraw.ImageDraw, text: str, weight: str, max_size: int, min_size: int, max_w: int) -> tuple[str, Any]:
    s = str(text or "").strip()
    for sz in range(max_size, min_size - 1, -2):
        f = get_font(weight, sz, s)
        if text_size(draw, s, f)[0] <= max_w:
            return s, f
    f = get_font(weight, min_size, s)
    while len(s) > 3 and text_size(draw, s, f)[0] > max_w:
        s = s[:-2].rstrip() + "…"
    return s, f

# ---------------------------------------------------------------------------
# Visual primitives (Drifting Bokeh BG, Soft Shadow Cards, Chrome, Cursor, Toast)
# ---------------------------------------------------------------------------

_BG_GRAD_CACHE: Image.Image | None = None
_ORB_CACHE: Image.Image | None = None

def _init_bg_layers() -> tuple[Image.Image, Image.Image]:
    global _BG_GRAD_CACHE, _ORB_CACHE
    if _BG_GRAD_CACHE is not None and _ORB_CACHE is not None:
        return _BG_GRAD_CACHE, _ORB_CACHE

    bg = Image.new("RGBA", (W, H), (*BG_BOT, 255))
    draw = ImageDraw.Draw(bg)
    for y in range(H):
        f = y / (H - 1)
        if f < 0.55:
            k = f / 0.55
            col = tuple(int(lerp(BG_TOP[i], BG_MID[i], k)) for i in range(3))
        else:
            k = (f - 0.55) / 0.45
            col = tuple(int(lerp(BG_MID[i], BG_BOT[i], k)) for i in range(3))
        draw.line([(0, y), (W, y)], fill=(*col, 255))

    # Subtle modern SaaS dot matrix
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(28, W, 36):
        for gy in range(28, H, 36):
            gd.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(148, 163, 184, 34))
    bg = Image.alpha_composite(bg, grid)

    # Oversized bokeh orb layer that we gently drift per frame (zero per-frame blur cost!)
    pad = 80
    orbs = Image.new("RGBA", (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbs)
    od.ellipse((pad - 120, pad - 100, pad + 380, pad + 400), fill=(186, 230, 253, 128))
    od.ellipse((pad + 420, pad + 60, pad + 860, pad + 500), fill=(199, 210, 254, 100))
    od.ellipse((pad - 80, pad + 680, pad + 340, pad + 1100), fill=(167, 243, 208, 76))
    od.ellipse((pad + 380, pad + 760, pad + 840, pad + 1220), fill=(191, 219, 254, 110))
    orbs = orbs.filter(ImageFilter.GaussianBlur(radius=62))

    _BG_GRAD_CACHE = bg
    _ORB_CACHE = orbs
    return bg, orbs

def make_bg_frame(global_t: float) -> Image.Image:
    bg, orbs = _init_bg_layers()
    canvas = bg.copy()
    dx = int(math.sin(global_t * 0.45) * 28)
    dy = int(math.cos(global_t * 0.35) * 24)
    crop = orbs.crop((80 + dx, 80 + dy, 80 + dx + W, 80 + dy + H))
    canvas.alpha_composite(crop)
    return canvas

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
        if len(_CARD_SHADOW_CACHE) > 64:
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
    f = get_font("bold", font_size, text)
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
    lbl, f = fit_text(draw, label, "bold", max(14, int(font_size * scale)), 14, max(40, sw - 20))
    tw, th = text_size(draw, lbl, f)
    draw.text((cx - tw // 2, cy - th // 2 - 2), lbl, font=f, fill=(*fg, 255))
    return x0, y0, x1, y1

def draw_cursor(canvas: Image.Image, x: float, y: float, click_t: float = -1.0) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    if 0.0 <= click_t <= 1.0:
        r = int(lerp(8, 54, ease_out_cubic(click_t)))
        alpha = int(lerp(185, 0, click_t))
        od.ellipse((x - r, y - r, x + r, y + r), outline=(*BLUE, alpha), width=4)
        r2 = int(lerp(4, 30, ease_out_cubic(click_t)))
        od.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(*BLUE, alpha // 4))

    press = 0.84 if 0.0 <= click_t <= 0.25 else 1.0
    pts = [(0, 0), (0, 34), (9, 26), (16, 39), (21, 36), (14, 24), (26, 23)]
    scaled = [(x + px * press, y + py * press) for px, py in pts]
    shadow_pts = [(px + 2, py + 4) for px, py in scaled]
    od.polygon(shadow_pts, fill=(15, 23, 42, 72))
    for i in range(len(scaled)):
        od.line([scaled[i], scaled[(i + 1) % len(scaled)]], fill=(255, 255, 255, 255), width=3)
    od.polygon(scaled, fill=(15, 23, 42, 255))
    canvas.alpha_composite(overlay)

def draw_toast(canvas: Image.Image, text: str, t_show: float) -> None:
    if t_show <= 0.0:
        return
    k = ease_out_back(clamp(t_show))
    w, h = 456, 66
    x = (W - w) // 2
    y = int(lerp(-90, 92, k))
    paste_card(canvas, x, y, w, h, radius=33, fill=(15, 23, 42), border=None, shadow_alpha=58)
    d = ImageDraw.Draw(canvas)
    cx, cy = x + 36, y + h // 2
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(*GREEN, 255))
    d.line([(cx - 7, cy), (cx - 2, cy + 6), (cx + 8, cy - 6)], fill=(255, 255, 255, 255), width=3)
    lbl, f = fit_text(d, text, "bold", 21, 16, w - 90)
    _, th = text_size(d, lbl, f)
    d.text((x + 66, y + (h - th) // 2 - 2), lbl, font=f, fill=(255, 255, 255, 255))

def draw_window_chrome(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, title: str) -> None:
    draw.rounded_rectangle((x, y, x + w, y + 54), radius=26, fill=(248, 250, 252, 255))
    draw.rectangle((x, y + 28, x + w, y + 54), fill=(248, 250, 252, 255))
    draw.line([(x, y + 54), (x + w, y + 54)], fill=(*BORDER, 255), width=2)
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx, cy = x + 28 + i * 24, y + 27
        draw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(*col, 255))
    lbl, f = fit_text(draw, title, "med", 19, 15, w - 210)
    tw, th = text_size(draw, lbl, f)
    draw.text((x + (w - tw) // 2, y + (54 - th) // 2 - 2), lbl, font=f, fill=(*TEXT_MUTED, 255))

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
    max_w: int = 500,
) -> None:
    if t_type <= 0.0 and placeholder:
        draw.text((x, y), placeholder, font=font, fill=(*TEXT_LIGHT, 255))
        return
    n = int(round(len(full_text) * clamp(t_type)))
    shown = full_text[:n]
    while len(shown) > 3 and text_size(draw, shown, font)[0] > max_w:
        shown = shown[1:]
    draw.text((x, y), shown, font=font, fill=(*color, 255))
    if show_caret and 0.0 < t_type < 1.05 and (frame_idx // 7) % 2 == 0:
        tw, th = text_size(draw, shown, font)
        cx = x + tw + 3
        draw.line([(cx, y + 2), (cx, y + max(22, th + 2))], fill=(*BLUE, 255), width=3)

def draw_hud(canvas: Image.Image, overall_p: float, scene_idx: int, total_scenes: int, handle: str = "") -> None:
    """Top progress bar + subtle step indicator + optional @handle."""
    d = ImageDraw.Draw(canvas)
    # Sleek top progress track
    bar_x, bar_y, bar_w, bar_h = 46, 36, W - 92, 6
    d.rounded_rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), radius=3, fill=(203, 213, 225, 190))
    fill_w = max(8, int(bar_w * clamp(overall_p)))
    d.rounded_rectangle((bar_x, bar_y, bar_x + fill_w, bar_y + bar_h), radius=3, fill=(*BLUE, 255))

    # Subtle step counter pill top-left
    step_txt = f"{scene_idx + 1:02d} / {total_scenes:02d}"
    draw_pill(d, 46, 54, step_txt, (255, 255, 255), TEXT_MUTED, font_size=15, pad_x=12, pad_y=5)

    # Optional brand handle top-right
    if handle:
        f = get_font("bold", 17, handle)
        tw, _ = text_size(d, handle, f)
        d.text((W - 46 - tw, 58), handle, font=f, fill=(*TEXT_MUTED, 220))

# ---------------------------------------------------------------------------
# Clean Roman Hinglish Word-Highlight Captions
# ---------------------------------------------------------------------------

def draw_captions(canvas: Image.Image, caption_text: str, t_norm: float) -> None:
    words = [w for w in str(caption_text or "").strip().split() if w]
    if not words:
        return

    chunk_size = 6
    chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
    total_w = len(words)
    active_global = min(total_w - 1, int(clamp(t_norm, 0.0, 0.999) * total_w))
    chunk_idx = active_global // chunk_size
    active_in_chunk = active_global % chunk_size
    chunk = chunks[chunk_idx]

    if len(chunk) > 3:
        mid = (len(chunk) + 1) // 2
        lines = [chunk[:mid], chunk[mid:]]
        offsets = [0, mid]
    else:
        lines = [chunk]
        offsets = [0]

    # Pick font size that fits cleanly within 620px
    sample = " ".join(chunk)
    f_size = 36
    d = ImageDraw.Draw(canvas)
    for sz in (38, 36, 34, 31, 28):
        ft = get_font("bold", sz, sample)
        if all(text_size(d, " ".join(ln), ft)[0] <= 610 for ln in lines):
            f_size = sz
            break
    f = get_font("bold", f_size, sample)
    line_h = int(f_size * 1.38)
    base_y = 1048 if len(lines) == 2 else 1076

    max_lw = max(text_size(d, " ".join(ln), f)[0] for ln in lines)
    pad_x, pad_y = 28, 16
    bx0 = (W - max_lw) // 2 - pad_x
    by0 = base_y - pad_y
    bx1 = (W + max_lw) // 2 + pad_x
    by1 = base_y + len(lines) * line_h + pad_y - 8

    back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back)
    bd.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(255, 255, 255, 224), outline=(*BORDER, 200), width=2)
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
# 9 Interactive UI Scene Renderers
# ---------------------------------------------------------------------------

def render_hero_metrics(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    enter = ease_out_back(prog(t, 0.0, 0.18))
    y_off = int(lerp(56, 0, enter))

    left_b = str(data.get("left_badge", "Gemini AI"))[:16]
    right_b = str(data.get("right_badge", "YouTube"))[:16]
    pill_y = 144 + y_off
    f_b = get_font("bold", 23, left_b + right_b)
    lw, _ = text_size(d, left_b, f_b)
    rw, _ = text_size(d, right_b, f_b)
    bw1, bw2 = min(260, lw + 48), min(260, rw + 48)
    total_w = bw1 + 60 + bw2
    sx = (W - total_w) // 2

    paste_card(canvas, sx, pill_y, bw1, 62, radius=31)
    paste_card(canvas, sx + bw1 + 60, pill_y, bw2, 62, radius=31)
    d = ImageDraw.Draw(canvas)
    ltxt, lf = fit_text(d, left_b, "bold", 23, 16, bw1 - 24)
    rtxt, rf = fit_text(d, right_b, "bold", 23, 16, bw2 - 24)
    ltw, lth = text_size(d, ltxt, lf)
    rtw, rth = text_size(d, rtxt, rf)
    d.text((sx + (bw1 - ltw) // 2, pill_y + (62 - lth) // 2 - 2), ltxt, font=lf, fill=(*BLUE, 255))
    d.text((sx + bw1 + 60 + (bw2 - rtw) // 2, pill_y + (62 - rth) // 2 - 2), rtxt, font=rf, fill=(*RED, 255))

    cx, cy = sx + bw1 + 30, pill_y + 31
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(*BLUE_SOFT, 255))
    d.text((cx - 7, cy - 13), "×", font=get_font("bold", 24), fill=(*BLUE, 255))

    card_x, card_y, card_w, card_h = 46, 242 + y_off, 628, 676
    paste_card(canvas, card_x, card_y, card_w, card_h, radius=32)
    d = ImageDraw.Draw(canvas)

    title, tf = fit_text(d, str(data.get("title", "Growth Overview")), "bold", 29, 20, 360)
    badge = str(data.get("badge", "LIVE GROWTH"))[:14]
    d.text((card_x + 34, card_y + 34), title, font=tf, fill=(*TEXT_DARK, 255))
    draw_pill(d, card_x + card_w - 196, card_y + 32, badge, GREEN_SOFT, (5, 150, 105), font_size=15, dot=GREEN)

    metrics = data.get("metrics") or [
        {"label": "Monthly Views", "start": 35.0, "end": 47.1, "prefix": "", "suffix": "K", "delta": "+34.6%"},
        {"label": "Est. Revenue", "start": 731, "end": 999, "prefix": "$", "suffix": "", "delta": "+36.7%"},
    ]
    cnt_p = ease_out_cubic(prog(t, 0.14, 0.78))
    tile_w = 266
    for i, m in enumerate(metrics[:2]):
        tx = card_x + 34 + i * (tile_w + 28)
        ty = card_y + 104
        d.rounded_rectangle((tx, ty, tx + tile_w, ty + 168), radius=22, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        mlbl, mf = fit_text(d, str(m.get("label", "Metric")), "med", 19, 15, tile_w - 40)
        d.text((tx + 22, ty + 20), mlbl, font=mf, fill=(*TEXT_MUTED, 255))
        try:
            sv = float(m.get("start", 0))
            ev = float(m.get("end", 100))
        except Exception:
            sv, ev = 0.0, 100.0
        cur = lerp(sv, ev, cnt_p)
        val_str = f"{cur:.1f}" if (abs(sv % 1) > 1e-6 or abs(ev % 1) > 1e-6) else f"{int(round(cur)):,}"
        full_val = f"{m.get('prefix', '')}{val_str}{m.get('suffix', '')}"
        vtxt, vf = fit_text(d, full_val, "bold", 40, 24, tile_w - 40)
        d.text((tx + 22, ty + 54), vtxt, font=vf, fill=(*TEXT_DARK, 255))
        draw_pill(d, tx + 22, ty + 114, str(m.get("delta", "+28%"))[:12], GREEN_SOFT, (5, 150, 105), font_size=16, pad_x=12, pad_y=5)

    gx0, gy0, gw, gh = card_x + 34, card_y + 312, card_w - 68, 296
    d.rounded_rectangle((gx0, gy0, gx0 + gw, gy0 + gh), radius=22, fill=(248, 252, 255, 255), outline=(*BORDER, 255), width=2)
    for gi in range(1, 4):
        ly = gy0 + int(gh * gi / 4)
        d.line([(gx0 + 18, ly), (gx0 + gw - 18, ly)], fill=(226, 232, 240, 180), width=1)

    pts_norm = [(0.0, 0.78), (0.16, 0.70), (0.32, 0.64), (0.48, 0.50), (0.66, 0.36), (0.83, 0.22), (1.0, 0.12)]
    curve_p = ease_out_cubic(prog(t, 0.16, 0.82))
    dense: list[tuple[float, float]] = []
    steps = 60
    for s in range(steps + 1):
        u = (s / steps) * curve_p
        seg_f = u * (len(pts_norm) - 1)
        idx = min(len(pts_norm) - 2, int(seg_f))
        frac = seg_f - idx
        nx = lerp(pts_norm[idx][0], pts_norm[idx + 1][0], frac)
        ny = lerp(pts_norm[idx][1], pts_norm[idx + 1][1], frac)
        dense.append((gx0 + 26 + nx * (gw - 52), gy0 + 28 + ny * (gh - 56)))

    if len(dense) >= 2:
        fill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fill_layer)
        poly = dense + [(dense[-1][0], gy0 + gh - 16), (dense[0][0], gy0 + gh - 16)]
        fd.polygon(poly, fill=(16, 185, 129, 36))
        canvas.alpha_composite(fill_layer)
        d = ImageDraw.Draw(canvas)
        d.line(dense, fill=(*GREEN, 255), width=6, joint="curve")
        ex, ey = dense[-1]
        d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=(16, 185, 129, 65))
        d.ellipse((ex - 8, ey - 8, ex + 8, ey + 8), fill=(*GREEN, 255), outline=(255, 255, 255, 255), width=3)

def render_app_search(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    wx, wy, ww, wh = 42, 178 + y_off, 636, 740
    paste_card(canvas, wx, wy, ww, wh, radius=28)
    d = ImageDraw.Draw(canvas)
    draw_window_chrome(d, wx, wy, ww, str(data.get("window_title", "console.cloud.google.com")))

    sw = 154
    d.rectangle((wx + 2, wy + 56, wx + sw, wy + wh - 26), fill=(*SURFACE_SUB, 255))
    d.line([(wx + sw, wy + 54), (wx + sw, wy + wh)], fill=(*BORDER, 255), width=2)
    nav = data.get("sidebar") or ["Dashboard", "APIs & Tools", "Credentials", "Analytics"]
    for i, item in enumerate(nav[:5]):
        iy = wy + 82 + i * 52
        active = i == 1
        if active:
            d.rounded_rectangle((wx + 12, iy - 8, wx + sw - 12, iy + 34), radius=12, fill=(*BLUE_SOFT, 255))
        itxt, ifont = fit_text(d, str(item), "bold" if active else "med", 17, 14, sw - 36)
        d.text((wx + 20, iy), itxt, font=ifont, fill=(*(BLUE if active else TEXT_MUTED), 255))

    mx = wx + sw + 24
    mw = ww - sw - 48
    sy = wy + 84
    d.rounded_rectangle((mx, sy, mx + mw, sy + 56), radius=16, fill=(255, 255, 255, 255), outline=(*BLUE, 255), width=2)
    d.ellipse((mx + 18, sy + 16, mx + 36, sy + 34), outline=(*TEXT_MUTED, 255), width=3)
    d.line([(mx + 34, sy + 32), (mx + 41, sy + 39)], fill=(*TEXT_MUTED, 255), width=3)

    query = str(data.get("query", "YouTube Data API v3"))
    draw_typing_text(d, mx + 52, sy + 15, query, prog(t, 0.12, 0.44), get_font("med", 20, query), TEXT_DARK, "Search...", True, fidx, mw - 66)

    res_p = ease_out_back(prog(t, 0.40, 0.56))
    if res_p > 0.02:
        ry = sy + 86 + int(lerp(24, 0, res_p))
        rh = 295
        d.rounded_rectangle((mx, ry, mx + mw, ry + rh), radius=22, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        draw_pill(d, mx + 22, ry + 22, str(data.get("result_tag", "OFFICIAL"))[:16], BLUE_SOFT, BLUE, font_size=15, pad_x=12, pad_y=6)
        rtitle, rtf = fit_text(d, str(data.get("result_title", "YouTube Data API v3")), "bold", 25, 18, mw - 44)
        d.text((mx + 22, ry + 66), rtitle, font=rtf, fill=(*TEXT_DARK, 255))
        sub_lines = wrap_lines(d, str(data.get("result_sub", "Manage videos, analytics & uploads")), get_font("reg", 18), mw - 44, 2)
        for si, sl in enumerate(sub_lines):
            d.text((mx + 22, ry + 104 + si * 24), sl, font=get_font("reg", 18, sl), fill=(*TEXT_MUTED, 255))

        btn_cx, btn_cy = mx + 122, ry + 220
        clicked = t >= 0.72
        btn_scale = 0.92 if 0.69 <= t <= 0.75 else 1.0
        lbl = str(data.get("btn_after", "✓ Enabled")) if clicked else str(data.get("btn_before", "ENABLE"))
        draw_button(d, btn_cx, btn_cy, 196, 56, lbl, GREEN if clicked else BLUE, scale=btn_scale, font_size=21)

        cur_p = ease_in_out_cubic(prog(t, 0.48, 0.69))
        cx = lerp(mx + mw - 40, btn_cx + 12, cur_p)
        cy = lerp(ry + rh + 70, btn_cy + 4, cur_p)
        draw_cursor(canvas, cx, cy, prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.76:
        draw_toast(canvas, str(data.get("toast", "Enabled Successfully!")), prog(t, 0.76, 0.88))

def render_form_create(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 195 + y_off, 608, 705
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)

    draw_pill(d, cx + 34, cy + 34, str(data.get("step", "STEP 2"))[:14], BLUE_SOFT, BLUE, font_size=16)
    title, tf = fit_text(d, str(data.get("title", "Create New Project")), "bold", 31, 22, cw - 68)
    d.text((cx + 34, cy + 84), title, font=tf, fill=(*TEXT_DARK, 255))
    sub, sf = fit_text(d, str(data.get("subtitle", "Set up your automation workspace")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 128), sub, font=sf, fill=(*TEXT_MUTED, 255))

    fields = data.get("fields") or [
        {"label": "Project Name", "value": "YT-Auto-Studio"},
        {"label": "Target Channel", "value": "@TechWadhSocial"},
    ]
    for i, fld in enumerate(fields[:2]):
        fy = cy + 196 + i * 142
        flbl, flf = fit_text(d, str(fld.get("label", "Field")), "bold", 20, 16, cw - 68)
        d.text((cx + 34, fy), flbl, font=flf, fill=(*TEXT_DARK, 255))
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
        val_txt = str(fld.get("value", ""))
        draw_typing_text(d, cx + 54, fy + 52, val_txt, prog(t, t_start, t_end), get_font("med", 22, val_txt), TEXT_DARK, "Type here...", True, fidx, cw - 110)

    btn_cx, btn_cy = cx + cw // 2, cy + 572
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "✓ Created")) if clicked else str(data.get("btn_before", "Create Project"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, GREEN if clicked else BLUE, scale=btn_scale, radius=18, font_size=24)

    cur_p = ease_in_out_cubic(prog(t, 0.56, 0.69))
    draw_cursor(canvas, lerp(cx + cw - 70, btn_cx + 30, cur_p), lerp(cy + 430, btn_cy + 4, cur_p), prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.75:
        draw_toast(canvas, str(data.get("toast", "Created & Ready!")), prog(t, 0.75, 0.88))

def render_connect_modal(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 190 + y_off, 608, 725
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)

    title, tf = fit_text(d, str(data.get("title", "Connect & Grant Access")), "bold", 30, 22, cw - 68)
    d.text((cx + 34, cy + 36), title, font=tf, fill=(*TEXT_DARK, 255))
    sub, sf = fit_text(d, str(data.get("subtitle", "Select permissions for your AI agent")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 78), sub, font=sf, fill=(*TEXT_MUTED, 255))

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
        bx, by = cx + 68, iy + 39
        if checked:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), fill=(*BLUE, 255))
            d.line([(bx - 7, by), (bx - 2, by + 6), (bx + 8, by - 6)], fill=(255, 255, 255, 255), width=3)
        else:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), outline=(*TEXT_LIGHT, 255), width=3)
        itxt, ifont = fit_text(d, str(item), "med", 21, 16, cw - 150)
        d.text((cx + 102, iy + 25), itxt, font=ifont, fill=(*TEXT_DARK, 255))

    btn_cx, btn_cy = cx + cw // 2, cy + 606
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "✓ Connected")) if clicked else str(data.get("btn_before", "Allow Access"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, GREEN if clicked else BLUE, scale=btn_scale, radius=18, font_size=24)

    cur_p = ease_in_out_cubic(prog(t, 0.54, 0.69))
    draw_cursor(canvas, lerp(cx + 120, btn_cx + 10, cur_p), lerp(cy + 460, btn_cy + 4, cur_p), prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.75:
        draw_toast(canvas, str(data.get("toast", "Account Linked Securely!")), prog(t, 0.75, 0.88))

def render_prompt_copy(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw = 52, 180 + y_off, 616

    paste_card(canvas, cx, cy, cw, 330, radius=28)
    d = ImageDraw.Draw(canvas)
    ctitle, ctf = fit_text(d, str(data.get("card_title", "Automation Prompt")), "bold", 25, 19, cw - 200)
    d.text((cx + 30, cy + 28), ctitle, font=ctf, fill=(*TEXT_DARK, 255))

    copied = t >= 0.42
    cbtn_cx, cbtn_cy = cx + cw - 92, cy + 44
    c_scale = 0.92 if 0.39 <= t <= 0.44 else 1.0
    draw_button(d, cbtn_cx, cbtn_cy, 132, 42, "✓ Copied" if copied else "Copy", GREEN if copied else BLUE, scale=c_scale, radius=12, font_size=18)

    prompt_lines = data.get("prompt_lines") or [
        "1. Analyze last 10 videos CTR & retention",
        "2. Generate 3 viral hooks + thumbnails",
        "3. Auto-schedule best performing slot",
    ]
    d.rounded_rectangle((cx + 28, cy + 84, cx + cw - 28, cy + 296), radius=18, fill=(241, 245, 249, 255))
    for i, ln in enumerate(prompt_lines[:4]):
        pl, pf = fit_text(d, str(ln), "med", 20, 15, cw - 92)
        d.text((cx + 46, cy + 106 + i * 44), pl, font=pf, fill=(*TEXT_DARK, 255))

    by = cy + 372
    paste_card(canvas, cx, by, cw, 324, radius=28)
    d = ImageDraw.Draw(canvas)
    chtitle, chtf = fit_text(d, str(data.get("chat_title", "Gemini Agent")), "bold", 25, 19, cw - 240)
    d.text((cx + 30, by + 28), chtitle, font=chtf, fill=(*TEXT_DARK, 255))
    if t >= 0.72:
        draw_pill(d, cx + cw - 190, by + 24, "Connected", GREEN_SOFT, (5, 150, 105), font_size=16, dot=GREEN)

    d.rounded_rectangle((cx + 28, by + 84, cx + cw - 28, by + 220), radius=18, fill=(*SURFACE_SUB, 255), outline=(*(BLUE if t >= 0.52 else BORDER), 255), width=2)
    paste_text = str(data.get("paste_text", "Run YouTube Automation Workflow..."))
    if t >= 0.52:
        draw_typing_text(d, cx + 48, by + 112, paste_text, prog(t, 0.52, 0.74), get_font("med", 21, paste_text), TEXT_DARK, "", True, fidx, cw - 96)
    else:
        d.text((cx + 48, by + 112), "Paste prompt here...", font=get_font("reg", 21), fill=(*TEXT_LIGHT, 255))

    draw_button(d, cx + cw - 104, by + 268, 152, 46, "✓ Running" if t >= 0.78 else "Send →", GREEN if t >= 0.78 else BLUE, radius=14, font_size=20)

    if t < 0.50:
        p1 = ease_in_out_cubic(prog(t, 0.14, 0.39))
        draw_cursor(canvas, lerp(cx + 200, cbtn_cx, p1), lerp(cy + 260, cbtn_cy, p1), prog(t, 0.40, 0.60) if t >= 0.40 else -1.0)
    else:
        p2 = ease_in_out_cubic(prog(t, 0.50, 0.75))
        draw_cursor(canvas, lerp(cbtn_cx, cx + cw - 104, p2), lerp(cbtn_cy, by + 268, p2), prog(t, 0.76, 0.96) if t >= 0.76 else -1.0)

def render_chat_demo(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    """Interactive AI Chat bubble flow: User types -> Thinking pulse -> AI output card."""
    enter = ease_out_back(prog(t, 0.0, 0.15))
    y_off = int(lerp(50, 0, enter))
    wx, wy, ww, wh = 46, 178 + y_off, 628, 745
    paste_card(canvas, wx, wy, ww, wh, radius=30)
    d = ImageDraw.Draw(canvas)
    draw_window_chrome(d, wx, wy, ww, str(data.get("window_title", "Gemini AI Assistant")))

    # User message bubble (right-aligned blue pill)
    user_msg = str(data.get("user_prompt", "Analyze my top 5 videos and write 3 viral hooks"))
    u_p = prog(t, 0.08, 0.32)
    if u_p > 0.01:
        ux, uy, uw, uh = wx + 100, wy + 84, ww - 130, 104
        d.rounded_rectangle((ux, uy, ux + uw, uy + uh), radius=22, fill=(*BLUE, 255))
        shown = user_msg[: max(1, int(len(user_msg) * u_p))]
        ulines = wrap_lines(d, shown, get_font("med", 21, shown), uw - 40, 3)
        for i, ln in enumerate(ulines):
            d.text((ux + 20, uy + 18 + i * 28), ln, font=get_font("med", 21, ln), fill=(255, 255, 255, 255))

    # Thinking indicator between 0.34 and 0.48
    if 0.34 <= t < 0.48:
        tx, ty = wx + 32, wy + 220
        d.rounded_rectangle((tx, ty, tx + 168, ty + 54), radius=20, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        for di in range(3):
            bounce = int(math.sin((t * 18) - di * 1.1) * 5)
            d.ellipse((tx + 38 + di * 34, ty + 21 + bounce, tx + 50 + di * 34, ty + 33 + bounce), fill=(*BLUE, 255))

    # AI Response Card pops in at t >= 0.46
    ai_p = ease_out_back(prog(t, 0.46, 0.62))
    if ai_p > 0.02:
        ax, ay, aw, ah = wx + 30, wy + 218 + int(lerp(34, 0, ai_p)), ww - 60, 488
        d.rounded_rectangle((ax, ay, ax + aw, ay + ah), radius=24, fill=(*SURFACE_SUB, 255), outline=(*BORDER, 255), width=2)
        draw_pill(d, ax + 22, ay + 20, str(data.get("ai_badge", "AI GENERATED"))[:16], PURPLE_SOFT, PURPLE, font_size=15, pad_x=12, pad_y=6)
        atitle, atf = fit_text(d, str(data.get("ai_title", "Ready-to-Post Action Plan")), "bold", 25, 18, aw - 44)
        d.text((ax + 22, ay + 66), atitle, font=atf, fill=(*TEXT_DARK, 255))

        bullets = data.get("ai_points") or [
            "Hook #1: Stop editing manually — let AI do it",
            "Best upload slot: Thu & Sun at 7:30 PM",
            "Projected CTR boost: +42% with clean UI cards",
        ]
        for bi, b in enumerate(bullets[:3]):
            bp = ease_out_cubic(prog(t, 0.56 + bi * 0.09, 0.68 + bi * 0.09))
            if bp <= 0.01:
                continue
            by = ay + 116 + bi * 92 + int(lerp(18, 0, bp))
            d.rounded_rectangle((ax + 22, by, ax + aw - 22, by + 76), radius=16, fill=(255, 255, 255, 255), outline=(*BORDER, 255), width=2)
            d.ellipse((ax + 40, by + 26, ax + 64, by + 50), fill=(*GREEN_SOFT, 255))
            d.text((ax + 46, by + 26), "✓", font=get_font("bold", 18), fill=(5, 150, 105, 255))
            blines = wrap_lines(d, str(b), get_font("med", 19), aw - 110, 2)
            for li, bl in enumerate(blines):
                d.text((ax + 78, by + 16 + li * 24), bl, font=get_font("med", 19, bl), fill=(*TEXT_DARK, 255))

        # Action button at bottom of AI card
        btn_cx, btn_cy = ax + aw // 2, ay + ah - 44
        clicked = t >= 0.84
        draw_button(d, btn_cx, btn_cy, aw - 44, 54, "✓ Applied to Workflow" if clicked else str(data.get("btn_label", "Apply Plan")), GREEN if clicked else BLUE, radius=16, font_size=20)
        cur_p = ease_in_out_cubic(prog(t, 0.72, 0.82))
        if t >= 0.70:
            draw_cursor(canvas, lerp(ax + aw - 60, btn_cx, cur_p), lerp(ay + ah + 50, btn_cy, cur_p), prog(t, 0.83, 0.98) if t >= 0.83 else -1.0)

def render_comparison_split(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    """Before vs After / Old Way vs AI Way high-contrast split comparison."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Old Way vs AI Automation")), "bold", 33, 22, W - 80)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 154), title, font=tf, fill=(*TEXT_DARK, 255))

    # Top card: Old / Manual Way (Red accent)
    p1 = ease_out_back(prog(t, 0.06, 0.22))
    ox, oy, ow, oh = 52, 228 + int(lerp(40, 0, p1)), 616, 305
    paste_card(canvas, ox, oy, ow, oh, radius=28, border=RED_SOFT)
    d = ImageDraw.Draw(canvas)
    draw_pill(d, ox + 28, oy + 24, str(data.get("bad_badge", "BEFORE • MANUAL"))[:22], RED_SOFT, RED, font_size=16)
    bad_items = data.get("bad_items") or ["4+ hours scripting & editing daily", "Low consistency & missed uploads", "Guessing thumbnails & titles"]
    for i, it in enumerate(bad_items[:3]):
        iy = oy + 82 + i * 68
        d.rounded_rectangle((ox + 28, iy, ox + ow - 28, iy + 54), radius=14, fill=(254, 242, 242, 255))
        d.text((ox + 46, iy + 13), "✕", font=get_font("bold", 22), fill=(*RED, 255))
        txt, f = fit_text(d, str(it), "med", 20, 15, ow - 120)
        d.text((ox + 82, iy + 15), txt, font=f, fill=(*TEXT_DARK, 255))

    # Bottom card: New / AI Way (Green/Blue winning accent)
    p2 = ease_out_back(prog(t, 0.26, 0.44))
    if p2 > 0.02:
        nx, ny, nw, nh = 52, 566 + int(lerp(48, 0, p2)), 616, 336
        paste_card(canvas, nx, ny, nw, nh, radius=28, border=GREEN if t >= 0.55 else BORDER, shadow_alpha=46)
        d = ImageDraw.Draw(canvas)
        draw_pill(d, nx + 28, ny + 24, str(data.get("good_badge", "AFTER • AI STUDIO"))[:22], GREEN_SOFT, (5, 150, 105), font_size=16, dot=GREEN)
        good_items = data.get("good_items") or ["Full reel ready in 3 minutes flat", "Auto-scheduled at peak hours", "Data-backed viral hooks & SEO"]
        for i, it in enumerate(good_items[:3]):
            gp = ease_out_cubic(prog(t, 0.42 + i * 0.12, 0.56 + i * 0.12))
            if gp <= 0.01:
                continue
            iy = ny + 84 + i * 74 + int(lerp(16, 0, gp))
            d.rounded_rectangle((nx + 28, iy, nx + nw - 28, iy + 58), radius=14, fill=(236, 253, 245, 255))
            d.ellipse((nx + 44, iy + 15, nx + 72, iy + 43), fill=(*GREEN, 255))
            d.text((nx + 51, iy + 16), "✓", font=get_font("bold", 19), fill=(255, 255, 255, 255))
            txt, f = fit_text(d, str(it), "bold", 21, 15, nw - 126)
            d.text((nx + 88, iy + 16), txt, font=f, fill=(*TEXT_DARK, 255))

def render_feature_cards(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Automated Weekly Workflow")), "bold", 33, 22, W - 80)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 160), title, font=tf, fill=(*TEXT_DARK, 255))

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
        "amber": (AMBER, AMBER_SOFT),
        "red": (RED, RED_SOFT),
    }
    for i, c in enumerate(cards[:4]):
        p = ease_out_back(prog(t, 0.08 + i * 0.14, 0.28 + i * 0.14))
        if p <= 0.01:
            continue
        x = 52
        y = 242 + i * 172 + int(lerp(42, 0, p))
        cw, ch = 616, 146
        paste_card(canvas, x, y, cw, ch, radius=26)
        d = ImageDraw.Draw(canvas)
        fg, bg = palette.get(str(c.get("color", "blue")), (BLUE, BLUE_SOFT))
        d.rounded_rectangle((x + 24, y + 28, x + 114, y + 118), radius=22, fill=(*bg, 255))
        tag, tgf = fit_text(d, str(c.get("tag", f"0{i+1}"))[:5], "bold", 23, 15, 78)
        ttw, tth = text_size(d, tag, tgf)
        d.text((x + 69 - ttw // 2, y + 73 - tth // 2 - 2), tag, font=tgf, fill=(*fg, 255))

        ct, ctf = fit_text(d, str(c.get("title", "")), "bold", 24, 17, cw - 275)
        cs, csf = fit_text(d, str(c.get("sub", "")), "reg", 18, 14, cw - 275)
        d.text((x + 136, y + 34), ct, font=ctf, fill=(*TEXT_DARK, 255))
        d.text((x + 136, y + 74), cs, font=csf, fill=(*TEXT_MUTED, 255))

        st = str(c.get("status", "Done"))[:10]
        draw_pill(d, x + cw - 126, y + 52, st, GREEN_SOFT, (5, 150, 105), font_size=15, pad_x=14, pad_y=7)

def render_viral_cta(canvas: Image.Image, data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))

    px, py, pw, ph = 56, 210 + y_off, 608, 176
    paste_card(canvas, px, py, pw, ph, radius=30)
    d = ImageDraw.Draw(canvas)
    d.ellipse((px + 30, py + 40, px + 126, py + 136), fill=(*BLUE, 255))
    initials = str(data.get("initials", "TW"))[:2].upper()
    iw, ih = text_size(d, initials, get_font("bold", 36))
    d.text((px + 78 - iw // 2, py + 88 - ih // 2 - 2), initials, font=get_font("bold", 36), fill=(255, 255, 255, 255))

    hnd, hf = fit_text(d, str(data.get("handle", "@TechWadh")), "bold", 27, 19, pw - 320)
    bio, bf = fit_text(d, str(data.get("bio", "Daily AI & Automation Reels")), "reg", 19, 15, pw - 320)
    d.text((px + 148, py + 48), hnd, font=hf, fill=(*TEXT_DARK, 255))
    d.text((px + 148, py + 90), bio, font=bf, fill=(*TEXT_MUTED, 255))

    followed = t >= 0.34
    fbtn_cx, fbtn_cy = px + pw - 96, py + 88
    f_scale = 0.90 if 0.31 <= t <= 0.36 else 1.0
    draw_button(d, fbtn_cx, fbtn_cy, 146, 52, "Following" if followed else "Follow", (15, 23, 42) if followed else BLUE, scale=f_scale, radius=26, font_size=20)

    cx, cy, cw, ch = 56, 430 + y_off, 608, 365
    paste_card(canvas, cx, cy, cw, ch, radius=30)
    d = ImageDraw.Draw(canvas)
    ct, ctf = fit_text(d, str(data.get("cta_title", "Get Full Setup Link in DM")), "bold", 27, 20, cw - 68)
    cs, csf = fit_text(d, str(data.get("cta_sub", "Comment the keyword below:")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 34), ct, font=ctf, fill=(*TEXT_DARK, 255))
    d.text((cx + 34, cy + 78), cs, font=csf, fill=(*TEXT_MUTED, 255))

    d.rounded_rectangle((cx + 34, cy + 138, cx + cw - 34, cy + 216), radius=20, fill=(*SURFACE_SUB, 255), outline=(*(BLUE if t >= 0.44 else BORDER), 255), width=3 if t >= 0.44 else 2)
    keyword = str(data.get("keyword", "YOUTUBE"))
    draw_typing_text(d, cx + 56, cy + 162, keyword, prog(t, 0.44, 0.66), get_font("bold", 27, keyword), BLUE, "Add a comment...", True, fidx, cw - 112)

    posted = t >= 0.78
    pbtn_cx, pbtn_cy = cx + cw // 2, cy + 288
    p_scale = 0.92 if 0.75 <= t <= 0.80 else 1.0
    draw_button(d, pbtn_cx, pbtn_cy, cw - 68, 62, "✓ Posted — Check DM!" if posted else "Post Comment", GREEN if posted else BLUE, scale=p_scale, radius=18, font_size=23)

    if t < 0.46:
        p1 = ease_in_out_cubic(prog(t, 0.08, 0.31))
        draw_cursor(canvas, lerp(px + 200, fbtn_cx, p1), lerp(py + 220, fbtn_cy, p1), prog(t, 0.32, 0.46) if t >= 0.32 else -1.0)
    else:
        p2 = ease_in_out_cubic(prog(t, 0.56, 0.75))
        draw_cursor(canvas, lerp(fbtn_cx, pbtn_cx + 20, p2), lerp(fbtn_cy, pbtn_cy + 4, p2), prog(t, 0.76, 0.96) if t >= 0.76 else -1.0)

    if t >= 0.80:
        draw_toast(canvas, str(data.get("toast", "Link sent to your DM!")), prog(t, 0.80, 0.92))

SCENE_RENDERERS = {
    "hero_metrics": render_hero_metrics,
    "app_search": render_app_search,
    "form_create": render_form_create,
    "connect_modal": render_connect_modal,
    "prompt_copy": render_prompt_copy,
    "chat_demo": render_chat_demo,
    "comparison_split": render_comparison_split,
    "feature_cards": render_feature_cards,
    "viral_cta": render_viral_cta,
}

SCENE_CLICK_TIMES = {
    "hero_metrics": [0.04],
    "app_search": [0.71],
    "form_create": [0.71],
    "connect_modal": [0.15, 0.26, 0.37, 0.48, 0.71],
    "prompt_copy": [0.41, 0.77],
    "chat_demo": [0.46, 0.83],
    "comparison_split": [0.28, 0.55],
    "feature_cards": [0.10, 0.24, 0.38, 0.52],
    "viral_cta": [0.33, 0.77],
}

# ---------------------------------------------------------------------------
# Procedural UI Click / Pop + Soft Transition Whoosh SFX Synthesizer
# ---------------------------------------------------------------------------

def synthesize_sfx_wav(
    out_wav: Path,
    total_duration: float,
    click_timestamps: list[float],
    transition_timestamps: list[float],
) -> None:
    sr = 44100
    n_samples = max(1, int(total_duration * sr))
    buf = [0.0] * n_samples

    # Crisp Apple-like tactile UI click/pop
    click_len = int(0.052 * sr)
    for ts in click_timestamps:
        start = int(ts * sr)
        for i in range(click_len):
            idx = start + i
            if 0 <= idx < n_samples:
                t = i / sr
                env = math.exp(-t * 90.0)
                val = 0.26 * env * (math.sin(2 * math.pi * 680 * t) + 0.5 * math.sin(2 * math.pi * 1360 * t))
                buf[idx] = max(-0.95, min(0.95, buf[idx] + val))

    # Subtle airy upward swoosh on scene transitions
    whoosh_len = int(0.18 * sr)
    for ts in transition_timestamps:
        start = max(0, int((ts - 0.08) * sr))
        for i in range(whoosh_len):
            idx = start + i
            if 0 <= idx < n_samples:
                u = i / whoosh_len
                env = math.sin(u * math.pi) ** 2
                freq = lerp(240.0, 520.0, u)
                val = 0.11 * env * math.sin(2 * math.pi * freq * (i / sr))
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
# Audio helpers for InfoReel --job mode
# ---------------------------------------------------------------------------

def probe_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(media_path)],
        text=True,
    ).strip()
    return max(0.5, float(out))

def find_scene_audio(job_dir: Path, idx_1based: int) -> Path | None:
    stem = job_dir / f"s{idx_1based:02d}"
    for ext in (".mp3", ".wav", ".m4a", ".ogg"):
        p = stem.with_suffix(ext)
        if p.is_file() and p.stat().st_size > 200:
            return p
    return None

def build_concat_narration(scene_audios: list[tuple[Path | None, float]], out_wav: Path, tmp_dir: Path) -> bool:
    """Normalizes each scene's narration to its exact frame-aligned duration and concats to one WAV."""
    if not any(a is not None for a, _ in scene_audios):
        return False
    parts: list[Path] = []
    for i, (apath, target_dur) in enumerate(scene_audios):
        part = tmp_dir / f"vo_{i:02d}.wav"
        if apath is not None:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(apath),
                    "-af", f"apad=whole_dur={target_dur:.4f},atrim=0:{target_dur:.4f}",
                    "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
                    str(part),
                ],
                check=True,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                    "-t", f"{target_dur:.4f}",
                    "-c:a", "pcm_s16le",
                    str(part),
                ],
                check=True,
            )
        parts.append(part)
    concat_txt = tmp_dir / "vo_concat.txt"
    concat_txt.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    return True

# ---------------------------------------------------------------------------
# Main Render Pipeline (Zero Temp PNGs — Pipes directly to FFmpeg)
# ---------------------------------------------------------------------------

def render_project(
    spec: dict[str, Any],
    out_mp4: Path,
    cover_jpg: Path | None = None,
    preview: bool = False,
    progress_file: Path | None = None,
    scene_audios: list[Path | None] | None = None,
    bgm_path: Path | None = None,
) -> dict[str, Any]:
    scenes = spec.get("scenes", [])
    if not scenes:
        raise ValueError("No scenes provided in UI Studio spec")

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    handle = str(spec.get("handle", "")).strip()

    # Compute exact frame counts, audio alignment, click & transition timestamps
    plan = []
    cur_t = 0.0
    clicks: list[float] = []
    transitions: list[float] = []
    audio_entries: list[tuple[Path | None, float]] = []

    for idx, sc in enumerate(scenes):
        stype = str(sc.get("type", "hero_metrics"))
        if stype not in SCENE_RENDERERS:
            stype = "hero_metrics"
        apath = scene_audios[idx] if (scene_audios and idx < len(scene_audios)) else None
        if apath is not None:
            dur = max(1.8, probe_duration(apath) + 0.20)
        else:
            dur = max(1.8, float(sc.get("duration", 4.0)))
        n_frames = max(12, int(round(dur * FPS)))
        actual_dur = n_frames / FPS
        if idx > 0:
            transitions.append(cur_t)
        for ct in SCENE_CLICK_TIMES.get(stype, []):
            clicks.append(cur_t + ct * actual_dur)
        plan.append((idx, stype, sc, n_frames, actual_dur))
        audio_entries.append((apath, actual_dur))
        cur_t += actual_dur

    total_dur = cur_t
    total_frames = sum(p[3] for p in plan)
    rw, rh = (540, 960) if preview else (OUT_W, OUT_H)

    with tempfile.TemporaryDirectory(prefix="ui_studio_") as tmpdir:
        tmp = Path(tmpdir)
        sfx_wav = tmp / "ui_sfx.wav"
        synthesize_sfx_wav(sfx_wav, total_dur, clicks, transitions)

        vo_wav = tmp / "vo_all.wav"
        has_voice = False
        if scene_audios:
            has_voice = build_concat_narration(audio_entries, vo_wav, tmp)
        elif spec.get("audio_path") and Path(spec["audio_path"]).is_file():
            vo_wav = Path(spec["audio_path"])
            has_voice = True

        has_bgm = bool(bgm_path and Path(bgm_path).is_file())

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(sfx_wav),
        ]
        if has_voice and has_bgm:
            cmd += ["-i", str(vo_wav), "-stream_loop", "-1", "-i", str(bgm_path)]
            cmd += [
                "-filter_complex",
                "[1:a]volume=0.72[sfx];[2:a]volume=1.05[vo];[3:a]volume=0.09[bgm];[vo][sfx][bgm]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        elif has_voice:
            cmd += ["-i", str(vo_wav)]
            cmd += [
                "-filter_complex",
                "[1:a]volume=0.72[sfx];[2:a]volume=1.05[vo];[vo][sfx]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",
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
            "-t", f"{total_dur:.4f}",
            "-movflags", "+faststart",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        cover_saved = False
        global_frame = 0
        prev_last_rgb: Image.Image | None = None

        try:
            for idx, stype, sc, n_frames, _ in plan:
                if progress_file is not None:
                    atomic_write(progress_file, {"scene": idx + 1, "of": len(plan), "type": stype})
                renderer = SCENE_RENDERERS[stype]
                caption = str(sc.get("caption", ""))
                data = sc.get("data", {})
                last_rgb_this: Image.Image | None = None

                for fi in range(n_frames):
                    t_norm = fi / max(1, n_frames - 1)
                    overall_p = global_frame / max(1, total_frames - 1)
                    canvas = make_bg_frame(global_frame / FPS)
                    renderer(canvas, data, t_norm, global_frame)
                    draw_hud(canvas, overall_p, idx, len(plan), handle)
                    if caption:
                        draw_captions(canvas, caption, t_norm)
                    rgb = canvas.convert("RGB")

                    # Smooth slide-fade transition from previous scene's final frame
                    if prev_last_rgb is not None and fi < TRANS_FRAMES:
                        alpha = ease_out_cubic((fi + 1) / (TRANS_FRAMES + 1))
                        out_frame = Image.blend(prev_last_rgb, rgb, alpha)
                    else:
                        out_frame = rgb

                    if cover_jpg and not cover_saved and idx == 0 and fi == int(n_frames * 0.65):
                        out_frame.resize((OUT_W, OUT_H), LANCZOS).save(cover_jpg, quality=92)
                        cover_saved = True

                    proc.stdin.write(out_frame.tobytes())
                    last_rgb_this = rgb
                    global_frame += 1

                prev_last_rgb = last_rgb_this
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
        "scenes": len(plan),
        "resolution": f"{rw}x{rh}",
        "fps": FPS,
        "has_voice": has_voice,
        "fonts": _discover_fonts(),
    }

# ---------------------------------------------------------------------------
# InfoReel Job Runner (--job <job_dir> [--preview])
# ---------------------------------------------------------------------------

def write_social_files(job_dir: Path, plan_obj: dict[str, Any]) -> None:
    try:
        import render as legacy_render
        legacy_render.write_social_caption(job_dir, plan_obj, "")
        return
    except Exception:
        pass
    title = str(plan_obj.get("title_en", "Tech Explainer"))
    lines = "\n".join(str(s.get("caption_roman") or s.get("line", "")) for s in plan_obj.get("scenes", []))
    (job_dir / "caption.txt").write_text(f"{title}\n\n{lines}\n", encoding="utf-8")

def run_inforeel_job(job_dir: Path, preview: bool = False) -> None:
    job_dir = job_dir.resolve()
    status_file = job_dir / ("motion_preview.status" if preview else "render.status")
    progress_file = job_dir / ("ui_studio_preview_progress.json" if preview else "ui_studio_progress.json")
    lock_path = Path(tempfile.gettempdir()) / f"uistudio_{job_dir.name}.lock"

    with lock_path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        atomic_write(status_file, "RUNNING")
        try:
            plan_obj = read_json(job_dir / "plan.json")
            if not isinstance(plan_obj, dict) or not plan_obj.get("scenes"):
                raise ValueError("Missing or invalid plan.json")

            brand = read_json(job_dir / "brand.snapshot.json", {}) or {}
            handle = str(brand.get("handle", "")).strip()

            default_cycle = [
                "hero_metrics", "app_search", "form_create", "connect_modal",
                "prompt_copy", "chat_demo", "comparison_split", "feature_cards", "viral_cta",
            ]
            spec_scenes = []
            scene_audios: list[Path | None] = []

            for i, sc in enumerate(plan_obj["scenes"]):
                ui = sc.get("ui") if isinstance(sc.get("ui"), dict) else {}
                stype = str(ui.get("type") or "").strip()
                if stype not in SCENE_RENDERERS:
                    stype = "viral_cta" if i == len(plan_obj["scenes"]) - 1 else default_cycle[i % len(default_cycle)]
                data = ui.get("data") if isinstance(ui.get("data"), dict) else {}
                caption = str(sc.get("caption_roman") or sc.get("caption_en") or sc.get("line") or "").strip()
                spec_scenes.append({
                    "type": stype,
                    "duration": 4.2,
                    "caption": caption,
                    "data": data,
                })
                scene_audios.append(find_scene_audio(job_dir, i + 1))

            spec = {"title": str(plan_obj.get("title_en", "")), "handle": handle, "scenes": spec_scenes}
            out_mp4 = job_dir / ("ui_studio_preview.mp4" if preview else "final.mp4")
            cover_jpg = None if preview else (job_dir / "cover.jpg")

            # Optional local BGM if user placed bgm.mp3 in NewsReel/assets
            bgm = None
            if not preview:
                assets = job_dir.parent / "assets"
                for name in ("bgm_tech.mp3", "bgm_upbeat.mp3", "bgm_calm.mp3", "bgm.mp3"):
                    cand = assets / name
                    if cand.is_file() and cand.stat().st_size > 2000:
                        bgm = cand
                        break

            info = render_project(
                spec,
                out_mp4,
                cover_jpg=cover_jpg,
                preview=preview,
                progress_file=progress_file,
                scene_audios=scene_audios,
                bgm_path=bgm,
            )
            if not preview:
                write_social_files(job_dir, plan_obj)
                atomic_write(job_dir / "ui_studio_layout.json", info)
            atomic_write(status_file, "OK")
        except Exception as e:
            atomic_write(status_file, "ERROR " + str(e)[-1200:])
            raise

def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--job":
        run_inforeel_job(Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--probe":
        print(f"{VERSION} pillow")
        return
    if len(sys.argv) < 3:
        print("Usage:\n  python ui_studio.py --job <job_dir> [--preview]\n  python ui_studio.py <spec.json> <output.mp4> [--preview] [--cover cover.jpg]")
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
