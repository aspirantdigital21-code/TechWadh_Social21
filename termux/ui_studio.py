#!/usr/bin/env python3
"""Viral UI Studio 4.0 (120 Themes · 21 Structural Concept Engines · 4 Visual Worlds).

Breaks out of single centered-box templates by combining:
- 21 distinct structural layouts:
    NEW Non-Card / Visual Archetypes (7):
      bento_grid, bar_chart, radial_gauge, node_flow, dm_thread,
      swipe_stack, split_headline (with optional real photo embed)
    Non-SaaS / Editorial (5):
      kinetic_hook, lockscreen_alerts, code_terminal, editorial_quote, step_timeline
    Interactive SaaS / App UI (9):
      hero_metrics, app_search, form_create, connect_modal, prompt_copy,
      chat_demo, comparison_split, feature_cards, viral_cta
- 4 distinct HUD Visual Worlds (saas_bar, minimal_none, editorial_masthead, cyber_telemetry)
- 120 contrast-verified themes with 40-reel anti-repeat history
- 5 transitions (applied BEFORE captions -> zero caption ghosting)
- 4 caption styles + validated font loader + crisp vector icons + fast phone encoding
"""

from __future__ import annotations

import fcntl
import json
import math
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import ui_themes

VERSION = "4.0.0"
W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
TRANS_FRAMES = 6
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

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
# Validated Font Discovery
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_FONT_PATHS: dict[str, str | None] | None = None

def _is_valid_ttf(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 4096:
        return False
    try:
        ImageFont.truetype(str(path), 24)
        return True
    except Exception:
        return False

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
    candidates_mono = [
        Path("/system/fonts/DroidSansMono.ttf"),
        Path("/system/fonts/RobotoMono-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansMono.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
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
            if _is_valid_ttf(p):
                return str(p)
        sys_fonts = Path("/system/fonts")
        if sys_fonts.is_dir():
            for pat in ("Roboto*.ttf", "*Sans*.ttf"):
                for p in sorted(sys_fonts.glob(pat)):
                    if _is_valid_ttf(p):
                        return str(p)
        return None

    reg = pick(candidates_reg)
    bold = pick(candidates_bold) or reg
    med = pick(candidates_med) or bold or reg
    mono = pick(candidates_mono) or reg
    hi = pick(candidates_hi) or bold
    _FONT_PATHS = {"reg": reg, "med": med, "bold": bold, "mono": mono, "hi": hi}
    return _FONT_PATHS

def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in text)

def _clean_glyphs(text: str) -> str:
    s = str(text or "")
    s = s.replace("✓", "").replace("✔", "").replace("✕", "x").replace("✖", "x")
    s = s.replace("→", "->").replace("•", "-")
    return " ".join(s.split())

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
    words = _clean_glyphs(text).split()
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
    if lines:
        last = lines[-1]
        while len(last) > 3 and text_size(draw, last, font)[0] > max_w:
            last = last[:-2].rstrip() + "..."
        lines[-1] = last
    return lines

def fit_text(draw: ImageDraw.ImageDraw, text: str, weight: str, max_size: int, min_size: int, max_w: int) -> tuple[str, Any]:
    s = _clean_glyphs(text)
    for sz in range(max_size, min_size - 1, -2):
        f = get_font(weight, sz, s)
        if text_size(draw, s, f)[0] <= max_w:
            return s, f
    f = get_font(weight, min_size, s)
    while len(s) > 3 and text_size(draw, s, f)[0] > max_w:
        s = s[:-2].rstrip() + "..."
    return s, f

# ---------------------------------------------------------------------------
# Vector Icon Primitives
# ---------------------------------------------------------------------------

def draw_check_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int = 12, color: tuple[int, int, int] = (255, 255, 255), width: int = 3) -> None:
    s = size
    draw.line([(cx - int(s * 0.55), cy), (cx - int(s * 0.12), cy + int(s * 0.45)), (cx + int(s * 0.62), cy - int(s * 0.45))], fill=(*color, 255), width=width, joint="curve")

def draw_cross_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int = 10, color: tuple[int, int, int] = (239, 68, 68), width: int = 3) -> None:
    r = size // 2
    draw.line([(cx - r, cy - r), (cx + r, cy + r)], fill=(*color, 255), width=width)
    draw.line([(cx + r, cy - r), (cx - r, cy + r)], fill=(*color, 255), width=width)

# ---------------------------------------------------------------------------
# Theme-Aware Background & Card Primitives (Cached per theme)
# ---------------------------------------------------------------------------

_BG_CACHE: dict[str, Image.Image] = {}
_CARD_SHADOW_CACHE: dict[tuple[int, int, int, int], Image.Image] = {}

def make_bg_frame(theme: dict[str, Any]) -> Image.Image:
    tid = theme["id"]
    if tid in _BG_CACHE:
        return _BG_CACHE[tid].copy()

    bg_top, bg_mid, bg_bot = theme["bg_top"], theme["bg_mid"], theme["bg_bot"]
    bg = Image.new("RGBA", (W, H), (*bg_bot, 255))
    draw = ImageDraw.Draw(bg)
    for y in range(H):
        f = y / (H - 1)
        if f < 0.55:
            k = f / 0.55
            col = tuple(int(lerp(bg_top[i], bg_mid[i], k)) for i in range(3))
        else:
            k = (f - 0.55) / 0.45
            col = tuple(int(lerp(bg_mid[i], bg_bot[i], k)) for i in range(3))
        draw.line([(0, y), (W, y)], fill=(*col, 255))

    orbs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(orbs)
    oc = theme["orbs"]
    od.ellipse((-120, -100, 380, 400), fill=tuple(oc[0]))
    od.ellipse((420, 60, 860, 500), fill=tuple(oc[1]))
    od.ellipse((-80, 680, 340, 1100), fill=tuple(oc[2]))
    od.ellipse((380, 760, 840, 1220), fill=tuple(oc[3]))
    orbs = orbs.filter(ImageFilter.GaussianBlur(radius=64))
    bg = Image.alpha_composite(bg, orbs)

    tex = theme.get("texture", "bokeh_dots")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(ov)
    line_col = (255, 255, 255, 20) if theme["mode"] == "dark" else (148, 163, 184, 34)
    if tex == "bokeh_dots":
        for gx in range(28, W, 36):
            for gy in range(28, H, 36):
                td.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=line_col)
    elif tex == "blueprint_grid":
        for gx in range(0, W, 48):
            td.line([(gx, 0), (gx, H)], fill=line_col, width=1)
        for gy in range(0, H, 48):
            td.line([(0, gy), (W, gy)], fill=line_col, width=1)
    elif tex == "diagonal_mesh":
        for offset in range(-H, W + H, 64):
            td.line([(offset, 0), (offset + H, H)], fill=line_col, width=1)
    bg = Image.alpha_composite(bg, ov)

    if len(_BG_CACHE) > 4:
        _BG_CACHE.clear()
    _BG_CACHE[tid] = bg
    return bg.copy()

def paste_card(
    canvas: Image.Image,
    theme: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int | None = None,
    fill: tuple[int, int, int] | None = None,
    border: tuple[int, int, int] | None = None,
    force_border: bool = True,
) -> None:
    r = theme.get("card_radius", 28) if radius is None else radius
    c_fill = theme["card_bg"] if fill is None else fill
    c_border = theme["border"] if (border is None and force_border) else border
    style = theme.get("card_style", "elevated")
    sh_alpha = theme.get("shadow_alpha", 34)

    if style == "brutal":
        d = ImageDraw.Draw(canvas)
        sh_col = (0, 0, 0, 120) if theme["mode"] == "dark" else (15, 23, 42, 46)
        d.rounded_rectangle((x + 8, y + 10, x + w + 8, y + h + 10), radius=r, fill=sh_col)
        d.rounded_rectangle((x, y, x + w, y + h), radius=r, fill=(*c_fill, 255), outline=(*(c_border or theme["border"]), 255), width=3)
        return

    pad = 36
    key = (w, h, r, sh_alpha)
    sh = _CARD_SHADOW_CACHE.get(key)
    if sh is None:
        sh = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle((pad, pad + 10, pad + w, pad + h + 10), radius=r, fill=(0, 0, 0, sh_alpha))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=16))
        if len(_CARD_SHADOW_CACHE) > 64:
            _CARD_SHADOW_CACHE.clear()
        _CARD_SHADOW_CACHE[key] = sh

    canvas.alpha_composite(sh, (x - pad, y - pad))
    draw = ImageDraw.Draw(canvas)
    bw = 2 if (c_border and style != "bordered") else (3 if c_border else 0)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=r, fill=(*c_fill, 255), outline=(*c_border, 255) if c_border else None, width=bw)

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
    clean = _clean_glyphs(text)
    f = get_font("bold", font_size, clean)
    tw, th = text_size(draw, clean, f)
    dot_w = 18 if dot else 0
    pw = tw + pad_x * 2 + dot_w
    ph = th + pad_y * 2
    draw.rounded_rectangle((x, y, x + pw, y + ph), radius=ph // 2, fill=(*bg, 255))
    tx = x + pad_x
    if dot:
        cy = y + ph // 2
        draw.ellipse((tx, cy - 5, tx + 10, cy + 5), fill=(*dot, 255))
        tx += 18
    draw.text((tx, y + pad_y - 2), clean, font=f, fill=(*fg, 255))
    return pw, ph

def _btn_fg(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (15, 23, 42) if lum > 175 else (255, 255, 255)

def draw_button(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    w: int,
    h: int,
    label: str,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int] | None = None,
    scale: float = 1.0,
    radius: int = 16,
    font_size: int = 24,
    checked: bool = False,
) -> tuple[int, int, int, int]:
    raw_lbl = str(label or "")
    has_check = checked or raw_lbl.strip().startswith(("✓", "✔"))
    clean_lbl = _clean_glyphs(raw_lbl)
    c_fg = _btn_fg(bg) if fg is None else fg
    sw, sh = int(w * scale), int(h * scale)
    x0, y0 = cx - sw // 2, cy - sh // 2
    x1, y1 = x0 + sw, y0 + sh
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=(*bg, 255))

    icon_space = 28 if has_check else 0
    lbl, f = fit_text(draw, clean_lbl, "bold", max(14, int(font_size * scale)), 14, max(40, sw - 24 - icon_space))
    tw, th = text_size(draw, lbl, f)
    total_w = tw + icon_space
    tx = cx - total_w // 2
    if has_check:
        draw_check_icon(draw, tx + 9, cy, size=11, color=c_fg, width=3)
        tx += icon_space
    draw.text((tx, cy - th // 2 - 2), lbl, font=f, fill=(*c_fg, 255))
    return x0, y0, x1, y1

def draw_cursor(canvas: Image.Image, theme: dict[str, Any], x: float, y: float, click_t: float = -1.0) -> None:
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    acc = theme["accent"]

    if 0.0 <= click_t <= 1.0:
        r = int(lerp(8, 54, ease_out_cubic(click_t)))
        alpha = int(lerp(195, 0, click_t))
        od.ellipse((x - r, y - r, x + r, y + r), outline=(*acc, alpha), width=4)
        r2 = int(lerp(4, 30, ease_out_cubic(click_t)))
        od.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(*acc, alpha // 4))

    press = 0.84 if 0.0 <= click_t <= 0.25 else 1.0
    pts = [(0, 0), (0, 34), (9, 26), (16, 39), (21, 36), (14, 24), (26, 23)]
    scaled = [(x + px * press, y + py * press) for px, py in pts]
    shadow_pts = [(px + 2, py + 4) for px, py in scaled]
    od.polygon(shadow_pts, fill=(0, 0, 0, 80))
    fill_c = (255, 255, 255, 255) if theme["mode"] == "dark" else (15, 23, 42, 255)
    out_c = (15, 23, 42, 255) if theme["mode"] == "dark" else (255, 255, 255, 255)
    for i in range(len(scaled)):
        od.line([scaled[i], scaled[(i + 1) % len(scaled)]], fill=out_c, width=3)
    od.polygon(scaled, fill=fill_c)
    canvas.alpha_composite(overlay)

def draw_toast(canvas: Image.Image, theme: dict[str, Any], text: str, t_show: float) -> None:
    if t_show <= 0.0:
        return
    k = ease_out_back(clamp(t_show))
    w, h = 456, 66
    x = (W - w) // 2
    y = int(lerp(-90, 92, k))
    t_bg = (248, 250, 252) if theme["mode"] == "dark" else (15, 23, 42)
    t_fg = (15, 23, 42) if theme["mode"] == "dark" else (255, 255, 255)
    paste_card(canvas, theme, x, y, w, h, radius=33, fill=t_bg, border=None, force_border=False)
    d = ImageDraw.Draw(canvas)
    cx, cy = x + 36, y + h // 2
    d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(*theme["good"], 255))
    draw_check_icon(d, cx, cy, size=11, color=_btn_fg(theme["good"]), width=3)
    lbl, f = fit_text(d, text, "bold", 21, 16, w - 90)
    _, th = text_size(d, lbl, f)
    d.text((x + 66, y + (h - th) // 2 - 2), lbl, font=f, fill=(*t_fg, 255))

def draw_window_chrome(draw: ImageDraw.ImageDraw, theme: dict[str, Any], x: int, y: int, w: int, title: str) -> None:
    r = theme.get("card_radius", 26)
    draw.rounded_rectangle((x, y, x + w, y + 54), radius=r, fill=(*theme["surface_sub"], 255))
    draw.rectangle((x, y + 28, x + w, y + 54), fill=(*theme["surface_sub"], 255))
    draw.line([(x, y + 54), (x + w, y + 54)], fill=(*theme["border"], 255), width=2)
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        cx, cy = x + 28 + i * 24, y + 27
        draw.ellipse((cx - 7, cy - 7, cx + 7, cy + 7), fill=(*col, 255))
    lbl, f = fit_text(draw, title, "med", 19, 15, w - 210)
    tw, th = text_size(draw, lbl, f)
    draw.text((x + (w - tw) // 2, y + (54 - th) // 2 - 2), lbl, font=f, fill=(*theme["text_muted"], 255))

def draw_typing_text(
    draw: ImageDraw.ImageDraw,
    theme: dict[str, Any],
    x: int,
    y: int,
    full_text: str,
    t_type: float,
    font: Any,
    color: tuple[int, int, int] | None = None,
    placeholder: str = "",
    show_caret: bool = True,
    frame_idx: int = 0,
    max_w: int = 500,
) -> None:
    clean = _clean_glyphs(full_text)
    fg = theme["text_dark"] if color is None else color
    if t_type <= 0.0 and placeholder:
        draw.text((x, y), placeholder, font=font, fill=(*theme["text_light"], 255))
        return
    n = int(round(len(clean) * clamp(t_type)))
    shown = clean[:n]
    while len(shown) > 3 and text_size(draw, shown, font)[0] > max_w:
        shown = shown[1:]
    draw.text((x, y), shown, font=font, fill=(*fg, 255))
    if show_caret and 0.0 < t_type < 1.05 and (frame_idx // 7) % 2 == 0:
        tw, th = text_size(draw, shown, font)
        cx = x + tw + 3
        draw.line([(cx, y + 2), (cx, y + max(22, th + 2))], fill=(*theme["accent"], 255), width=3)

# ---------------------------------------------------------------------------
# 4 Distinct HUD Visual Worlds (no more identical top chrome on every video)
# ---------------------------------------------------------------------------

def draw_hud(
    canvas: Image.Image,
    theme: dict[str, Any],
    overall_p: float,
    scene_idx: int,
    total_scenes: int,
    handle: str = "",
    category: str = "",
    frame_idx: int = 0,
) -> None:
    style = theme.get("hud_style", "saas_bar")
    d = ImageDraw.Draw(canvas)
    h_clean = _clean_glyphs(handle)

    if style == "minimal_none":
        # Clean full-bleed aesthetic: no progress bar, no step pill — only subtle handle
        if h_clean:
            f = get_font("bold", 17, h_clean)
            tw, _ = text_size(d, h_clean, f)
            d.text(((W - tw) // 2, 42), h_clean, font=f, fill=(*theme["text_muted"], 185))
        return

    if style == "editorial_masthead":
        # Magazine top rule + category tag left + handle right
        cat = _clean_glyphs(category or theme["family"].replace("_", " ")).upper()[:16]
        d.text((46, 38), cat, font=get_font("bold", 16), fill=(*theme["accent"], 255))
        if h_clean:
            f = get_font("med", 16, h_clean)
            tw, _ = text_size(d, h_clean, f)
            d.text((W - 46 - tw, 38), h_clean, font=f, fill=(*theme["text_muted"], 220))
        d.line([(46, 68), (W - 46, 68)], fill=(*theme["border"], 220), width=2)
        prog_w = int((W - 92) * clamp(overall_p))
        if prog_w > 4:
            d.line([(46, 68), (46 + prog_w, 68)], fill=(*theme["accent"], 255), width=3)
        return

    if style == "cyber_telemetry":
        # Monospace dev/cyber status bar with blinking live dot
        mf = get_font("mono", 16)
        blink = (frame_idx // 12) % 2 == 0
        if blink:
            d.ellipse((46, 44, 56, 54), fill=(*theme["good"], 255))
        d.text((66, 40), f"SEQ [{scene_idx + 1:02d}/{total_scenes:02d}]", font=mf, fill=(*theme["accent"], 255))
        if h_clean:
            tw, _ = text_size(d, h_clean, mf)
            d.text((W - 46 - tw, 40), h_clean, font=mf, fill=(*theme["text_muted"], 220))
        return

    # Default: saas_bar
    bar_x, bar_y, bar_w, bar_h = 46, 36, W - 92, 6
    track_c = (255, 255, 255, 42) if theme["mode"] == "dark" else (203, 213, 225, 190)
    d.rounded_rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), radius=3, fill=track_c)
    fill_w = max(8, int(bar_w * clamp(overall_p)))
    d.rounded_rectangle((bar_x, bar_y, bar_x + fill_w, bar_y + bar_h), radius=3, fill=(*theme["accent"], 255))
    step_txt = f"{scene_idx + 1:02d} / {total_scenes:02d}"
    draw_pill(d, 46, 54, step_txt, theme["card_bg"], theme["text_muted"], font_size=15, pad_x=12, pad_y=5)
    if h_clean:
        f = get_font("bold", 17, h_clean)
        tw, _ = text_size(d, h_clean, f)
        d.text((W - 46 - tw, 58), h_clean, font=f, fill=(*theme["text_muted"], 220))

# ---------------------------------------------------------------------------
# 4 Caption Styles (Drawn AFTER transition blend -> zero caption ghosting)
# ---------------------------------------------------------------------------

def draw_captions(canvas: Image.Image, theme: dict[str, Any], caption_text: str, t_norm: float) -> None:
    words = [w for w in _clean_glyphs(caption_text).split() if w]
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

    sample = " ".join(chunk)
    f_size = 42
    d = ImageDraw.Draw(canvas)
    for sz in (46, 44, 42, 38, 34, 30):
        ft = get_font("bold", sz, sample)
        if all(text_size(d, " ".join(ln), ft)[0] <= 624 for ln in lines):
            f_size = sz
            break
    f = get_font("bold", f_size, sample)
    line_h = int(f_size * 1.38)
    base_y = 1042 if len(lines) == 2 else 1072
    style = theme.get("caption_style", "floating_halo")
    is_dark = theme["mode"] == "dark"
    halo = (10, 14, 24, 240) if is_dark else (255, 255, 255, 245)

    if style == "pill_box":
        max_lw = max(text_size(d, " ".join(ln), f)[0] for ln in lines)
        bx0, by0 = (W - max_lw) // 2 - 26, base_y - 14
        bx1, by1 = (W + max_lw) // 2 + 26, base_y + len(lines) * line_h + 6
        back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(back)
        bd.rounded_rectangle((bx0, by0, bx1, by1), radius=24, fill=(*theme["card_bg"], 232), outline=(*theme["border"], 220), width=2)
        canvas.alpha_composite(back)
        d = ImageDraw.Draw(canvas)

    for li, ln in enumerate(lines):
        full_line = " ".join(ln)
        lw, _ = text_size(d, full_line, f)
        cx = (W - lw) // 2
        cy = base_y + li * line_h
        for wi, word in enumerate(ln):
            is_active = (offsets[li] + wi) == active_in_chunk
            ww_word, wh_word = text_size(d, word, f)
            if style == "highlight_bar" and is_active:
                d.rounded_rectangle((cx - 8, cy - 2, cx + ww_word + 8, cy + wh_word + 8), radius=12, fill=(*theme["accent"], 255))
                d.text((cx, cy), word, font=f, fill=(*_btn_fg(theme["accent"]), 255))
            elif style in ("pill_box", "minimal_clean"):
                col = theme["accent"] if is_active else theme["text_dark"]
                if style == "minimal_clean":
                    d.text((cx, cy + 2), word, font=f, fill=(0, 0, 0, 60))
                d.text((cx, cy), word, font=f, fill=(*col, 255))
            else:
                col = theme["accent"] if is_active else theme["text_dark"]
                d.text((cx, cy + 3), word, font=f, fill=(0, 0, 0, 48))
                d.text((cx, cy), word, font=f, fill=(*col, 255), stroke_width=5, stroke_fill=halo)
            ww, _ = text_size(d, word + " ", f)
            cx += ww

# ---------------------------------------------------------------------------
# 7 BRAND-NEW STRUCTURAL ENGINES (Breaking the Centered-Box Pattern!)
# ---------------------------------------------------------------------------

def render_bento_grid(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Apple Keynote Asymmetric Bento Grid: 1 wide hero tile + 2 square tiles + 1 wide footer tile."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "At a Glance")), "bold", 34, 22, W - 88)
    d.text((46, 118), title, font=tf, fill=(*theme["text_dark"], 255))

    tiles = data.get("tiles") or [
        {"kicker": "SPEED", "big": "10X Faster", "sub": "Automated end-to-end pipeline"},
        {"kicker": "COST", "big": "$0", "sub": "100% Free tools"},
        {"kicker": "REACH", "big": "+340%", "sub": "Avg retention boost"},
        {"kicker": "KEY ADVANTAGE", "big": "Zero PC Needed", "sub": "Runs completely on Android + Termux"},
    ]
    # 4 asymmetric bento boxes: (x, y, w, h, accent_bg)
    layout = [
        (46, 186, 628, 220, True),
        (46, 428, 302, 260, False),
        (372, 428, 302, 260, False),
        (46, 710, 628, 210, False),
    ]
    for i, (bx, by, bw, bh, is_accent) in enumerate(layout):
        if i >= len(tiles):
            break
        tp = ease_out_back(prog(t, 0.04 + i * 0.13, 0.24 + i * 0.13))
        if tp <= 0.02:
            continue
        item = tiles[i]
        y = by + int(lerp(38, 0, tp))
        fill = theme["accent"] if is_accent else theme["card_bg"]
        fg_main = _btn_fg(theme["accent"]) if is_accent else theme["text_dark"]
        fg_sub = _btn_fg(theme["accent"]) if is_accent else theme["text_muted"]
        paste_card(canvas, theme, bx, y, bw, bh, radius=28, fill=fill, force_border=not is_accent)
        d = ImageDraw.Draw(canvas)

        kicker = _clean_glyphs(item.get("kicker", f"0{i+1}")).upper()[:18]
        d.text((bx + 26, y + 24), kicker, font=get_font("bold", 16), fill=(*(fg_sub if is_accent else theme["accent"]), 230))
        big, bf = fit_text(d, str(item.get("big", "")), "bold", 54 if bw > 400 else 46, 26, bw - 52)
        d.text((bx + 26, y + 60), big, font=bf, fill=(*fg_main, 255))
        slines = wrap_lines(d, str(item.get("sub", "")), get_font("med", 20), bw - 52, 2)
        for li, sl in enumerate(slines):
            d.text((bx + 26, y + bh - 76 + li * 26), sl, font=get_font("med", 20, sl), fill=(*fg_sub, 225))

def render_bar_chart(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Animated Data Bar Chart with proportional rising bars & live value labels."""
    d = ImageDraw.Draw(canvas)
    badge = str(data.get("badge", "DATA BREAKDOWN"))[:20]
    draw_pill(d, 46, 124, badge, theme["accent_soft"], theme["accent"], font_size=16)
    title, tf = fit_text(d, str(data.get("title", "Performance Comparison")), "bold", 34, 22, W - 92)
    d.text((46, 174), title, font=tf, fill=(*theme["text_dark"], 255))

    bars = data.get("bars") or [
        {"label": "Manual", "value": 25, "display": "25%"},
        {"label": "Basic AI", "value": 58, "display": "58%"},
        {"label": "Auto UI", "value": 94, "display": "94%", "winner": True},
    ]
    bars = bars[:4]
    max_v = max((float(b.get("value", 1)) for b in bars), default=100.0) or 100.0

    # Chart baseline area (no heavy outer box — open editorial data feel!)
    base_y = 830
    chart_h = 500
    d.line([(46, base_y), (W - 46, base_y)], fill=(*theme["border"], 255), width=3)
    for gi in range(1, 5):
        gy = base_y - int(chart_h * gi / 4)
        d.line([(46, gy), (W - 46, gy)], fill=(*theme["border"], 110), width=1)

    n = len(bars)
    gap = 28
    bar_w = min(148, (W - 92 - gap * (n - 1)) // max(1, n))
    total_w = n * bar_w + (n - 1) * gap
    start_x = (W - total_w) // 2

    for i, b in enumerate(bars):
        bp = ease_out_cubic(prog(t, 0.08 + i * 0.12, 0.56 + i * 0.10))
        val = float(b.get("value", 50))
        h = max(18, int((val / max_v) * chart_h * bp))
        bx = start_x + i * (bar_w + gap)
        by = base_y - h
        is_win = bool(b.get("winner")) or (val == max_v)
        col = theme["accent"] if is_win else theme["surface_sub"]
        border_c = theme["accent"] if is_win else theme["border"]
        d.rounded_rectangle((bx, by, bx + bar_w, base_y), radius=20, fill=(*col, 255), outline=(*border_c, 255), width=3)

        # Value label floating above bar
        disp = str(b.get("display", f"{int(round(val * bp))}"))
        if bp < 0.98 and disp.rstrip("%+xX").replace(".", "").isdigit():
            suf = disp[len(disp.rstrip("%+xX")):]
            disp = f"{int(round(val * bp))}{suf}"
        vtxt, vf = fit_text(d, disp, "bold", 30, 18, bar_w + 14)
        vw, vh = text_size(d, vtxt, vf)
        d.text((bx + (bar_w - vw) // 2, by - vh - 14), vtxt, font=vf, fill=(*(theme["accent"] if is_win else theme["text_dark"]), 255))

        # X-axis label
        ltxt, lf = fit_text(d, str(b.get("label", f"Item {i+1}")), "bold" if is_win else "med", 21, 14, bar_w + 16)
        lw, _ = text_size(d, ltxt, lf)
        d.text((bx + (bar_w - lw) // 2, base_y + 18), ltxt, font=lf, fill=(*theme["text_dark"], 255))

    foot = str(data.get("footnote", "")).strip()
    if foot:
        ftxt, ff = fit_text(d, foot, "med", 20, 15, W - 92)
        fw, _ = text_size(d, ftxt, ff)
        d.text(((W - fw) // 2, 910), ftxt, font=ff, fill=(*theme["text_muted"], 255))

def render_radial_gauge(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Giant Animated Circular Progress / Speedometer Ring + 2 bottom stat pills."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Efficiency Score")), "bold", 36, 24, W - 92)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 134), title, font=tf, fill=(*theme["text_dark"], 255))

    sub, sf = fit_text(d, str(data.get("subtitle", "Measured across real workflows")), "reg", 21, 16, W - 92)
    sw, _ = text_size(d, sub, sf)
    d.text(((W - sw) // 2, 184), sub, font=sf, fill=(*theme["text_muted"], 255))

    # Giant central ring (open on canvas — zero box!)
    cx, cy, r = W // 2, 470, 206
    bbox = (cx - r, cy - r, cx + r, cy + r)
    track_col = theme["surface_sub"] if theme["mode"] == "dark" else theme["border"]
    d.arc(bbox, start=0, end=360, fill=(*track_col, 255), width=32)

    pct_target = clamp(float(data.get("percent", 88)), 5.0, 100.0)
    gp = ease_out_cubic(prog(t, 0.08, 0.74))
    sweep_deg = 360.0 * (pct_target / 100.0) * gp
    if sweep_deg > 2:
        d.arc(bbox, start=-90, end=-90 + sweep_deg, fill=(*theme["accent"], 255), width=32)
        # Glowing round end cap
        ang = math.radians(-90 + sweep_deg)
        ex = cx + (r - 16) * math.cos(ang)
        ey = cy + (r - 16) * math.sin(ang)
        d.ellipse((ex - 16, ey - 16, ex + 16, ey + 16), fill=(*theme["accent"], 255))

    # Center live counter
    cur_val = int(round(pct_target * gp))
    center_lbl = str(data.get("center_display") or f"{cur_val}%")
    if gp < 0.96:
        center_lbl = f"{cur_val}%"
    ctxt, cf = fit_text(d, center_lbl, "bold", 96, 52, 290)
    cw, ch = text_size(d, ctxt, cf)
    d.text((cx - cw // 2, cy - ch // 2 - 22), ctxt, font=cf, fill=(*theme["text_dark"], 255))

    unit, uf = fit_text(d, str(data.get("unit_label", "IMPACT SCORE")), "bold", 20, 14, 260)
    uw, _ = text_size(d, unit, uf)
    d.text((cx - uw // 2, cy + 54), unit, font=uf, fill=(*theme["accent"], 255))

    # 2 clean stat cards at bottom
    stats = data.get("stats") or [
        {"label": "Time Saved", "value": "3.5 hrs/day"},
        {"label": "Output Boost", "value": "4X Reels"},
    ]
    for i, st in enumerate(stats[:2]):
        sp = ease_out_back(prog(t, 0.34 + i * 0.14, 0.56 + i * 0.14))
        if sp <= 0.02:
            continue
        sx = 46 + i * 328
        sy = 744 + int(lerp(36, 0, sp))
        paste_card(canvas, theme, sx, sy, 300, 152, radius=26)
        d = ImageDraw.Draw(canvas)
        sl, slf = fit_text(d, str(st.get("label", "")), "med", 19, 15, 256)
        sv, svf = fit_text(d, str(st.get("value", "")), "bold", 34, 22, 256)
        d.text((sx + 24, sy + 26), sl, font=slf, fill=(*theme["text_muted"], 255))
        d.text((sx + 24, sy + 68), sv, font=svf, fill=(*theme["text_dark"], 255))

def render_node_flow(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Connected Architecture / System Node Diagram with animated glowing data pulses."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "How The System Works")), "bold", 34, 22, W - 92)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 130), title, font=tf, fill=(*theme["text_dark"], 255))

    nodes = data.get("nodes") or [
        {"tag": "INPUT", "title": "Topic or Link", "sub": "Drop any idea or URL"},
        {"tag": "AI BRAIN", "title": "Script + Visual Plan", "sub": "Matches best concept theme"},
        {"tag": "ENGINE", "title": "Phone Render (1080p)", "sub": "Voice + SFX + Animations"},
        {"tag": "OUTPUT", "title": "Viral Ready Reel", "sub": "Auto cover & captions"},
    ]
    nodes = nodes[:4]
    n = len(nodes)
    # Zig-zag alternating left/right nodes for dynamic non-box flow!
    positions = []
    for i in range(n):
        nx = 54 if i % 2 == 0 else 174
        ny = 216 + i * 188
        positions.append((nx, ny, 492, 130))

    # Draw connecting pipes & animated glowing data packet between nodes
    for i in range(n - 1):
        x1, y1, w1, h1 = positions[i]
        x2, y2, w2, h2 = positions[i + 1]
        p1 = (x1 + w1 // 2, y1 + h1)
        p2 = (x2 + w2 // 2, y2)
        mid_y = (p1[1] + p2[1]) // 2
        pts = [p1, (p1[0], mid_y), (p2[0], mid_y), p2]
        d.line(pts, fill=(*theme["border"], 255), width=5)

        seg_p = prog(t, 0.14 + i * 0.20, 0.36 + i * 0.20)
        if seg_p > 0.01:
            d.line(pts, fill=(*theme["accent"], 255), width=5)
            # Moving glowing pulse dot along the connector
            if seg_p < 0.99:
                if seg_p < 0.33:
                    u = seg_p / 0.33
                    px, py = p1[0], lerp(p1[1], mid_y, u)
                elif seg_p < 0.66:
                    u = (seg_p - 0.33) / 0.33
                    px, py = lerp(p1[0], p2[0], u), mid_y
                else:
                    u = (seg_p - 0.66) / 0.34
                    px, py = p2[0], lerp(mid_y, p2[1], u)
                d.ellipse((px - 13, py - 13, px + 13, py + 13), fill=(*theme["accent"], 90))
                d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=(*theme["accent"], 255))

    for i, (nx, ny, nw, nh) in enumerate(positions):
        np = ease_out_back(prog(t, 0.04 + i * 0.18, 0.22 + i * 0.18))
        if np <= 0.02:
            continue
        nd = nodes[i]
        is_lit = t >= (0.14 + i * 0.18)
        off_x = int(lerp(-40 if i % 2 == 0 else 40, 0, np))
        paste_card(canvas, theme, nx + off_x, ny, nw, nh, radius=24, border=theme["accent"] if is_lit else theme["border"])
        d = ImageDraw.Draw(canvas)
        tag = _clean_glyphs(nd.get("tag", f"NODE {i+1}")).upper()[:14]
        draw_pill(d, nx + off_x + 22, ny + 18, tag, theme["accent_soft"], theme["accent"], font_size=14, pad_x=12, pad_y=4)
        nt, ntf = fit_text(d, str(nd.get("title", "")), "bold", 25, 18, nw - 44)
        ns, nsf = fit_text(d, str(nd.get("sub", "")), "reg", 19, 15, nw - 44)
        d.text((nx + off_x + 22, ny + 54), nt, font=ntf, fill=(*theme["text_dark"], 255))
        d.text((nx + off_x + 22, ny + 88), ns, font=nsf, fill=(*theme["text_muted"], 255))

def render_dm_thread(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Authentic Mobile DM / Chat Conversation (alternating bubbles + typing indicator)."""
    # Clean full-width top chat header bar (no outer card frame!)
    d = ImageDraw.Draw(canvas)
    hx, hy, hw, hh = 36, 118, W - 72, 92
    paste_card(canvas, theme, hx, hy, hw, hh, radius=28)
    d = ImageDraw.Draw(canvas)
    d.ellipse((hx + 20, hy + 18, hx + 76, hy + 74), fill=(*theme["accent"], 255))
    ini = _clean_glyphs(data.get("contact", "AI"))[:2].upper()
    iw, ih = text_size(d, ini, get_font("bold", 24))
    d.text((hx + 48 - iw // 2, hy + 46 - ih // 2 - 2), ini, font=get_font("bold", 24), fill=(*_btn_fg(theme["accent"]), 255))
    # Green online dot
    d.ellipse((hx + 62, hy + 60, hx + 76, hy + 74), fill=(*theme["good"], 255), outline=(*theme["card_bg"], 255), width=2)

    cname, cf = fit_text(d, str(data.get("contact", "Creator Bot")), "bold", 24, 18, 360)
    d.text((hx + 94, hy + 20), cname, font=cf, fill=(*theme["text_dark"], 255))
    d.text((hx + 94, hy + 52), str(data.get("status", "Active now"))[:24], font=get_font("med", 17), fill=(*theme["good"], 255))

    msgs = data.get("messages") or [
        {"side": "left", "text": "Bro ye reel kis PC software se banayi?"},
        {"side": "right", "text": "PC nahi bhai, 100% phone par bani hai!"},
        {"side": "left", "text": "Wait seriously? Kitna time laga?"},
        {"side": "right", "text": "Bas 60 seconds! Link DM mein bhej diya."},
    ]
    cur_y = 246
    for i, m in enumerate(msgs[:4]):
        st = 0.06 + i * 0.20
        mp = ease_out_back(prog(t, st, st + 0.16))
        if mp <= 0.02:
            # Show animated typing dots briefly before next message arrives
            if st - 0.10 <= t < st:
                tx = 46 if m.get("side") == "left" else W - 180
                d.rounded_rectangle((tx, cur_y, tx + 132, cur_y + 52), radius=24, fill=(*theme["card_bg"], 255), outline=(*theme["border"], 255), width=2)
                for di in range(3):
                    bnc = int(math.sin((t * 22) - di * 1.1) * 5)
                    d.ellipse((tx + 28 + di * 30, cur_y + 20 + bnc, tx + 40 + di * 30, cur_y + 32 + bnc), fill=(*theme["text_muted"], 255))
            break

        is_right = str(m.get("side", "left")).lower() == "right"
        txt = _clean_glyphs(m.get("text", ""))
        bf = get_font("med", 23, txt)
        blines = wrap_lines(d, txt, bf, 460, 3)
        bw = min(510, max((text_size(d, ln, bf)[0] for ln in blines), default=120) + 48)
        bh = len(blines) * 32 + 34
        bx = (W - 42 - bw) if is_right else 42
        by = cur_y + int(lerp(28, 0, mp))
        bg_c = theme["accent"] if is_right else theme["card_bg"]
        fg_c = _btn_fg(theme["accent"]) if is_right else theme["text_dark"]
        paste_card(canvas, theme, bx, by, bw, bh, radius=26, fill=bg_c, force_border=not is_right)
        d = ImageDraw.Draw(canvas)
        for li, ln in enumerate(blines):
            d.text((bx + 24, by + 17 + li * 32), ln, font=bf, fill=(*fg_c, 255))
        cur_y += bh + 26

def render_swipe_stack(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Layered 3-Card Deck where top cards physically swipe away to reveal the next card."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "3 Secrets Nobody Tells You")), "bold", 34, 22, W - 88)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 132), title, font=tf, fill=(*theme["text_dark"], 255))

    cards = data.get("cards") or [
        {"tag": "SECRET 01", "headline": "Hook Under 2 Seconds", "detail": "Viewers decide to scroll or stay in the very first frame."},
        {"tag": "SECRET 02", "headline": "Change Visual Rhythm", "detail": "Mix charts, DMs, terminals and bold type every 4 seconds."},
        {"tag": "SECRET 03", "headline": "Clear Action Payoff", "detail": "Give one unforgettable takeaway or keyword CTA at the end."},
    ]
    cards = cards[:3]
    n = len(cards)
    # Determine which card is currently swiping out
    # Card 0 swipes out at t=0.28..0.44, Card 1 swipes out at t=0.60..0.76, Card 2 stays!
    def draw_deck_card(idx: int, cx_off: int, cy_off: int, scale: float, angle: float, is_front: bool) -> None:
        cw, ch = int(560 * scale), int(580 * scale)
        card_img = Image.new("RGBA", (cw + 80, ch + 80), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card_img)
        # Soft drop shadow + card body
        cd.rounded_rectangle((46, 52, 46 + cw, 52 + ch), radius=34, fill=(0, 0, 0, 56 if is_front else 32))
        fill_c = theme["accent"] if (idx == n - 1 and is_front) else theme["card_bg"]
        fg_c = _btn_fg(theme["accent"]) if (idx == n - 1 and is_front) else theme["text_dark"]
        sub_c = _btn_fg(theme["accent"]) if (idx == n - 1 and is_front) else theme["text_muted"]
        cd.rounded_rectangle((40, 40, 40 + cw, 40 + ch), radius=34, fill=(*fill_c, 255), outline=(*theme["border"], 255), width=3)

        item = cards[idx]
        tag = _clean_glyphs(item.get("tag", f"CARD 0{idx+1}")).upper()[:18]
        p_bg = (255, 255, 255) if (idx == n - 1 and is_front) else theme["accent_soft"]
        p_fg = theme["accent"]
        draw_pill(cd, 74, 78, tag, p_bg, p_fg, font_size=18)

        # Big index watermark top-right
        cd.text((cw - 56, 70), f"0{idx+1}", font=get_font("bold", 42), fill=(*sub_c, 95))

        hl_lines = wrap_lines(cd, str(item.get("headline", "")), get_font("bold", 44), cw - 68, 3)
        for li, hl in enumerate(hl_lines):
            cd.text((74, 178 + li * 56), hl, font=get_font("bold", 44, hl), fill=(*fg_c, 255))

        det_lines = wrap_lines(cd, str(item.get("detail", "")), get_font("med", 24), cw - 68, 4)
        for li, dl in enumerate(det_lines):
            cd.text((74, 384 + li * 34), dl, font=get_font("med", 24, dl), fill=(*sub_c, 230))

        if abs(angle) > 0.2:
            card_img = card_img.rotate(angle, resample=Image.BICUBIC, expand=True)
        px = (W - card_img.width) // 2 + cx_off
        py = 224 + (660 - card_img.height) // 2 + cy_off
        canvas.alpha_composite(card_img, (px, py))

    # Draw back-to-front so front card sits on top
    active_idx = 0 if t < 0.44 else (1 if t < 0.76 else n - 1)
    for idx in range(n - 1, -1, -1):
        if idx < active_idx:
            continue
        depth = idx - active_idx
        swipe_p = 0.0
        if idx == 0 and n > 1:
            swipe_p = ease_in_out_cubic(prog(t, 0.28, 0.44))
        elif idx == 1 and n > 2:
            swipe_p = ease_in_out_cubic(prog(t, 0.60, 0.76))
        if swipe_p >= 0.99:
            continue
        dir_sign = 1 if idx % 2 == 0 else -1
        cx_off = int(dir_sign * 780 * swipe_p)
        cy_off = depth * 26 - int(40 * swipe_p)
        scale = 1.0 - depth * 0.06
        angle = (-dir_sign * 18.0 * swipe_p) + (depth * (2.5 if idx % 2 else -2.5))
        draw_deck_card(idx, cx_off, cy_off, scale, angle, depth == 0)

def render_split_headline(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Full-Bleed 50/50 Split Screen — Bold Accent Top Hero + Clean Bottom Takeaways (zero box)."""
    d = ImageDraw.Draw(canvas)
    split_y = 536
    # Top full-bleed solid accent block sliding down smoothly
    top_p = ease_out_cubic(prog(t, 0.0, 0.16))
    cur_h = int(split_y * top_p)
    if cur_h > 10:
        d.rectangle((0, 0, W, cur_h), fill=(*theme["accent"], 255))
        # Subtle geometric accent circle in top-right corner
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse((W - 220, -100, W + 160, 280), fill=(255, 255, 255, 28))
        canvas.alpha_composite(ov)
        d = ImageDraw.Draw(canvas)

    fg_top = _btn_fg(theme["accent"])
    kicker = _clean_glyphs(data.get("kicker", "BIG SHIFT")).upper()[:22]
    d.text((52, 132), kicker, font=get_font("bold", 20), fill=(*fg_top, 210))

    hl = _clean_glyphs(data.get("headline", "The New Way To Build"))
    hf = get_font("bold", 58, hl)
    hlines = wrap_lines(d, hl, hf, W - 104, 3)
    for i, ln in enumerate(hlines):
        lp = ease_out_back(prog(t, 0.06 + i * 0.09, 0.24 + i * 0.09))
        if lp <= 0.02:
            continue
        d.text((52, 178 + i * 72 + int(lerp(28, 0, lp))), ln, font=hf, fill=(*fg_top, 255))

    sub = str(data.get("subline", "")).strip()
    if sub:
        stxt, sf = fit_text(d, sub, "med", 23, 17, W - 104)
        d.text((52, split_y - 68), stxt, font=sf, fill=(*fg_top, 220))

    # Bottom half: clean open takeaways with vertical accent bars (no boxes!)
    points = data.get("points") or [
        "No more repetitive dashboard templates",
        "Concept-matched layouts & visual worlds",
        "Fast 1080p export directly on Android",
    ]
    for i, pt in enumerate(points[:3]):
        pp = ease_out_cubic(prog(t, 0.22 + i * 0.14, 0.40 + i * 0.14))
        if pp <= 0.02:
            continue
        py = split_y + 52 + i * 124 + int(lerp(26, 0, pp))
        d.rounded_rectangle((52, py, 60, py + 76), radius=4, fill=(*theme["accent"], 255))
        d.text((84, py - 2), f"0{i+1}", font=get_font("bold", 18), fill=(*theme["accent"], 255))
        plines = wrap_lines(d, str(pt), get_font("bold", 26), W - 136, 2)
        for li, pl in enumerate(plines):
            d.text((84, py + 24 + li * 34), pl, font=get_font("bold", 26, pl), fill=(*theme["text_dark"], 255))

# ---------------------------------------------------------------------------
# 5 Non-SaaS / Editorial Concept Engines
# ---------------------------------------------------------------------------

def render_kinetic_hook(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    badge = str(data.get("badge", "WATCH THIS"))[:22]
    b_p = ease_out_back(prog(t, 0.0, 0.16))
    pw, _ = draw_pill(d, 0, -100, badge, theme["accent_soft"], theme["accent"], font_size=20)
    draw_pill(d, (W - pw) // 2, int(lerp(180, 224, b_p)), badge, theme["accent_soft"], theme["accent"], font_size=20, dot=theme["accent"])

    headline = _clean_glyphs(data.get("headline", "Stop Doing This Manually"))
    highlight_word = _clean_glyphs(data.get("highlight", "")).lower()
    words = headline.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if cur and len(cand) > 13:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    lines = lines[:4]

    start_y = 330 if len(lines) >= 3 else 390
    for i, ln in enumerate(lines):
        lp = ease_out_back(prog(t, 0.06 + i * 0.11, 0.24 + i * 0.11))
        if lp <= 0.02:
            continue
        txt, f = fit_text(d, ln, "bold", 78, 44, W - 96)
        tw, th = text_size(d, txt, f)
        x = (W - tw) // 2
        y = start_y + i * 110 + int(lerp(46, 0, lp))
        is_hl = (i == len(lines) - 1) or (highlight_word and highlight_word in txt.lower())
        if is_hl:
            sweep = ease_out_cubic(prog(t, 0.18 + i * 0.11, 0.36 + i * 0.11))
            sw = int((tw + 36) * sweep)
            if sw > 12:
                d.rounded_rectangle((x - 18, y - 4, x - 18 + sw, y + th + 16), radius=20, fill=(*theme["accent"], 255))
            d.text((x, y), txt, font=f, fill=(*_btn_fg(theme["accent"]), 255))
        else:
            d.text((x, y), txt, font=f, fill=(*theme["text_dark"], 255))

    sub = str(data.get("subline", "")).strip()
    if sub and t >= 0.45:
        sp = ease_out_cubic(prog(t, 0.45, 0.62))
        stxt, sf = fit_text(d, sub, "med", 26, 18, W - 120)
        stw, _ = text_size(d, stxt, sf)
        d.text(((W - stw) // 2, start_y + len(lines) * 110 + 36 + int(lerp(20, 0, sp))), stxt, font=sf, fill=(*theme["text_muted"], 255))

def render_lockscreen_alerts(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    date_txt = _clean_glyphs(data.get("date", "Monday, 12 Jan"))
    time_txt = _clean_glyphs(data.get("time", "09:41"))
    df = get_font("med", 24, date_txt)
    tf = get_font("bold", 96, time_txt)
    dw, _ = text_size(d, date_txt, df)
    tw, _ = text_size(d, time_txt, tf)
    d.text(((W - dw) // 2, 134), date_txt, font=df, fill=(*theme["text_muted"], 255))
    d.text(((W - tw) // 2, 166), time_txt, font=tf, fill=(*theme["text_dark"], 255))

    alerts = data.get("alerts") or [
        {"app": "YouTube Studio", "time": "now", "title": "Policy Update 2027", "body": "New monetization rules just dropped"},
        {"app": "Instagram", "time": "2m ago", "title": "142 New Comments", "body": "Auto-DM workflow replied in 4 sec"},
        {"app": "Analytics", "time": "5m ago", "title": "Views +340% Today", "body": "Your latest reel is trending!"},
    ]
    colors = [theme["accent"], theme["accent2"], theme["good"], theme["amber"]]
    for i, al in enumerate(alerts[:4]):
        ap = ease_out_back(prog(t, 0.10 + i * 0.18, 0.28 + i * 0.18))
        if ap <= 0.02:
            continue
        cx, cy, cw, ch = 46, 306 + i * 168 + int(lerp(52, 0, ap)), 628, 146
        paste_card(canvas, theme, cx, cy, cw, ch, radius=28)
        d = ImageDraw.Draw(canvas)
        col = colors[i % len(colors)]
        d.rounded_rectangle((cx + 22, cy + 28, cx + 94, cy + 100), radius=20, fill=(*col, 255))
        ini = _clean_glyphs(al.get("app", "A"))[:2].upper()
        iw, ih = text_size(d, ini, get_font("bold", 26))
        d.text((cx + 58 - iw // 2, cy + 64 - ih // 2 - 2), ini, font=get_font("bold", 26), fill=(*_btn_fg(col), 255))

        app_name, af = fit_text(d, str(al.get("app", "Alert")), "bold", 18, 14, 280)
        d.text((cx + 114, cy + 22), app_name, font=af, fill=(*theme["text_muted"], 255))
        tm = _clean_glyphs(al.get("time", "now"))[:10]
        tmw, _ = text_size(d, tm, get_font("reg", 17))
        d.text((cx + cw - 24 - tmw, cy + 22), tm, font=get_font("reg", 17), fill=(*theme["text_light"], 255))

        atitle, atf = fit_text(d, str(al.get("title", "")), "bold", 23, 17, cw - 144)
        d.text((cx + 114, cy + 52), atitle, font=atf, fill=(*theme["text_dark"], 255))
        abody, abf = fit_text(d, str(al.get("body", "")), "reg", 19, 15, cw - 144)
        d.text((cx + 114, cy + 88), abody, font=abf, fill=(*theme["text_muted"], 255))

def render_code_terminal(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.15))
    y_off = int(lerp(50, 0, enter))
    wx, wy, ww, wh = 44, 184 + y_off, 632, 728
    term_bg, term_bar = (15, 20, 30), (24, 31, 46)
    paste_card(canvas, theme, wx, wy, ww, wh, radius=26, fill=term_bg, border=(51, 65, 95))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((wx, wy, wx + ww, wy + 52), radius=24, fill=(*term_bar, 255))
    d.rectangle((wx, wy + 26, wx + ww, wy + 52), fill=(*term_bar, 255))
    for i, col in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        d.ellipse((wx + 22 + i * 24, wy + 19, wx + 36 + i * 24, wy + 33), fill=(*col, 255))
    title, tf = fit_text(d, str(data.get("window_title", "bash - automation.sh")), "mono", 18, 14, ww - 180)
    tw, _ = text_size(d, title, tf)
    d.text((wx + (ww - tw) // 2, wy + 16), title, font=tf, fill=(148, 163, 184, 255))

    cmds = data.get("commands") or [
        "$ git pull origin main",
        "$ python auto_reel.py --viral",
        "Loading AI script & voiceover...",
        "Rendering 1080p @ 25 FPS...",
    ]
    mf = get_font("mono", 21)
    y_cur = wy + 84
    for i, line in enumerate(cmds[:5]):
        st = 0.08 + i * 0.14
        en = st + 0.13
        if t < st:
            continue
        txt = _clean_glyphs(line)
        is_cmd = txt.startswith("$") or txt.startswith(">")
        col = (56, 189, 248) if is_cmd else (203, 213, 225)
        draw_typing_text(d, theme, wx + 28, y_cur, txt, prog(t, st, en), mf, col, "", is_cmd, fidx, ww - 56)
        y_cur += 54

    if t >= 0.56:
        bp = ease_out_cubic(prog(t, 0.56, 0.82))
        by = wy + 408
        d.text((wx + 28, by - 34), f"Processing... {int(bp * 100)}%", font=get_font("mono", 20), fill=(148, 163, 184, 255))
        d.rounded_rectangle((wx + 28, by, wx + ww - 28, by + 22), radius=11, fill=(30, 41, 59, 255))
        fw = max(16, int((ww - 56) * bp))
        d.rounded_rectangle((wx + 28, by, wx + 28 + fw, by + 22), radius=11, fill=(16, 185, 129, 255))

    if t >= 0.80:
        sp = ease_out_back(prog(t, 0.80, 0.94))
        sy = wy + 486 + int(lerp(24, 0, sp))
        d.rounded_rectangle((wx + 28, sy, wx + ww - 28, sy + 168), radius=18, fill=(6, 78, 59, 255), outline=(16, 185, 129, 255), width=2)
        draw_check_icon(d, wx + 62, sy + 48, size=14, color=(110, 231, 183), width=4)
        ok_title, otf = fit_text(d, str(data.get("result_title", "BUILD & EXPORT COMPLETE")), "bold", 23, 17, ww - 130)
        d.text((wx + 90, sy + 34), ok_title, font=otf, fill=(236, 253, 245, 255))
        ok_sub, osf = fit_text(d, str(data.get("result_sub", "Ready in 48s - Zero errors")), "mono", 19, 15, ww - 80)
        d.text((wx + 48, sy + 96), ok_sub, font=osf, fill=(167, 243, 208, 255))

def render_editorial_quote(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(48, 0, enter))
    cx, cy, cw, ch = 48, 198 + y_off, 624, 690
    paste_card(canvas, theme, cx, cy, cw, ch, radius=32)
    d = ImageDraw.Draw(canvas)

    d.rounded_rectangle((cx + 36, cy + 36, cx + 124, cy + 46), radius=5, fill=(*theme["accent"], 255))
    tag = str(data.get("tag", "KEY FACT"))[:20]
    draw_pill(d, cx + cw - 190, cy + 28, tag, theme["accent_soft"], theme["accent"], font_size=15)

    big_stat = _clean_glyphs(data.get("big_stat", "10X"))[:12]
    if big_stat:
        sp = ease_out_back(prog(t, 0.10, 0.30))
        stxt, sf = fit_text(d, big_stat, "bold", int(lerp(72, 108, clamp(sp))), 54, cw - 72)
        d.text((cx + 36, cy + 92), stxt, font=sf, fill=(*theme["accent"], 255))

    quote = _clean_glyphs(data.get("quote", "Creators who automate repetitive work publish 3x more consistently."))
    q_y = cy + (248 if big_stat else 128)
    qf = get_font("bold", 34, quote)
    qlines = wrap_lines(d, quote, qf, cw - 72, 5)
    for i, ln in enumerate(qlines):
        lp = ease_out_cubic(prog(t, 0.20 + i * 0.09, 0.34 + i * 0.09))
        if lp <= 0.01:
            continue
        ly = q_y + i * 50 + int(lerp(18, 0, lp))
        if i == 0:
            tw, th = text_size(d, ln, qf)
            sw = int((tw + 16) * ease_out_cubic(prog(t, 0.32, 0.56)))
            if sw > 8:
                d.rounded_rectangle((cx + 30, ly + th - 10, cx + 30 + sw, ly + th + 8), radius=6, fill=(*theme["accent_soft"], 255))
        d.text((cx + 36, ly), ln, font=qf, fill=(*theme["text_dark"], 255))

    src = str(data.get("source", "Verified Creator Data")).strip()
    if src:
        d.line([(cx + 36, cy + ch - 104), (cx + cw - 36, cy + ch - 104)], fill=(*theme["border"], 255), width=2)
        stxt, sf = fit_text(d, src, "med", 20, 15, cw - 72)
        d.text((cx + 36, cy + ch - 76), stxt, font=sf, fill=(*theme["text_muted"], 255))

def render_step_timeline(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Step-by-Step Roadmap")), "bold", 34, 22, W - 80)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 150), title, font=tf, fill=(*theme["text_dark"], 255))

    steps = data.get("steps") or [
        {"badge": "01", "title": "Pick One Niche", "detail": "Focus on high-demand AI & Tech problems"},
        {"badge": "02", "title": "Automate Scripting", "detail": "Generate 7 hooks in 30 seconds flat"},
        {"badge": "03", "title": "Batch Render Reels", "detail": "Clean UI explainers right on your phone"},
        {"badge": "04", "title": "Auto-DM Monetize", "detail": "Convert comments into leads & income"},
    ]
    n = min(4, len(steps))
    spine_x, top_y, gap = 96, 280, 176
    if n >= 2:
        d.line([(spine_x, top_y), (spine_x, top_y + (n - 1) * gap)], fill=(*theme["border"], 255), width=6)
        lit_h = int((n - 1) * gap * ease_out_cubic(prog(t, 0.12, 0.82)))
        if lit_h > 4:
            d.line([(spine_x, top_y), (spine_x, top_y + lit_h)], fill=(*theme["accent"], 255), width=6)

    for i, st in enumerate(steps[:4]):
        sp = ease_out_back(prog(t, 0.08 + i * 0.16, 0.28 + i * 0.16))
        if sp <= 0.02:
            continue
        cy = top_y + i * gap
        lit = t >= (0.14 + i * 0.16)
        d.ellipse((spine_x - 28, cy - 28, spine_x + 28, cy + 28), fill=(*(theme["accent"] if lit else theme["card_bg"]), 255), outline=(*theme["accent"], 255), width=4)
        bdg = _clean_glyphs(st.get("badge", f"0{i+1}"))[:4]
        bw, bh = text_size(d, bdg, get_font("bold", 20))
        d.text((spine_x - bw // 2, cy - bh // 2 - 2), bdg, font=get_font("bold", 20), fill=(*(_btn_fg(theme["accent"]) if lit else theme["text_dark"]), 255))

        cx = 152 + int(lerp(36, 0, sp))
        cw, ch = 520, 138
        paste_card(canvas, theme, cx, cy - ch // 2, cw, ch, radius=24)
        d = ImageDraw.Draw(canvas)
        stitle, stf = fit_text(d, str(st.get("title", "")), "bold", 25, 18, cw - 48)
        d.text((cx + 24, cy - ch // 2 + 24), stitle, font=stf, fill=(*theme["text_dark"], 255))
        slines = wrap_lines(d, str(st.get("detail", "")), get_font("reg", 19), cw - 48, 2)
        for li, sl in enumerate(slines):
            d.text((cx + 24, cy - ch // 2 + 62 + li * 26), sl, font=get_font("reg", 19, sl), fill=(*theme["text_muted"], 255))

# ---------------------------------------------------------------------------
# 9 Interactive SaaS / App UI Engines (with right-edge cursor landing fix)
# ---------------------------------------------------------------------------

def render_hero_metrics(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    enter = ease_out_back(prog(t, 0.0, 0.18))
    y_off = int(lerp(56, 0, enter))

    left_b = _clean_glyphs(data.get("left_badge", "Gemini AI"))[:16]
    right_b = _clean_glyphs(data.get("right_badge", "YouTube"))[:16]
    pill_y = 144 + y_off
    f_b = get_font("bold", 23, left_b + right_b)
    lw, _ = text_size(d, left_b, f_b)
    rw, _ = text_size(d, right_b, f_b)
    bw1, bw2 = min(260, lw + 48), min(260, rw + 48)
    sx = (W - (bw1 + 60 + bw2)) // 2

    paste_card(canvas, theme, sx, pill_y, bw1, 62, radius=31)
    paste_card(canvas, theme, sx + bw1 + 60, pill_y, bw2, 62, radius=31)
    d = ImageDraw.Draw(canvas)
    ltxt, lf = fit_text(d, left_b, "bold", 23, 16, bw1 - 24)
    rtxt, rf = fit_text(d, right_b, "bold", 23, 16, bw2 - 24)
    ltw, lth = text_size(d, ltxt, lf)
    rtw, rth = text_size(d, rtxt, rf)
    d.text((sx + (bw1 - ltw) // 2, pill_y + (62 - lth) // 2 - 2), ltxt, font=lf, fill=(*theme["accent"], 255))
    d.text((sx + bw1 + 60 + (bw2 - rtw) // 2, pill_y + (62 - rth) // 2 - 2), rtxt, font=rf, fill=(*theme["accent2"], 255))

    cx, cy = sx + bw1 + 30, pill_y + 31
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(*theme["accent_soft"], 255))
    draw_cross_icon(d, cx, cy, size=12, color=theme["accent"], width=3)

    card_x, card_y, card_w, card_h = 46, 242 + y_off, 628, 676
    paste_card(canvas, theme, card_x, card_y, card_w, card_h)
    d = ImageDraw.Draw(canvas)

    title, tf = fit_text(d, str(data.get("title", "Growth Overview")), "bold", 29, 20, 360)
    badge = str(data.get("badge", "LIVE GROWTH"))[:14]
    d.text((card_x + 34, card_y + 34), title, font=tf, fill=(*theme["text_dark"], 255))
    draw_pill(d, card_x + card_w - 196, card_y + 32, badge, theme["good_soft"], theme["good"], font_size=15, dot=theme["good"])

    metrics = data.get("metrics") or [
        {"label": "Monthly Views", "start": 35.0, "end": 47.1, "prefix": "", "suffix": "K", "delta": "+34.6%"},
        {"label": "Est. Revenue", "start": 731, "end": 999, "prefix": "$", "suffix": "", "delta": "+36.7%"},
    ]
    cnt_p = ease_out_cubic(prog(t, 0.14, 0.78))
    tile_w = 266
    for i, m in enumerate(metrics[:2]):
        tx = card_x + 34 + i * (tile_w + 28)
        ty = card_y + 104
        d.rounded_rectangle((tx, ty, tx + tile_w, ty + 168), radius=22, fill=(*theme["surface_sub"], 255), outline=(*theme["border"], 255), width=2)
        mlbl, mf = fit_text(d, str(m.get("label", "Metric")), "med", 19, 15, tile_w - 40)
        d.text((tx + 22, ty + 20), mlbl, font=mf, fill=(*theme["text_muted"], 255))
        try:
            sv, ev = float(m.get("start", 0)), float(m.get("end", 100))
        except Exception:
            sv, ev = 0.0, 100.0
        cur = lerp(sv, ev, cnt_p)
        val_str = f"{cur:.1f}" if (abs(sv % 1) > 1e-6 or abs(ev % 1) > 1e-6) else f"{int(round(cur)):,}"
        full_val = f"{m.get('prefix', '')}{val_str}{m.get('suffix', '')}"
        vtxt, vf = fit_text(d, full_val, "bold", 42, 24, tile_w - 40)
        d.text((tx + 22, ty + 54), vtxt, font=vf, fill=(*theme["text_dark"], 255))
        draw_pill(d, tx + 22, ty + 114, str(m.get("delta", "+28%"))[:12], theme["good_soft"], theme["good"], font_size=16, pad_x=12, pad_y=5)

    gx0, gy0, gw, gh = card_x + 34, card_y + 312, card_w - 68, 296
    d.rounded_rectangle((gx0, gy0, gx0 + gw, gy0 + gh), radius=22, fill=(*theme["surface_sub"], 255), outline=(*theme["border"], 255), width=2)
    for gi in range(1, 4):
        ly = gy0 + int(gh * gi / 4)
        d.line([(gx0 + 18, ly), (gx0 + gw - 18, ly)], fill=(*theme["border"], 180), width=1)

    pts_norm = [(0.0, 0.78), (0.16, 0.70), (0.32, 0.64), (0.48, 0.50), (0.66, 0.36), (0.83, 0.22), (1.0, 0.12)]
    curve_p = ease_out_cubic(prog(t, 0.16, 0.82))
    dense: list[tuple[float, float]] = []
    for s in range(61):
        u = (s / 60) * curve_p
        seg_f = u * (len(pts_norm) - 1)
        idx = min(len(pts_norm) - 2, int(seg_f))
        frac = seg_f - idx
        dense.append((gx0 + 26 + lerp(pts_norm[idx][0], pts_norm[idx + 1][0], frac) * (gw - 52), gy0 + 28 + lerp(pts_norm[idx][1], pts_norm[idx + 1][1], frac) * (gh - 56)))

    if len(dense) >= 2:
        fill_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fill_layer)
        fd.polygon(dense + [(dense[-1][0], gy0 + gh - 16), (dense[0][0], gy0 + gh - 16)], fill=(*theme["good"], 42))
        canvas.alpha_composite(fill_layer)
        d = ImageDraw.Draw(canvas)
        d.line(dense, fill=(*theme["good"], 255), width=6, joint="curve")
        ex, ey = dense[-1]
        d.ellipse((ex - 14, ey - 14, ex + 14, ey + 14), fill=(*theme["good"], 70))
        d.ellipse((ex - 8, ey - 8, ex + 8, ey + 8), fill=(*theme["good"], 255), outline=(255, 255, 255, 255), width=3)

def render_app_search(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    wx, wy, ww, wh = 42, 178 + y_off, 636, 740
    paste_card(canvas, theme, wx, wy, ww, wh)
    d = ImageDraw.Draw(canvas)
    draw_window_chrome(d, theme, wx, wy, ww, str(data.get("window_title", "console.cloud.google.com")))

    sw = 154
    d.rectangle((wx + 2, wy + 56, wx + sw, wy + wh - 26), fill=(*theme["surface_sub"], 255))
    d.line([(wx + sw, wy + 54), (wx + sw, wy + wh)], fill=(*theme["border"], 255), width=2)
    nav = data.get("sidebar") or ["Dashboard", "APIs & Tools", "Credentials", "Analytics"]
    for i, item in enumerate(nav[:5]):
        iy = wy + 82 + i * 52
        active = i == 1
        if active:
            d.rounded_rectangle((wx + 12, iy - 8, wx + sw - 12, iy + 34), radius=12, fill=(*theme["accent_soft"], 255))
        itxt, ifont = fit_text(d, str(item), "bold" if active else "med", 17, 14, sw - 36)
        d.text((wx + 20, iy), itxt, font=ifont, fill=(*(theme["accent"] if active else theme["text_muted"]), 255))

    mx, mw, sy = wx + sw + 24, ww - sw - 48, wy + 84
    d.rounded_rectangle((mx, sy, mx + mw, sy + 56), radius=16, fill=(*theme["card_bg"], 255), outline=(*theme["accent"], 255), width=2)
    d.ellipse((mx + 18, sy + 16, mx + 36, sy + 34), outline=(*theme["text_muted"], 255), width=3)
    d.line([(mx + 34, sy + 32), (mx + 41, sy + 39)], fill=(*theme["text_muted"], 255), width=3)

    query = str(data.get("query", "YouTube Data API v3"))
    draw_typing_text(d, theme, mx + 52, sy + 15, query, prog(t, 0.10, 0.42), get_font("med", 20, query), None, "Search...", True, fidx, mw - 66)

    res_p = ease_out_back(prog(t, 0.38, 0.54))
    if res_p > 0.02:
        ry = sy + 86 + int(lerp(24, 0, res_p))
        rh = 295
        d.rounded_rectangle((mx, ry, mx + mw, ry + rh), radius=22, fill=(*theme["surface_sub"], 255), outline=(*theme["border"], 255), width=2)
        draw_pill(d, mx + 22, ry + 22, str(data.get("result_tag", "OFFICIAL"))[:16], theme["accent_soft"], theme["accent"], font_size=15, pad_x=12, pad_y=6)
        rtitle, rtf = fit_text(d, str(data.get("result_title", "YouTube Data API v3")), "bold", 25, 18, mw - 44)
        d.text((mx + 22, ry + 66), rtitle, font=rtf, fill=(*theme["text_dark"], 255))
        sub_lines = wrap_lines(d, str(data.get("result_sub", "Manage videos, analytics & uploads")), get_font("reg", 18), mw - 44, 2)
        for si, sl in enumerate(sub_lines):
            d.text((mx + 22, ry + 104 + si * 24), sl, font=get_font("reg", 18, sl), fill=(*theme["text_muted"], 255))

        btn_cx, btn_cy = mx + 122, ry + 220
        clicked = t >= 0.72
        btn_scale = 0.92 if 0.69 <= t <= 0.75 else 1.0
        lbl = str(data.get("btn_after", "Enabled")) if clicked else str(data.get("btn_before", "ENABLE"))
        draw_button(d, btn_cx, btn_cy, 196, 56, lbl, theme["good"] if clicked else theme["accent"], scale=btn_scale, font_size=21, checked=clicked)

        cur_p = ease_in_out_cubic(prog(t, 0.48, 0.69))
        draw_cursor(canvas, theme, lerp(mx + mw - 20, btn_cx + 76, cur_p), lerp(ry + rh + 70, btn_cy + 12, cur_p), prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.76:
        draw_toast(canvas, theme, str(data.get("toast", "Enabled Successfully!")), prog(t, 0.76, 0.88))

def render_form_create(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 195 + y_off, 608, 705
    paste_card(canvas, theme, cx, cy, cw, ch)
    d = ImageDraw.Draw(canvas)

    draw_pill(d, cx + 34, cy + 34, str(data.get("step", "STEP 2"))[:14], theme["accent_soft"], theme["accent"], font_size=16)
    title, tf = fit_text(d, str(data.get("title", "Create New Project")), "bold", 31, 22, cw - 68)
    d.text((cx + 34, cy + 84), title, font=tf, fill=(*theme["text_dark"], 255))
    sub, sf = fit_text(d, str(data.get("subtitle", "Set up your automation workspace")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 128), sub, font=sf, fill=(*theme["text_muted"], 255))

    fields = data.get("fields") or [
        {"label": "Project Name", "value": "YT-Auto-Studio"},
        {"label": "Target Channel", "value": "@TechWadhSocial"},
    ]
    for i, fld in enumerate(fields[:2]):
        fy = cy + 196 + i * 142
        flbl, flf = fit_text(d, str(fld.get("label", "Field")), "bold", 20, 16, cw - 68)
        d.text((cx + 34, fy), flbl, font=flf, fill=(*theme["text_dark"], 255))
        t_start = 0.12 + i * 0.24
        t_end = t_start + 0.22
        is_typing = t_start <= t <= t_end
        d.rounded_rectangle(
            (cx + 34, fy + 34, cx + cw - 34, fy + 98),
            radius=16,
            fill=(*theme["surface_sub"], 255),
            outline=(*(theme["accent"] if is_typing else theme["border"]), 255),
            width=3 if is_typing else 2,
        )
        val_txt = str(fld.get("value", ""))
        draw_typing_text(d, theme, cx + 54, fy + 52, val_txt, prog(t, t_start, t_end), get_font("med", 22, val_txt), None, "Type here...", True, fidx, cw - 110)

    btn_cx, btn_cy = cx + cw // 2, cy + 572
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "Created")) if clicked else str(data.get("btn_before", "Create Project"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, theme["good"] if clicked else theme["accent"], scale=btn_scale, radius=18, font_size=24, checked=clicked)

    # Cursor lands on right edge of button -> never obscures label text
    cur_p = ease_in_out_cubic(prog(t, 0.56, 0.69))
    draw_cursor(canvas, theme, lerp(cx + cw - 30, btn_cx + 185, cur_p), lerp(cy + 430, btn_cy + 14, cur_p), prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.75:
        draw_toast(canvas, theme, str(data.get("toast", "Created & Ready!")), prog(t, 0.75, 0.88))

def render_connect_modal(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw, ch = 56, 190 + y_off, 608, 725
    paste_card(canvas, theme, cx, cy, cw, ch)
    d = ImageDraw.Draw(canvas)

    title, tf = fit_text(d, str(data.get("title", "Connect & Grant Access")), "bold", 30, 22, cw - 68)
    d.text((cx + 34, cy + 36), title, font=tf, fill=(*theme["text_dark"], 255))
    sub, sf = fit_text(d, str(data.get("subtitle", "Select permissions for your AI agent")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 78), sub, font=sf, fill=(*theme["text_muted"], 255))

    items = data.get("items") or [
        "Read channel analytics & stats",
        "Draft titles, tags & descriptions",
        "Schedule weekly video uploads",
        "Auto-reply to top comments",
    ]
    for i, item in enumerate(items[:4]):
        iy = cy + 148 + i * 96
        checked = t >= (0.14 + i * 0.11)
        d.rounded_rectangle(
            (cx + 34, iy, cx + cw - 34, iy + 78),
            radius=18,
            fill=(*(theme["accent_soft"] if checked else theme["surface_sub"]), 255),
            outline=(*(theme["accent"] if checked else theme["border"]), 255),
            width=2,
        )
        bx, by = cx + 68, iy + 39
        if checked:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), fill=(*theme["accent"], 255))
            draw_check_icon(d, bx, by, size=11, color=_btn_fg(theme["accent"]), width=3)
        else:
            d.ellipse((bx - 16, by - 16, bx + 16, by + 16), outline=(*theme["text_light"], 255), width=3)
        itxt, ifont = fit_text(d, str(item), "med", 21, 16, cw - 150)
        d.text((cx + 102, iy + 25), itxt, font=ifont, fill=(*theme["text_dark"], 255))

    btn_cx, btn_cy = cx + cw // 2, cy + 606
    clicked = t >= 0.72
    btn_scale = 0.92 if 0.69 <= t <= 0.74 else 1.0
    lbl = str(data.get("btn_after", "Connected")) if clicked else str(data.get("btn_before", "Allow Access"))
    draw_button(d, btn_cx, btn_cy, cw - 68, 66, lbl, theme["good"] if clicked else theme["accent"], scale=btn_scale, radius=18, font_size=24, checked=clicked)

    cur_p = ease_in_out_cubic(prog(t, 0.54, 0.69))
    draw_cursor(canvas, theme, lerp(cx + cw - 40, btn_cx + 185, cur_p), lerp(cy + 460, btn_cy + 14, cur_p), prog(t, 0.70, 0.92) if t >= 0.70 else -1.0)

    if t >= 0.75:
        draw_toast(canvas, theme, str(data.get("toast", "Account Linked Securely!")), prog(t, 0.75, 0.88))

def render_prompt_copy(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))
    cx, cy, cw = 52, 180 + y_off, 616

    paste_card(canvas, theme, cx, cy, cw, 330)
    d = ImageDraw.Draw(canvas)
    ctitle, ctf = fit_text(d, str(data.get("card_title", "Automation Prompt")), "bold", 25, 19, cw - 200)
    d.text((cx + 30, cy + 28), ctitle, font=ctf, fill=(*theme["text_dark"], 255))

    copied = t >= 0.42
    cbtn_cx, cbtn_cy = cx + cw - 92, cy + 44
    c_scale = 0.92 if 0.39 <= t <= 0.44 else 1.0
    draw_button(d, cbtn_cx, cbtn_cy, 138, 42, "Copied" if copied else "Copy", theme["good"] if copied else theme["accent"], scale=c_scale, radius=12, font_size=18, checked=copied)

    prompt_lines = data.get("prompt_lines") or [
        "1. Analyze last 10 videos CTR & retention",
        "2. Generate 3 viral hooks + thumbnails",
        "3. Auto-schedule best performing slot",
    ]
    d.rounded_rectangle((cx + 28, cy + 84, cx + cw - 28, cy + 296), radius=18, fill=(*theme["surface_sub"], 255))
    for i, ln in enumerate(prompt_lines[:4]):
        pl, pf = fit_text(d, str(ln), "med", 20, 15, cw - 92)
        d.text((cx + 46, cy + 106 + i * 44), pl, font=pf, fill=(*theme["text_dark"], 255))

    by = cy + 372
    paste_card(canvas, theme, cx, by, cw, 324)
    d = ImageDraw.Draw(canvas)
    chtitle, chtf = fit_text(d, str(data.get("chat_title", "Gemini Agent")), "bold", 25, 19, cw - 240)
    d.text((cx + 30, by + 28), chtitle, font=chtf, fill=(*theme["text_dark"], 255))
    if t >= 0.72:
        draw_pill(d, cx + cw - 190, by + 24, "Connected", theme["good_soft"], theme["good"], font_size=16, dot=theme["good"])

    d.rounded_rectangle((cx + 28, by + 84, cx + cw - 28, by + 220), radius=18, fill=(*theme["surface_sub"], 255), outline=(*(theme["accent"] if t >= 0.52 else theme["border"]), 255), width=2)
    paste_text = str(data.get("paste_text", "Run YouTube Automation Workflow..."))
    if t >= 0.52:
        draw_typing_text(d, theme, cx + 48, by + 112, paste_text, prog(t, 0.52, 0.74), get_font("med", 21, paste_text), None, "", True, fidx, cw - 96)
    else:
        d.text((cx + 48, by + 112), "Paste prompt here...", font=get_font("reg", 21), fill=(*theme["text_light"], 255))

    running = t >= 0.78
    draw_button(d, cx + cw - 104, by + 268, 156, 46, "Running" if running else "Send", theme["good"] if running else theme["accent"], radius=14, font_size=20, checked=running)

    if t < 0.50:
        p1 = ease_in_out_cubic(prog(t, 0.14, 0.39))
        draw_cursor(canvas, theme, lerp(cx + 200, cbtn_cx + 46, p1), lerp(cy + 260, cbtn_cy + 10, p1), prog(t, 0.40, 0.60) if t >= 0.40 else -1.0)
    else:
        p2 = ease_in_out_cubic(prog(t, 0.50, 0.75))
        draw_cursor(canvas, theme, lerp(cbtn_cx + 46, cx + cw - 48, p2), lerp(cbtn_cy + 10, by + 278, p2), prog(t, 0.76, 0.96) if t >= 0.76 else -1.0)

def render_chat_demo(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.14))
    y_off = int(lerp(42, 0, enter))
    wx, wy, ww, wh = 46, 178 + y_off, 628, 745
    paste_card(canvas, theme, wx, wy, ww, wh)
    d = ImageDraw.Draw(canvas)
    draw_window_chrome(d, theme, wx, wy, ww, str(data.get("window_title", "Gemini AI Assistant")))

    user_msg = _clean_glyphs(data.get("user_prompt", "Analyze my top 5 videos and write 3 viral hooks"))
    u_p = prog(t, 0.02, 0.28)
    ux, uy, uw, uh = wx + 100, wy + 84, ww - 130, 104
    d.rounded_rectangle((ux, uy, ux + uw, uy + uh), radius=22, fill=(*theme["accent"], 255))
    shown = user_msg[: max(1, int(len(user_msg) * max(0.08, u_p)))]
    ulines = wrap_lines(d, shown, get_font("med", 21, shown), uw - 40, 3)
    for i, ln in enumerate(ulines):
        d.text((ux + 20, uy + 18 + i * 28), ln, font=get_font("med", 21, ln), fill=(*_btn_fg(theme["accent"]), 255))

    if 0.30 <= t < 0.44:
        tx, ty = wx + 32, wy + 220
        d.rounded_rectangle((tx, ty, tx + 168, ty + 54), radius=20, fill=(*theme["surface_sub"], 255), outline=(*theme["border"], 255), width=2)
        for di in range(3):
            bounce = int(math.sin((t * 18) - di * 1.1) * 5)
            d.ellipse((tx + 38 + di * 34, ty + 21 + bounce, tx + 50 + di * 34, ty + 33 + bounce), fill=(*theme["accent"], 255))

    ai_p = ease_out_back(prog(t, 0.42, 0.58))
    if ai_p > 0.02:
        ax, ay, aw, ah = wx + 30, wy + 218 + int(lerp(34, 0, ai_p)), ww - 60, 488
        d.rounded_rectangle((ax, ay, ax + aw, ay + ah), radius=24, fill=(*theme["surface_sub"], 255), outline=(*theme["border"], 255), width=2)
        draw_pill(d, ax + 22, ay + 20, str(data.get("ai_badge", "AI GENERATED"))[:16], theme["accent2_soft"], theme["accent2"], font_size=15, pad_x=12, pad_y=6)
        atitle, atf = fit_text(d, str(data.get("ai_title", "Ready-to-Post Action Plan")), "bold", 25, 18, aw - 44)
        d.text((ax + 22, ay + 66), atitle, font=atf, fill=(*theme["text_dark"], 255))

        bullets = data.get("ai_points") or [
            "Hook #1: Stop editing manually - let AI do it",
            "Best upload slot: Thu & Sun at 7:30 PM",
            "Projected CTR boost: +42% with clean UI cards",
        ]
        for bi, b in enumerate(bullets[:3]):
            bp = ease_out_cubic(prog(t, 0.50 + bi * 0.08, 0.62 + bi * 0.08))
            if bp <= 0.01:
                continue
            by = ay + 116 + bi * 92 + int(lerp(18, 0, bp))
            d.rounded_rectangle((ax + 22, by, ax + aw - 22, by + 76), radius=16, fill=(*theme["card_bg"], 255), outline=(*theme["border"], 255), width=2)
            d.ellipse((ax + 38, by + 24, ax + 66, by + 52), fill=(*theme["good_soft"], 255))
            draw_check_icon(d, ax + 52, by + 38, size=10, color=theme["good"], width=3)
            blines = wrap_lines(d, str(b), get_font("med", 19), aw - 110, 2)
            for li, bl in enumerate(blines):
                d.text((ax + 78, by + 16 + li * 24), bl, font=get_font("med", 19, bl), fill=(*theme["text_dark"], 255))

        btn_cx, btn_cy = ax + aw // 2, ay + ah - 44
        clicked = t >= 0.84
        draw_button(d, btn_cx, btn_cy, aw - 44, 54, "Applied to Workflow" if clicked else str(data.get("btn_label", "Apply Plan")), theme["good"] if clicked else theme["accent"], radius=16, font_size=20, checked=clicked)
        if t >= 0.70:
            cur_p = ease_in_out_cubic(prog(t, 0.72, 0.82))
            draw_cursor(canvas, theme, lerp(ax + aw - 20, btn_cx + 165, cur_p), lerp(ay + ah + 50, btn_cy + 10, cur_p), prog(t, 0.83, 0.98) if t >= 0.83 else -1.0)

def render_comparison_split(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Old Way vs AI Automation")), "bold", 33, 22, W - 80)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 154), title, font=tf, fill=(*theme["text_dark"], 255))

    p1 = ease_out_back(prog(t, 0.06, 0.22))
    ox, oy, ow, oh = 52, 228 + int(lerp(40, 0, p1)), 616, 305
    paste_card(canvas, theme, ox, oy, ow, oh, border=theme["bad_soft"])
    d = ImageDraw.Draw(canvas)
    draw_pill(d, ox + 28, oy + 24, str(data.get("bad_badge", "BEFORE - MANUAL"))[:22], theme["bad_soft"], theme["bad"], font_size=16)
    bad_items = data.get("bad_items") or ["4+ hours scripting & editing daily", "Low consistency & missed uploads", "Guessing thumbnails & titles"]
    for i, it in enumerate(bad_items[:3]):
        iy = oy + 82 + i * 68
        d.rounded_rectangle((ox + 28, iy, ox + ow - 28, iy + 54), radius=14, fill=(*theme["surface_sub"], 255))
        draw_cross_icon(d, ox + 56, iy + 27, size=12, color=theme["bad"], width=3)
        txt, f = fit_text(d, str(it), "med", 20, 15, ow - 120)
        d.text((ox + 82, iy + 15), txt, font=f, fill=(*theme["text_dark"], 255))

    p2 = ease_out_back(prog(t, 0.24, 0.40))
    if p2 > 0.02:
        nx, ny, nw, nh = 52, 566 + int(lerp(44, 0, p2)), 616, 336
        paste_card(canvas, theme, nx, ny, nw, nh, border=theme["good"] if t >= 0.42 else theme["border"])
        d = ImageDraw.Draw(canvas)
        draw_pill(d, nx + 28, ny + 24, str(data.get("good_badge", "AFTER - AI STUDIO"))[:22], theme["good_soft"], theme["good"], font_size=16, dot=theme["good"])
        good_items = data.get("good_items") or ["Full reel ready in 3 minutes flat", "Auto-scheduled at peak hours", "Data-backed viral hooks & SEO"]
        for i, it in enumerate(good_items[:3]):
            gp = ease_out_cubic(prog(t, 0.28 + i * 0.09, 0.42 + i * 0.09))
            if gp <= 0.01:
                continue
            iy = ny + 84 + i * 74 + int(lerp(14, 0, gp))
            d.rounded_rectangle((nx + 28, iy, nx + nw - 28, iy + 58), radius=14, fill=(*theme["surface_sub"], 255))
            d.ellipse((nx + 44, iy + 15, nx + 72, iy + 43), fill=(*theme["good"], 255))
            draw_check_icon(d, nx + 58, iy + 29, size=10, color=_btn_fg(theme["good"]), width=3)
            txt, f = fit_text(d, str(it), "bold", 21, 15, nw - 126)
            d.text((nx + 88, iy + 16), txt, font=f, fill=(*theme["text_dark"], 255))

def render_feature_cards(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, str(data.get("title", "Automated Weekly Workflow")), "bold", 33, 22, W - 80)
    tw, _ = text_size(d, title, tf)
    d.text(((W - tw) // 2, 160), title, font=tf, fill=(*theme["text_dark"], 255))

    cards = data.get("cards") or [
        {"tag": "MON", "title": "Viral Script & Hook", "sub": "Auto-researched trending topic", "status": "Done", "color": "blue"},
        {"tag": "WED", "title": "Thumbnail + SEO Tags", "sub": "High-CTR title variations", "status": "Done", "color": "purple"},
        {"tag": "FRI", "title": "Auto Schedule & Post", "sub": "Peak audience time slot", "status": "Active", "color": "green"},
        {"tag": "SUN", "title": "Analytics Report", "sub": "Retention & growth insights", "status": "Ready", "color": "amber"},
    ]
    palette = {
        "blue": (theme["accent"], theme["accent_soft"]),
        "green": (theme["good"], theme["good_soft"]),
        "purple": (theme["accent2"], theme["accent2_soft"]),
        "amber": (theme["amber"], theme["amber_soft"]),
        "red": (theme["bad"], theme["bad_soft"]),
    }
    for i, c in enumerate(cards[:4]):
        p = ease_out_back(prog(t, 0.08 + i * 0.14, 0.28 + i * 0.14))
        if p <= 0.01:
            continue
        x, y, cw, ch = 52, 242 + i * 172 + int(lerp(42, 0, p)), 616, 146
        paste_card(canvas, theme, x, y, cw, ch)
        d = ImageDraw.Draw(canvas)
        fg, bg = palette.get(str(c.get("color", "blue")), (theme["accent"], theme["accent_soft"]))
        d.rounded_rectangle((x + 24, y + 28, x + 114, y + 118), radius=22, fill=(*bg, 255))
        tag, tgf = fit_text(d, str(c.get("tag", f"0{i+1}"))[:5], "bold", 23, 15, 78)
        ttw, tth = text_size(d, tag, tgf)
        d.text((x + 69 - ttw // 2, y + 73 - tth // 2 - 2), tag, font=tgf, fill=(*fg, 255))

        ct, ctf = fit_text(d, str(c.get("title", "")), "bold", 24, 17, cw - 275)
        cs, csf = fit_text(d, str(c.get("sub", "")), "reg", 18, 14, cw - 275)
        d.text((x + 136, y + 34), ct, font=ctf, fill=(*theme["text_dark"], 255))
        d.text((x + 136, y + 74), cs, font=csf, fill=(*theme["text_muted"], 255))

        st = str(c.get("status", "Done"))[:10]
        draw_pill(d, x + cw - 126, y + 52, st, theme["good_soft"], theme["good"], font_size=15, pad_x=14, pad_y=7)

def render_viral_cta(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(50, 0, enter))

    px, py, pw, ph = 56, 210 + y_off, 608, 176
    paste_card(canvas, theme, px, py, pw, ph)
    d = ImageDraw.Draw(canvas)
    d.ellipse((px + 30, py + 40, px + 126, py + 136), fill=(*theme["accent"], 255))
    initials = _clean_glyphs(data.get("initials", "TW"))[:2].upper() or "TW"
    iw, ih = text_size(d, initials, get_font("bold", 36))
    d.text((px + 78 - iw // 2, py + 88 - ih // 2 - 2), initials, font=get_font("bold", 36), fill=(*_btn_fg(theme["accent"]), 255))

    hnd, hf = fit_text(d, str(data.get("handle", "@TechWadh")), "bold", 27, 19, pw - 320)
    bio, bf = fit_text(d, str(data.get("bio", "Daily AI & Automation Reels")), "reg", 19, 15, pw - 320)
    d.text((px + 148, py + 48), hnd, font=hf, fill=(*theme["text_dark"], 255))
    d.text((px + 148, py + 90), bio, font=bf, fill=(*theme["text_muted"], 255))

    followed = t >= 0.34
    fbtn_cx, fbtn_cy = px + pw - 96, py + 88
    f_scale = 0.90 if 0.31 <= t <= 0.36 else 1.0
    f_bg = theme["surface_sub"] if followed else theme["accent"]
    draw_button(d, fbtn_cx, fbtn_cy, 146, 52, "Following" if followed else "Follow", f_bg, theme["text_dark"] if followed else None, scale=f_scale, radius=26, font_size=20)

    cx, cy, cw, ch = 56, 430 + y_off, 608, 365
    paste_card(canvas, theme, cx, cy, cw, ch)
    d = ImageDraw.Draw(canvas)
    ct, ctf = fit_text(d, str(data.get("cta_title", "Get Full Setup Link in DM")), "bold", 27, 20, cw - 68)
    cs, csf = fit_text(d, str(data.get("cta_sub", "Comment the keyword below:")), "reg", 20, 16, cw - 68)
    d.text((cx + 34, cy + 34), ct, font=ctf, fill=(*theme["text_dark"], 255))
    d.text((cx + 34, cy + 78), cs, font=csf, fill=(*theme["text_muted"], 255))

    d.rounded_rectangle((cx + 34, cy + 138, cx + cw - 34, cy + 216), radius=20, fill=(*theme["surface_sub"], 255), outline=(*(theme["accent"] if t >= 0.44 else theme["border"]), 255), width=3 if t >= 0.44 else 2)
    keyword = str(data.get("keyword", "YOUTUBE"))
    draw_typing_text(d, theme, cx + 56, cy + 162, keyword, prog(t, 0.44, 0.66), get_font("bold", 27, keyword), theme["accent"], "Add a comment...", True, fidx, cw - 112)

    posted = t >= 0.78
    pbtn_cx, pbtn_cy = cx + cw // 2, cy + 288
    p_scale = 0.92 if 0.75 <= t <= 0.80 else 1.0
    draw_button(d, pbtn_cx, pbtn_cy, cw - 68, 62, "Posted - Check DM!" if posted else "Post Comment", theme["good"] if posted else theme["accent"], scale=p_scale, radius=18, font_size=23, checked=posted)

    if t < 0.46:
        p1 = ease_in_out_cubic(prog(t, 0.08, 0.31))
        draw_cursor(canvas, theme, lerp(px + 200, fbtn_cx + 46, p1), lerp(py + 220, fbtn_cy + 12, p1), prog(t, 0.32, 0.46) if t >= 0.32 else -1.0)
    else:
        p2 = ease_in_out_cubic(prog(t, 0.56, 0.75))
        draw_cursor(canvas, theme, lerp(fbtn_cx + 46, pbtn_cx + 185, p2), lerp(fbtn_cy + 12, pbtn_cy + 12, p2), prog(t, 0.76, 0.96) if t >= 0.76 else -1.0)

    if t >= 0.80:
        draw_toast(canvas, theme, str(data.get("toast", "Link sent to your DM!")), prog(t, 0.80, 0.92))

SCENE_RENDERERS = {
    # 7 New Structural Non-Card Engines
    "bento_grid": render_bento_grid,
    "bar_chart": render_bar_chart,
    "radial_gauge": render_radial_gauge,
    "node_flow": render_node_flow,
    "dm_thread": render_dm_thread,
    "swipe_stack": render_swipe_stack,
    "split_headline": render_split_headline,
    # 5 Non-SaaS / Editorial Engines
    "kinetic_hook": render_kinetic_hook,
    "lockscreen_alerts": render_lockscreen_alerts,
    "code_terminal": render_code_terminal,
    "editorial_quote": render_editorial_quote,
    "step_timeline": render_step_timeline,
    # 9 Interactive SaaS / App Engines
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
    "bento_grid": [0.06, 0.20, 0.34, 0.48],
    "bar_chart": [0.12, 0.28, 0.44],
    "radial_gauge": [0.10, 0.40],
    "node_flow": [0.14, 0.32, 0.50, 0.68],
    "dm_thread": [0.08, 0.28, 0.48, 0.68],
    "swipe_stack": [0.30, 0.62],
    "split_headline": [0.08, 0.26, 0.40, 0.54],
    "kinetic_hook": [0.08, 0.22, 0.36],
    "lockscreen_alerts": [0.11, 0.29, 0.47, 0.65],
    "code_terminal": [0.12, 0.80],
    "editorial_quote": [0.12, 0.34],
    "step_timeline": [0.14, 0.30, 0.46, 0.62],
    "hero_metrics": [0.04],
    "app_search": [0.71],
    "form_create": [0.71],
    "connect_modal": [0.14, 0.25, 0.36, 0.47, 0.71],
    "prompt_copy": [0.41, 0.77],
    "chat_demo": [0.43, 0.83],
    "comparison_split": [0.25, 0.42],
    "feature_cards": [0.10, 0.24, 0.38, 0.52],
    "viral_cta": [0.33, 0.77],
}

# ---------------------------------------------------------------------------
# 5 Multi-Style Scene Transitions
# ---------------------------------------------------------------------------

def apply_transition(prev_img: Image.Image, curr_img: Image.Image, p: float, kind: str) -> Image.Image:
    p = ease_out_cubic(clamp(p))
    if kind == "hard_cut":
        return curr_img
    if kind == "crossfade":
        return Image.blend(prev_img, curr_img, p)
    if kind == "slide_left":
        out = Image.new("RGBA", (W, H))
        dx = int(W * p)
        out.paste(prev_img, (-dx, 0))
        out.paste(curr_img, (W - dx, 0))
        return out
    if kind == "slide_up":
        out = Image.new("RGBA", (W, H))
        dy = int(H * p)
        out.paste(prev_img, (0, -dy))
        out.paste(curr_img, (0, H - dy))
        return out
    if kind == "zoom_punch":
        scale = lerp(1.08, 1.0, p)
        nw, nh = int(W * scale), int(H * scale)
        zoomed = curr_img.resize((nw, nh), Image.BILINEAR)
        crop = zoomed.crop(((nw - W) // 2, (nh - H) // 2, (nw + W) // 2, (nh + H) // 2))
        return Image.blend(prev_img, crop, p)
    return Image.blend(prev_img, curr_img, p)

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

    click_len = int(0.052 * sr)
    for ts in click_timestamps:
        start = int(ts * sr)
        for i in range(click_len):
            idx = start + i
            if 0 <= idx < n_samples:
                t = i / sr
                env = math.exp(-t * 90.0)
                val = 0.25 * env * (math.sin(2 * math.pi * 680 * t) + 0.5 * math.sin(2 * math.pi * 1360 * t))
                buf[idx] = max(-0.95, min(0.95, buf[idx] + val))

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
# Main Render Pipeline
# ---------------------------------------------------------------------------

def render_project(
    spec: dict[str, Any],
    out_mp4: Path,
    cover_jpg: Path | None = None,
    preview: bool = False,
    progress_file: Path | None = None,
    scene_audios: list[Path | None] | None = None,
    bgm_path: Path | None = None,
    recent_themes: list[str] | None = None,
) -> dict[str, Any]:
    scenes = spec.get("scenes", [])
    if not scenes:
        raise ValueError("No scenes provided in UI Studio spec")

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    handle = str(spec.get("handle", "")).strip()
    category = str(spec.get("category", "")).strip()

    theme = ui_themes.pick_theme(
        family=str(spec.get("concept_family", "")),
        recent_ids=recent_themes,
        explicit_id=spec.get("theme_id"),
        seed_text=f"{spec.get('title', '')} {scenes[0].get('caption', '')}",
    )
    trans_kind = str(spec.get("transition") or theme["transition"])

    plan = []
    cur_t = 0.0
    clicks: list[float] = []
    transitions: list[float] = []
    audio_entries: list[tuple[Path | None, float]] = []

    for idx, sc in enumerate(scenes):
        stype = str(sc.get("type", "bento_grid"))
        if stype not in SCENE_RENDERERS:
            stype = "bento_grid"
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
            "-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast",
            "-threads", "2",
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
        prev_ui_rgba: Image.Image | None = None

        try:
            for idx, stype, sc, n_frames, _ in plan:
                if progress_file is not None:
                    atomic_write(progress_file, {"scene": idx + 1, "of": len(plan), "type": stype, "theme": theme["id"]})
                renderer = SCENE_RENDERERS[stype]
                caption = str(sc.get("caption", ""))
                data = sc.get("data", {})
                last_ui_this: Image.Image | None = None

                for fi in range(n_frames):
                    t_norm = fi / max(1, n_frames - 1)
                    overall_p = global_frame / max(1, total_frames - 1)
                    ui_canvas = make_bg_frame(theme)
                    renderer(ui_canvas, theme, data, t_norm, global_frame)
                    last_ui_this = ui_canvas

                    if prev_ui_rgba is not None and fi < TRANS_FRAMES:
                        composed = apply_transition(prev_ui_rgba, ui_canvas, (fi + 1) / (TRANS_FRAMES + 1), trans_kind)
                    else:
                        composed = ui_canvas.copy()

                    draw_hud(composed, theme, overall_p, idx, len(plan), handle, category, global_frame)
                    if caption:
                        draw_captions(composed, theme, caption, t_norm)
                    rgb = composed.convert("RGB")

                    if cover_jpg and not cover_saved and idx == 0 and fi == int(n_frames * 0.65):
                        rgb.resize((OUT_W, OUT_H), LANCZOS).save(cover_jpg, quality=92)
                        cover_saved = True

                    proc.stdin.write(rgb.tobytes())
                    global_frame += 1

                prev_ui_rgba = last_ui_this
        finally:
            proc.stdin.close()

        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")

    return {
        "version": VERSION,
        "theme_id": theme["id"],
        "concept_family": theme["family"],
        "hud_style": theme["hud_style"],
        "transition": trans_kind,
        "caption_style": theme["caption_style"],
        "total_themes_available": len(ui_themes.THEMES),
        "total_engines_available": len(SCENE_RENDERERS),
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

            assets_dir = job_dir.parent / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            hist_file = assets_dir / "ui_studio_history.json"
            hist = read_json(hist_file, [])
            recent_ids = [h.get("theme_id") for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]

            default_cycle = [
                "split_headline", "bento_grid", "bar_chart", "node_flow",
                "dm_thread", "radial_gauge", "swipe_stack", "kinetic_hook",
                "code_terminal", "viral_cta",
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

            spec = {
                "title": str(plan_obj.get("title_en", "")),
                "category": str(plan_obj.get("category", "")),
                "concept_family": str(plan_obj.get("concept_family", "")),
                "theme_id": plan_obj.get("theme_id"),
                "handle": handle,
                "scenes": spec_scenes,
            }
            out_mp4 = job_dir / ("ui_studio_preview.mp4" if preview else "final.mp4")
            cover_jpg = None if preview else (job_dir / "cover.jpg")

            bgm = None
            if not preview:
                for name in ("bgm_tech.mp3", "bgm_upbeat.mp3", "bgm_calm.mp3", "bgm.mp3"):
                    cand = assets_dir / name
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
                recent_themes=recent_ids,
            )
            if not preview:
                write_social_files(job_dir, plan_obj)
                atomic_write(job_dir / "ui_studio_layout.json", info)
                hist = [h for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]
                hist.append({"job": job_dir.name, "theme_id": info["theme_id"], "family": info["concept_family"]})
                atomic_write(hist_file, hist[-40:])
            atomic_write(status_file, "OK")
        except Exception as e:
            atomic_write(status_file, "ERROR " + str(e)[-1200:])
            raise

def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--job":
        run_inforeel_job(Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--probe":
        print(f"{VERSION} pillow themes={len(ui_themes.THEMES)} engines={len(SCENE_RENDERERS)}")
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
