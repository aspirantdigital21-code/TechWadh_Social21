#!/usr/bin/env python3
"""Documentary / Evidence Board Studio 1.0 (Vox / Nitish Rajput Investigative Engine).

100% phone-native Pillow + FFmpeg renderer built specifically for investigative
case studies, scams, exposed breakdowns, finance dossiers, and tech journalism:
- 6 Curated Documentary Visual Worlds with anti-repeat history ledger:
    kraft_paper, dark_warroom, archive_sepia, newsroom_ivory, cyber_dossier, noir_crime
- Procedural film grain + warm lamp vignette + graph/corkboard texture (cached once)
- 8 Specialized Documentary Scene Engines:
    1. evidence_cutout     (tilted newspaper clipping + red pin + yellow highlighter + stamp)
    2. redaction_reveal    (declassified dossier where black censorship bars peel away)
    3. connection_web      (corkboard pinned cards + animated taut red evidence string)
    4. money_trail         (investigative financial flow ledger + live amount counter)
    5. chronicle_timeline  (case-file dated evidence timeline with red ink connector)
    6. quote_dossier       (whistleblower / court filing pull-quote + animated marker)
    7. verdict_split       (THE CLAIM vs THE PROOF with animated red strikethrough)
    8. case_verdict_cta    (stamped CASE CLOSED dossier + creator handle + DM CTA)
- Procedural Documentary SFX: rubber stamp thud, paper slide whoosh, highlighter swipe, pin click
- Zero caption ghosting (Roman Hinglish subtitles drawn AFTER scene transition)
- Full InfoReel --job mode synced to per-scene TTS audio + optional tense/calm BGM ducking
"""

from __future__ import annotations

import fcntl
import hashlib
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

VERSION = "1.0.0"
W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
TRANS_FRAMES = 6
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

# ---------------------------------------------------------------------------
# 6 Curated Documentary Visual Worlds
# ---------------------------------------------------------------------------

DOC_THEMES: dict[str, dict[str, Any]] = {
    "kraft_paper": {
        "id": "kraft_paper", "mode": "light", "texture": "graph_paper",
        "bg": (240, 232, 214), "grid": (205, 192, 168, 115), "vig": (42, 30, 18, 95),
        "paper": (255, 252, 245), "paper_sub": (245, 239, 226), "border": (196, 182, 158),
        "ink": (22, 19, 16), "muted": (96, 86, 74), "light_ink": (146, 136, 122),
        "accent": (214, 34, 34), "accent_soft": (254, 226, 226),
        "hl": (253, 224, 71), "good": (21, 128, 61), "good_soft": (220, 252, 231),
        "string": (214, 34, 34), "pin": (220, 38, 38),
    },
    "dark_warroom": {
        "id": "dark_warroom", "mode": "dark", "texture": "cork_grid",
        "bg": (20, 22, 28), "grid": (255, 255, 255, 20), "vig": (0, 0, 0, 140),
        "paper": (32, 36, 46), "paper_sub": (42, 47, 60), "border": (74, 82, 102),
        "ink": (248, 247, 242), "muted": (176, 182, 196), "light_ink": (122, 128, 144),
        "accent": (248, 113, 113), "accent_soft": (127, 29, 29),
        "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
        "string": (239, 68, 68), "pin": (248, 113, 113),
    },
    "archive_sepia": {
        "id": "archive_sepia", "mode": "light", "texture": "dossier_lines",
        "bg": (228, 216, 194), "grid": (182, 166, 138, 110), "vig": (54, 38, 18, 115),
        "paper": (250, 244, 230), "paper_sub": (238, 228, 208), "border": (180, 164, 136),
        "ink": (32, 24, 16), "muted": (106, 90, 70), "light_ink": (150, 134, 114),
        "accent": (185, 28, 28), "accent_soft": (254, 226, 226),
        "hl": (252, 211, 77), "good": (15, 118, 110), "good_soft": (204, 251, 241),
        "string": (185, 28, 28), "pin": (194, 65, 12),
    },
    "newsroom_ivory": {
        "id": "newsroom_ivory", "mode": "light", "texture": "dot_press",
        "bg": (247, 246, 242), "grid": (148, 163, 184, 52), "vig": (30, 41, 59, 65),
        "paper": (255, 255, 255), "paper_sub": (242, 244, 248), "border": (203, 213, 225),
        "ink": (15, 23, 42), "muted": (82, 94, 112), "light_ink": (142, 154, 172),
        "accent": (37, 99, 235), "accent_soft": (219, 234, 254),
        "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
        "string": (37, 99, 235), "pin": (220, 38, 38),
    },
    "cyber_dossier": {
        "id": "cyber_dossier", "mode": "dark", "texture": "scanlines",
        "bg": (12, 18, 26), "grid": (56, 189, 248, 22), "vig": (0, 0, 0, 135),
        "paper": (20, 30, 44), "paper_sub": (28, 41, 58), "border": (56, 82, 112),
        "ink": (240, 249, 255), "muted": (148, 182, 208), "light_ink": (98, 132, 158),
        "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
        "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
        "string": (245, 158, 11), "pin": (245, 158, 11),
    },
    "noir_crime": {
        "id": "noir_crime", "mode": "dark", "texture": "cork_grid",
        "bg": (14, 12, 15), "grid": (239, 68, 68, 22), "vig": (0, 0, 0, 155),
        "paper": (26, 23, 28), "paper_sub": (36, 32, 40), "border": (78, 64, 76),
        "ink": (252, 248, 248), "muted": (186, 174, 178), "light_ink": (132, 120, 126),
        "accent": (239, 68, 68), "accent_soft": (127, 29, 29),
        "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
        "string": (239, 68, 68), "pin": (239, 68, 68),
    },
}

THEME_IDS = list(DOC_THEMES.keys())

def pick_doc_theme(explicit: str | None = None, recent: list[str] | None = None, seed: str = "") -> dict[str, Any]:
    if explicit and explicit in DOC_THEMES:
        return DOC_THEMES[explicit]
    used = set((recent or [])[-4:])
    pool = [tid for tid in THEME_IDS if tid not in used] or THEME_IDS
    h = int(hashlib.sha256(f"{seed}|{len(used)}".encode("utf-8", "ignore")).hexdigest(), 16)
    return DOC_THEMES[pool[h % len(pool)]]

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
# Validated Font Loader (Bold, Reg, Serif, Mono, Devanagari)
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
        d.line([(86, 0), (86, H)], fill=(214, 34, 34, 52), width=2)
    elif tex == "dot_press":
        for gx in range(24, W, 32):
            for gy in range(24, H, 32):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=gc)
    elif tex == "scanlines":
        for gy in range(0, H, 6):
            d.line([(0, gy), (W, gy)], fill=gc, width=1)

    # Fast deterministic film grain tile (120x120 tiled across canvas -> <20ms)
    rng = random.Random(tid)
    tile = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    px = tile.load()
    for y in range(120):
        for x in range(120):
            v = rng.randint(0, 255)
            a = rng.randint(4, 16)
            px[x, y] = (v, v, v, a)
    grain = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for gy in range(0, H, 120):
        for gx in range(0, W, 120):
            grain.paste(tile, (gx, gy))
    bg = Image.alpha_composite(bg, grain)

    # Warm overhead desk-lamp vignette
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
# Reusable Documentary Props (3D Pin, Rubber Stamp, Tape, Check/Cross)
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

def draw_doc_hud(canvas: Image.Image, theme: dict[str, Any], overall_p: float, idx: int, total: int, case_id: str, handle: str) -> None:
    d = ImageDraw.Draw(canvas)
    mf = get_font("mono", 17)
    d.text((44, 34), f"FILE #{case_id}  |  EXHIBIT {idx + 1:02d}/{total:02d}", font=mf, fill=(*theme["accent"], 255))
    if handle:
        h = _clean(handle)
        tw, _ = tsize(d, h, mf)
        d.text((W - 44 - tw, 34), h, font=mf, fill=(*theme["muted"], 220))
    d.line([(44, 66), (W - 44, 66)], fill=(*theme["border"], 220), width=2)
    pw = int((W - 88) * clamp(overall_p))
    if pw > 4:
        d.line([(44, 66), (44 + pw, 66)], fill=(*theme["accent"], 255), width=4)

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

    # Documentary subtitle strip (dark ink card with yellow active word highlight)
    max_lw = max(tsize(d, " ".join(ln), f)[0] for ln in lines)
    bx0, by0 = (W - max_lw) // 2 - 26, base_y - 14
    bx1, by1 = (W + max_lw) // 2 + 26, base_y + len(lines) * line_h + 6
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((bx0, by0, bx1, by1), radius=16, fill=(14, 15, 19, 232), outline=(*theme["hl"], 160), width=2)
    canvas.alpha_composite(ov)
    d = ImageDraw.Draw(canvas)

    for li, ln in enumerate(lines):
        lw, _ = tsize(d, " ".join(ln), f)
        cx = (W - lw) // 2
        cy = base_y + li * line_h
        for wi, word in enumerate(ln):
            is_act = (offsets[li] + wi) == active_in
            col = theme["hl"] if is_act else (248, 250, 252)
            d.text((cx, cy), word, font=f, fill=(*col, 255))
            ww, _ = tsize(d, word + " ", f)
            cx += ww

# ---------------------------------------------------------------------------
# 8 SPECIALIZED DOCUMENTARY SCENE ENGINES
# ---------------------------------------------------------------------------

def render_evidence_cutout(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Tilted newspaper/article clipping pinned to board + yellow highlighter + red circle + stamp."""
    cw, ch = 610, 620
    card = Image.new("RGBA", (cw + 40, ch + 40), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((28, 32, cw + 22, ch + 22), radius=8, fill=(0, 0, 0, 72))
    cd.rounded_rectangle((18, 20, cw + 12, ch + 12), radius=6, fill=(*theme["paper"], 255), outline=(*theme["border"], 255), width=2)

    source = _clean(data.get("source", "INVESTIGATIVE REPORT  |  EXHIBIT A")).upper()[:40]
    cd.text((46, 46), source, font=get_font("mono", 17), fill=(*theme["accent"], 255))
    cd.line([(46, 76), (cw - 16, 76)], fill=(*theme["ink"], 255), width=3)

    # Headline with 2-line animated yellow highlighter sweep
    hl_text = _clean(data.get("headline", "THE HIDDEN TRUTH BEHIND THE SCAM"))
    hf = get_font("serif", 40, hl_text)
    hlines = wrap_lines(cd, hl_text, hf, cw - 72, 2)
    for i, ln in enumerate(hlines):
        tw, th = tsize(cd, ln, hf)
        hp = ease_out_cubic(prog(t, 0.12 + i * 0.18, 0.36 + i * 0.18))
        ly = 104 + i * 58
        if hp > 0.02:
            hl_col = (*theme["hl"], 215 if theme["mode"] == "light" else 235)
            cd.rectangle((42, ly + 4, 42 + int((tw + 14) * hp), ly + th + 10), fill=hl_col)
        text_col = (18, 16, 14) if (hp > 0.3 and theme["mode"] == "dark") else theme["ink"]
        cd.text((48, ly), ln, font=hf, fill=(*text_col, 255))

    # Body snippet
    body = _clean(data.get("body", "Leaked records show a massive gap between public claims and actual numbers."))
    bf = get_font("reg", 24, body)
    blines = wrap_lines(cd, body, bf, cw - 72, 4)
    for i, ln in enumerate(blines):
        cd.text((48, 250 + i * 38), ln, font=bf, fill=(*theme["muted"], 255))

    # Highlighted Key Stat Box circled in animated red ink
    key_fig = _clean(data.get("key_figure", "Rs 1,200 Cr"))[:22]
    key_lbl = _clean(data.get("key_label", "UNACCOUNTED IMPACT"))[:30]
    cd.rounded_rectangle((46, 426, cw - 20, 540), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
    cd.text((68, 444), key_lbl.upper(), font=get_font("mono", 16), fill=(*theme["muted"], 255))
    kf_txt, kf_f = fit_text(cd, key_fig, "bold", 42, 24, cw - 110)
    cd.text((68, 474), kf_txt, font=kf_f, fill=(*theme["accent"], 255))

    cir_p = prog(t, 0.46, 0.68)
    if cir_p > 0.02:
        cd.arc((54, 466, 360, 536), start=0, end=int(360 * cir_p), fill=(*theme["accent"], 255), width=5)

    draw_pin(cd, cw // 2 + 15, 22, theme["pin"])

    ent = ease_out_cubic(prog(t, 0.0, 0.20))
    rot = card.rotate(lerp(-4.5, -1.5, ent), resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(rot, ((W - rot.width) // 2, 136 + int(lerp(56, 0, ent))))

    # Bottom Investigator Margin Note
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

    # Slamming Rubber Stamp
    stamp_txt = _clean(data.get("stamp", "EXPOSED"))
    if stamp_txt and t >= 0.66:
        draw_stamp(canvas, stamp_txt, W - 195, 730, theme["accent"], prog(t, 0.66, 0.80), angle=-12.0)

def render_redaction_reveal(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Declassified top-secret file where black censorship bars physically peel away."""
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(48, 0, enter))
    cx, cy, cw, ch = 46, 126 + y_off, W - 92, 828
    draw_paper_card(canvas, theme, cx, cy, cw, ch, radius=10)
    d = ImageDraw.Draw(canvas)

    # Top secret header bar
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
        lbl = _clean(item.get("label", f"FACT 0{i+1}")).upper()[:24]
        sec = _clean(item.get("secret", ""))
        d.text((cx + 28, ry), lbl, font=get_font("mono", 17), fill=(*theme["muted"], 255))

        box_y = ry + 30
        box_h = 114
        d.rounded_rectangle((cx + 28, box_y, cx + cw - 28, box_y + box_h), radius=10, fill=(*theme["paper_sub"], 255), outline=(*theme["border"], 255), width=2)
        slines = wrap_lines(d, sec, get_font("bold", 25), cw - 92, 2)
        for li, sl in enumerate(slines):
            d.text((cx + 46, box_y + 22 + li * 36), sl, font=get_font("bold", 25, sl), fill=(*theme["ink"], 255))

        # Black redaction bar slides right & peels away to reveal the secret!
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
    """Investigation corkboard with 3 pinned evidence cards connected by animated red string."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Connecting The Dots"), "serif", 36, 24, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 108), title, font=tf, fill=(*theme["ink"], 255))

    nodes = data.get("nodes") or [
        {"tag": "SOURCE", "title": "Viral Promise", "detail": "Claims 10X overnight results", "link": "LEADS TO"},
        {"tag": "MECHANISM", "title": "Hidden Trap", "detail": "Auto-renewing paywall inside", "link": "FUNDS"},
        {"tag": "IMPACT", "title": "Real Loser", "detail": "Everyday users lose money", "link": ""},
    ]
    nodes = nodes[:3]
    # Staggered organic corkboard positions
    boxes = [
        (54, 184, 460, 198),
        (206, 444, 460, 198),
        (74, 712, 540, 210),
    ]
    pins = [(bx + bw // 2, by + 10) for (bx, by, bw, bh) in boxes]

    # Draw cards first
    for i, (bx, by, bw, bh) in enumerate(boxes[: len(nodes)]):
        np = ease_out_back(prog(t, 0.05 + i * 0.22, 0.22 + i * 0.22))
        if np <= 0.02:
            continue
        nd = nodes[i]
        ny = by + int(lerp(36, 0, np))
        draw_paper_card(canvas, theme, bx, ny, bw, bh, radius=10, border_col=theme["accent"] if i == len(nodes) - 1 else theme["border"])
        d = ImageDraw.Draw(canvas)
        tag = _clean(nd.get("tag", f"NODE {i+1}")).upper()[:18]
        d.text((bx + 24, ny + 26), tag, font=get_font("mono", 16), fill=(*theme["accent"], 255))
        nt, ntf = fit_text(d, nd.get("title", ""), "bold", 28, 19, bw - 48)
        d.text((bx + 24, ny + 56), nt, font=ntf, fill=(*theme["ink"], 255))
        dlines = wrap_lines(d, nd.get("detail", ""), get_font("reg", 21), bw - 48, 2)
        for li, dl in enumerate(dlines):
            d.text((bx + 24, ny + 100 + li * 30), dl, font=get_font("reg", 21, dl), fill=(*theme["muted"], 255))
        draw_pin(d, pins[i][0], ny + 10, theme["pin"])

    # Draw animated taut red evidence strings ON TOP of cards between pins
    d = ImageDraw.Draw(canvas)
    for i in range(len(nodes) - 1):
        sp = ease_out_cubic(prog(t, 0.20 + i * 0.24, 0.40 + i * 0.24))
        if sp <= 0.02:
            continue
        p1, p2 = pins[i], pins[i + 1]
        ex, ey = lerp(p1[0], p2[0], sp), lerp(p1[1], p2[1], sp)
        d.line([(p1[0] + 3, p1[1] + 5), (ex + 3, ey + 5)], fill=(0, 0, 0, 85), width=6)
        d.line([p1, (ex, ey)], fill=(*theme["string"], 255), width=5)
        draw_pin(d, p1[0], p1[1], theme["pin"])
        if sp > 0.9:
            draw_pin(d, p2[0], p2[1], theme["pin"])
            # Relationship tag pill at midpoint
            lbl = _clean(nodes[i].get("link", "")).upper()[:16]
            if lbl:
                mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
                lf = get_font("bold", 16)
                lw, lh = tsize(d, lbl, lf)
                d.rounded_rectangle((mx - lw // 2 - 14, my - 16, mx + lw // 2 + 14, my + 16), radius=8, fill=(*theme["accent"], 255))
                d.text((mx - lw // 2, my - lh // 2 - 1), lbl, font=lf, fill=(255, 255, 255, 255))

def render_money_trail(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Investigative financial trail ledger with animated flow & total impact counter."""
    d = ImageDraw.Draw(canvas)
    badge = _clean(data.get("badge", "FOLLOW THE MONEY")).upper()[:26]
    d.text((48, 108), badge, font=get_font("mono", 18), fill=(*theme["accent"], 255))
    title, tf = fit_text(d, data.get("title", "Where The Money Actually Went"), "serif", 34, 22, W - 96)
    d.text((48, 138), title, font=tf, fill=(*theme["ink"], 255))

    # Top giant animated ledger total
    draw_paper_card(canvas, theme, 48, 206, W - 96, 152, radius=14, border_col=theme["accent"])
    d = ImageDraw.Draw(canvas)
    d.text((76, 226), _clean(data.get("total_label", "TOTAL FLOW TRACKED")).upper()[:30], font=get_font("mono", 17), fill=(*theme["muted"], 255))
    total_disp = _clean(data.get("total_value", "Rs 450 Crore"))[:20]
    tt, ttf = fit_text(d, total_disp, "bold", 56, 32, W - 156)
    # Animated highlighter sweep behind figure
    hp = ease_out_cubic(prog(t, 0.08, 0.34))
    tw, th = tsize(d, tt, ttf)
    if hp > 0.02:
        d.rectangle((72, 266, 72 + int((tw + 16) * hp), 266 + th + 10), fill=(*theme["hl"], 215))
    tcol = (18, 16, 14) if (hp > 0.3 and theme["mode"] == "dark") else theme["ink"]
    d.text((78, 264), tt, font=ttf, fill=(*tcol, 255))

    hops = data.get("hops") or [
        {"stage": "01  COLLECTION", "actor": "Public / Users", "amount": "100% Inflow"},
        {"stage": "02  MIDDLEMEN", "actor": "Shell Agencies", "amount": "38% Skimmed"},
        {"stage": "03  FINAL STOP", "actor": "Offshore Accounts", "amount": "62% Siphoned"},
    ]
    for i, hop in enumerate(hops[:3]):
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

        if i < min(3, len(hops)) - 1:
            d.line([(W // 2, hy + 138), (W // 2, hy + 178)], fill=(*theme["accent"], 255), width=4)
            d.polygon([(W // 2 - 10, hy + 168), (W // 2 + 10, hy + 168), (W // 2, hy + 182)], fill=(*theme["accent"], 255))

def render_chronicle_timeline(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Case-file chronological evidence timeline with red ink spine & pinned slips."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "How It Unfolded"), "serif", 36, 22, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 112), title, font=tf, fill=(*theme["ink"], 255))

    events = data.get("events") or [
        {"date": "2022", "title": "The Launch", "detail": "Viral ads promised guaranteed returns"},
        {"date": "2024", "title": "First Warning", "detail": "Users reported delayed withdrawals"},
        {"date": "2026", "title": "The Leak", "detail": "Audit exposed missing reserve funds"},
        {"date": "2027", "title": "Action Taken", "detail": "Regulators froze linked accounts"},
    ]
    events = events[:4]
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
        # Date tag pill on the spine
        dt = _clean(ev.get("date", f"0{i+1}"))[:8]
        df = get_font("mono", 18)
        dw, dh = tsize(d, dt, df)
        d.rounded_rectangle((spine_x - dw // 2 - 14, cy - 22, spine_x + dw // 2 + 14, cy + 22), radius=8, fill=(*theme["accent"], 255))
        d.text((spine_x - dw // 2, cy - dh // 2 - 1), dt, font=df, fill=(255, 255, 255, 255))

        cx = 186 + int(lerp(36, 0, ep))
        cw, ch = W - 230, 144
        draw_paper_card(canvas, theme, cx, cy - ch // 2, cw, ch, radius=10)
        d = ImageDraw.Draw(canvas)
        et, etf = fit_text(d, ev.get("title", ""), "bold", 26, 18, cw - 40)
        d.text((cx + 22, cy - ch // 2 + 22), et, font=etf, fill=(*theme["ink"], 255))
        dlines = wrap_lines(d, ev.get("detail", ""), get_font("reg", 20), cw - 40, 2)
        for li, dl in enumerate(dlines):
            d.text((cx + 22, cy - ch // 2 + 60 + li * 28), dl, font=get_font("reg", 20, dl), fill=(*theme["muted"], 255))

def render_quote_dossier(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Whistleblower / Official Statement Pull-Quote with animated marker underline."""
    enter = ease_out_back(prog(t, 0.0, 0.16))
    y_off = int(lerp(44, 0, enter))
    cx, cy, cw, ch = 46, 152 + y_off, W - 92, 744
    draw_paper_card(canvas, theme, cx, cy, cw, ch, radius=14)
    d = ImageDraw.Draw(canvas)

    draw_pin(d, cx + cw // 2, cy + 12, theme["pin"])
    tag = _clean(data.get("tag", "VERBATIM RECORD")).upper()[:26]
    d.text((cx + 38, cy + 48), tag, font=get_font("mono", 18), fill=(*theme["accent"], 255))
    # Giant editorial quote mark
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
            tw, th = tsize(d, ln, qf)
            hp = ease_out_cubic(prog(t, 0.26 + i * 0.16, 0.48 + i * 0.16))
            if hp > 0.02:
                d.rectangle((cx + 34, ly + 8, cx + 34 + int((tw + 14) * hp), ly + th + 8), fill=(*theme["hl"], 210))
        tcol = (18, 16, 14) if (i in (0, 1) and t >= 0.34 and theme["mode"] == "dark") else theme["ink"]
        d.text((cx + 40, ly), ln, font=qf, fill=(*tcol, 255))

    # Attribution footer
    d.line([(cx + 38, cy + ch - 134), (cx + cw - 38, cy + ch - 134)], fill=(*theme["border"], 255), width=2)
    who, wf = fit_text(d, data.get("attribution", "- Official Audit Filing"), "bold", 24, 17, cw - 76)
    ctx, cf = fit_text(d, data.get("context", "Verified Public Record"), "mono", 18, 14, cw - 76)
    d.text((cx + 38, cy + ch - 108), who, font=wf, fill=(*theme["ink"], 255))
    d.text((cx + 38, cy + ch - 68), ctx, font=cf, fill=(*theme["muted"], 255))

def render_verdict_split(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Fact-check board: THE CLAIM (crossed out with animated red strike) vs THE REALITY."""
    d = ImageDraw.Draw(canvas)
    title, tf = fit_text(d, data.get("title", "Fact Check: Claim vs Proof"), "serif", 34, 22, W - 88)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 108), title, font=tf, fill=(*theme["ink"], 255))

    # Top card: THE CLAIM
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

    # Bottom card: THE PROOF
    p2 = ease_out_back(prog(t, 0.38, 0.54))
    if p2 > 0.02:
        cy2 = 546 + int(lerp(42, 0, p2))
        draw_paper_card(canvas, theme, 48, cy2, W - 96, 376, radius=14, border_col=theme["good"])
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((74, cy2 + 24, 304, cy2 + 60), radius=8, fill=(*theme["good_soft"], 255))
        d.text((90, cy2 + 32), _clean(data.get("proof_badge", "WHAT PROOF SHOWS")).upper()[:20], font=get_font("bold", 16), fill=(*theme["good"], 255))

        proofs = data.get("proof_points") or [
            "Terms had a hidden lock-in clause",
            "Over 70% users never got full refunds",
            "Real numbers were 5x lower than ads",
        ]
        for i, pt in enumerate(proofs[:3]):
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
    """Final documentary sign-off dossier with CASE CLOSED stamp & creator CTA."""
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
            tw, th = tsize(d, ln, vf)
            hp = ease_out_cubic(prog(t, 0.14, 0.36))
            if hp > 0.02:
                d.rectangle((cx + 32, ly + 6, cx + 32 + int((tw + 14) * hp), ly + th + 6), fill=(*theme["hl"], 215))
        tcol = (18, 16, 14) if (i == 0 and t >= 0.24 and theme["mode"] == "dark") else theme["ink"]
        d.text((cx + 36, ly), ln, font=vf, fill=(*tcol, 255))

    # Creator Follow & Keyword CTA Strip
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
    d.text((cx + cw // 2 - ctw // 2, by + 165 - cth // 2 - 2), ct, font=ctf, fill=(255, 255, 255, 255))

    if t >= 0.42:
        draw_stamp(canvas, str(data.get("stamp", "CASE CLOSED")), cx + cw - 170, cy + 390, theme["accent"], prog(t, 0.42, 0.58), angle=-11.0)

DOC_RENDERERS = {
    "evidence_cutout": render_evidence_cutout,
    "redaction_reveal": render_redaction_reveal,
    "connection_web": render_connection_web,
    "money_trail": render_money_trail,
    "chronicle_timeline": render_chronicle_timeline,
    "quote_dossier": render_quote_dossier,
    "verdict_split": render_verdict_split,
    "case_verdict_cta": render_case_verdict_cta,
}

# (norm_time, sfx_kind)
DOC_SFX_EVENTS = {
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
# Procedural Documentary SFX Synthesizer (Stamp Thud, Paper Slide, Marker, Pin)
# ---------------------------------------------------------------------------

def synthesize_doc_sfx(out_wav: Path, total_dur: float, events: list[tuple[float, str]]) -> None:
    sr = 44100
    n = max(1, int(total_dur * sr))
    buf = [0.0] * n
    rng = random.Random(42)

    for ts, kind in events:
        st = max(0, int(ts * sr))
        if kind == "stamp":
            # Heavy documentary rubber stamp thud (bass drop 110->45Hz + paper smack)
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
            # Soft highlighter swipe across paper
            L = int(0.22 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi)
                    raw = rng.uniform(-1, 1)
                    prev = prev * 0.72 + raw * 0.28
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.14 * env * prev))
        elif kind == "paper":
            # Crisp paper slide / redaction peel
            L = int(0.16 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi) ** 1.5
                    raw = rng.uniform(-1, 1)
                    prev = prev * 0.55 + raw * 0.45
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.15 * env * prev))
        else:  # pin / typewriter tick
            L = int(0.045 * sr)
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    t = i / sr
                    env = math.exp(-t * 110.0)
                    val = 0.24 * env * math.sin(2 * math.pi * 820 * t)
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

    theme = pick_doc_theme(
        explicit=spec.get("doc_theme"),
        recent=recent_themes,
        seed=f"{spec.get('title', '')} {scenes[0].get('caption', '')}",
    )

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
                        p_tr = ease_out_cubic((fi + 1) / (TRANS_FRAMES + 1))
                        composed = Image.new("RGBA", (W, H))
                        dx = int(W * p_tr)
                        composed.paste(prev_ui, (-dx, 0))
                        composed.paste(board, (W - dx, 0))
                    else:
                        composed = board.copy()

                    draw_doc_hud(composed, theme, overall_p, idx, len(plan), case_id, handle)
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
        "total_themes": len(DOC_THEMES),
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
                "evidence_cutout", "redaction_reveal", "connection_web",
                "money_trail", "chronicle_timeline", "quote_dossier",
                "verdict_split", "case_verdict_cta",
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
                hist.append({"job": job_dir.name, "theme_id": info["theme_id"]})
                atomic_write(hist_file, hist[-20:])
            atomic_write(status_file, "OK")
        except Exception as e:
            atomic_write(status_file, "ERROR " + str(e)[-1200:])
            raise

def main() -> None:
    if len(sys.argv) >= 3 and sys.argv[1] == "--job":
        run_inforeel_job(Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
        return
    if len(sys.argv) == 2 and sys.argv[1] == "--probe":
        print(f"{VERSION} pillow themes={len(DOC_THEMES)} engines={len(DOC_RENDERERS)}")
        return
    if len(sys.argv) < 3:
        print("Usage: python doc_studio.py --job <job_dir> [--preview]")
        sys.exit(1)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    info = render_project(spec, Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
    print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
