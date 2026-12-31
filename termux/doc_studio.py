#!/usr/bin/env python3
"""Documentary / Evidence Board Studio 2.0 (120 Styles · 14 Structural Engines · 5 HUD Worlds).

100% phone-native Pillow + FFmpeg investigative documentary renderer:
- 120 contrast-verified styles (termux/doc_themes.py): 6 families x 4 palettes x 5 placement/HUD/transition variants
- 14 Specialized Structural Documentary Engines:
    Original 8 (upgraded with placement variance + polish fixes):
      evidence_cutout, redaction_reveal, connection_web, money_trail,
      chronicle_timeline, quote_dossier, verdict_split, case_verdict_cta
    6 BRAND-NEW Structural Archetypes:
      suspect_dossier, bar_evidence, headline_stack, leak_chat_log,
      bento_dossier, split_expose
- 5 Distinct Documentary HUDs (file_header, classified_bar, newsroom_ticker, minimal_exhibit, timecode_rec)
- 4 Subtitle Styles (ink_box, yellow_marker, news_lower_third, floating_clean)
- 5 Transitions (paper_slide_left, dossier_flip_up, zoom_focus, crossfade, hard_cut)
- Polish fixes: tight figure oval, bottom-to-top connection string (never crosses text),
  clipped dark-mode highlighter sweep (zero dimmed unhighlighted text).
"""

from __future__ import annotations

import fcntl
import json
import math
import random
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import doc_themes

VERSION = "2.0.0"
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

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def prog(t: float, s: float, e: float) -> float:
    if e <= s:
        return 1.0 if t >= s else 0.0
    return clamp((t - s) / (e - s))

def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3

def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2

def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)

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
# Validated Font Loader
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[tuple[str, int], Any] = {}
_FONT_PATHS: dict[str, str | None] | None = None

def _is_valid_ttf(p: Path) -> bool:
    if not p.is_file() or p.stat().st_size < 4096:
        return False
    try:
        ImageFont.truetype(str(p), 24)
        return True
    except Exception:
        return False

def _discover_fonts() -> dict[str, str | None]:
    global _FONT_PATHS
    if _FONT_PATHS is not None:
        return _FONT_PATHS
    home = Path.home()
    bold_c = [
        home / ".newsreel/fonts/Inter-Bold.ttf",
        Path("/system/fonts/Roboto-Bold.ttf"),
        Path("/system/fonts/RobotoStatic-Bold.ttf"),
        Path("/system/fonts/NotoSans-Bold.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    reg_c = [
        home / ".newsreel/fonts/Inter-Regular.ttf",
        Path("/system/fonts/Roboto-Regular.ttf"),
        Path("/system/fonts/RobotoStatic-Regular.ttf"),
        Path("/system/fonts/NotoSans-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    ]
    serif_c = [
        Path("/system/fonts/NotoSerif-Bold.ttf"),
        Path("/system/fonts/DroidSerif-Bold.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
    ]
    mono_c = [
        Path("/system/fonts/DroidSansMono.ttf"),
        Path("/system/fonts/RobotoMono-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansMono.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    ]
    hi_c = [
        home / ".newsreel/fonts/NotoSansDevanagari-Bold.ttf",
        Path("/system/fonts/NotoSansDevanagari-Bold.ttf"),
        Path("/system/fonts/NotoSansDevanagari-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/NotoSansDevanagari-Bold.ttf"),
    ]

    def pick(lst: list[Path]) -> str | None:
        for p in lst:
            if _is_valid_ttf(p):
                return str(p)
        sf = Path("/system/fonts")
        if sf.is_dir():
            for pat in ("Roboto*.ttf", "*Sans*.ttf"):
                for p in sorted(sf.glob(pat)):
                    if _is_valid_ttf(p):
                        return str(p)
        return None

    reg = pick(reg_c)
    bold = pick(bold_c) or reg
    serif = pick(serif_c) or bold
    mono = pick(mono_c) or reg
    hi = pick(hi_c) or bold
    _FONT_PATHS = {"reg": reg, "bold": bold, "serif": serif, "mono": mono, "hi": hi}
    return _FONT_PATHS

def _has_dev(text: str) -> bool:
    return any("\u0900" <= c <= "\u097f" for c in text)

def _clean(text: Any) -> str:
    s = str(text or "")
    for a, b in (("✓", ""), ("✔", ""), ("✕", "x"), ("✖", "x"), ("→", "->"), ("•", "-"), ("₹", "Rs ")):
        s = s.replace(a, b)
    return " ".join(s.split())

def get_font(weight: str = "bold", size: int = 26, text: str = "") -> Any:
    if text and _has_dev(text):
        weight = "hi"
    k = (weight, size)
    if k not in _FONT_CACHE:
        p = _discover_fonts().get(weight) or _discover_fonts().get("bold")
        try:
            _FONT_CACHE[k] = ImageFont.truetype(p, size) if p else ImageFont.load_default()
        except Exception:
            _FONT_CACHE[k] = ImageFont.load_default()
    return _FONT_CACHE[k]

def tsize(draw: ImageDraw.ImageDraw, text: str, font: Any) -> tuple[int, int]:
    if not text:
        return 0, 0
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]

def fit_text(draw: ImageDraw.ImageDraw, text: Any, weight: str, max_sz: int, min_sz: int, max_w: int) -> tuple[str, Any]:
    s = _clean(text)
    for sz in range(max_sz, min_sz - 1, -2):
        f = get_font(weight, sz, s)
        if tsize(draw, s, f)[0] <= max_w:
            return s, f
    f = get_font(weight, min_sz, s)
    while len(s) > 3 and tsize(draw, s, f)[0] > max_w:
        s = s[:-2].rstrip() + "..."
    return s, f

def wrap_lines(draw: ImageDraw.ImageDraw, text: Any, font: Any, max_w: int, max_lines: int = 3) -> list[str]:
    words = _clean(text).split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = (cur + " " + w).strip()
        if cur and tsize(draw, cand, font)[0] > max_w:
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
        while len(last) > 3 and tsize(draw, last, font)[0] > max_w:
            last = last[:-2].rstrip() + "..."
        lines[-1] = last
    return lines

def _btn_fg(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (15, 23, 42) if lum > 175 else (255, 255, 255)

# ---------------------------------------------------------------------------
# Clipped Highlighter Helper (Fixes Dark-Mode Mid-Sweep Dimming Bug!)
# ---------------------------------------------------------------------------

def draw_highlighted_line(
    target_img: Image.Image,
    x: int,
    y: int,
    text: str,
    font: Any,
    theme: dict[str, Any],
    sweep_p: float,
) -> None:
    d = ImageDraw.Draw(target_img)
    tw, th = tsize(d, text, font)
    # 1) Draw full unhighlighted text in crisp theme ink
    d.text((x, y), text, font=font, fill=(*theme["ink"], 255))
    # 2) If highlighter is sweeping, composite ONLY the swept width with dark ink on yellow
    if sweep_p > 0.02 and tw > 4:
        sw = int((tw + 14) * clamp(sweep_p))
        if sw > 4:
            strip = Image.new("RGBA", (sw, th + 16), (*theme["hl"], 232))
            sd = ImageDraw.Draw(strip)
            sd.text((6, -2), text, font=font, fill=(18, 16, 14, 255))
            target_img.alpha_composite(strip, (x - 6, y + 2))

# ---------------------------------------------------------------------------
# Cached Documentary Paper / Corkboard Background + Film Grain + Vignette
# ---------------------------------------------------------------------------

_BG_CACHE: dict[str, Image.Image] = {}

def make_doc_bg(theme: dict[str, Any]) -> Image.Image:
    tid = theme["id"]
    if tid in _BG_CACHE:
        return _BG_CACHE[tid].copy()

    bg = Image.new("RGBA", (W, H), (*theme["bg"], 255))
    d = ImageDraw.Draw(bg)
    tex = theme["texture"]
    gc = theme["grid"]

    if tex == "graph_paper":
        for gx in range(0, W, 36):
            d.line([(gx, 0), (gx, H)], fill=gc, width=1)
        for gy in range(0, H, 36):
            d.line([(0, gy), (W, gy)], fill=gc, width=1)
    elif tex == "cork_grid":
        for gx in range(0, W, 48):
            d.line([(gx, 0), (gx, H)], fill=gc, width=1)
        for gy in range(0, H, 48):
            d.line([(0, gy), (W, gy)], fill=gc, width=1)
    elif tex == "dossier_lines":
        for gy in range(60, H, 44):
            d.line([(36, gy), (W - 36, gy)], fill=gc, width=1)
        d.line([(86, 0), (86, H)], fill=(*theme["accent"], 52), width=2)
    elif tex == "dot_press":
        for gx in range(24, W, 32):
            for gy in range(24, H, 32):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=gc)
    elif tex == "scanlines":
        for gy in range(0, H, 6):
            d.line([(0, gy), (W, gy)], fill=gc, width=1)

    rng = random.Random(tid)
    tile = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    px = tile.load()
    for y in range(120):
        for x in range(120):
            v = rng.randint(0, 255)
            px[x, y] = (v, v, v, rng.randint(4, 15))
    grain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for gy in range(0, H, 120):
        for gx in range(0, W, 120):
            grain.paste(tile, (gx, gy))
    bg = Image.alpha_composite(bg, grain)

    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, W, H), outline=theme["vig"], width=54)
    vig = vig.filter(ImageFilter.GaussianBlur(radius=48))
    bg = Image.alpha_composite(bg, vig)

    if len(_BG_CACHE) > 4:
        _BG_CACHE.clear()
    _BG_CACHE[tid] = bg
    return bg.copy()

# ---------------------------------------------------------------------------
# Reusable Documentary Props
# ---------------------------------------------------------------------------

def draw_pin(d: ImageDraw.ImageDraw, cx: int, cy: int, col: tuple[int, int, int]) -> None:
    d.ellipse((cx - 12, cy - 8, cx + 16, cy + 20), fill=(0, 0, 0, 75))
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(*col, 255), outline=(90, 14, 14, 255), width=2)
    d.ellipse((cx - 6, cy - 8, cx + 2, cy), fill=(255, 225, 225, 220))

def draw_stamp(canvas: Image.Image, text: str, cx: int, cy: int, col: tuple[int, int, int], t_slam: float, angle: float = -10.0) -> None:
    if t_slam <= 0.0:
        return
    k = ease_out_back(clamp(t_slam))
    scale = lerp(1.55, 1.0, clamp(k))
    lbl = _clean(text).upper()[:16]
    f = get_font("bold", 34)
    tmp = Image.new("RGBA", (420, 120), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    tw, th = tsize(td, lbl, f)
    bw, bh = tw + 44, th + 28
    x0, y0 = (420 - bw) // 2, (120 - bh) // 2
    td.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=10, outline=(*col, 235), width=6)
    td.rounded_rectangle((x0 + 6, y0 + 6, x0 + bw - 6, y0 + bh - 6), radius=6, outline=(*col, 150), width=2)
    td.text((x0 + 22, y0 + 12), lbl, font=f, fill=(*col, 240))
    if abs(scale - 1.0) > 0.01:
        tmp = tmp.resize((int(tmp.width * scale), int(tmp.height * scale)), Image.BILINEAR)
    rot = tmp.rotate(angle, resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(rot, (cx - rot.width // 2, cy - rot.height // 2))

def draw_paper_card(
    canvas: Image.Image,
    theme: dict[str, Any],
    x: int,
    y: int,
    w: int,
    h: int,
    radius: int = 12,
    border_col: tuple[int, int, int] | None = None,
) -> None:
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x + 8, y + 12, x + w + 8, y + h + 12), radius=radius, fill=(0, 0, 0, 68 if theme["mode"] == "dark" else 42))
    d.rounded_rectangle((x, y, x + w, y + h), radius=radius, fill=(*theme["paper"], 255), outline=(*(border_col or theme["border"]), 255), width=2)

def draw_check(d: ImageDraw.ImageDraw, cx: int, cy: int, s: int = 12, col: tuple[int, int, int] = (255, 255, 255), w: int = 3) -> None:
    d.line([(cx - int(s * 0.55), cy), (cx - int(s * 0.12), cy + int(s * 0.45)), (cx + int(s * 0.62), cy - int(s * 0.45))], fill=(*col, 255), width=w, joint="curve")

# ---------------------------------------------------------------------------
# 5 Distinct Documentary HUD Styles
# ---------------------------------------------------------------------------

def draw_doc_hud(canvas: Image.Image, theme: dict[str, Any], overall_p: float, idx: int, total: int, case_id: str, handle: str, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    style = theme.get("hud_style", "file_header")
    mf = get_font("mono", 17)
    h = _clean(handle)

    if style == "minimal_exhibit":
        if h:
            tw, _ = tsize(d, h, get_font("bold", 17, h))
            d.text(((W - tw) // 2, 38), h, font=get_font("bold", 17, h), fill=(*theme["muted"], 195))
        return

    if style == "classified_bar":
        d.rounded_rectangle((44, 30, 232, 62), radius=6, fill=(*theme["accent"], 255))
        d.text((58, 37), f"CASE #{case_id}  CONFID.", font=get_font("mono", 15), fill=(*_btn_fg(theme["accent"]), 255))
        d.text((248, 37), f"EX-{idx + 1:02d}/{total:02d}", font=mf, fill=(*theme["muted"], 255))
        if h:
            tw, _ = tsize(d, h, mf)
            d.text((W - 44 - tw, 37), h, font=mf, fill=(*theme["muted"], 220))
        return

    if style == "newsroom_ticker":
        d.rectangle((0, 0, W, 62), fill=(15, 20, 30, 240))
        d.rectangle((0, 58, int(W * clamp(overall_p)), 62), fill=(*theme["accent"], 255))
        d.ellipse((24, 24, 36, 36), fill=(239, 68, 68, 255))
        d.text((48, 20), f"SPECIAL REPORT  |  PART {idx + 1}/{total}", font=get_font("bold", 18), fill=(248, 250, 252, 255))
        if h:
            tw, _ = tsize(d, h, get_font("med", 17, h))
            d.text((W - 24 - tw, 20), h, font=get_font("med", 17, h), fill=(148, 163, 184, 255))
        return

    if style == "timecode_rec":
        blink = (fidx // 12) % 2 == 0
        if blink:
            d.ellipse((44, 38, 56, 50), fill=(239, 68, 68, 255))
        sec = fidx // FPS
        tc = f"REC  00:{sec:02d}:{fidx % FPS:02d}  //  EX-{idx + 1:02d}"
        d.text((66, 34), tc, font=mf, fill=(*theme["accent"], 255))
        if h:
            tw, _ = tsize(d, h, mf)
            d.text((W - 44 - tw, 34), h, font=mf, fill=(*theme["muted"], 220))
        return

    # Default: file_header
    d.text((44, 34), f"FILE #{case_id}  |  EXHIBIT {idx + 1:02d}/{total:02d}", font=mf, fill=(*theme["accent"], 255))
    if h:
        tw, _ = tsize(d, h, mf)
        d.text((W - 44 - tw, 34), h, font=mf, fill=(*theme["muted"], 220))
    d.line([(44, 66), (W - 44, 66)], fill=(*theme["border"], 220), width=2)
    pw = int((W - 88) * clamp(overall_p))
    if pw > 4:
        d.line([(44, 66), (44 + pw, 66)], fill=(*theme["accent"], 255), width=4)

# ---------------------------------------------------------------------------
# 4 Documentary Subtitle Styles (Drawn AFTER transitions -> zero ghosting)
# ---------------------------------------------------------------------------

def draw_doc_captions(canvas: Image.Image, theme: dict[str, Any], caption_text: str, t_norm: float) -> None:
    words = [w for w in _clean(caption_text).split() if w]
    if not words:
        return
    chunk_size = 6
    chunks = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
    total_w = len(words)
    active_global = min(total_w - 1, int(clamp(t_norm, 0.0, 0.999) * total_w))
    chunk = chunks[active_global // chunk_size]
    active_in = active_global % chunk_size

    if len(chunk) > 3:
        mid = (len(chunk) + 1) // 2
        lines, offsets = [chunk[:mid], chunk[mid:]], [0, mid]
    else:
        lines, offsets = [chunk], [0]

    sample = " ".join(chunk)
    d = ImageDraw.Draw(canvas)
    f_size = 40
    for sz in (44, 42, 40, 36, 32, 28):
        ft = get_font("bold", sz, sample)
        if all(tsize(d, " ".join(ln), ft)[0] <= 620 for ln in lines):
            f_size = sz
            break
    f = get_font("bold", f_size, sample)
    line_h = int(f_size * 1.38)
    base_y = 1044 if len(lines) == 2 else 1076
    style = theme.get("caption_style", "ink_box")

    if style == "news_lower_third":
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle((0, base_y - 18, W, base_y + len(lines) * line_h + 14), fill=(12, 15, 22, 232))
        od.rectangle((0, base_y - 18, 12, base_y + len(lines) * line_h + 14), fill=(*theme["accent"], 255))
        canvas.alpha_composite(ov)
        d = ImageDraw.Draw(canvas)
    elif style == "ink_box":
        max_lw = max(tsize(d, " ".join(ln), f)[0] for ln in lines)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle(((W - max_lw) // 2 - 26, base_y - 14, (W + max_lw) // 2 + 26, base_y + len(lines) * line_h + 6), radius=16, fill=(14, 15, 19, 232), outline=(*theme["hl"], 160), width=2)
        canvas.alpha_composite(ov)
        d = ImageDraw.Draw(canvas)

    halo = (12, 14, 18, 240) if theme["mode"] == "dark" else (255, 255, 255, 245)
    for li, ln in enumerate(lines):
        lw, _ = tsize(d, " ".join(ln), f)
        cx = (W - lw) // 2
        cy = base_y + li * line_h
        for wi, word in enumerate(ln):
            is_act = (offsets[li] + wi) == active_in
            ww_w, wh_w = tsize(d, word, f)
            if style == "yellow_marker":
                if is_act:
                    d.rounded_rectangle((cx - 8, cy - 2, cx + ww_w + 8, cy + wh_w + 8), radius=10, fill=(*theme["hl"], 255))
                    d.text((cx, cy), word, font=f, fill=(18, 16, 14, 255))
                else:
                    d.text((cx, cy), word, font=f, fill=(*theme["ink"], 255), stroke_width=5, stroke_fill=halo)
            elif style == "floating_clean":
                col = theme["accent"] if is_act else theme["ink"]
                d.text((cx, cy + 3), word, font=f, fill=(0, 0, 0, 52))
                d.text((cx, cy), word, font=f, fill=(*col, 255), stroke_width=5, stroke_fill=halo)
            else:
                col = theme["hl"] if is_act else (248, 250, 252)
                d.text((cx, cy), word, font=f, fill=(*col, 255))
            ww, _ = tsize(d, word + " ", f)
            cx += ww

# ---------------------------------------------------------------------------
# 6 BRAND-NEW STRUCTURAL DOCUMENTARY ENGINES
# ---------------------------------------------------------------------------

def render_suspect_dossier(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Split Entity / Subject Dossier: Left emblem/mugshot card + right structured intel + bottom flags."""
    xs = theme.get("x_shift", 0)
    ent = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(44, 0, ent))
    bx, by, bw, bh = 44 + xs // 2, 118 + y_off, W - 88, 840
    draw_paper_card(canvas, theme, bx, by, bw, bh, radius=14)
    d = ImageDraw.Draw(canvas)

    # Top dossier strip
    d.rectangle((bx + 2, by + 2, bx + bw - 2, by + 62), fill=(*theme["paper_sub"], 255))
    d.line([(bx, by + 62), (bx + bw, by + 62)], fill=(*theme["border"], 255), width=2)
    d.text((bx + 26, by + 20), _clean(data.get("header", "SUBJECT DOSSIER  //  PROFILE")).upper()[:36], font=get_font("mono", 17), fill=(*theme["accent"], 255))

    # Left mugshot / entity emblem box
    mx, my, mw, mh = bx + 26, by + 88, 210, 250
    d.rounded_rectangle((mx, my, mx + mw, my + mh), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["accent"], 255), width=3)
    # Minimal silhouette / monogram inside frame
    d.ellipse((mx + 62, my + 42, mx + 148, my + 128), fill=(*theme["accent_soft"], 255), outline=(*theme["accent"], 255), width=3)
    ini = _clean(data.get("initials") or data.get("subject", "ID"))[:2].upper()
    iw, ih = tsize(d, ini, get_font("bold", 42))
    d.text((mx + 105 - iw // 2, my + 85 - ih // 2 - 2), ini, font=get_font("bold", 42), fill=(*theme["accent"], 255))
    d.rounded_rectangle((mx + 22, my + 162, mx + mw - 22, my + 218), radius=8, fill=(*theme["accent"], 255))
    st_lbl, st_f = fit_text(d, data.get("status", "UNDER REVIEW"), "bold", 17, 13, mw - 54)
    sw, sh = tsize(d, st_lbl, st_f)
    d.text((mx + mw // 2 - sw // 2, my + 190 - sh // 2 - 1), st_lbl, font=st_f, fill=(*_btn_fg(theme["accent"]), 255))

    # Right structured profile fields
    rx = mx + mw + 24
    rw = bw - mw - 76
    subj, sf = fit_text(d, data.get("subject", "Primary Entity"), "serif", 32, 20, rw)
    d.text((rx, my + 4), subj, font=sf, fill=(*theme["ink"], 255))
    fields = data.get("fields") or [
        {"k": "ROLE", "v": "Main Operator"},
        {"k": "TIMELINE", "v": "2024 - 2027"},
        {"k": "IMPACT", "v": "High Risk"},
    ]
    for i, fld in enumerate(fields[:3]):
        fy = my + 62 + i * 64
        d.text((rx, fy), _clean(fld.get("k", "")).upper()[:18], font=get_font("mono", 14), fill=(*theme["muted"], 255))
        vv, vf = fit_text(d, fld.get("v", ""), "bold", 22, 16, rw)
        d.text((rx, fy + 20), vv, font=vf, fill=(*theme["ink"], 255))

    # Bottom red-flagged findings list
    d.line([(bx + 26, by + 370), (bx + bw - 26, by + 370)], fill=(*theme["border"], 255), width=2)
    d.text((bx + 26, by + 392), "KEY FINDINGS ON RECORD", font=get_font("mono", 17), fill=(*theme["accent"], 255))
    flags = data.get("findings") or [
        "Repeated discrepancies in official filings",
        "Unverified public claims flagged by auditors",
        "Multiple linked entities under scrutiny",
    ]
    for i, flg in enumerate(flags[:3]):
        fp = ease_out_cubic(prog(t, 0.20 + i * 0.16, 0.38 + i * 0.16))
        if fp <= 0.02:
            continue
        fy = by + 434 + i * 118 + int(lerp(20, 0, fp))
        d.rounded_rectangle((bx + 26, fy, bx + bw - 26, fy + 98), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
        d.rounded_rectangle((bx + 26, fy, bx + 36, fy + 98), radius=4, fill=(*theme["accent"], 255))
        flines = wrap_lines(d, flg, get_font("bold", 23), bw - 104, 2)
        for li, fl in enumerate(flines):
            d.text((bx + 54, fy + 20 + li * 30), fl, font=get_font("bold", 23, fl), fill=(*theme["ink"], 255))

    if t >= 0.72:
        draw_stamp(canvas, str(data.get("stamp", "FLAGGED")), bx + bw - 154, by + 336, theme["accent"], prog(t, 0.72, 0.86), angle=-12.0)

def render_bar_evidence(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Open-Board Forensic Bar Comparison (zero outer box) with animated rising evidence bars."""
    d = ImageDraw.Draw(canvas)
    badge = _clean(data.get("badge", "DATA EXHIBIT")).upper()[:24]
    d.text((48, 108), badge, font=get_font("mono", 18), fill=(*theme["accent"], 255))
    title, tf = fit_text(d, data.get("title", "The Numbers Don't Lie"), "serif", 36, 22, W - 96)
    d.text((48, 140), title, font=tf, fill=(*theme["ink"], 255))

    bars = (data.get("bars") or [
        {"label": "2023", "value": 24, "display": "24"},
        {"label": "2024", "value": 46, "display": "46"},
        {"label": "2025", "value": 68, "display": "68"},
        {"label": "2026", "value": 95, "display": "95", "highlight": True},
    ])[:4]
    max_v = max((float(b.get("value", 1)) for b in bars), default=100.0) or 100.0

    base_y, chart_h = 840, 520
    d.line([(48, base_y), (W - 48, base_y)], fill=(*theme["ink"], 255), width=3)
    for gi in range(1, 5):
        gy = base_y - int(chart_h * gi / 4)
        d.line([(48, gy), (W - 48, gy)], fill=(*theme["border"], 120), width=1)

    n = len(bars)
    gap = 26
    bar_w = min(142, (W - 96 - gap * (n - 1)) // max(1, n))
    start_x = (W - (n * bar_w + (n - 1) * gap)) // 2

    for i, b in enumerate(bars):
        bp = ease_out_cubic(prog(t, 0.08 + i * 0.13, 0.56 + i * 0.10))
        val = float(b.get("value", 50))
        bh = max(18, int((val / max_v) * chart_h * bp))
        bx = start_x + i * (bar_w + gap)
        by = base_y - bh
        is_hl = bool(b.get("highlight")) or (val == max_v)
        fill_c = theme["accent"] if is_hl else theme["paper"]
        bd_c = theme["accent"] if is_hl else theme["border"]
        d.rounded_rectangle((bx, by, bx + bar_w, base_y), radius=10, fill=(*fill_c, 255), outline=(*bd_c, 255), width=3)

        disp = _clean(b.get("display", f"{int(round(val))}"))
        vtxt, vf = fit_text(d, disp, "bold", 30, 18, bar_w + 18)
        vw, vh = tsize(d, vtxt, vf)
        d.text((bx + (bar_w - vw) // 2, by - vh - 12), vtxt, font=vf, fill=(*(theme["accent"] if is_hl else theme["ink"]), 255))

        ltxt, lf = fit_text(d, b.get("label", f"#{i+1}"), "bold" if is_hl else "mono", 20, 14, bar_w + 16)
        lw, _ = tsize(d, ltxt, lf)
        d.text((bx + (bar_w - lw) // 2, base_y + 18), ltxt, font=lf, fill=(*theme["ink"], 255))

    foot = _clean(data.get("footnote", ""))
    if foot:
        ft, ff = fit_text(d, foot, "mono", 19, 14, W - 96)
        fw, _ = tsize(d, ft, ff)
        d.text(((W - fw) // 2, 916), ft, font=ff, fill=(*theme["muted"], 255))

def render_headline_stack(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Vox-Style Cascading Newspaper Headlines stacking onto the board with alternating angles."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Headlines That Said It All"), "serif", 34, 22, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 108), title, font=tf, fill=(*theme["ink"], 255))

    clips = (data.get("headlines") or [
        {"outlet": "DAILY PRESS", "date": "JAN 2025", "headline": "Rapid rise sparks industry questions"},
        {"outlet": "MARKET WATCH", "date": "AUG 2025", "headline": "Regulators flag irregular payouts"},
        {"outlet": "TECH DESK", "date": "FEB 2026", "headline": "Full audit confirms massive shortfall"},
    ])[:3]
    angles = [-2.4, 2.1, -1.3]
    y_slots = [184, 434, 686]

    for i, cl in enumerate(clips):
        cp = ease_out_back(prog(t, 0.06 + i * 0.24, 0.26 + i * 0.24))
        if cp <= 0.02:
            continue
        cw, ch = 590, 212
        slip = Image.new("RGBA", (cw + 36, ch + 36), (0, 0, 0, 0))
        sd = ImageDraw.Draw(slip)
        sd.rounded_rectangle((24, 28, cw + 20, ch + 20), radius=8, fill=(0, 0, 0, 66))
        sd.rounded_rectangle((16, 18, cw + 12, ch + 12), radius=6, fill=(*theme["paper"], 255), outline=(*(theme["accent"] if i == len(clips) - 1 else theme["border"]), 255), width=3 if i == len(clips) - 1 else 2)
        outlet = _clean(cl.get("outlet", "NEWS DESK")).upper()[:22]
        dt = _clean(cl.get("date", "")).upper()[:12]
        sd.text((38, 36), outlet, font=get_font("mono", 16), fill=(*theme["accent"], 255))
        dw, _ = tsize(sd, dt, get_font("mono", 16))
        sd.text((cw - 14 - dw, 36), dt, font=get_font("mono", 16), fill=(*theme["muted"], 255))
        sd.line([(38, 64), (cw - 14, 64)], fill=(*theme["border"], 255), width=2)

        hl = _clean(cl.get("headline", ""))
        hf = get_font("serif", 30, hl)
        hlines = wrap_lines(sd, hl, hf, cw - 58, 2)
        for li, ln in enumerate(hlines):
            if li == 0 and i == len(clips) - 1:
                draw_highlighted_line(slip, 38, 82 + li * 42, ln, hf, theme, prog(t, 0.72, 0.90))
            else:
                sd.text((38, 82 + li * 42), ln, font=hf, fill=(*theme["ink"], 255))
        draw_pin(sd, cw // 2 + 14, 20, theme["pin"])

        rot = slip.rotate(angles[i % len(angles)], resample=Image.BICUBIC, expand=True)
        px = (W - rot.width) // 2 + (-14 if i % 2 == 0 else 14)
        py = y_slots[i] + int(lerp(60, 0, cp))
        canvas.alpha_composite(rot, (px, py))

def render_leak_chat_log(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Forensic Leaked Message Transcript with timestamps & yellow-highlighted smoking-gun line."""
    d = ImageDraw.Draw(canvas)
    # Header bar
    draw_paper_card(canvas, theme, 44, 110, W - 88, 84, radius=14, border_col=theme["accent"])
    d = ImageDraw.Draw(canvas)
    d.text((70, 128), _clean(data.get("header", "LEAKED TRANSCRIPT  //  EXHIBIT")).upper()[:34], font=get_font("mono", 17), fill=(*theme["accent"], 255))
    sub, sf = fit_text(d, data.get("sub", "Verified Internal Messages"), "bold", 22, 16, W - 140)
    d.text((70, 154), sub, font=sf, fill=(*theme["ink"], 255))

    msgs = (data.get("messages") or [
        {"side": "left", "sender": "INSIDER", "time": "02:11", "text": "Withdrawals are already delayed by 12 days."},
        {"side": "right", "sender": "ADMIN", "time": "02:13", "text": "Keep pushing ads until Friday night."},
        {"side": "left", "sender": "INSIDER", "time": "02:14", "text": "Users are noticing the fake dashboard."},
        {"side": "right", "sender": "ADMIN", "time": "02:15", "text": "Switch off support chat before Monday.", "smoking_gun": True},
    ])[:4]
    cur_y = 228
    for i, m in enumerate(msgs):
        mp = ease_out_back(prog(t, 0.06 + i * 0.19, 0.22 + i * 0.19))
        if mp <= 0.02:
            continue
        is_r = str(m.get("side", "left")).lower() == "right"
        is_sg = bool(m.get("smoking_gun")) or (i == len(msgs) - 1)
        txt = _clean(m.get("text", ""))
        bf = get_font("bold" if is_sg else "reg", 22, txt)
        blines = wrap_lines(d, txt, bf, 456, 3)
        bw = min(520, max((tsize(d, ln, bf)[0] for ln in blines), default=180) + 52)
        bh = len(blines) * 32 + 64
        bx = (W - 44 - bw) if is_r else 44
        by = cur_y + int(lerp(28, 0, mp))
        draw_paper_card(canvas, theme, bx, by, bw, bh, radius=16, border_col=theme["accent"] if is_sg else theme["border"])
        d = ImageDraw.Draw(canvas)
        snd = _clean(m.get("sender", "SOURCE")).upper()[:14]
        tm = _clean(m.get("time", "00:00"))[:10]
        d.text((bx + 22, by + 14), f"{snd}  -  {tm}", font=get_font("mono", 15), fill=(*(theme["accent"] if is_sg else theme["muted"]), 255))
        for li, ln in enumerate(blines):
            if is_sg and li == 0:
                draw_highlighted_line(canvas, bx + 22, by + 44 + li * 32, ln, bf, theme, prog(t, 0.72, 0.90))
                d = ImageDraw.Draw(canvas)
            else:
                d.text((bx + 22, by + 44 + li * 32), ln, font=bf, fill=(*theme["ink"], 255))
        cur_y += bh + 22

def render_bento_dossier(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Asymmetric 4-Tile Forensic Evidence Grid pinned across the board."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Evidence Summary"), "serif", 34, 22, W - 92)
    d.text((46, 108), title, font=tf, fill=(*theme["ink"], 255))

    tiles = (data.get("tiles") or [
        {"tag": "TOTAL IMPACT", "big": "4.2 Lakh", "sub": "Affected users nationwide"},
        {"tag": "DURATION", "big": "90 Days", "sub": "Before collapse"},
        {"tag": "RECOVERY", "big": "Under 8%", "sub": "Funds traced so far"},
        {"tag": "CORE LESSON", "big": "Verify First", "sub": "Never trust guaranteed daily return apps"},
    ])[:4]
    layout = [
        (46, 174, 628, 224, True),
        (46, 420, 302, 260, False),
        (372, 420, 302, 260, False),
        (46, 702, 628, 214, False),
    ]
    for i, (bx, by, bw, bh, is_acc) in enumerate(layout[: len(tiles)]):
        tp = ease_out_back(prog(t, 0.04 + i * 0.14, 0.24 + i * 0.14))
        if tp <= 0.02:
            continue
        item = tiles[i]
        y = by + int(lerp(36, 0, tp))
        if is_acc:
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle((bx + 8, y + 12, bx + bw + 8, y + bh + 12), radius=14, fill=(0, 0, 0, 64))
            d.rounded_rectangle((bx, y, bx + bw, y + bh), radius=14, fill=(*theme["accent"], 255))
            fg1 = _btn_fg(theme["accent"])
            fg2 = fg1
        else:
            draw_paper_card(canvas, theme, bx, y, bw, bh, radius=14)
            fg1, fg2 = theme["ink"], theme["muted"]
        d = ImageDraw.Draw(canvas)
        draw_pin(d, bx + bw - 26, y + 22, theme["hl"] if is_acc else theme["pin"])
        d.text((bx + 24, y + 24), _clean(item.get("tag", f"EX 0{i+1}")).upper()[:20], font=get_font("mono", 16), fill=(*(fg2 if is_acc else theme["accent"]), 235))
        big, bf = fit_text(d, item.get("big", ""), "bold", 54 if bw > 400 else 44, 24, bw - 56)
        d.text((bx + 24, y + 58), big, font=bf, fill=(*fg1, 255))
        slines = wrap_lines(d, item.get("sub", ""), get_font("reg", 20), bw - 48, 2)
        for li, sl in enumerate(slines):
            d.text((bx + 24, y + bh - 76 + li * 26), sl, font=get_font("reg", 20, sl), fill=(*fg2, 230))

def render_split_expose(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Full-Bleed 50/50 Investigative Split: Top solid accent hero + bottom numbered takeaways (zero boxes)."""
    d = ImageDraw.Draw(canvas)
    split_y = 528
    top_p = ease_out_cubic(prog(t, 0.0, 0.16))
    cur_h = int(split_y * top_p)
    if cur_h > 10:
        d.rectangle((0, 0, W, cur_h), fill=(*theme["accent"], 255))
    fg = _btn_fg(theme["accent"])
    kicker = _clean(data.get("kicker", "EXPOSED  //  KEY SHIFT")).upper()[:26]
    d.text((52, 118), kicker, font=get_font("mono", 19), fill=(*fg, 220))

    hl = _clean(data.get("headline", "The Real Story Nobody Covered"))
    hf = get_font("serif", 54, hl)
    hlines = wrap_lines(d, hl, hf, W - 104, 3)
    for i, ln in enumerate(hlines):
        lp = ease_out_back(prog(t, 0.06 + i * 0.09, 0.24 + i * 0.09))
        if lp <= 0.02:
            continue
        d.text((52, 168 + i * 68 + int(lerp(28, 0, lp))), ln, font=hf, fill=(*fg, 255))

    sub = _clean(data.get("subline", ""))
    if sub:
        st, sf = fit_text(d, sub, "reg", 22, 16, W - 104)
        d.text((52, split_y - 64), st, font=sf, fill=(*fg, 225))

    points = (data.get("points") or [
        "Every record pointed to the same hidden pattern",
        "Official disclaimers contradicted public promises",
        "Early warning signs were visible months ago",
    ])[:3]
    for i, pt in enumerate(points):
        pp = ease_out_cubic(prog(t, 0.22 + i * 0.14, 0.40 + i * 0.14))
        if pp <= 0.02:
            continue
        py = split_y + 48 + i * 134 + int(lerp(26, 0, pp))
        d.rounded_rectangle((52, py, 60, py + 82), radius=4, fill=(*theme["accent"], 255))
        d.text((84, py - 2), f"POINT 0{i+1}", font=get_font("mono", 16), fill=(*theme["accent"], 255))
        plines = wrap_lines(d, pt, get_font("bold", 25), W - 136, 2)
        for li, pl in enumerate(plines):
            d.text((84, py + 24 + li * 34), pl, font=get_font("bold", 25, pl), fill=(*theme["ink"], 255))

# ---------------------------------------------------------------------------
# ORIGINAL 8 DOCUMENTARY ENGINES (Upgraded with Placement Variance + All 4 Fixes)
# ---------------------------------------------------------------------------

def render_evidence_cutout(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Tilted newspaper clipping + clean clipped highlighter + tight-fit red circle + stamp."""
    cw, ch = 610, 620
    card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((28, 32, cw + 22, ch + 22), radius=8, fill=(0, 0, 0, 72))
    cd.rounded_rectangle((18, 20, cw + 12, ch + 12), radius=6, fill=(*theme["paper"], 255), outline=(*theme["border"], 255), width=2)

    source = _clean(data.get("source", "INVESTIGATIVE REPORT  |  EXHIBIT A")).upper()[:40]
    cd.text((46, 46), source, font=get_font("mono", 17), fill=(*theme["accent"], 255))
    cd.line([(46, 76), (cw - 16, 76)], fill=(*theme["ink"], 255), width=3)

    hl_text = _clean(data.get("headline", "THE HIDDEN TRUTH BEHIND THE SCAM"))
    hf = get_font("serif", 40, hl_text)
    hlines = wrap_lines(cd, hl_text, hf, cw - 72, 2)
    for i, ln in enumerate(hlines):
        hp = ease_out_cubic(prog(t, 0.12 + i * 0.18, 0.36 + i * 0.18))
        draw_highlighted_line(card, 48, 104 + i * 58, ln, hf, theme, hp)
    cd = ImageDraw.Draw(card)

    body = _clean(data.get("body", "Leaked records show a massive gap between public claims and actual numbers."))
    bf = get_font("reg", 24, body)
    blines = wrap_lines(cd, body, bf, cw - 72, 4)
    for i, ln in enumerate(blines):
        cd.text((48, 250 + i * 38), ln, font=bf, fill=(*theme["muted"], 255))

    key_fig = _clean(data.get("key_figure", "Rs 1,200 Cr"))[:22]
    key_lbl = _clean(data.get("key_label", "UNACCOUNTED IMPACT"))[:30]
    cd.rounded_rectangle((46, 426, cw - 20, 548), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
    cd.text((70, 444), key_lbl.upper(), font=get_font("mono", 16), fill=(*theme["muted"], 255))
    kf_txt, kf_f = fit_text(cd, key_fig, "bold", 42, 24, cw - 120)
    kf_w, kf_h = tsize(cd, kf_txt, kf_f)
    cd.text((72, 476), kf_txt, font=kf_f, fill=(*theme["accent"], 255))

    # Tight dynamic oval around exact figure width (Fix #1!)
    cir_p = prog(t, 0.46, 0.68)
    if cir_p > 0.02:
        ox0 = 54
        oy0 = 466
        ox1 = max(ox0 + 82, 72 + kf_w + 22)
        oy1 = max(oy0 + 58, 476 + kf_h + 16)
        cd.arc((ox0, oy0, ox1, oy1), start=0, end=int(360 * cir_p), fill=(*theme["accent"], 255), width=5)

    draw_pin(cd, cw // 2 + 15, 22, theme["pin"])

    ent = ease_out_cubic(prog(t, 0.0, 0.20))
    tilt = float(theme.get("card_tilt", -1.6))
    rot = card.rotate(lerp(tilt * 2.2, tilt, ent), resample=Image.BICUBIC, expand=True)
    px = (W - rot.width) // 2 + int(theme.get("x_shift", 0))
    canvas.alpha_composite(rot, (px, 132 + int(lerp(56, 0, ent))))

    note = _clean(data.get("note", ""))
    if note and t >= 0.40:
        np = ease_out_back(prog(t, 0.40, 0.56))
        ny = 824 + int(lerp(40, 0, np))
        draw_paper_card(canvas, theme, 52, ny, W - 104, 152, radius=12, border_col=theme["accent"])
        d = ImageDraw.Draw(canvas)
        d.text((78, ny + 22), "INVESTIGATOR NOTE", font=get_font("mono", 16), fill=(*theme["accent"], 255))
        nlines = wrap_lines(d, note, get_font("bold", 24), W - 156, 2)
        for li, nl in enumerate(nlines):
            d.text((78, ny + 54 + li * 34), nl, font=get_font("bold", 24, nl), fill=(*theme["ink"], 255))

    stamp_txt = _clean(data.get("stamp", "EXPOSED"))
    if stamp_txt and t >= 0.66:
        draw_stamp(canvas, stamp_txt, W - 195, 730, theme["accent"], prog(t, 0.66, 0.80), angle=-12.0)

def render_redaction_reveal(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(48, 0, enter))
    xs = int(theme.get("x_shift", 0)) // 2
    cx, cy, cw, ch = 46 + xs, 126 + y_off, W - 92, 828
    draw_paper_card(canvas, theme, cx, cy, cw, ch, radius=10)
    d = ImageDraw.Draw(canvas)

    d.rectangle((cx + 2, cy + 2, cx + cw - 2, cy + 72), fill=(*theme["paper_sub"], 255))
    d.line([(cx, cy + 72), (cx + cw, cy + 72)], fill=(*theme["border"], 255), width=2)
    doc_code = _clean(data.get("doc_code", "DECLASSIFIED  //  DOSSIER #409")).upper()[:38]
    d.text((cx + 28, cy + 24), doc_code, font=get_font("mono", 19), fill=(*theme["accent"], 255))

    title, tf = fit_text(d, data.get("title", "What They Tried To Hide"), "serif", 36, 22, cw - 56)
    d.text((cx + 28, cy + 98), title, font=tf, fill=(*theme["ink"], 255))

    facts = data.get("redacted_lines") or [
        {"label": "FINDING 01", "secret": "Hidden fees took 34% of creator revenue"},
        {"label": "FINDING 02", "secret": "Zero public warning for 14 straight months"},
        {"label": "FINDING 03", "secret": "Internal memo predicted user backlash"},
    ]
    for i, item in enumerate(facts[:3]):
        ry = cy + 186 + i * 184
        d.text((cx + 28, ry), _clean(item.get("label", f"FACT 0{i+1}")).upper()[:24], font=get_font("mono", 17), fill=(*theme["muted"], 255))
        box_y, box_h = ry + 30, 114
        d.rounded_rectangle((cx + 28, box_y, cx + cw - 28, box_y + box_h), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
        slines = wrap_lines(d, item.get("secret", ""), get_font("bold", 25), cw - 92, 2)
        for li, sl in enumerate(slines):
            d.text((cx + 46, box_y + 22 + li * 36), sl, font=get_font("bold", 25, sl), fill=(*theme["ink"], 255))

        peel = ease_in_out_cubic(prog(t, 0.16 + i * 0.22, 0.34 + i * 0.22))
        if peel < 0.99:
            bar_w = int((cw - 64) * (1.0 - peel))
            if bar_w > 4:
                bx = cx + 32 + int((cw - 64) * peel)
                d.rectangle((bx, box_y + 6, bx + bar_w, box_y + box_h - 6), fill=(15, 15, 18, 255))
                if bar_w > 180:
                    d.text((bx + 18, box_y + 44), "[ REDACTED ]", font=get_font("mono", 22), fill=(148, 163, 184, 255))

    if t >= 0.78:
        draw_stamp(canvas, str(data.get("stamp", "DECLASSIFIED")), cx + cw - 170, cy + ch - 70, theme["accent"], prog(t, 0.78, 0.92), angle=-8.0)

def render_connection_web(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Corkboard pinned cards with red string routed BOTTOM-to-TOP so it NEVER crosses text (Fix #2!)."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Connecting The Dots"), "serif", 36, 24, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 108), title, font=tf, fill=(*theme["ink"], 255))

    nodes = (data.get("nodes") or [
        {"tag": "SOURCE", "title": "Viral Promise", "detail": "Claims 10X overnight results", "link": "LEADS TO"},
        {"tag": "MECHANISM", "title": "Hidden Trap", "detail": "Auto-renewing paywall inside", "link": "FUNDS"},
        {"tag": "IMPACT", "title": "Real Loser", "detail": "Everyday users lose money", "link": ""},
    ])[:3]

    # Alternate layout direction based on theme placement
    flip = theme.get("placement") in ("right_offset", "tilted_collage")
    boxes = [
        (206 if flip else 54, 178, 460, 188),
        (54 if flip else 206, 456, 460, 188),
        (74, 738, 572, 198),
    ]

    for i, (bx, by, bw, bh) in enumerate(boxes[: len(nodes)]):
        np = ease_out_back(prog(t, 0.05 + i * 0.22, 0.22 + i * 0.22))
        if np <= 0.02:
            continue
        nd = nodes[i]
        ny = by + int(lerp(36, 0, np))
        draw_paper_card(canvas, theme, bx, ny, bw, bh, radius=10, border_col=theme["accent"] if i == len(nodes) - 1 else theme["border"])
        d = ImageDraw.Draw(canvas)
        d.text((bx + 24, ny + 26), _clean(nd.get("tag", f"NODE {i+1}")).upper()[:18], font=get_font("mono", 16), fill=(*theme["accent"], 255))
        nt, ntf = fit_text(d, nd.get("title", ""), "bold", 27, 19, bw - 48)
        d.text((bx + 24, ny + 54), nt, font=ntf, fill=(*theme["ink"], 255))
        dlines = wrap_lines(d, nd.get("detail", ""), get_font("reg", 20), bw - 48, 2)
        for li, dl in enumerate(dlines):
            d.text((bx + 24, ny + 96 + li * 28), dl, font=get_font("reg", 20, dl), fill=(*theme["muted"], 255))
        draw_pin(d, bx + bw // 2, ny + 8, theme["pin"])

    # String connects BOTTOM anchor of card i to TOP pin of card i+1 -> zero text overlap!
    d = ImageDraw.Draw(canvas)
    for i in range(len(nodes) - 1):
        sp = ease_out_cubic(prog(t, 0.20 + i * 0.24, 0.40 + i * 0.24))
        if sp <= 0.02:
            continue
        bx1, by1, bw1, bh1 = boxes[i]
        bx2, by2, bw2, _ = boxes[i + 1]
        p1 = (bx1 + bw1 // 2, by1 + bh1 - 4)
        p2 = (bx2 + bw2 // 2, by2 + 8)
        ex, ey = lerp(p1[0], p2[0], sp), lerp(p1[1], p2[1], sp)
        d.line([(p1[0] + 2, p1[1] + 4), (ex + 2, ey + 4)], fill=(0, 0, 0, 85), width=6)
        d.line([p1, (ex, ey)], fill=(*theme["string"], 255), width=5)
        draw_pin(d, p1[0], p1[1], theme["pin"])
        if sp > 0.9:
            draw_pin(d, p2[0], p2[1], theme["pin"])
            lbl = _clean(nodes[i].get("link", "")).upper()[:16]
            if lbl:
                mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
                lf = get_font("bold", 16)
                lw, lh = tsize(d, lbl, lf)
                d.rounded_rectangle((mx - lw // 2 - 14, my - 16, mx + lw // 2 + 14, my + 16), radius=8, fill=(*theme["accent"], 255))
                d.text((mx - lw // 2, my - lh // 2 - 1), lbl, font=lf, fill=(*_btn_fg(theme["accent"]), 255))

def render_money_trail(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    d.text((48, 108), _clean(data.get("badge", "FOLLOW THE MONEY")).upper()[:26], font=get_font("mono", 18), fill=(*theme["accent"], 255))
    title, tf = fit_text(d, data.get("title", "Where The Money Actually Went"), "serif", 34, 22, W - 96)
    d.text((48, 138), title, font=tf, fill=(*theme["ink"], 255))

    draw_paper_card(canvas, theme, 48, 206, W - 96, 152, radius=14, border_col=theme["accent"])
    d = ImageDraw.Draw(canvas)
    d.text((76, 226), _clean(data.get("total_label", "TOTAL FLOW TRACKED")).upper()[:30], font=get_font("mono", 17), fill=(*theme["muted"], 255))
    tt, ttf = fit_text(d, data.get("total_value", "Rs 450 Crore"), "bold", 54, 30, W - 156)
    draw_highlighted_line(canvas, 78, 266, tt, ttf, theme, ease_out_cubic(prog(t, 0.08, 0.34)))

    hops = (data.get("hops") or [
        {"stage": "01  COLLECTION", "actor": "Public / Users", "amount": "100% Inflow"},
        {"stage": "02  MIDDLEMEN", "actor": "Shell Agencies", "amount": "38% Skimmed"},
        {"stage": "03  FINAL STOP", "actor": "Offshore Accounts", "amount": "62% Siphoned"},
    ])[:3]
    for i, hop in enumerate(hops):
        hp_in = ease_out_back(prog(t, 0.20 + i * 0.20, 0.38 + i * 0.20))
        if hp_in <= 0.02:
            continue
        hy = 406 + i * 184 + int(lerp(36, 0, hp_in))
        draw_paper_card(canvas, theme, 48, hy, W - 96, 134, radius=12)
        d = ImageDraw.Draw(canvas)
        d.text((74, hy + 20), _clean(hop.get("stage", f"STAGE 0{i+1}")).upper()[:24], font=get_font("mono", 16), fill=(*theme["accent"], 255))
        act, af = fit_text(d, hop.get("actor", ""), "bold", 28, 19, 360)
        d.text((74, hy + 54), act, font=af, fill=(*theme["ink"], 255))
        amt, amf = fit_text(d, hop.get("amount", ""), "bold", 26, 18, 220)
        aw, _ = tsize(d, amt, amf)
        d.rounded_rectangle((W - 76 - aw - 24, hy + 44, W - 76, hy + 94), radius=10, fill=(*theme["accent_soft"], 255))
        d.text((W - 76 - aw - 12, hy + 54), amt, font=amf, fill=(*theme["accent"], 255))
        if i < len(hops) - 1:
            d.line([(W // 2, hy + 138), (W // 2, hy + 178)], fill=(*theme["accent"], 255), width=4)
            d.polygon([(W // 2 - 10, hy + 168), (W // 2 + 10, hy + 168), (W // 2, hy + 182)], fill=(*theme["accent"], 255))

def render_chronicle_timeline(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "How It Unfolded"), "serif", 36, 22, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 112), title, font=tf, fill=(*theme["ink"], 255))

    events = (data.get("events") or [
        {"date": "2022", "title": "The Launch", "detail": "Viral ads promised guaranteed returns"},
        {"date": "2024", "title": "First Warning", "detail": "Users reported delayed withdrawals"},
        {"date": "2026", "title": "The Leak", "detail": "Audit exposed missing reserve funds"},
        {"date": "2027", "title": "Action Taken", "detail": "Regulators froze linked accounts"},
    ])[:4]
    spine_x, top_y, gap = 114, 240, 186
    if len(events) >= 2:
        d.line([(spine_x, top_y), (spine_x, top_y + (len(events) - 1) * gap)], fill=(*theme["border"], 255), width=5)
        lit_h = int((len(events) - 1) * gap * ease_out_cubic(prog(t, 0.08, 0.80)))
        if lit_h > 4:
            d.line([(spine_x, top_y), (spine_x, top_y + lit_h)], fill=(*theme["accent"], 255), width=5)

    for i, ev in enumerate(events):
        ep = ease_out_back(prog(t, 0.06 + i * 0.16, 0.24 + i * 0.16))
        if ep <= 0.02:
            continue
        cy = top_y + i * gap
        dt = _clean(ev.get("date", f"0{i+1}"))[:8]
        df = get_font("mono", 18)
        dw, dh = tsize(d, dt, df)
        d.rounded_rectangle((spine_x - dw // 2 - 14, cy - 22, spine_x + dw // 2 + 14, cy + 22), radius=8, fill=(*theme["accent"], 255))
        d.text((spine_x - dw // 2, cy - dh // 2 - 1), dt, font=df, fill=(*_btn_fg(theme["accent"]), 255))

        cx, cw, ch = 186 + int(lerp(36, 0, ep)), W - 230, 144
        draw_paper_card(canvas, theme, cx, cy - ch // 2, cw, ch, radius=10)
        d = ImageDraw.Draw(canvas)
        et, etf = fit_text(d, ev.get("title", ""), "bold", 26, 18, cw - 40)
        d.text((cx + 22, cy - ch // 2 + 22), et, font=etf, fill=(*theme["ink"], 255))
        dlines = wrap_lines(d, ev.get("detail", ""), get_font("reg", 20), cw - 40, 2)
        for li, dl in enumerate(dlines):
            d.text((cx + 22, cy - ch // 2 + 60 + li * 28), dl, font=get_font("reg", 20, dl), fill=(*theme["muted"], 255))

def render_quote_dossier(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(44, 0, enter))
    cx, cy, cw, ch = 46, 152 + y_off, W - 92, 744
    draw_paper_card(canvas, theme, cx, cy, cw, ch, radius=14)
    d = ImageDraw.Draw(canvas)

    draw_pin(d, cx + cw // 2, cy + 12, theme["pin"])
    d.text((cx + 38, cy + 48), _clean(data.get("tag", "VERBATIM RECORD")).upper()[:26], font=get_font("mono", 18), fill=(*theme["accent"], 255))
    d.text((cx + 32, cy + 78), "\"", font=get_font("serif", 132), fill=(*theme["accent"], 120))

    quote = _clean(data.get("quote", "Every single warning sign was buried inside the terms nobody reads."))
    qf = get_font("serif", 38, quote)
    qlines = wrap_lines(d, quote, qf, cw - 76, 6)
    for i, ln in enumerate(qlines):
        lp = ease_out_cubic(prog(t, 0.14 + i * 0.08, 0.28 + i * 0.08))
        if lp <= 0.02:
            continue
        ly = cy + 206 + i * 58 + int(lerp(18, 0, lp))
        if i in (0, 1):
            draw_highlighted_line(canvas, cx + 40, ly, ln, qf, theme, ease_out_cubic(prog(t, 0.26 + i * 0.16, 0.48 + i * 0.16)))
        else:
            ImageDraw.Draw(canvas).text((cx + 40, ly), ln, font=qf, fill=(*theme["ink"], 255))

    d = ImageDraw.Draw(canvas)
    d.line([(cx + 38, cy + ch - 134), (cx + cw - 38, cy + ch - 134)], fill=(*theme["border"], 255), width=2)
    who, wf = fit_text(d, data.get("attribution", "- Official Audit Filing"), "bold", 24, 17, cw - 76)
    ctx, cf = fit_text(d, data.get("context", "Verified Public Record"), "mono", 18, 14, cw - 76)
    d.text((cx + 38, cy + ch - 108), who, font=wf, fill=(*theme["ink"], 255))
    d.text((cx + 38, cy + ch - 68), ctx, font=cf, fill=(*theme["muted"], 255))

def render_verdict_split(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Fact Check: Claim vs Proof"), "serif", 34, 22, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 108), title, font=tf, fill=(*theme["ink"], 255))

    p1 = ease_out_back(prog(t, 0.04, 0.20))
    cy1 = 178 + int(lerp(36, 0, p1))
    draw_paper_card(canvas, theme, 48, cy1, W - 96, 332, radius=14, border_col=theme["accent"])
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((74, cy1 + 24, 282, cy1 + 60), radius=8, fill=(*theme["accent_soft"], 255))
    d.text((90, cy1 + 32), _clean(data.get("claim_badge", "WHAT THEY CLAIMED")).upper()[:20], font=get_font("bold", 16), fill=(*theme["accent"], 255))

    claim_txt = _clean(data.get("claim", "100% safe, zero risk and instant payouts for every single member."))
    cf = get_font("bold", 30, claim_txt)
    clines = wrap_lines(d, claim_txt, cf, W - 152, 4)
    strike_p = ease_out_cubic(prog(t, 0.34, 0.56))
    for i, ln in enumerate(clines):
        ly = cy1 + 88 + i * 48
        d.text((74, ly), ln, font=cf, fill=(*theme["muted"], 255) if strike_p > 0.5 else (*theme["ink"], 255))
        if strike_p > 0.02:
            tw, th = tsize(d, ln, cf)
            d.line([(70, ly + th // 2 + 2), (70 + int((tw + 8) * strike_p), ly + th // 2 + 2)], fill=(*theme["accent"], 255), width=6)

    if t >= 0.44:
        draw_stamp(canvas, str(data.get("claim_stamp", "FALSE")), W - 172, cy1 + 256, theme["accent"], prog(t, 0.44, 0.58), angle=-14.0)

    p2 = ease_out_back(prog(t, 0.38, 0.54))
    if p2 > 0.02:
        cy2 = 546 + int(lerp(42, 0, p2))
        draw_paper_card(canvas, theme, 48, cy2, W - 96, 376, radius=14, border_col=theme["good"])
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((74, cy2 + 24, 304, cy2 + 60), radius=8, fill=(*theme["good_soft"], 255))
        d.text((90, cy2 + 32), _clean(data.get("proof_badge", "WHAT PROOF SHOWS")).upper()[:20], font=get_font("bold", 16), fill=(*theme["good"], 255))

        proofs = (data.get("proof_points") or [
            "Terms had a hidden lock-in clause",
            "Over 70% users never got full refunds",
            "Real numbers were 5x lower than ads",
        ])[:3]
        for i, pt in enumerate(proofs):
            pp = ease_out_cubic(prog(t, 0.50 + i * 0.10, 0.64 + i * 0.10))
            if pp <= 0.02:
                continue
            py = cy2 + 86 + i * 88 + int(lerp(16, 0, pp))
            d.rounded_rectangle((74, py, W - 74, py + 72), radius=10, fill=(*theme["paper_sub"], 255))
            d.ellipse((90, py + 20, 122, py + 52), fill=(*theme["good"], 255))
            draw_check(d, 106, py + 36, s=11, col=(255, 255, 255), w=3)
            plines = wrap_lines(d, pt, get_font("bold", 22), W - 220, 2)
            for li, pl in enumerate(plines):
                d.text((138, py + 12 + li * 26), pl, font=get_font("bold", 22, pl), fill=(*theme["ink"], 255))

def render_case_verdict_cta(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(46, 0, enter))
    cx, cy, cw, ch = 48, 152 + y_off, W - 96, 754
    draw_paper_card(canvas, theme, cx, cy, cw, ch, radius=16, border_col=theme["accent"])
    d = ImageDraw.Draw(canvas)

    draw_pin(d, cx + cw // 2, cy + 12, theme["pin"])
    d.text((cx + 36, cy + 48), "FINAL VERDICT  //  TAKEAWAY", font=get_font("mono", 18), fill=(*theme["accent"], 255))
    d.line([(cx + 36, cy + 80), (cx + cw - 36, cy + 80)], fill=(*theme["border"], 255), width=2)

    verdict = _clean(data.get("verdict", "Always verify the fine print before trusting viral hype."))
    vf = get_font("serif", 38, verdict)
    vlines = wrap_lines(d, verdict, vf, cw - 72, 4)
    for i, ln in enumerate(vlines):
        ly = cy + 114 + i * 56
        if i == 0:
            draw_highlighted_line(canvas, cx + 36, ly, ln, vf, theme, ease_out_cubic(prog(t, 0.14, 0.36)))
        else:
            ImageDraw.Draw(canvas).text((cx + 36, ly), ln, font=vf, fill=(*theme["ink"], 255))

    d = ImageDraw.Draw(canvas)
    by = cy + 460
    d.rounded_rectangle((cx + 34, by, cx + cw - 34, by + 236), radius=14, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
    handle, hf = fit_text(d, data.get("handle", "@TechWadh"), "bold", 30, 20, cw - 140)
    d.text((cx + 60, by + 28), handle, font=hf, fill=(*theme["ink"], 255))
    sub, sf = fit_text(d, data.get("cta_sub", "Follow for real tech & scam breakdowns"), "reg", 21, 16, cw - 140)
    d.text((cx + 60, by + 72), sub, font=sf, fill=(*theme["muted"], 255))

    kw = _clean(data.get("keyword", "REPORT")).upper()[:16]
    d.rounded_rectangle((cx + 60, by + 128, cx + cw - 60, by + 202), radius=12, fill=(*theme["accent"], 255))
    ct, ctf = fit_text(d, f"COMMENT '{kw}' FOR FULL SOURCES", "bold", 23, 16, cw - 150)
    ctw, cth = tsize(d, ct, ctf)
    d.text((cx + cw // 2 - ctw // 2, by + 165 - cth // 2 - 2), ct, font=ctf, fill=(*_btn_fg(theme["accent"]), 255))

    if t >= 0.42:
        draw_stamp(canvas, str(data.get("stamp", "CASE CLOSED")), cx + cw - 170, cy + 390, theme["accent"], prog(t, 0.42, 0.58), angle=-11.0)

DOC_RENDERERS = {
    # 6 New Structural Documentary Engines
    "suspect_dossier": render_suspect_dossier,
    "bar_evidence": render_bar_evidence,
    "headline_stack": render_headline_stack,
    "leak_chat_log": render_leak_chat_log,
    "bento_dossier": render_bento_dossier,
    "split_expose": render_split_expose,
    # 8 Core Documentary Engines
    "evidence_cutout": render_evidence_cutout,
    "redaction_reveal": render_redaction_reveal,
    "connection_web": render_connection_web,
    "money_trail": render_money_trail,
    "chronicle_timeline": render_chronicle_timeline,
    "quote_dossier": render_quote_dossier,
    "verdict_split": render_verdict_split,
    "case_verdict_cta": render_case_verdict_cta,
}

DOC_SFX_EVENTS = {
    "suspect_dossier": [(0.22, "pin"), (0.38, "pin"), (0.72, "stamp")],
    "bar_evidence": [(0.12, "pin"), (0.32, "pin"), (0.52, "marker")],
    "headline_stack": [(0.08, "paper"), (0.32, "paper"), (0.56, "paper"), (0.74, "marker")],
    "leak_chat_log": [(0.08, "pin"), (0.27, "pin"), (0.46, "pin"), (0.65, "marker")],
    "bento_dossier": [(0.06, "pin"), (0.22, "pin"), (0.38, "pin"), (0.54, "pin")],
    "split_expose": [(0.06, "stamp"), (0.26, "pin"), (0.42, "pin")],
    "evidence_cutout": [(0.14, "marker"), (0.66, "stamp")],
    "redaction_reveal": [(0.18, "paper"), (0.40, "paper"), (0.62, "paper"), (0.78, "stamp")],
    "connection_web": [(0.08, "pin"), (0.30, "pin"), (0.52, "pin")],
    "money_trail": [(0.10, "marker"), (0.24, "pin"), (0.44, "pin"), (0.64, "pin")],
    "chronicle_timeline": [(0.10, "pin"), (0.26, "pin"), (0.42, "pin"), (0.58, "pin")],
    "quote_dossier": [(0.28, "marker")],
    "verdict_split": [(0.36, "marker"), (0.44, "stamp")],
    "case_verdict_cta": [(0.16, "marker"), (0.42, "stamp")],
}

# ---------------------------------------------------------------------------
# 5 Multi-Style Documentary Transitions
# ---------------------------------------------------------------------------

def apply_doc_transition(prev_img: Image.Image, curr_img: Image.Image, p: float, kind: str) -> Image.Image:
    p = ease_out_cubic(clamp(p))
    if kind == "hard_cut":
        return curr_img
    if kind == "crossfade":
        return Image.blend(prev_img, curr_img, p)
    if kind == "dossier_flip_up":
        out = Image.new("RGBA", (W, H))
        dy = int(H * p)
        out.paste(prev_img, (0, -dy))
        out.paste(curr_img, (0, H - dy))
        return out
    if kind == "zoom_focus":
        sc = lerp(1.08, 1.0, p)
        nw, nh = int(W * sc), int(H * sc)
        z = curr_img.resize((nw, nh), Image.BILINEAR)
        crop = z.crop(((nw - W) // 2, (nh - H) // 2, (nw + W) // 2, (nh + H) // 2))
        return Image.blend(prev_img, crop, p)
    # Default: paper_slide_left
    out = Image.new("RGBA", (W, H))
    dx = int(W * p)
    out.paste(prev_img, (-dx, 0))
    out.paste(curr_img, (W - dx, 0))
    return out

# ---------------------------------------------------------------------------
# Procedural Documentary SFX Synthesizer
# ---------------------------------------------------------------------------

def synthesize_doc_sfx(out_wav: Path, total_dur: float, events: list[tuple[float, str]]) -> None:
    sr = 44100
    n = max(1, int(total_dur * sr))
    buf = [0.0] * n
    rng = random.Random(42)

    for ts, kind in events:
        st = max(0, int(ts * sr))
        if kind == "stamp":
            L = int(0.14 * sr)
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    t = i / sr
                    env = math.exp(-t * 28.0)
                    f = lerp(115.0, 42.0, clamp(t / 0.08))
                    smack = (rng.uniform(-1, 1) * math.exp(-t * 140.0)) * 0.25
                    val = 0.42 * env * math.sin(2 * math.pi * f * t) + smack
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + val))
        elif kind == "marker":
            L = int(0.22 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi)
                    prev = prev * 0.72 + rng.uniform(-1, 1) * 0.28
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.14 * env * prev))
        elif kind == "paper":
            L = int(0.16 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi) ** 1.5
                    prev = prev * 0.55 + rng.uniform(-1, 1) * 0.45
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.15 * env * prev))
        else:
            L = int(0.045 * sr)
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    t = i / sr
                    val = 0.24 * math.exp(-t * 110.0) * math.sin(2 * math.pi * 820 * t)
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
# Audio Helpers
# ---------------------------------------------------------------------------

def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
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
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(apath),
                 "-af", f"apad=whole_dur={target_dur:.4f},atrim=0:{target_dur:.4f}",
                 "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(part)],
                check=True,
            )
        else:
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                 "-i", "anullsrc=r=44100:cl=mono", "-t", f"{target_dur:.4f}", "-c:a", "pcm_s16le", str(part)],
                check=True,
            )
        parts.append(part)
    ct = tmp_dir / "vo_concat.txt"
    ct.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(ct), "-c:a", "pcm_s16le", str(out_wav)],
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
        raise ValueError("No scenes provided in Documentary Studio spec")

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    handle = str(spec.get("handle", "")).strip()
    case_id = str(spec.get("case_id", "")).strip() or f"{abs(hash(spec.get('title', 'DOC'))) % 900 + 100}"

    theme = doc_themes.pick_doc_theme(
        family=str(spec.get("doc_family", "")),
        explicit=spec.get("doc_theme"),
        recent=recent_themes,
        seed=f"{spec.get('title', '')} {scenes[0].get('caption', '')}",
    )
    trans_kind = str(spec.get("transition") or theme["transition"])

    plan = []
    cur_t = 0.0
    sfx_events: list[tuple[float, str]] = []
    audio_entries: list[tuple[Path | None, float]] = []

    for idx, sc in enumerate(scenes):
        stype = str(sc.get("type", "evidence_cutout"))
        if stype not in DOC_RENDERERS:
            stype = "evidence_cutout"
        apath = scene_audios[idx] if (scene_audios and idx < len(scene_audios)) else None
        dur = max(2.0, probe_duration(apath) + 0.22) if apath is not None else max(2.0, float(sc.get("duration", 4.2)))
        n_frames = max(12, int(round(dur * FPS)))
        actual_dur = n_frames / FPS
        if idx > 0:
            sfx_events.append((cur_t - 0.05, "paper"))
        for nt, sk in DOC_SFX_EVENTS.get(stype, []):
            sfx_events.append((cur_t + nt * actual_dur, sk))
        plan.append((idx, stype, sc, n_frames, actual_dur))
        audio_entries.append((apath, actual_dur))
        cur_t += actual_dur

    total_dur = cur_t
    total_frames = sum(p[3] for p in plan)
    rw, rh = (540, 960) if preview else (OUT_W, OUT_H)

    with tempfile.TemporaryDirectory(prefix="doc_studio_") as tmpdir:
        tmp = Path(tmpdir)
        sfx_wav = tmp / "doc_sfx.wav"
        synthesize_doc_sfx(sfx_wav, total_dur, sfx_events)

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
                "[1:a]volume=0.80[sfx];[2:a]volume=1.05[vo];[3:a]volume=0.10[bgm];[vo][sfx][bgm]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        elif has_voice:
            cmd += ["-i", str(vo_wav)]
            cmd += [
                "-filter_complex",
                "[1:a]volume=0.80[sfx];[2:a]volume=1.05[vo];[vo][sfx]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        else:
            cmd += ["-map", "0:v", "-map", "1:a"]

        cmd += [
            "-vf", f"scale={rw}:{rh}:flags=lanczos",
            "-c:v", "libx264", "-preset", "ultrafast" if preview else "veryfast",
            "-threads", "2", "-crf", "23" if preview else "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-t", f"{total_dur:.4f}", "-movflags", "+faststart",
            str(out_mp4),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        cover_saved = False
        global_frame = 0
        prev_ui: Image.Image | None = None

        try:
            for idx, stype, sc, n_frames, _ in plan:
                if progress_file is not None:
                    atomic_write(progress_file, {"scene": idx + 1, "of": len(plan), "type": stype, "theme": theme["id"]})
                renderer = DOC_RENDERERS[stype]
                caption = str(sc.get("caption", ""))
                data = sc.get("data", {})
                last_ui_this: Image.Image | None = None

                for fi in range(n_frames):
                    t_norm = fi / max(1, n_frames - 1)
                    overall_p = global_frame / max(1, total_frames - 1)
                    board = make_doc_bg(theme)
                    renderer(board, theme, data, t_norm, global_frame)
                    last_ui_this = board

                    if prev_ui is not None and fi < TRANS_FRAMES:
                        composed = apply_doc_transition(prev_ui, board, (fi + 1) / (TRANS_FRAMES + 1), trans_kind)
                    else:
                        composed = board.copy()

                    draw_doc_hud(composed, theme, overall_p, idx, len(plan), case_id, handle, global_frame)
                    if caption:
                        draw_doc_captions(composed, theme, caption, t_norm)
                    rgb = composed.convert("RGB")

                    if cover_jpg and not cover_saved and idx == 0 and fi == int(n_frames * 0.72):
                        rgb.resize((OUT_W, OUT_H), LANCZOS).save(cover_jpg, quality=92)
                        cover_saved = True

                    proc.stdin.write(rgb.tobytes())
                    global_frame += 1

                prev_ui = last_ui_this
        finally:
            proc.stdin.close()

        if proc.wait() != 0:
            raise RuntimeError("FFmpeg render failed in doc_studio")

    return {
        "version": VERSION,
        "theme_id": theme["id"],
        "family": theme["family"],
        "placement": theme["placement"],
        "hud_style": theme["hud_style"],
        "caption_style": theme["caption_style"],
        "transition": trans_kind,
        "total_themes": len(doc_themes.DOC_THEMES),
        "total_engines": len(DOC_RENDERERS),
        "output": str(out_mp4),
        "duration": round(total_dur, 2),
        "frames": global_frame,
        "scenes": len(plan),
        "resolution": f"{rw}x{rh}",
        "fps": FPS,
        "has_voice": has_voice,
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
    title = str(plan_obj.get("title_en", "Investigative Report"))
    lines = "\n".join(str(s.get("caption_roman") or s.get("line", "")) for s in plan_obj.get("scenes", []))
    (job_dir / "caption.txt").write_text(f"{title}\n\n{lines}\n", encoding="utf-8")

def run_inforeel_job(job_dir: Path, preview: bool = False) -> None:
    job_dir = job_dir.resolve()
    status_file = job_dir / ("motion_preview.status" if preview else "render.status")
    progress_file = job_dir / ("doc_studio_preview_progress.json" if preview else "doc_studio_progress.json")
    lock_path = Path(tempfile.gettempdir()) / f"docstudio_{job_dir.name}.lock"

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
            hist_file = assets_dir / "doc_studio_history.json"
            hist = read_json(hist_file, [])
            recent = [h.get("theme_id") for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]

            default_cycle = [
                "split_expose", "evidence_cutout", "headline_stack", "suspect_dossier",
                "bar_evidence", "redaction_reveal", "connection_web", "leak_chat_log",
                "bento_dossier", "money_trail", "verdict_split", "case_verdict_cta",
            ]
            spec_scenes = []
            scene_audios: list[Path | None] = []
            for i, sc in enumerate(plan_obj["scenes"]):
                doc = sc.get("doc") if isinstance(sc.get("doc"), dict) else (sc.get("ui") if isinstance(sc.get("ui"), dict) else {})
                stype = str(doc.get("type") or "").strip()
                if stype not in DOC_RENDERERS:
                    stype = "case_verdict_cta" if i == len(plan_obj["scenes"]) - 1 else default_cycle[i % len(default_cycle)]
                data = doc.get("data") if isinstance(doc.get("data"), dict) else {}
                caption = str(sc.get("caption_roman") or sc.get("caption_en") or sc.get("line") or "").strip()
                spec_scenes.append({"type": stype, "duration": 4.2, "caption": caption, "data": data})
                scene_audios.append(find_scene_audio(job_dir, i + 1))

            spec = {
                "title": str(plan_obj.get("title_en", "")),
                "doc_family": str(plan_obj.get("doc_family", "")),
                "doc_theme": plan_obj.get("doc_theme"),
                "case_id": str(plan_obj.get("case_id", "")),
                "handle": handle,
                "scenes": spec_scenes,
            }
            out_mp4 = job_dir / ("doc_studio_preview.mp4" if preview else "final.mp4")
            cover_jpg = None if preview else (job_dir / "cover.jpg")

            bgm = None
            if not preview:
                for name in ("bgm_tense.mp3", "bgm_breaking.mp3", "bgm_calm.mp3", "bgm.mp3"):
                    cand = assets_dir / name
                    if cand.is_file() and cand.stat().st_size > 2000:
                        bgm = cand
                        break

            info = render_project(
                spec, out_mp4, cover_jpg=cover_jpg, preview=preview,
                progress_file=progress_file, scene_audios=scene_audios,
                bgm_path=bgm, recent_themes=recent,
            )
            if not preview:
                write_social_files(job_dir, plan_obj)
                atomic_write(job_dir / "doc_studio_layout.json", info)
                hist = [h for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]
                hist.append({"job": job_dir.name, "theme_id": info["theme_id"], "family": info["family"]})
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
        print(f"{VERSION} pillow themes={len(doc_themes.DOC_THEMES)} engines={len(DOC_RENDERERS)}")
        return
    if len(sys.argv) < 3:
        print("Usage: python doc_studio.py --job <job_dir> [--preview]")
        sys.exit(1)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    info = render_project(spec, Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
    print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
