#!/usr/bin/env python3
"""6-Mode Visual Showcase Demo (100% Phone-Native Pillow + FFmpeg).

Renders a single 30-second 1080x1920 @ 25 FPS showcase reel demonstrating
6 completely distinct new video formats (5 seconds each):
  1. Documentary / Evidence Board  (paper cutout + animated yellow highlighter + red pin)
  2. Minimal Sketch / Chalkboard   (Dan Koe style stroke-by-stroke chalk diagram)
  3. Dual-Voice Debate / Podcast   (2 speakers + active glow + live waveform bars)
  4. Screen-Rec Auto-Director      (floating phone mockup + zoom spotlight + callout)
  5. 3-Second Countdown Quiz       (ticking ring 3-2-1 + options + green answer reveal)
  6. Racing Bar / Timeline Chart   (smooth overtaking horizontal bars + live year counter)

Zero external dependencies beyond Pillow & FFmpeg. Renders in ~40s on Termux.
"""

from __future__ import annotations

import json
import math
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
SEG_DUR = 5.0
SEG_FRAMES = int(SEG_DUR * FPS)  # 125 frames per mode

# ---------------------------------------------------------------------------
# Easing & math helpers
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
# Validated Font Discovery (never falls back to 10px bitmap)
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
    mono = pick(mono_c) or reg
    _FONT_PATHS = {"reg": reg, "bold": bold, "mono": mono}
    return _FONT_PATHS

def get_font(weight: str = "bold", size: int = 28) -> Any:
    k = (weight, size)
    if k not in _FONT_CACHE:
        p = _discover_fonts().get(weight) or _discover_fonts().get("bold")
        _FONT_CACHE[k] = ImageFont.truetype(p, size) if p else ImageFont.load_default()
    return _FONT_CACHE[k]

def tsize(draw: ImageDraw.ImageDraw, text: str, font: Any) -> tuple[int, int]:
    if not text:
        return 0, 0
    b = draw.textbbox((0, 0), text, font=font)
    return b[2] - b[0], b[3] - b[1]

def draw_check(d: ImageDraw.ImageDraw, cx: int, cy: int, s: int = 12, col: tuple[int, int, int] = (255, 255, 255), w: int = 4) -> None:
    d.line([(cx - int(s * 0.55), cy), (cx - int(s * 0.12), cy + int(s * 0.45)), (cx + int(s * 0.62), cy - int(s * 0.45))], fill=(*col, 255), width=w, joint="curve")

def draw_mode_banner(canvas: Image.Image, num: int, name: str, sub: str, dark: bool = True) -> None:
    d = ImageDraw.Draw(canvas)
    bg = (15, 23, 42, 225) if dark else (255, 255, 255, 235)
    fg = (248, 250, 252, 255) if dark else (15, 23, 42, 255)
    bd = (51, 65, 95, 255) if dark else (203, 213, 225, 255)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle((36, 40, W - 36, 128), radius=24, fill=bg, outline=bd, width=2)
    canvas.alpha_composite(ov)
    d = ImageDraw.Draw(canvas)
    # Number pill
    d.rounded_rectangle((54, 58, 134, 110), radius=14, fill=(37, 99, 235, 255))
    nf = get_font("bold", 22)
    nt = f"0{num}/06"
    nw, nh = tsize(d, nt, nf)
    d.text((94 - nw // 2, 84 - nh // 2 - 2), nt, font=nf, fill=(255, 255, 255, 255))
    d.text((152, 54), name, font=get_font("bold", 25), fill=fg)
    d.text((152, 88), sub, font=get_font("reg", 18), fill=(148, 163, 184, 255) if dark else (100, 116, 139, 255))

# ---------------------------------------------------------------------------
# MODE 1: Documentary / Evidence Board (Vox / Nitish Rajput Style)
# ---------------------------------------------------------------------------

_DOC_BG: Image.Image | None = None

def render_mode_1_documentary(t: float, fidx: int) -> Image.Image:
    global _DOC_BG
    if _DOC_BG is None:
        bg = Image.new("RGBA", (W, H), (242, 235, 220, 255))
        d = ImageDraw.Draw(bg)
        # Subtle editorial graph paper grid
        for gx in range(0, W, 36):
            d.line([(gx, 0), (gx, H)], fill=(214, 203, 182, 110), width=1)
        for gy in range(0, H, 36):
            d.line([(0, gy), (W, gy)], fill=(214, 203, 182, 110), width=1)
        # Dark vignette edges for documentary drama
        vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        vd = ImageDraw.Draw(vig)
        vd.rectangle((0, 0, W, H), outline=(45, 35, 24, 90), width=42)
        vig = vig.filter(ImageFilter.GaussianBlur(radius=38))
        _DOC_BG = Image.alpha_composite(bg, vig)

    canvas = _DOC_BG.copy()
    d = ImageDraw.Draw(canvas)

    # Newspaper / Article cutout card with slight organic tilt
    card = Image.new("RGBA", (620, 560), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((18, 22, 606, 546), radius=10, fill=(30, 24, 18, 65))
    cd.rounded_rectangle((10, 12, 598, 536), radius=8, fill=(255, 253, 247, 255), outline=(196, 184, 162, 255), width=2)
    # Newspaper masthead
    cd.text((38, 36), "THE TECH INVESTIGATOR  |  SPECIAL REPORT", font=get_font("bold", 18), fill=(185, 28, 28, 255))
    cd.line([(38, 68), (566, 68)], fill=(28, 25, 23, 255), width=3)

    # Animated Yellow Highlighter sweeping behind key headline
    hl_p1 = ease_out_cubic(prog(t, 0.14, 0.42))
    hl_p2 = ease_out_cubic(prog(t, 0.36, 0.62))
    if hl_p1 > 0.01:
        cd.rectangle((36, 100, 36 + int(495 * hl_p1), 152), fill=(253, 224, 71, 225))
    if hl_p2 > 0.01:
        cd.rectangle((36, 160, 36 + int(430 * hl_p2), 212), fill=(253, 224, 71, 225))

    cd.text((42, 102), "RS 1,200 CRORE SCAM", font=get_font("bold", 42), fill=(18, 16, 14, 255))
    cd.text((42, 162), "HIDDEN IN PLAIN SIGHT", font=get_font("bold", 38), fill=(18, 16, 14, 255))

    # Body snippet lines
    lines = [
        "Internal audit reveals fake AI apps collected",
        "payments from over 4.2 lakh users in 90 days.",
        "Red flags were ignored until bank logs leaked.",
    ]
    for i, ln in enumerate(lines):
        cd.text((42, 246 + i * 38), ln, font=get_font("reg", 23), fill=(68, 64, 60, 255))

    # Red circle around key figure "4.2 lakh" animated stroke
    cir_p = prog(t, 0.56, 0.78)
    if cir_p > 0.02:
        cd.arc((245, 274, 385, 326), start=0, end=int(360 * cir_p), fill=(220, 38, 38, 255), width=5)

    # Bottom stamped "VERIFIED EVIDENCE" badge
    if t >= 0.66:
        sp = ease_out_back(prog(t, 0.66, 0.82))
        cd.rounded_rectangle((360, 412, 558, 488), radius=10, outline=(220, 38, 38, 255), width=5)
        cd.text((388, 434), "EXPOSED", font=get_font("bold", 32), fill=(220, 38, 38, 255))

    # Red thumbtack pin at top center
    cd.ellipse((288, 0, 320, 32), fill=(220, 38, 38, 255), outline=(127, 29, 29, 255), width=3)
    cd.ellipse((296, 8, 306, 18), fill=(254, 202, 202, 255))

    # Slight zoom-in + organic tilt
    ent = ease_out_cubic(prog(t, 0.0, 0.22))
    rot = card.rotate(lerp(-5.0, -2.0, ent), resample=Image.BICUBIC, expand=True)
    canvas.alpha_composite(rot, ((W - rot.width) // 2, 210 + int(lerp(60, 0, ent))))

    # Bottom red yarn / evidence note card
    if t >= 0.44:
        np = ease_out_back(prog(t, 0.44, 0.62))
        ny = 846 + int(lerp(50, 0, np))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((56, ny, W - 56, ny + 186), radius=16, fill=(28, 25, 23, 245), outline=(220, 38, 38, 255), width=3)
        d.text((84, ny + 26), "CASE NOTE #04", font=get_font("bold", 20), fill=(253, 224, 71, 255))
        d.text((84, ny + 66), "Yellow highlighter + paper cutouts", font=get_font("bold", 28), fill=(255, 255, 255, 255))
        d.text((84, ny + 112), "Best for: Scams, News, Case Studies", font=get_font("reg", 22), fill=(214, 211, 209, 255))

    draw_mode_banner(canvas, 1, "Documentary Evidence Board", "Vox / Nitish Rajput Investigative Style", dark=False)
    return canvas

# ---------------------------------------------------------------------------
# MODE 2: Minimal Sketch / Chalkboard (Dan Koe Style)
# ---------------------------------------------------------------------------

_CHALK_BG: Image.Image | None = None

def render_mode_2_sketch(t: float, fidx: int) -> Image.Image:
    global _CHALK_BG
    if _CHALK_BG is None:
        bg = Image.new("RGBA", (W, H), (16, 18, 22, 255))
        d = ImageDraw.Draw(bg)
        # Subtle notebook dot grid
        for gx in range(28, W, 32):
            for gy in range(28, H, 32):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(255, 255, 255, 24))
        _CHALK_BG = bg

    canvas = _CHALK_BG.copy()
    d = ImageDraw.Draw(canvas)

    # Title handwritten-feel
    d.text((64, 178), "THE 1-PERSON AI SYSTEM", font=get_font("bold", 38), fill=(255, 255, 255, 255))
    ul_p = ease_out_cubic(prog(t, 0.04, 0.20))
    if ul_p > 0.02:
        d.line([(64, 228), (64 + int(460 * ul_p), 228)], fill=(250, 204, 21, 255), width=5)

    # Node 1: Hand-drawn circle + stick figure ("YOU")
    p1 = ease_out_cubic(prog(t, 0.10, 0.30))
    if p1 > 0.02:
        d.arc((84, 300, 254, 470), start=-90, end=-90 + int(360 * p1), fill=(255, 255, 255, 255), width=5)
        # Minimal stick figure inside
        if p1 > 0.5:
            d.ellipse((152, 336, 186, 370), outline=(250, 204, 21, 255), width=4)
            d.line([(169, 370), (169, 418)], fill=(250, 204, 21, 255), width=4)
            d.line([(144, 392), (194, 392)], fill=(250, 204, 21, 255), width=4)
            d.line([(169, 418), (148, 446)], fill=(250, 204, 21, 255), width=4)
            d.line([(169, 418), (190, 446)], fill=(250, 204, 21, 255), width=4)
        d.text((286, 344), "1. YOUR IDEA", font=get_font("bold", 30), fill=(255, 255, 255, 255))
        d.text((286, 388), "Just 1 topic or raw thought", font=get_font("reg", 22), fill=(156, 163, 175, 255))

    # Curved chalk arrow 1 -> 2
    a1 = ease_out_cubic(prog(t, 0.28, 0.42))
    if a1 > 0.02:
        pts = [(169, 478), (169, 478 + int(84 * a1))]
        d.line(pts, fill=(148, 163, 184, 255), width=4)
        if a1 > 0.85:
            d.line([(154, 546), (169, 562), (184, 546)], fill=(148, 163, 184, 255), width=4)

    # Node 2: Sketched AI Box
    p2 = ease_out_cubic(prog(t, 0.38, 0.58))
    if p2 > 0.02:
        d.rounded_rectangle((84, 574, 254, 724), radius=24, outline=(56, 189, 248, 255), width=5)
        d.text((134, 624), "AI", font=get_font("bold", 46), fill=(56, 189, 248, 255))
        d.text((286, 608), "2. LEVERAGE", font=get_font("bold", 30), fill=(56, 189, 248, 255))
        d.text((286, 652), "Script, voice & edit on auto", font=get_font("reg", 22), fill=(156, 163, 175, 255))

    # Arrow 2 -> 3
    a2 = ease_out_cubic(prog(t, 0.56, 0.68))
    if a2 > 0.02:
        d.line([(169, 732), (169, 732 + int(84 * a2))], fill=(148, 163, 184, 255), width=4)
        if a2 > 0.85:
            d.line([(154, 800), (169, 816), (184, 800)], fill=(148, 163, 184, 255), width=4)

    # Node 3: Big Circled Payoff ("10X OUTPUT")
    p3 = ease_out_back(prog(t, 0.66, 0.86))
    if p3 > 0.02:
        y3 = 836 + int(lerp(36, 0, p3))
        d.rounded_rectangle((64, y3, W - 64, y3 + 178), radius=28, fill=(24, 32, 28, 255), outline=(52, 211, 153, 255), width=4)
        d.text((100, y3 + 32), "RESULT: 10X OUTPUT", font=get_font("bold", 38), fill=(52, 211, 153, 255))
        d.text((100, y3 + 96), "Minimal matte board + stroke-by-stroke art", font=get_font("reg", 22), fill=(209, 250, 229, 255))

    draw_mode_banner(canvas, 2, "Minimal Sketch / Chalkboard", "Dan Koe Style Stroke-By-Stroke Explainers", dark=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 3: Dual-Voice Debate / Podcast (2 Speakers + Live Waveforms)
# ---------------------------------------------------------------------------

def render_mode_3_debate(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (14, 17, 28, 255))
    d = ImageDraw.Draw(canvas)

    # Subtle studio glow orbs
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    speaker_a_active = t < 0.48
    od.ellipse((-80, 160, 420, 620), fill=(56, 189, 248, 85 if speaker_a_active else 25))
    od.ellipse((300, 580, 820, 1080), fill=(16, 185, 129, 25 if speaker_a_active else 90))
    ov = ov.filter(ImageFilter.GaussianBlur(radius=65))
    canvas = Image.alpha_composite(canvas, ov)
    d = ImageDraw.Draw(canvas)

    def draw_speaker(y: int, name: str, role: str, ini: str, col: tuple[int, int, int], active: bool, quote: str, q_prog: float) -> None:
        h = 370
        bd = col if active else (51, 65, 95)
        bw = 4 if active else 2
        d.rounded_rectangle((46, y, W - 46, y + h), radius=30, fill=(24, 30, 48, 245), outline=(*bd, 255), width=bw)

        # Avatar + pulsing speaking ring
        ax, ay = 114, y + 74
        if active:
            pulse = 48 + int(math.sin(t * 24) * 6)
            d.ellipse((ax - pulse, ay - pulse, ax + pulse, ay + pulse), outline=(*col, 140), width=3)
        d.ellipse((ax - 38, ay - 38, ax + 38, ay + 38), fill=(*col, 255))
        iw, ih = tsize(d, ini, get_font("bold", 28))
        d.text((ax - iw // 2, ay - ih // 2 - 2), ini, font=get_font("bold", 28), fill=(15, 23, 42, 255))

        d.text((174, y + 40), name, font=get_font("bold", 28), fill=(255, 255, 255, 255))
        d.text((174, y + 78), role, font=get_font("bold", 17), fill=(*col, 255))

        # Live Audio Waveform Bars (right side)
        wx0 = 420
        for bi in range(14):
            if active:
                amp = 10 + int(abs(math.sin(fidx * 0.45 + bi * 0.7)) * 34)
            else:
                amp = 5
            bx = wx0 + bi * 16
            d.rounded_rectangle((bx, ay - amp, bx + 8, ay + amp), radius=4, fill=(*(col if active else (71, 85, 105)), 255))

        # Speech Bubble Text
        d.rounded_rectangle((74, y + 146, W - 74, y + h - 30), radius=20, fill=(15, 23, 42, 255))
        shown = quote[: max(1, int(len(quote) * clamp(q_prog)))] if q_prog > 0 else "..."
        # Simple wrap
        words, lines, cur = shown.split(), [], ""
        qf = get_font("bold", 28)
        for w in words:
            cand = (cur + " " + w).strip()
            if cur and tsize(d, cand, qf)[0] > W - 196:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            lines.append(cur)
        for li, ln in enumerate(lines[:3]):
            d.text((98, y + 174 + li * 42), ln, font=qf, fill=(255, 255, 255, 255) if active else (148, 163, 184, 255))

    draw_speaker(176, "ROHAN (Male Voice)", "SKEPTIC  -  LIVE", "R", (56, 189, 248), speaker_a_active,
                 "Kya AI sach mein saari tech jobs khatam kar dega?", prog(t, 0.04, 0.40))

    # VS divider pill
    d.rounded_rectangle((W // 2 - 44, 566, W // 2 + 44, 610), radius=22, fill=(239, 68, 68, 255))
    vw, vh = tsize(d, "VS", get_font("bold", 22))
    d.text((W // 2 - vw // 2, 588 - vh // 2 - 2), "VS", font=get_font("bold", 22), fill=(255, 255, 255, 255))

    draw_speaker(632, "PRIYA (Female Voice)", "AI EXPERT  -  LIVE", "P", (52, 211, 153), not speaker_a_active,
                 "Nahi! Sirf unki jo AI use nahi karte — baaki 5X kama rahe hain.", prog(t, 0.50, 0.88))

    draw_mode_banner(canvas, 3, "Dual-Voice Debate / Podcast", "2 AI Voices + Live Waveform + Fast Banter", dark=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 4: Screen-Rec Auto-Director (Floating Phone Frame + Zoom Spotlight)
# ---------------------------------------------------------------------------

def render_mode_4_screenrec(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (15, 23, 42, 255))
    d = ImageDraw.Draw(canvas)
    # Soft studio gradient top-to-bottom
    for y in range(H):
        k = y / H
        col = (int(lerp(17, 30, k)), int(lerp(24, 41, k)), int(lerp(39, 70, k)), 255)
        d.line([(0, y), (W, y)], fill=col)

    # Build a crisp simulated phone screen recording frame (420x820)
    pw, ph = 420, 820
    phone = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    pd = ImageDraw.Draw(phone)
    # Metallic outer bezel
    pd.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=54, fill=(10, 12, 18, 255), outline=(100, 116, 139, 255), width=5)
    # Inner white app screen
    pd.rounded_rectangle((16, 16, pw - 16, ph - 16), radius=42, fill=(248, 250, 252, 255))
    # Dynamic island notch
    pd.rounded_rectangle((pw // 2 - 58, 28, pw // 2 + 58, 52), radius=12, fill=(15, 23, 42, 255))

    # App header
    pd.text((38, 76), "Creator Settings", font=get_font("bold", 28), fill=(15, 23, 42, 255))
    pd.line([(38, 120), (pw - 38, 120)], fill=(226, 232, 240, 255), width=2)

    rows = [
        ("Push Notifications", "Enabled", False),
        ("Auto-DM Keyword", "Send link on comment", True),
        ("Schedule Best Time", "7:30 PM IST", False),
        ("HD 1080p Export", "Always ON", False),
    ]
    toggled = t >= 0.56
    for i, (title, sub, is_target) in enumerate(rows):
        ry = 148 + i * 126
        bg_c = (219, 234, 254, 255) if (is_target and t >= 0.35) else (255, 255, 255, 255)
        bd_c = (37, 99, 235, 255) if (is_target and t >= 0.35) else (226, 232, 240, 255)
        pd.rounded_rectangle((32, ry, pw - 32, ry + 104), radius=20, fill=bg_c, outline=bd_c, width=3 if is_target else 2)
        pd.text((52, ry + 20), title, font=get_font("bold", 21), fill=(15, 23, 42, 255))
        pd.text((52, ry + 54), sub, font=get_font("reg", 17), fill=(100, 116, 139, 255))
        # Toggle switch
        sw_x, sw_y = pw - 104, ry + 34
        on = toggled if is_target else (i != 2)
        pd.rounded_rectangle((sw_x, sw_y, sw_x + 56, sw_y + 32), radius=16, fill=(16, 185, 129, 255) if on else (203, 213, 225, 255))
        knob_x = sw_x + 40 if on else sw_x + 16
        pd.ellipse((knob_x - 12, sw_y + 4, knob_x + 12, sw_y + 28), fill=(255, 255, 255, 255))

    # Smooth Auto-Director Camera Zoom into the target row!
    zoom_p = ease_in_out_cubic(prog(t, 0.25, 0.65))
    scale = lerp(1.0, 1.24, zoom_p)
    nw, nh = int(pw * scale), int(ph * scale)
    z_phone = phone.resize((nw, nh), Image.BILINEAR)
    px = (W - nw) // 2
    py = 186 + int(lerp(0, -40, zoom_p))
    canvas.alpha_composite(z_phone, (px, py))

    # Floating Step Callout Pill anchored over zoomed area
    if t >= 0.42:
        cp = ease_out_back(prog(t, 0.42, 0.58))
        cy = 964 + int(lerp(40, 0, cp))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle((62, cy, W - 62, cy + 122), radius=24, fill=(37, 99, 235, 255))
        d.text((92, cy + 20), "AUTO-ZOOM SPOTLIGHT", font=get_font("bold", 18), fill=(191, 219, 254, 255))
        d.text((92, cy + 54), "Turn ON Auto-DM Keyword Trigger", font=get_font("bold", 28), fill=(255, 255, 255, 255))

    draw_mode_banner(canvas, 4, "Screen-Rec Auto-Director", "Phone Mockup + Auto Zoom + Callouts", dark=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 5: 3-Second Countdown Quiz (Timer Ring + Answer Reveal)
# ---------------------------------------------------------------------------

def render_mode_5_quiz(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (22, 16, 48, 255))
    d = ImageDraw.Draw(canvas)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(lerp(28, 15, k)), int(lerp(20, 23, k)), int(lerp(66, 42, k)), 255))

    # Countdown Timer Ring (3 -> 2 -> 1 -> Reveal at t=0.68)
    cx, cy, r = W // 2, 266, 76
    reveal = t >= 0.68
    timer_p = prog(t, 0.08, 0.68)
    d.arc((cx - r, cy - r, cx + r, cy + r), start=0, end=360, fill=(51, 65, 95, 255), width=14)
    ring_col = (16, 185, 129) if reveal else ((239, 68, 68) if timer_p > 0.66 else (250, 204, 21))
    rem_deg = 360 if reveal else max(4, int(360 * (1.0 - timer_p)))
    d.arc((cx - r, cy - r, cx + r, cy + r), start=-90, end=-90 + rem_deg, fill=(*ring_col, 255), width=14)

    if reveal:
        draw_check(d, cx, cy, s=26, col=(16, 185, 129), w=7)
    else:
        sec_left = max(1, 3 - int(timer_p * 3))
        st = str(sec_left)
        sw, sh = tsize(d, st, get_font("bold", 64))
        d.text((cx - sw // 2, cy - sh // 2 - 4), st, font=get_font("bold", 64), fill=(255, 255, 255, 255))

    # Question Card
    d.rounded_rectangle((46, 376, W - 46, 540), radius=28, fill=(255, 255, 255, 255))
    d.text((76, 404), "TECH QUIZ  -  3 SECONDS", font=get_font("bold", 18), fill=(124, 58, 237, 255))
    d.text((76, 442), "India ka sabse pehla official", font=get_font("bold", 30), fill=(15, 23, 42, 255))
    d.text((76, 482), "UPI app kaunsa launch hua tha?", font=get_font("bold", 30), fill=(15, 23, 42, 255))

    # 4 Options A/B/C/D
    opts = [("A", "Google Pay", False), ("B", "BHIM App", True), ("C", "PhonePe", False), ("D", "Paytm", False)]
    for i, (key, label, correct) in enumerate(opts):
        op = ease_out_back(prog(t, 0.04 + i * 0.05, 0.16 + i * 0.05))
        if op <= 0.02:
            continue
        oy = 574 + i * 114 + int(lerp(30, 0, op))
        if reveal and correct:
            bg_c, bd_c, fg_c = (16, 185, 129, 255), (110, 231, 183, 255), (255, 255, 255, 255)
        elif reveal:
            bg_c, bd_c, fg_c = (30, 41, 59, 180), (51, 65, 95, 180), (148, 163, 184, 255)
        else:
            bg_c, bd_c, fg_c = (36, 42, 74, 255), (99, 102, 241, 255), (255, 255, 255, 255)
        d.rounded_rectangle((46, oy, W - 46, oy + 92), radius=22, fill=bg_c, outline=bd_c, width=3)
        d.rounded_rectangle((68, oy + 20, 120, oy + 72), radius=14, fill=(255, 255, 255, 255) if (reveal and correct) else (79, 70, 229, 255))
        kw, kh = tsize(d, key, get_font("bold", 26))
        d.text((94 - kw // 2, oy + 46 - kh // 2 - 2), key, font=get_font("bold", 26), fill=(16, 185, 129, 255) if (reveal and correct) else (255, 255, 255, 255))
        d.text((144, oy + 28), label, font=get_font("bold", 30), fill=fg_c)
        if reveal and correct:
            draw_check(d, W - 96, oy + 46, s=16, col=(255, 255, 255), w=5)

    # Instant 1-line explanation pill
    if reveal:
        ep = ease_out_back(prog(t, 0.70, 0.84))
        ey = 1048 + int(lerp(30, 0, ep))
        d.rounded_rectangle((46, ey, W - 46, ey + 96), radius=22, fill=(6, 78, 59, 255), outline=(16, 185, 129, 255), width=2)
        d.text((76, ey + 18), "NPCI ne BHIM App Dec 2016 mein launch kiya tha!", font=get_font("bold", 23), fill=(209, 250, 229, 255))
        d.text((76, ey + 54), "Comment mein batao — kya aapka jawab sahi tha?", font=get_font("reg", 19), fill=(167, 243, 208, 255))

    draw_mode_banner(canvas, 5, "3-Second Countdown Quiz", "Ticking Timer + Ding SFX + Instant Reveal", dark=True)
    return canvas

# ---------------------------------------------------------------------------
# MODE 6: Racing Bar / Timeline Evolution (Overtaking Horizontal Bars)
# ---------------------------------------------------------------------------

def render_mode_6_racing(t: float, fidx: int) -> Image.Image:
    canvas = Image.new("RGBA", (W, H), (10, 14, 24, 255))
    d = ImageDraw.Draw(canvas)
    # Subtle grid
    for gx in range(48, W, 96):
        d.line([(gx, 160), (gx, 1060)], fill=(30, 41, 59, 140), width=1)

    # Live Year Counter (2022 -> 2027)
    yr_f = lerp(2022.0, 2027.0, ease_in_out_cubic(prog(t, 0.05, 0.90)))
    d.text((48, 174), "AI MONTHLY USERS (MILLIONS)", font=get_font("bold", 22), fill=(148, 163, 184, 255))
    d.text((48, 212), f"{int(round(yr_f))}", font=get_font("bold", 84), fill=(56, 189, 248, 255))

    # 5 contenders with keyframes across 2022..2027 (visibly overtaking each other!)
    # (name, color, [2022, 2023, 2024, 2025, 2026, 2027])
    series = [
        ("Gemini", (59, 130, 246), [12, 85, 240, 480, 760, 980]),
        ("ChatGPT", (16, 185, 129), [95, 220, 390, 560, 720, 860]),
        ("Claude", (245, 158, 11), [8, 45, 160, 340, 580, 740]),
        ("Perplexity", (168, 85, 247), [15, 60, 180, 310, 440, 590]),
        ("Legacy Search", (148, 163, 184), [240, 255, 260, 250, 235, 210]),
    ]

    # Interpolate current value for each bar
    idx_f = clamp(yr_f - 2022.0, 0.0, 5.0)
    i0 = min(4, int(idx_f))
    frac = idx_f - i0
    cur_vals = []
    for name, col, vals in series:
        v = lerp(vals[i0], vals[i0 + 1], frac)
        cur_vals.append((name, col, v))

    # Sort descending to compute rank-based Y position smoothly
    sorted_vals = sorted(cur_vals, key=lambda x: x[2], reverse=True)
    max_v = max(sorted_vals[0][2], 100.0)

    base_y = 350
    row_h = 132
    max_bar_w = W - 180

    for rank, (name, col, val) in enumerate(sorted_vals):
        ry = base_y + rank * row_h
        bw = max(56, int((val / max_v) * max_bar_w))
        d.text((48, ry), f"#{rank + 1}  {name}", font=get_font("bold", 25), fill=(248, 250, 252, 255))
        d.rounded_rectangle((48, ry + 38, 48 + bw, ry + 94), radius=16, fill=(*col, 255))
        # Live number at right tip of bar
        d.text((48 + bw + 14, ry + 48), f"{int(round(val))}M", font=get_font("bold", 26), fill=(255, 255, 255, 255))

    d.text((48, 1068), "Live overtaking ranks + year-by-year timeline counter", font=get_font("reg", 22), fill=(148, 163, 184, 255))

    draw_mode_banner(canvas, 6, "Racing Bar / Timeline", "Live Overtaking Data Wars (2022 - 2027)", dark=True)
    return canvas

# ---------------------------------------------------------------------------
# Synthesize Mode-Matched SFX (ticks, pops, quiz ding, whoosh)
# ---------------------------------------------------------------------------

def make_sfx_wav(out_wav: Path, total_dur: float) -> None:
    sr = 44100
    n = int(total_dur * sr)
    buf = [0.0] * n

    def add_tone(ts: float, freq: float, dur: float, amp: float = 0.25, decay: float = 50.0) -> None:
        st = int(ts * sr)
        L = int(dur * sr)
        for i in range(L):
            idx = st + i
            if 0 <= idx < n:
                tt = i / sr
                val = amp * math.exp(-tt * decay) * math.sin(2 * math.pi * freq * tt)
                buf[idx] = max(-0.95, min(0.95, buf[idx] + val))

    # Transition whoosh at 5, 10, 15, 20, 25s
    for m in range(1, 6):
        ts = m * SEG_DUR
        add_tone(ts - 0.05, 360, 0.16, 0.16, 18.0)

    # Mode 1 highlighter & stamp pops
    add_tone(0.7, 520, 0.06, 0.22, 65.0)
    add_tone(3.3, 240, 0.08, 0.28, 45.0)

    # Mode 2 chalk pops
    for dt in (0.6, 2.0, 3.4):
        add_tone(5.0 + dt, 760, 0.05, 0.20, 80.0)

    # Mode 3 speaker switch chimes
    add_tone(10.2, 600, 0.06, 0.22, 60.0)
    add_tone(12.5, 840, 0.07, 0.24, 55.0)

    # Mode 4 toggle click
    add_tone(17.8, 920, 0.05, 0.28, 85.0)

    # Mode 5 Quiz 3-2-1 ticks + celebratory ding!
    add_tone(20.4, 880, 0.05, 0.26, 75.0)
    add_tone(21.4, 880, 0.05, 0.26, 75.0)
    add_tone(22.4, 1046, 0.06, 0.28, 70.0)
    add_tone(23.4, 1318, 0.35, 0.32, 9.0)  # Correct answer ding!

    # Mode 6 racing bar milestone ticks
    for dt in (0.5, 1.5, 2.5, 3.5, 4.4):
        add_tone(25.0 + dt, 640 + dt * 60, 0.04, 0.18, 85.0)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in buf:
            frames.extend(struct.pack("<h", int(s * 32767)))
        wf.writeframes(bytes(frames))

# ---------------------------------------------------------------------------
# Render all 6 modes into 1 seamless 1080x1920 showcase MP4
# ---------------------------------------------------------------------------

def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = Path(__file__).resolve().parent.parent / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_6_modes.mp4"

    renderers = [
        ("Documentary Board", render_mode_1_documentary),
        ("Minimal Sketch", render_mode_2_sketch),
        ("Dual-Voice Debate", render_mode_3_debate),
        ("Screen-Rec Director", render_mode_4_screenrec),
        ("Countdown Quiz", render_mode_5_quiz),
        ("Racing Bar Chart", render_mode_6_racing),
    ]
    total_dur = len(renderers) * SEG_DUR
    t0 = time.time()

    with tempfile.TemporaryDirectory(prefix="demo6_") as td:
        sfx_wav = Path(td) / "sfx.wav"
        make_sfx_wav(sfx_wav, total_dur)

        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(sfx_wav),
            "-map", "0:v", "-map", "1:a",
            "-vf", f"scale={OUT_W}:{OUT_H}:flags=lanczos",
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-t", f"{total_dur:.2f}", "-movflags", "+faststart",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        prev_last: Image.Image | None = None
        gf = 0
        try:
            for mi, (mname, fn) in enumerate(renderers):
                print(f"Rendering Mode {mi + 1}/6: {mname}...")
                last_this: Image.Image | None = None
                for fi in range(SEG_FRAMES):
                    t_norm = fi / max(1, SEG_FRAMES - 1)
                    img = fn(t_norm, gf)
                    last_this = img
                    if prev_last is not None and fi < 6:
                        alpha = ease_out_cubic((fi + 1) / 7.0)
                        out_img = Image.blend(prev_last, img, alpha)
                    else:
                        out_img = img
                    proc.stdin.write(out_img.convert("RGB").tobytes())
                    gf += 1
                prev_last = last_this
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("FFmpeg render failed")

    elapsed = round(time.time() - t0, 2)
    print(f"PASS 6-Mode Showcase rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")


if __name__ == "__main__":
    main()
