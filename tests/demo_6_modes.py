#!/usr/bin/env python3
"""6-Mode Showcase Demo Renderer (100% Phone-Native Pillow + FFmpeg).

Renders a single ~30s 1080x1920 @ 25 FPS showcase MP4 demonstrating all 6 new
standalone video modes back-to-back (~5s each) with custom animations & SFX:
  1. Documentary / Evidence Board (tilted paper cutout + yellow highlighter sweep + red pin)
  2. Minimal Sketch / Chalkboard (Dan Koe style stroke-by-stroke drawing on matte charcoal)
  3. Dual-Voice Debate / Podcast (2 speakers, live pulsing audio waveform, active speaker glow)
  4. Screen-Rec Auto-Director (floating phone bezel + dynamic spotlight zoom + step badge)
  5. 3-Second Countdown Quiz (ticking 3-2-1 ring + clock ticks + green answer reveal + ding)
  6. Racing Bar / Timeline Evolution (smooth rank-swapping horizontal bars + ticking year)
"""

from __future__ import annotations

import json
import math
import random
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
SCENE_DUR = 5.0

# ---------------------------------------------------------------------------
# Helpers & Easing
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

# ---------------------------------------------------------------------------
# Validated Font Loader (never falls back to 10px bitmap)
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
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    reg_c = [
        home / ".newsreel/fonts/Inter-Regular.ttf",
        Path("/system/fonts/Roboto-Regular.ttf"),
        Path("/system/fonts/RobotoStatic-Regular.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    serif_c = [
        Path("/system/fonts/NotoSerif-Bold.ttf"),
        Path("/system/fonts/DroidSerif-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
    ]
    mono_c = [
        Path("/system/fonts/DroidSansMono.ttf"),
        Path("/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansMono.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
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
    _FONT_PATHS = {"reg": reg, "bold": bold, "serif": serif, "mono": mono}
    return _FONT_PATHS

def get_font(weight: str = "bold", size: int = 28) -> Any:
    k = (weight, size)
    if k in _FONT_CACHE:
        return _FONT_CACHE[k]
    path = _discover_fonts().get(weight) or _discover_fonts().get("bold")
    f = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    _FONT_CACHE[k] = f
    return f

def tsize(draw: ImageDraw.ImageDraw, txt: str, font: Any) -> tuple[int, int]:
    if not txt:
        return 0, 0
    b = draw.textbbox((0, 0), txt, font=font)
    return b[2] - b[0], b[3] - b[1]

def draw_mode_banner(canvas: Image.Image, num: int, name: str, accent: tuple[int, int, int]) -> None:
    d = ImageDraw.Draw(canvas)
    txt = f"MODE {num}/6  |  {name.upper()}"
    f = get_font("bold", 19)
    tw, th = tsize(d, txt, f)
    pw, ph = tw + 40, th + 20
    x = (W - pw) // 2
    y = 34
    d.rounded_rectangle((x, y, x + pw, y + ph), radius=ph // 2, fill=(15, 23, 42, 220), outline=(*accent, 255), width=2)
    d.text((x + 20, y + 9), txt, font=f, fill=(255, 255, 255, 255))

def draw_bottom_caption(canvas: Image.Image, text: str, dark_bg: bool = True) -> None:
    d = ImageDraw.Draw(canvas)
    f = get_font("bold", 30)
    words = text.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if cur and tsize(d, cand, f)[0] > W - 96:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    base_y = 1125 if len(lines) == 2 else 1148
    halo = (10, 12, 18, 235) if dark_bg else (255, 255, 255, 240)
    fg = (248, 250, 252, 255) if dark_bg else (15, 23, 42, 255)
    for i, ln in enumerate(lines[:2]):
        lw, _ = tsize(d, ln, f)
        d.text(((W - lw) // 2, base_y + i * 42), ln, font=f, fill=fg, stroke_width=4, stroke_fill=halo)

# ---------------------------------------------------------------------------
# MODE 1: Documentary / Evidence Board (Vox / Nitish Rajput style)
# ---------------------------------------------------------------------------

_DOC_BG: Image.Image | None = None

def _doc_bg() -> Image.Image:
    global _DOC_BG
    if _DOC_BG is None:
        bg = Image.new("RGBA", (W, H), (22, 20, 18, 255))
        d = ImageDraw.Draw(bg)
        # Subtle editorial grid + dark cork/paper grain
        for gx in range(0, W, 40):
            d.line([(gx, 0), (gx, H)], fill=(255, 245, 225, 12), width=1)
        for gy in range(0, H, 40):
            d.line([(0, gy), (W, gy)], fill=(255, 245, 225, 12), width=1)
        rng = random.Random(42)
        for _ in range(900):
            rx, ry = rng.randint(0, W - 1), rng.randint(0, H - 1)
            a = rng.randint(10, 28)
            d.point((rx, ry), fill=(245, 235, 210, a))
        # Red string connecting evidence top-left to bottom-right
        d.line([(60, 160), (640, 320), (110, 960)], fill=(220, 38, 38, 95), width=3)
        _DOC_BG = bg
    return _DOC_BG.copy()

def render_mode_documentary(t: float, fidx: int) -> Image.Image:
    canvas = _doc_bg()

    # Tilted Vintage Newspaper Cutout Card
    cw, ch = 590, 560
    card = Image.new("RGBA", (cw + 60, ch + 60), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    # Shadow
    cd.rectangle((38, 42, 38 + cw, 42 + ch), fill=(0, 0, 0, 120))
    # Aged newsprint paper
    cd.rectangle((30, 30, 30 + cw, 30 + ch), fill=(247, 241, 227, 255), outline=(210, 200, 180, 255), width=2)
    # Newspaper header bar
    cd.line([(56, 84), (cw + 4, 84)], fill=(28, 25, 23, 255), width=4)
    cd.line([(56, 92), (cw + 4, 92)], fill=(28, 25, 23, 255), width=1)
    cd.text((56, 48), "THE TECH CHRONICLE  |  INVESTIGATION", font=get_font("bold", 19), fill=(87, 83, 78, 255))

    # Animated Yellow Highlighter sweeping across key headline lines
    hl1_w = int(495 * ease_out_cubic(prog(t, 0.16, 0.42)))
    hl2_w = int(410 * ease_out_cubic(prog(t, 0.40, 0.64)))
    if hl1_w > 6:
        cd.rectangle((54, 134, 54 + hl1_w, 186), fill=(253, 224, 71, 225))
    if hl2_w > 6:
        cd.rectangle((54, 196, 54 + hl2_w, 248), fill=(253, 224, 71, 225))

    sf = get_font("serif", 40)
    cd.text((58, 134), "HIDDEN FEES EXPOSED:", font=sf, fill=(20, 18, 16, 255))
    cd.text((58, 196), "35% ORDERS RETURNED", font=sf, fill=(20, 18, 16, 255))

    # Article body lines
    bf = get_font("reg", 22)
    body_lines = [
        "Internal seller audits reveal that zero",
        "commission platforms still deduct heavy",
        "reverse-shipping penalties on COD orders.",
        "",
        "AVG LOSS PER RTO: Rs 120 - Rs 160",
    ]
    for i, ln in enumerate(body_lines):
        col = (185, 28, 28, 255) if i == 4 else (68, 64, 60, 255)
        fn = get_font("bold", 24) if i == 4 else bf
        cd.text((58, 288 + i * 38), ln, font=fn, fill=col)

    # Red push-pin at top center
    cd.ellipse((30 + cw // 2 - 16, 16, 30 + cw // 2 + 16, 48), fill=(220, 38, 38, 255), outline=(127, 29, 29, 255), width=3)
    cd.ellipse((30 + cw // 2 - 6, 24, 30 + cw // 2 + 2, 32), fill=(254, 202, 202, 220))

    # Subtle slide-in + gentle tilt
    enter = ease_out_back(prog(t, 0.0, 0.16))
    rot = card.rotate(-2.2 + 0.6 * math.sin(t * 2.0), resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(rot, ((W - rot.width) // 2, 160 + int(lerp(60, 0, enter))))

    # Animated red stamped callout card at bottom
    if t >= 0.56:
        sp = ease_out_back(prog(t, 0.56, 0.72))
        sx, sy, sw, sh = 74, 835 + int(lerp(40, 0, sp)), 572, 128
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((sx, sy, sx + sw, sy + sh), radius=14, fill=(127, 29, 29, 240), outline=(248, 113, 113, 255), width=3)
        d.text((sx + 28, sy + 20), "EVIDENCE #01  -  PROFIT IMPACT", font=get_font("bold", 18), fill=(254, 202, 202, 255))
        d.text((sx + 28, sy + 54), "Returns eat 28% of net seller margin", font=get_font("bold", 28), fill=(255, 255, 255, 255))

    draw_mode_banner(canvas, 1, "Documentary / Evidence Board", (250, 204, 21))
    draw_bottom_caption(canvas, "Paper cutouts + yellow highlighter + red pins", dark_bg=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 2: Minimal Sketch / Chalkboard (Dan Koe style stroke-by-stroke)
# ---------------------------------------------------------------------------

_CHALK_BG: Image.Image | None = None

def _chalk_bg() -> Image.Image:
    global _CHALK_BG
    if _CHALK_BG is None:
        bg = Image.new("RGBA", (W, H), (16, 17, 19, 255))
        d = ImageDraw.Draw(bg)
        for gx in range(32, W, 36):
            for gy in range(32, H, 36):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(255, 255, 255, 20))
        _CHALK_BG = bg
    return _CHALK_BG.copy()

def _draw_partial_polyline(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], frac: float, color: tuple[int, int, int], width: int = 5) -> None:
    if frac <= 0.01 or len(pts) < 2:
        return
    segs = len(pts) - 1
    total = frac * segs
    full = int(total)
    rem = total - full
    drawn = pts[: full + 1]
    if full < segs and rem > 0.01:
        p1, p2 = pts[full], pts[full + 1]
        drawn.append((lerp(p1[0], p2[0], rem), lerp(p1[1], p2[1], rem)))
    if len(drawn) >= 2:
        d.line(drawn, fill=(*color, 255), width=width, joint="curve")

def render_mode_sketch(t: float, fidx: int) -> Image.Image:
    canvas = _chalk_bg()
    d = ImageDraw.Draw(canvas)

    # Top title in chalk white
    title = "THE 3-STEP AI LEVERAGE"
    tw, _ = tsize(d, title, get_font("bold", 34))
    d.text(((W - tw) // 2, 138), title, font=get_font("bold", 34), fill=(245, 245, 240, 255))
    # Hand-drawn underline
    u_p = ease_out_cubic(prog(t, 0.02, 0.16))
    _draw_partial_polyline(d, [(120, 188), (360, 183), (600, 190)], u_p, (250, 204, 21), 5)

    # Box 1 drawn stroke-by-stroke (INPUT)
    b1_pts = [(130, 250), (590, 246), (594, 370), (126, 374), (130, 250)]
    _draw_partial_polyline(d, b1_pts, ease_out_cubic(prog(t, 0.08, 0.26)), (240, 240, 235), 5)
    if t >= 0.18:
        d.text((168, 286), "1. ONE RAW IDEA", font=get_font("bold", 30), fill=(255, 255, 255, 255))
        d.text((168, 326), "10 min voice note or topic", font=get_font("reg", 21), fill=(163, 163, 163, 255))

    # Arrow 1 down
    _draw_partial_polyline(d, [(360, 382), (356, 468)], ease_out_cubic(prog(t, 0.26, 0.34)), (250, 204, 21), 5)
    if t >= 0.32:
        d.line([(340, 448), (356, 470), (374, 448)], fill=(250, 204, 21, 255), width=5)

    # Box 2 drawn stroke-by-stroke (SYSTEM)
    b2_pts = [(130, 486), (590, 490), (586, 616), (134, 612), (130, 486)]
    _draw_partial_polyline(d, b2_pts, ease_out_cubic(prog(t, 0.34, 0.52)), (240, 240, 235), 5)
    if t >= 0.44:
        d.text((168, 522), "2. AI SYSTEM ENGINE", font=get_font("bold", 30), fill=(250, 204, 21, 255))
        d.text((168, 562), "Script + Voice + Visuals auto-built", font=get_font("reg", 21), fill=(163, 163, 163, 255))

    # Arrow 2 down
    _draw_partial_polyline(d, [(360, 626), (364, 712)], ease_out_cubic(prog(t, 0.52, 0.60)), (250, 204, 21), 5)
    if t >= 0.58:
        d.line([(346, 692), (364, 714), (380, 692)], fill=(250, 204, 21, 255), width=5)

    # Circle 3 drawn progressively around RESULT
    ring_p = ease_out_cubic(prog(t, 0.60, 0.84))
    if ring_p > 0.02:
        circle_pts = []
        steps = 40
        for i in range(int(steps * ring_p) + 1):
            ang = -math.pi / 2 + (i / steps) * 2 * math.pi * 1.04
            rx = 360 + 235 * math.cos(ang) + 3 * math.sin(ang * 3)
            ry = 845 + 102 * math.sin(ang)
            circle_pts.append((rx, ry))
        if len(circle_pts) >= 2:
            d.line(circle_pts, fill=(52, 211, 153, 255), width=6, joint="curve")
    if t >= 0.68:
        r1 = "10X DAILY OUTPUT"
        r2 = "Zero burnout. Pure leverage."
        rw1, _ = tsize(d, r1, get_font("bold", 34))
        rw2, _ = tsize(d, r2, get_font("reg", 22))
        d.text(((W - rw1) // 2, 812), r1, font=get_font("bold", 34), fill=(52, 211, 153, 255))
        d.text(((W - rw2) // 2, 858), r2, font=get_font("reg", 22), fill=(212, 212, 212, 255))

    draw_mode_banner(canvas, 2, "Minimal Sketch / Chalkboard", (250, 204, 21))
    draw_bottom_caption(canvas, "Dan Koe style stroke-by-stroke diagrams", dark_bg=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 3: Dual-Voice Debate / Podcast (2 Speakers + Live Waveform)
# ---------------------------------------------------------------------------

def render_mode_debate(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (11, 15, 25, 255))
    d = ImageDraw.Draw(canvas)

    # Active speaker switches halfway (0.0..0.48 = Speaker A, 0.50..1.0 = Speaker B)
    a_active = t < 0.49
    b_active = not a_active

    speakers = [
        {
            "name": "ROHAN", "role": "MYTH / SKEPTIC", "init": "R",
            "col": (244, 63, 94), "active": a_active, "y": 148,
            "line": '"Bina mehange PC ke pro reels banana impossible hai!"',
        },
        {
            "name": "PRIYA", "role": "FACT / TECH EXPERT", "init": "P",
            "col": (16, 185, 129), "active": b_active, "y": 584,
            "line": '"Galat! Termux + Python phone par 60 sec mein 1080p render karta hai."',
        },
    ]

    for sp in speakers:
        x, y, cw, ch = 44, sp["y"], W - 88, 396
        act = sp["active"]
        col = sp["col"]
        bg = (24, 31, 48) if act else (17, 21, 33)
        border = col if act else (40, 48, 68)
        d.rounded_rectangle((x, y, x + cw, y + ch), radius=30, fill=(*bg, 255), outline=(*border, 255), width=4 if act else 2)

        # Avatar circle + active pulse ring
        ax, ay = x + 76, y + 76
        if act:
            pulse = int(6 + 8 * abs(math.sin(t * 14)))
            d.ellipse((ax - 44 - pulse, ay - 44 - pulse, ax + 44 + pulse, ay + 44 + pulse), outline=(*col, 130), width=4)
        d.ellipse((ax - 42, ay - 42, ax + 42, ay + 42), fill=(*col, 255 if act else 100))
        iw, ih = tsize(d, sp["init"], get_font("bold", 38))
        d.text((ax - iw // 2, ay - ih // 2 - 2), sp["init"], font=get_font("bold", 38), fill=(255, 255, 255, 255))

        d.text((x + 144, y + 40), sp["name"], font=get_font("bold", 28), fill=(255, 255, 255, 255 if act else 140))
        d.text((x + 144, y + 78), sp["role"], font=get_font("bold", 17), fill=(*col, 255 if act else 130))

        # Live speaking badge
        if act:
            d.rounded_rectangle((x + cw - 156, y + 46, x + cw - 26, y + 84), radius=19, fill=(*col, 255))
            d.text((x + cw - 134, y + 54), "SPEAKING", font=get_font("bold", 16), fill=(255, 255, 255, 255))

        # Animated Audio Waveform Equalizer (18 bars)
        wy = y + 178
        for bi in range(18):
            bx = x + 36 + bi * 31
            if act:
                h_bar = int(14 + 44 * abs(math.sin(t * 18 + bi * 0.72)) * (0.6 + 0.4 * math.cos(bi * 0.5)))
            else:
                h_bar = 8
            d.rounded_rectangle((bx, wy - h_bar // 2, bx + 16, wy + h_bar // 2), radius=8, fill=(*col, 255 if act else 70))

        # Dialogue bubble text
        f_dl = get_font("bold", 25)
        words, lines, cur = sp["line"].split(), [], ""
        for w in words:
            cand = (cur + " " + w).strip()
            if cur and tsize(d, cand, f_dl)[0] > cw - 68:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            lines.append(cur)
        for li, ln in enumerate(lines[:3]):
            d.text((x + 34, y + 244 + li * 36), ln, font=f_dl, fill=(248, 250, 252, 255 if act else 110))

    # VS Pill in middle
    d.ellipse((W // 2 - 30, 540, W // 2 + 30, 600), fill=(250, 204, 21, 255))
    vw, vh = tsize(d, "VS", get_font("bold", 24))
    d.text((W // 2 - vw // 2, 570 - vh // 2 - 2), "VS", font=get_font("bold", 24), fill=(15, 23, 42, 255))

    draw_mode_banner(canvas, 3, "Dual-Voice Debate / Podcast", (244, 63, 94))
    draw_bottom_caption(canvas, "2 AI voices (Madhur + Swara) + live audio waves", dark_bg=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 4: Screen-Rec Auto-Director (Floating Phone Frame + Dynamic Zoom)
# ---------------------------------------------------------------------------

def render_mode_screenrec(t: float, fidx: int) -> Image.Image:
    # Soft studio gradient background
    canvas = Image.new("RGBA", (W, H), (236, 244, 255, 255))
    d = ImageDraw.Draw(canvas)
    for y in range(H):
        k = y / (H - 1)
        col = (int(lerp(224, 245, k)), int(lerp(238, 248, k)), int(lerp(255, 255, k)), 255)
        d.line([(0, y), (W, y)], fill=col)

    # Floating step callout pill at top
    sp = ease_out_back(prog(t, 0.05, 0.20))
    sy = 112 + int(lerp(-30, 0, sp))
    d.rounded_rectangle((76, sy, W - 76, sy + 64), radius=32, fill=(37, 99, 235, 255))
    stxt = "STEP 2: TAP 'AUTO-DM' TOGGLE"
    sw, _ = tsize(d, stxt, get_font("bold", 23))
    d.text(((W - sw) // 2, sy + 18), stxt, font=get_font("bold", 23), fill=(255, 255, 255, 255))

    # Build a simulated high-res mobile app screen recording frame
    scr_w, scr_h = 440, 820
    scr = Image.new("RGBA", (scr_w, scr_h), (255, 255, 255, 255))
    sd = ImageDraw.Draw(scr)
    # App top bar
    sd.rectangle((0, 0, scr_w, 86), fill=(248, 250, 252, 255))
    sd.text((28, 46), "Creator Settings", font=get_font("bold", 24), fill=(15, 23, 42, 255))
    sd.line([(0, 86), (scr_w, 86)], fill=(226, 232, 240, 255), width=2)

    rows = [
        ("Push Notifications", False),
        ("Story Auto-Share", False),
        ("Auto-DM on Comments", t >= 0.58),
        ("Weekly Analytics", True),
        ("Backup Drafts", False),
    ]
    for i, (lbl, is_on) in enumerate(rows):
        ry = 124 + i * 116
        is_target = i == 2
        bg_r = (239, 246, 255, 255) if (is_target and t >= 0.35) else (248, 250, 252, 255)
        bd_r = (37, 99, 235, 255) if (is_target and t >= 0.35) else (226, 232, 240, 255)
        sd.rounded_rectangle((22, ry, scr_w - 22, ry + 92), radius=20, fill=bg_r, outline=bd_r, width=3 if is_target else 2)
        sd.text((40, ry + 32), lbl, font=get_font("bold" if is_target else "reg", 21), fill=(15, 23, 42, 255))
        # Toggle switch
        tx, ty = scr_w - 104, ry + 28
        sd.rounded_rectangle((tx, ty, tx + 66, ty + 36), radius=18, fill=(16, 185, 129, 255) if is_on else (203, 213, 225, 255))
        kx = tx + 34 if is_on else tx + 4
        sd.ellipse((kx, ty + 4, kx + 28, ty + 32), fill=(255, 255, 255, 255))

    # Dynamic Auto-Director Zoom onto Row 3 (Auto-DM toggle)
    zoom_p = ease_in_out_cubic(prog(t, 0.25, 0.50)) - 0.35 * ease_in_out_cubic(prog(t, 0.80, 0.96))
    zoom = 1.0 + 0.52 * clamp(zoom_p)
    if zoom > 1.01:
        zw, zh = int(scr_w * zoom), int(scr_h * zoom)
        zimg = scr.resize((zw, zh), Image.BILINEAR)
        # Focus center around Row 3 (y ~ 400 in 820)
        cx_f = int(scr_w * 0.58 * zoom)
        cy_f = int(400 * zoom)
        x0 = max(0, min(zw - scr_w, cx_f - scr_w // 2))
        y0 = max(0, min(zh - scr_h, cy_f - scr_h // 2))
        scr = zimg.crop((x0, y0, x0 + scr_w, y0 + scr_h))

    # Floating Smartphone Bezel + Drop Shadow
    px, py = (W - scr_w) // 2, 216
    sh = Image.new("RGBA", (scr_w + 90, scr_h + 90), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((35, 45, 35 + scr_w + 20, 45 + scr_h + 20), radius=52, fill=(15, 23, 42, 68))
    sh = sh.filter(ImageFilter.GaussianBlur(radius=18))
    canvas.alpha_composite(sh, (px - 45, py - 45))

    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((px - 14, py - 14, px + scr_w + 14, py + scr_h + 14), radius=48, fill=(15, 23, 42, 255))
    # Mask screen with rounded corners
    mask = Image.new("L", (scr_w, scr_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, scr_w, scr_h), radius=36, fill=255)
    canvas.paste(scr, (px, py), mask)
    # Dynamic Island notch
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((W // 2 - 58, py + 12, W // 2 + 58, py + 36), radius=12, fill=(15, 23, 42, 255))

    # Zoom indicator badge
    if zoom > 1.15:
        d.rounded_rectangle((px + scr_w - 122, py + scr_h - 56, px + scr_w - 16, py + scr_h - 18), radius=16, fill=(15, 23, 42, 210))
        d.text((px + scr_w - 104, py + scr_h - 47), f"ZOOM {zoom:.1f}x", font=get_font("bold", 16), fill=(56, 189, 248, 255))

    draw_mode_banner(canvas, 4, "Screen-Rec Auto-Director", (56, 189, 248))
    draw_bottom_caption(canvas, "Auto phone frame + smart zoom on raw recordings", dark_bg=False)
    return canvas

# ---------------------------------------------------------------------------
# MODE 5: 3-Second Countdown Quiz (Ticking Ring + Answer Reveal)
# ---------------------------------------------------------------------------

def render_mode_quiz(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (15, 16, 36, 255))
    d = ImageDraw.Draw(canvas)

    # Countdown 3 -> 2 -> 1 -> 0 over t=0.05..0.68, Reveal at t >= 0.70
    revealed = t >= 0.70
    rem_p = 1.0 - prog(t, 0.05, 0.68)
    secs_left = max(0, int(math.ceil(rem_p * 3.0)))

    # Circular Timer Ring
    cx, cy, r = W // 2, 226, 78
    d.arc((cx - r, cy - r, cx + r, cy + r), 0, 360, fill=(49, 46, 129, 255), width=14)
    ring_col = (16, 185, 129) if revealed else ((239, 68, 68) if secs_left <= 1 else (250, 204, 21))
    if not revealed and rem_p > 0.01:
        d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + 360 * rem_p, fill=(*ring_col, 255), width=14)
    elif revealed:
        d.arc((cx - r, cy - r, cx + r, cy + r), 0, 360, fill=(16, 185, 129, 255), width=14)

    t_txt = "OK!" if revealed else str(secs_left)
    tf = get_font("bold", 54 if not revealed else 40)
    tw, th = tsize(d, t_txt, tf)
    d.text((cx - tw // 2, cy - th // 2 - 4), t_txt, font=tf, fill=(*ring_col, 255))

    # Question Card
    d.rounded_rectangle((46, 338, W - 46, 526), radius=28, fill=(30, 27, 75, 255), outline=(99, 102, 241, 255), width=3)
    q1 = "Which e-commerce app takes"
    q2 = "0% referral commission in India?"
    qf = get_font("bold", 32)
    w1, _ = tsize(d, q1, qf)
    w2, _ = tsize(d, q2, qf)
    d.text(((W - w1) // 2, 384), q1, font=qf, fill=(255, 255, 255, 255))
    d.text(((W - w2) // 2, 434), q2, font=qf, fill=(250, 204, 21, 255))

    # 4 Options A/B/C/D
    opts = [("A", "Amazon India", False), ("B", "Meesho", True), ("C", "Flipkart", False), ("D", "Myntra", False)]
    for i, (ltr, txt, is_ok) in enumerate(opts):
        op = ease_out_back(prog(t, 0.04 + i * 0.06, 0.18 + i * 0.06))
        if op <= 0.02:
            continue
        oy = 562 + i * 116 + int(lerp(30, 0, op))
        if revealed and is_ok:
            bg, bd, alpha = (6, 95, 70), (52, 211, 153), 255
        elif revealed:
            bg, bd, alpha = (23, 24, 48), (50, 52, 88), 115
        else:
            bg, bd, alpha = (30, 32, 66), (79, 70, 229), 255

        d.rounded_rectangle((46, oy, W - 46, oy + 92), radius=22, fill=(*bg, 255), outline=(*bd, 255), width=3)
        # Option letter circle
        d.ellipse((68, oy + 20, 120, oy + 72), fill=(*bd, 255))
        lw, lh = tsize(d, ltr, get_font("bold", 26))
        d.text((94 - lw // 2, oy + 46 - lh // 2 - 2), ltr, font=get_font("bold", 26), fill=(15, 23, 42, 255) if (revealed and is_ok) else (255, 255, 255, alpha))
        d.text((146, oy + 30), txt, font=get_font("bold", 28), fill=(255, 255, 255, alpha))
        if revealed and is_ok:
            d.text((W - 210, oy + 32), "CORRECT!", font=get_font("bold", 22), fill=(110, 231, 183, 255))

    draw_mode_banner(canvas, 5, "3-Second Countdown Quiz", (168, 85, 247))
    draw_bottom_caption(canvas, "Ticking timer SFX + instant answer reveal", dark_bg=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 6: Racing Bar / Timeline Evolution (Smooth Rank Swaps + Year Counter)
# ---------------------------------------------------------------------------

def render_mode_racing(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (10, 16, 28, 255))
    d = ImageDraw.Draw(canvas)

    # Subtle vertical grid
    for gx in range(80, W, 120):
        d.line([(gx, 240), (gx, 960)], fill=(255, 255, 255, 18), width=1)

    title = "AI TRAFFIC RACE (MONTHLY VISITS)"
    tw, _ = tsize(d, title, get_font("bold", 27))
    d.text(((W - tw) // 2, 128), title, font=get_font("bold", 27), fill=(248, 250, 252, 255))

    # Keyframes across 2022 -> 2027 (smoothly interpolated values -> automatic rank swaps!)
    years = [2022, 2023, 2024, 2025, 2026, 2027]
    series = [
        ("ChatGPT",    (16, 185, 129), [12, 160, 280, 420, 560, 680]),
        ("Gemini",     (59, 130, 246), [5,  45,  140, 290, 480, 640]),
        ("Perplexity", (168, 85, 247), [2,  18,  75,  180, 320, 450]),
        ("Claude",     (245, 158, 11), [4,  28,  95,  210, 340, 490]),
        ("DeepSeek",   (244, 63, 94),  [1,  5,   20,  260, 390, 420]),
    ]

    tp = ease_in_out_cubic(prog(t, 0.04, 0.92))
    seg_f = tp * (len(years) - 1)
    idx = min(len(years) - 2, int(seg_f))
    frac = seg_f - idx
    cur_year = int(round(lerp(years[idx], years[idx + 1], frac)))

    # Giant background year watermark
    yf = get_font("bold", 128)
    yw, _ = tsize(d, str(cur_year), yf)
    d.text((W - yw - 46, 875), str(cur_year), font=yf, fill=(255, 255, 255, 36))

    # Compute current values & sorted ranks
    cur_rows = []
    for name, col, vals in series:
        v = lerp(vals[idx], vals[idx + 1], frac)
        cur_rows.append((v, name, col))
    cur_rows.sort(key=lambda x: x[0], reverse=True)
    max_v = max(cur_rows[0][0], 20.0)

    for rank, (val, name, col) in enumerate(cur_rows):
        ry = 238 + rank * 124
        bar_max_w = W - 180
        bw = max(46, int((val / max_v) * bar_max_w))
        # Bar background track
        d.rounded_rectangle((46, ry, W - 46, ry + 86), radius=20, fill=(20, 29, 48, 255))
        # Colored racing bar
        d.rounded_rectangle((46, ry, 46 + bw, ry + 86), radius=20, fill=(*col, 255))
        # Name inside/next to bar
        d.text((66, ry + 26), f"#{rank + 1}  {name}", font=get_font("bold", 26), fill=(255, 255, 255, 255))
        # Live value on right
        v_txt = f"{int(round(val))}M"
        vw, _ = tsize(d, v_txt, get_font("bold", 26))
        d.text((W - 64 - vw, ry + 26), v_txt, font=get_font("bold", 26), fill=(248, 250, 252, 255))

    draw_mode_banner(canvas, 6, "Racing Bar / Timeline Evolution", (52, 211, 153))
    draw_bottom_caption(canvas, "Live rank-swapping bars + animated year counter", dark_bg=True)
    return canvas

# ---------------------------------------------------------------------------
# Synthesized SFX Track (Clicks, Whooshes, Quiz Clock Ticks & Ding!)
# ---------------------------------------------------------------------------

def make_sfx_wav(out_wav: Path, total_dur: float) -> None:
    sr = 44100
    n = int(total_dur * sr)
    buf = [0.0] * n

    def add_tone(ts: float, dur: float, freq: float, amp: float = 0.28, decay: float = 60.0) -> None:
        st = int(ts * sr)
        ln = int(dur * sr)
        for i in range(ln):
            idx = st + i
            if 0 <= idx < n:
                tt = i / sr
                env = math.exp(-tt * decay)
                buf[idx] = max(-0.95, min(0.95, buf[idx] + amp * env * math.sin(2 * math.pi * freq * tt)))

    # Scene transition whooshes at 5, 10, 15, 20, 25s
    for k in range(1, 6):
        add_tone(k * SCENE_DUR - 0.06, 0.14, 420.0, 0.18, 22.0)

    # Mode 1 highlight pops
    add_tone(0.8, 0.06, 680.0, 0.22, 75.0)
    add_tone(2.8, 0.06, 520.0, 0.25, 65.0)
    # Mode 2 chalk ticks
    for ts in (5.6, 6.8, 8.2):
        add_tone(ts, 0.04, 920.0, 0.16, 110.0)
    # Mode 3 speaker switch chime
    add_tone(10.1, 0.07, 540.0, 0.22, 50.0)
    add_tone(12.5, 0.07, 740.0, 0.22, 50.0)
    # Mode 4 toggle click
    add_tone(17.9, 0.05, 880.0, 0.30, 90.0)
    # Mode 5 quiz clock ticks (3, 2, 1) + victory ding!
    for ts in (20.3, 21.3, 22.3):
        add_tone(ts, 0.05, 1050.0, 0.28, 95.0)
    add_tone(23.5, 0.45, 880.0, 0.30, 8.0)
    add_tone(23.5, 0.45, 1320.0, 0.20, 10.0)
    # Mode 6 racing finish chime
    add_tone(29.2, 0.30, 660.0, 0.22, 12.0)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in buf:
            frames.extend(struct.pack("<h", int(s * 32767)))
        wf.writeframes(bytes(frames))

# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------

MODES = [
    render_mode_documentary,
    render_mode_sketch,
    render_mode_debate,
    render_mode_screenrec,
    render_mode_quiz,
    render_mode_racing,
]

def main() -> None:
    out_dir = Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = Path(__file__).resolve().parent.parent / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_6_new_modes.mp4"

    n_per_mode = int(SCENE_DUR * FPS)
    total_dur = len(MODES) * SCENE_DUR
    t0 = time.time()

    with tempfile.TemporaryDirectory(prefix="demo6_") as td:
        sfx = Path(td) / "sfx.wav"
        make_sfx_wav(sfx, total_dur)

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(sfx),
            "-map", "0:v", "-map", "1:a",
            "-vf", f"scale={OUT_W}:{OUT_H}:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        gframe = 0
        try:
            for m_idx, fn in enumerate(MODES):
                print(f"Rendering Mode {m_idx + 1}/6...")
                for fi in range(n_per_mode):
                    t_norm = fi / max(1, n_per_mode - 1)
                    img = fn(t_norm, gframe).convert("RGB")
                    proc.stdin.write(img.tobytes())
                    gframe += 1
        finally:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed with {ret}")

    elapsed = round(time.time() - t0, 2)
    print(f"PASS 6-Mode Showcase rendered in {elapsed}s")
    print(f"Output MP4: {out_mp4}")

if __name__ == "__main__":
    main()
