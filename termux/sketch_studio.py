#!/usr/bin/env python3
"""Minimal Sketch / Chalkboard Studio 1.0 (Dan Koe Style · 120 Themes · 14 Engines).

100% phone-native Pillow + FFmpeg stroke-by-stroke sketch explainer renderer:
- 120 contrast-verified board/notebook themes across 10 worlds (termux/sketch_themes.py)
- Organic hand-drawn stroke primitives (progressive lines, wobbly circles, curved arrows,
  stick figures, lightbulbs, hand-drawn underlines & checkmarks)
- 14 Distinct Structural Sketch Engines:
    1. sketch_hook        (giant thesis + hand-circled key word + sparks)
    2. stickman_journey   (stick-figure moving from Stuck -> Bridge -> Freedom)
    3. flywheel_loop      (3-node circular compounding flywheel with curved arrows)
    4. iceberg_depth      (waterline + visible tip vs 3 hidden deep layers)
    5. pyramid_hierarchy  (3-tier stacked chalk pyramid + side callout arrows)
    6. quadrant_matrix    (2x2 X/Y matrix with circled winning quadrant)
    7. versus_chalk       (split chalk board: crossed-out Old Way vs circled New Way)
    8. mindmap_hub        (central hub circle + 4 radiating hand-drawn branches)
    9. equation_formula   (visual chalk equation A + B = PAYOFF)
   10. growth_curve       (X/Y axes + exponential hockey-stick curve drawing live)
   11. funnel_filter      (3-stage hand-drawn funnel narrowing noise -> signal)
   12. step_ladder        (ascending 4-step chalk staircase + climbing stick-figure)
   13. notebook_list      (minimalist hand-checked action list)
   14. sketch_cta         (double-framed manifesto + circled keyword + creator handle)
- 4 HUD Worlds, 5 Transitions (including chalkboard wipe), 4 Caption Styles (zero ghosting)
- Procedural Chalk/Pen/Marker SFX + full InfoReel --job TTS sync & 40-reel anti-repeat ledger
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

import sketch_themes

VERSION = "1.0.0"
W, H = 720, 1280
OUT_W, OUT_H = 1080, 1920
FPS = 25
TRANS_FRAMES = 6
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

# ---------------------------------------------------------------------------
# Easing & math helpers
# ---------------------------------------------------------------------------


def _load_manual_controls(mode_key: str = "sketch_studio") -> dict:
    try:
        p = Path("/sdcard/Movies/NewsReel/assets/mode_controls.json")
        if p.exists():
            data = read_json(p, {}) or {}
            c = data.get(mode_key) or {}
            return {k: v for k, v in c.items() if v and str(v).lower() != "auto"}
    except Exception:
        pass
    return {}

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

def _btn_fg(bg: tuple[int, int, int]) -> tuple[int, int, int]:
    lum = 0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]
    return (15, 20, 28) if lum > 165 else (255, 255, 255)

# ---------------------------------------------------------------------------
# Validated Font Discovery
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
    mono = pick(mono_c) or reg
    hi = pick(hi_c) or bold
    _FONT_PATHS = {"reg": reg, "bold": bold, "mono": mono, "hi": hi}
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
# Organic Hand-Drawn Stroke Primitives (Progressive Drawing + Subtle Wobble)
# ---------------------------------------------------------------------------

def sketch_polyline(
    d: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    col: tuple[int, int, int],
    width: int = 5,
    progress: float = 1.0,
    wobble: float = 1.6,
    seed: int = 1,
    alpha: int = 255,
) -> None:
    p = clamp(progress)
    if p <= 0.01 or len(pts) < 2:
        return
    # Compute cumulative segment lengths
    segs = []
    total_len = 0.0
    for i in range(len(pts) - 1):
        dx = pts[i + 1][0] - pts[i][0]
        dy = pts[i + 1][1] - pts[i][1]
        L = math.hypot(dx, dy)
        segs.append((pts[i], pts[i + 1], L))
        total_len += L
    if total_len < 1.0:
        return

    target = total_len * p
    drawn = 0.0
    out_pts: list[tuple[float, float]] = []
    rng = random.Random(seed)
    step = 18.0
    for p0, p1, L in segs:
        if drawn >= target:
            break
        take = min(L, target - drawn)
        n_sub = max(2, int(take / step) + 1)
        for si in range(n_sub):
            u = (si / max(1, n_sub - 1)) * (take / max(1e-6, L))
            px = lerp(p0[0], p1[0], u)
            py = lerp(p0[1], p1[1], u)
            if 0 < si < n_sub - 1 and wobble > 0.1:
                px += rng.uniform(-wobble, wobble)
                py += rng.uniform(-wobble, wobble)
            out_pts.append((px, py))
        drawn += L
    if len(out_pts) >= 2:
        d.line(out_pts, fill=(*col, alpha), width=width, joint="curve")

def sketch_line(
    d: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    col: tuple[int, int, int],
    width: int = 5,
    progress: float = 1.0,
    wobble: float = 1.6,
    seed: int = 1,
) -> None:
    sketch_polyline(d, [p0, p1], col, width, progress, wobble, seed)

def sketch_rect(
    d: ImageDraw.ImageDraw,
    x: int,
    y: int,
    w: int,
    h: int,
    col: tuple[int, int, int],
    width: int = 5,
    progress: float = 1.0,
    wobble: float = 1.8,
    fill: tuple[int, int, int] | None = None,
    fill_alpha: int = 220,
    seed: int = 7,
) -> None:
    p = clamp(progress)
    if p <= 0.01:
        return
    if fill is not None and p > 0.15:
        d.rounded_rectangle((x + 3, y + 3, x + w - 3, y + h - 3), radius=14, fill=(*fill, int(fill_alpha * clamp((p - 0.15) / 0.4))))
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    sketch_polyline(d, pts, col, width, p, wobble, seed)

def sketch_ellipse(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    col: tuple[int, int, int],
    width: int = 5,
    progress: float = 1.0,
    wobble: float = 1.8,
    fill: tuple[int, int, int] | None = None,
    seed: int = 11,
) -> None:
    p = clamp(progress)
    if p <= 0.01:
        return
    if fill is not None and p > 0.2:
        d.ellipse((cx - rx + 3, cy - ry + 3, cx + rx - 3, cy + ry - 3), fill=(*fill, int(220 * clamp((p - 0.2) / 0.4))))
    rng = random.Random(seed)
    steps = 44
    n = max(2, int(steps * p) + 1)
    pts = []
    for i in range(n):
        ang = -math.pi / 2 + (2 * math.pi * 1.04) * (i / steps)
        j = rng.uniform(-wobble, wobble) if wobble > 0.1 else 0.0
        pts.append((cx + (rx + j) * math.cos(ang), cy + (ry + j) * math.sin(ang)))
    if len(pts) >= 2:
        d.line(pts, fill=(*col, 255), width=width, joint="curve")

def sketch_arrow(
    d: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    p1: tuple[float, float],
    col: tuple[int, int, int],
    width: int = 5,
    progress: float = 1.0,
    wobble: float = 1.5,
    curve: float = 0.0,
    seed: int = 19,
) -> None:
    p = clamp(progress)
    if p <= 0.01:
        return
    # Quadratic Bezier curve if curve != 0
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / L, dx / L
    ctrl = (mx + nx * curve, my + ny * curve)
    pts = []
    for i in range(19):
        u = i / 18.0
        bx = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * ctrl[0] + u ** 2 * p1[0]
        by = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * ctrl[1] + u ** 2 * p1[1]
        pts.append((bx, by))
    sketch_polyline(d, pts, col, width, p, wobble, seed)
    if p >= 0.85:
        a = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
        hl = 18
        h1 = (p1[0] - hl * math.cos(a - 0.55), p1[1] - hl * math.sin(a - 0.55))
        h2 = (p1[0] - hl * math.cos(a + 0.55), p1[1] - hl * math.sin(a + 0.55))
        d.line([h1, p1, h2], fill=(*col, 255), width=width, joint="curve")

def sketch_stickman(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    scale: float,
    col: tuple[int, int, int],
    pose: str = "stand",
    progress: float = 1.0,
    width: int = 5,
) -> None:
    p = clamp(progress)
    if p <= 0.02:
        return
    r = 22 * scale
    sketch_ellipse(d, cx, cy - 54 * scale, r, r, col, width, prog(p, 0.0, 0.35), wobble=1.2, seed=31)
    sketch_line(d, (cx, cy - 32 * scale), (cx, cy + 20 * scale), col, width, prog(p, 0.25, 0.55), wobble=1.0, seed=32)
    if pose == "celebrate":
        sketch_line(d, (cx, cy - 18 * scale), (cx - 32 * scale, cy - 42 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=33)
        sketch_line(d, (cx, cy - 18 * scale), (cx + 32 * scale, cy - 42 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=34)
    elif pose == "climb":
        sketch_line(d, (cx, cy - 18 * scale), (cx - 24 * scale, cy - 4 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=33)
        sketch_line(d, (cx, cy - 18 * scale), (cx + 28 * scale, cy - 34 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=34)
    else:
        sketch_line(d, (cx, cy - 18 * scale), (cx - 28 * scale, cy + 4 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=33)
        sketch_line(d, (cx, cy - 18 * scale), (cx + 28 * scale, cy + 4 * scale), col, width, prog(p, 0.45, 0.75), wobble=1.0, seed=34)
    sketch_line(d, (cx, cy + 20 * scale), (cx - 22 * scale, cy + 56 * scale), col, width, prog(p, 0.65, 1.0), wobble=1.0, seed=35)
    sketch_line(d, (cx, cy + 20 * scale), (cx + 22 * scale, cy + 56 * scale), col, width, prog(p, 0.65, 1.0), wobble=1.0, seed=36)

def sketch_check(d: ImageDraw.ImageDraw, cx: int, cy: int, s: int, col: tuple[int, int, int], width: int = 5, p: float = 1.0) -> None:
    pts = [(cx - int(s * 0.55), cy), (cx - int(s * 0.10), cy + int(s * 0.48)), (cx + int(s * 0.68), cy - int(s * 0.48))]
    sketch_polyline(d, pts, col, width, p, wobble=1.0, seed=41)

def sketch_cross(d: ImageDraw.ImageDraw, cx: int, cy: int, s: int, col: tuple[int, int, int], width: int = 5, p: float = 1.0) -> None:
    r = s // 2
    sketch_line(d, (cx - r, cy - r), (cx + r, cy + r), col, width, prog(p, 0.0, 0.55), wobble=1.0, seed=42)
    sketch_line(d, (cx + r, cy - r), (cx - r, cy + r), col, width, prog(p, 0.45, 1.0), wobble=1.0, seed=43)

def sketch_sparks(d: ImageDraw.ImageDraw, cx: int, cy: int, r: int, col: tuple[int, int, int], p: float) -> None:
    if p <= 0.05:
        return
    for ang_deg in (-55, -20, 20, 55, 125, 160, 200, 235):
        a = math.radians(ang_deg)
        p0 = (cx + r * math.cos(a), cy + r * math.sin(a))
        p1 = (cx + (r + 18 * p) * math.cos(a), cy + (r + 18 * p) * math.sin(a))
        d.line([p0, p1], fill=(*col, 235), width=4)

# ---------------------------------------------------------------------------
# Cached Board / Notebook Background Generator
# ---------------------------------------------------------------------------

_BG_CACHE: dict[str, Image.Image] = {}

def make_sketch_bg(theme: dict[str, Any]) -> Image.Image:
    tid = theme["id"]
    if tid in _BG_CACHE:
        return _BG_CACHE[tid].copy()

    bg = Image.new("RGBA", (W, H), (*theme["bg"], 255))
    d = ImageDraw.Draw(bg)
    tex = theme["texture"]
    gc = theme["grid"]

    if tex == "dot_grid":
        for gx in range(28, W, 32):
            for gy in range(28, H, 32):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=gc)
    elif tex == "notebook_ruled":
        for gy in range(72, H, 42):
            d.line([(36, gy), (W - 36, gy)], fill=gc, width=1)
        d.line([(72, 0), (72, H)], fill=(*theme["accent"], 58), width=2)
    elif tex == "graph_fine":
        for gx in range(0, W, 36):
            d.line([(gx, 0), (gx, H)], fill=gc, width=1)
        for gy in range(0, H, 36):
            d.line([(0, gy), (W, gy)], fill=gc, width=1)
    elif tex == "isometric_dots":
        for row, gy in enumerate(range(24, H, 32)):
            off = 18 if row % 2 else 0
            for gx in range(24 + off, W, 36):
                d.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=gc)
    elif tex == "chalk_dust":
        rng = random.Random(tid)
        tile = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        px = tile.load()
        for y in range(120):
            for x in range(120):
                v = 240 if theme["mode"] == "dark" else 40
                px[x, y] = (v, v, v, rng.randint(2, 11))
        dust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for gy in range(0, H, 120):
            for gx in range(0, W, 120):
                dust.paste(tile, (gx, gy))
        bg = Image.alpha_composite(bg, dust)

    # Subtle matte studio vignette
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vcol = (0, 0, 0, 115) if theme["mode"] == "dark" else (30, 26, 20, 48)
    vd.rectangle((0, 0, W, H), outline=vcol, width=48)
    vig = vig.filter(ImageFilter.GaussianBlur(radius=46))
    bg = Image.alpha_composite(bg, vig)

    if len(_BG_CACHE) > 4:
        _BG_CACHE.clear()
    _BG_CACHE[tid] = bg
    return bg.copy()

# ---------------------------------------------------------------------------
# 4 Distinct Sketch HUD Worlds
# ---------------------------------------------------------------------------

def draw_sketch_hud(canvas: Image.Image, theme: dict[str, Any], overall_p: float, idx: int, total: int, handle: str, title: str) -> None:
    style = theme.get("hud_style", "sketch_minimal")
    d = ImageDraw.Draw(canvas)
    h = _clean(handle)

    if style == "sketch_minimal":
        if h:
            f = get_font("mono", 16, h)
            tw, _ = tsize(d, h, f)
            d.text(((W - tw) // 2, 36), h, font=f, fill=(*theme["muted"], 180))
        return

    if style == "notebook_header":
        lbl = f"NOTE {idx + 1:02d} / {total:02d}"
        d.text((46, 34), lbl, font=get_font("mono", 17), fill=(*theme["accent"], 255))
        if h:
            f = get_font("mono", 16, h)
            tw, _ = tsize(d, h, f)
            d.text((W - 46 - tw, 34), h, font=f, fill=(*theme["muted"], 210))
        sketch_line(d, (46, 66), (W - 46, 66), theme["faint"], width=2, progress=1.0, wobble=1.0, seed=91)
        pw = int((W - 92) * clamp(overall_p))
        if pw > 6:
            sketch_line(d, (46, 66), (46 + pw, 66), theme["accent"], width=4, progress=1.0, wobble=0.9, seed=92)
        return

    if style == "chalk_tally":
        # Hand-drawn chalk tally marks for progress!
        for ti in range(min(total, 12)):
            tx = 46 + ti * 16
            col = theme["accent"] if ti <= idx else theme["faint"]
            d.line([(tx, 34), (tx + 3, 56)], fill=(*col, 255), width=3)
        if h:
            f = get_font("mono", 16, h)
            tw, _ = tsize(d, h, f)
            d.text((W - 46 - tw, 36), h, font=f, fill=(*theme["muted"], 210))
        return

    # blueprint_spec
    mf = get_font("mono", 16)
    d.text((46, 34), f"FIG {idx + 1:02d}/{total:02d}", font=mf, fill=(*theme["accent"], 255))
    if h:
        tw, _ = tsize(d, h, mf)
        d.text((W - 46 - tw, 34), h, font=mf, fill=(*theme["muted"], 210))
    # Blueprint corner ticks
    for cx, cy, dx, dy in ((28, 22, 18, 18), (W - 28, 22, -18, 18)):
        d.line([(cx, cy), (cx + dx, cy)], fill=(*theme["faint"], 200), width=2)
        d.line([(cx, cy), (cx, cy + dy)], fill=(*theme["faint"], 200), width=2)

# ---------------------------------------------------------------------------
# 4 Distinct Sketch Caption Styles (Drawn AFTER Transition -> Zero Ghosting)
# ---------------------------------------------------------------------------

def draw_sketch_captions(canvas: Image.Image, theme: dict[str, Any], caption_text: str, t_norm: float) -> None:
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
    style = theme.get("caption_style", "chalk_clean")
    halo = (10, 12, 16, 240) if theme["mode"] == "dark" else (255, 255, 255, 245)

    if style == "sketch_box":
        max_lw = max(tsize(d, " ".join(ln), f)[0] for ln in lines)
        bx0, by0 = (W - max_lw) // 2 - 26, base_y - 14
        bx1, by1 = (W + max_lw) // 2 + 26, base_y + len(lines) * line_h + 8
        sketch_rect(d, bx0, by0, bx1 - bx0, by1 - by0, theme["accent"], width=3, progress=1.0, wobble=1.2, fill=theme["surface"], fill_alpha=230, seed=77)

    for li, ln in enumerate(lines):
        lw, _ = tsize(d, " ".join(ln), f)
        cx = (W - lw) // 2
        cy = base_y + li * line_h
        for wi, word in enumerate(ln):
            is_act = (offsets[li] + wi) == active_in
            ww_w, wh_w = tsize(d, word, f)
            if style == "marker_highlight" and is_act:
                d.rounded_rectangle((cx - 8, cy - 2, cx + ww_w + 8, cy + wh_w + 8), radius=10, fill=(*theme["accent"], 255))
                d.text((cx, cy), word, font=f, fill=(*_btn_fg(theme["accent"]), 255))
            elif style == "minimal_underline":
                col = theme["accent"] if is_act else theme["ink"]
                d.text((cx, cy), word, font=f, fill=(*col, 255), stroke_width=4, stroke_fill=halo)
                if is_act:
                    sketch_line(d, (cx - 2, cy + wh_w + 6), (cx + ww_w + 2, cy + wh_w + 6), theme["accent"], width=4, progress=1.0, wobble=1.0, seed=88)
            else:
                col = theme["accent"] if is_act else theme["ink"]
                d.text((cx, cy), word, font=f, fill=(*col, 255), stroke_width=4, stroke_fill=halo)
            ww, _ = tsize(d, word + " ", f)
            cx += ww

# ---------------------------------------------------------------------------
# 14 STROKE-BY-STROKE SKETCH ENGINES (Dan Koe Style)
# ---------------------------------------------------------------------------

def render_sketch_hook(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Giant bold handwritten-feel thesis + hand-drawn circle around focal word + sparks."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    kicker = _clean(data.get("kicker", "READ THIS TWICE")).upper()[:26]
    kw, _ = tsize(d, kicker, get_font("mono", 20))
    d.text(((W - kw) // 2, 168), kicker, font=get_font("mono", 20), fill=(*theme["accent"], 255))
    sketch_line(d, ((W - kw) // 2, 200), ((W + kw) // 2, 200), theme["accent"], width=3, progress=ease_out_cubic(prog(t, 0.02, 0.18)), wobble=wb, seed=1)

    headline = _clean(data.get("headline", "Your Attention Is Your Real Currency"))
    hl_word = _clean(data.get("highlight", "")).lower()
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

    start_y = 290 if len(lines) >= 3 else 360
    for i, ln in enumerate(lines):
        lp = ease_out_back(prog(t, 0.06 + i * 0.12, 0.24 + i * 0.12))
        if lp <= 0.02:
            continue
        txt, f = fit_text(d, ln, "bold", 72, 40, W - 108)
        tw, th = tsize(d, txt, f)
        x = (W - tw) // 2
        y = start_y + i * 114 + int(lerp(36, 0, lp))
        is_hl = (i == len(lines) - 1) or (hl_word and hl_word in txt.lower())
        d.text((x, y), txt, font=f, fill=(*(theme["accent"] if is_hl else theme["ink"]), 255))
        if is_hl:
            cp = ease_out_cubic(prog(t, 0.22 + i * 0.12, 0.46 + i * 0.12))
            sketch_ellipse(d, W // 2, y + th // 2 + 4, tw // 2 + 34, th // 2 + 22, theme["accent"], width=sw, progress=cp, wobble=wb, seed=10 + i)
            if cp > 0.7:
                sketch_sparks(d, W // 2, y + th // 2, max(tw // 2 + 48, 90), theme["accent2"], prog(t, 0.50, 0.72))

    sub = _clean(data.get("subline", ""))
    if sub and t >= 0.48:
        sp = ease_out_cubic(prog(t, 0.48, 0.66))
        stxt, sf = fit_text(d, sub, "reg", 26, 18, W - 120)
        stw, _ = tsize(d, stxt, sf)
        d.text(((W - stw) // 2, start_y + len(lines) * 114 + 54 + int(lerp(18, 0, sp))), stxt, font=sf, fill=(*theme["muted"], 255))

def render_stickman_journey(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Stick-figure moving from Stuck/Before across a hand-drawn bridge to Freedom/After."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "The Shift Most People Miss"), "bold", 38, 24, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 128), title, font=tf, fill=(*theme["ink"], 255))
    sketch_line(d, ((W - tw) // 2, 178), ((W + tw) // 2, 178), theme["accent"], width=4, progress=prog(t, 0.04, 0.20), wobble=wb, seed=2)

    # Left island: BEFORE
    sketch_rect(d, 50, 260, 250, 280, theme["bad"], width=sw, progress=prog(t, 0.08, 0.28), wobble=wb, fill=theme["surface"], seed=21)
    sketch_stickman(d, 175, 365, 0.95, theme["muted"], "stand", prog(t, 0.14, 0.34), width=sw)
    b_lbl, bf = fit_text(d, data.get("left_label", "OLD TRAP"), "bold", 24, 17, 220)
    bw, _ = tsize(d, b_lbl, bf)
    d.text((175 - bw // 2, 466), b_lbl, font=bf, fill=(*theme["bad"], 255))
    b_sub, bsf = fit_text(d, data.get("left_sub", "Trading time"), "reg", 19, 14, 220)
    bsw, _ = tsize(d, b_sub, bsf)
    d.text((175 - bsw // 2, 498), b_sub, font=bsf, fill=(*theme["muted"], 255))

    # Curved bridge arrow across the middle
    sketch_arrow(d, (308, 380), (412, 380), theme["accent"], width=sw + 1, progress=ease_out_cubic(prog(t, 0.30, 0.52)), wobble=wb, curve=-45, seed=22)
    br_lbl, brf = fit_text(d, data.get("bridge_label", "SYSTEM"), "bold", 21, 15, 160)
    brw, _ = tsize(d, br_lbl, brf)
    if t >= 0.36:
        d.text((W // 2 - brw // 2, 304), br_lbl, font=brf, fill=(*theme["accent"], 255))

    # Right island: AFTER
    sketch_rect(d, 420, 260, 250, 280, theme["good"], width=sw, progress=prog(t, 0.44, 0.64), wobble=wb, fill=theme["surface"], seed=23)
    sketch_stickman(d, 545, 365, 1.0, theme["good"], "celebrate", prog(t, 0.52, 0.74), width=sw)
    r_lbl, rf = fit_text(d, data.get("right_label", "LEVERAGE"), "bold", 24, 17, 220)
    rw, _ = tsize(d, r_lbl, rf)
    d.text((545 - rw // 2, 466), r_lbl, font=rf, fill=(*theme["good"], 255))
    r_sub, rsf = fit_text(d, data.get("right_sub", "10X output"), "reg", 19, 14, 220)
    rsw, _ = tsize(d, r_sub, rsf)
    d.text((545 - rsw // 2, 498), r_sub, font=rsf, fill=(*theme["muted"], 255))

    # Bottom hand-drawn insight callout box
    if t >= 0.62:
        bp = ease_out_back(prog(t, 0.62, 0.80))
        by = 626 + int(lerp(36, 0, bp))
        sketch_rect(d, 54, by, W - 108, 230, theme["accent"], width=sw, progress=prog(t, 0.62, 0.78), wobble=wb, fill=theme["surface"], seed=24)
        d.text((86, by + 28), _clean(data.get("takeaway_tag", "KEY INSIGHT")).upper()[:22], font=get_font("mono", 18), fill=(*theme["accent"], 255))
        tlines = wrap_lines(d, data.get("takeaway", "Build once, let code and media work for you 24/7."), get_font("bold", 30), W - 172, 3)
        for li, ln in enumerate(tlines):
            d.text((86, by + 68 + li * 42), ln, font=get_font("bold", 30, ln), fill=(*theme["ink"], 255))

def render_flywheel_loop(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """3-Node Circular Compounding Flywheel with curved clockwise chalk arrows."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "The Compounding Flywheel"), "bold", 38, 24, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 126), title, font=tf, fill=(*theme["ink"], 255))

    nodes = (data.get("nodes") or [
        {"title": "1. LEARN", "sub": "Master 1 high-value skill"},
        {"title": "2. BUILD", "sub": "Turn it into digital assets"},
        {"title": "3. SHARE", "sub": "Attract audience & trust"},
    ])[:3]
    centers = [(W // 2, 336), (528, 704), (192, 704)]
    cols = [theme["accent"], theme["accent2"], theme["good"]]

    # Curved clockwise arrows connecting 0->1, 1->2, 2->0
    arrow_pairs = [
        ((466, 378), (540, 580), -58),
        ((410, 748), (310, 748), -44),
        ((180, 580), (254, 378), -58),
    ]
    for i, (p0, p1, crv) in enumerate(arrow_pairs):
        sketch_arrow(d, p0, p1, cols[i], width=sw, progress=ease_out_cubic(prog(t, 0.20 + i * 0.20, 0.38 + i * 0.20)), wobble=wb, curve=crv, seed=50 + i)

    for i, (cx, cy) in enumerate(centers):
        np = ease_out_cubic(prog(t, 0.06 + i * 0.20, 0.24 + i * 0.20))
        if np <= 0.02:
            continue
        sketch_ellipse(d, cx, cy, 134, 108, cols[i], width=sw, progress=np, wobble=wb, fill=theme["surface"], seed=60 + i)
        nd = nodes[i]
        nt, ntf = fit_text(d, nd.get("title", ""), "bold", 26, 17, 224)
        ntw, _ = tsize(d, nt, ntf)
        d.text((cx - ntw // 2, cy - 36), nt, font=ntf, fill=(*cols[i], 255))
        slines = wrap_lines(d, nd.get("sub", ""), get_font("reg", 19), 216, 2)
        for li, sl in enumerate(slines):
            slw, _ = tsize(d, sl, get_font("reg", 19, sl))
            d.text((cx - slw // 2, cy + 4 + li * 26), sl, font=get_font("reg", 19, sl), fill=(*theme["ink"], 255))

    # Center badge
    if t >= 0.72:
        cp = ease_out_back(prog(t, 0.72, 0.88))
        clbl, cf = fit_text(d, data.get("center", "REPEAT"), "bold", int(lerp(20, 32, clamp(cp))), 18, 220)
        cw, ch = tsize(d, clbl, cf)
        d.text((W // 2 - cw // 2, 554 - ch // 2), clbl, font=cf, fill=(*theme["accent"], 255))

def render_iceberg_depth(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Hand-drawn Iceberg: Waterline + Visible Tip vs 3 Deep Hidden Layers."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "What You See vs Reality"), "bold", 36, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 120), title, font=tf, fill=(*theme["ink"], 255))

    water_y = 434
    # Animated wavy waterline
    wp = ease_out_cubic(prog(t, 0.04, 0.24))
    wpts = [(40 + i * 32, water_y + int(math.sin(i * 1.1) * 7)) for i in range(21)]
    sketch_polyline(d, wpts, theme["accent2"], width=4, progress=wp, wobble=1.0, seed=71)
    d.text((50, water_y - 34), "SURFACE (10%)", font=get_font("mono", 16), fill=(*theme["accent2"], 255))
    d.text((50, water_y + 16), "HIDDEN (90%)", font=get_font("mono", 16), fill=(*theme["accent"], 255))

    # Visible Tip triangle
    tip_pts = [(W // 2, 226), (484, water_y - 4), (236, water_y - 4), (W // 2, 226)]
    sketch_polyline(d, tip_pts, theme["ink"], width=sw, progress=prog(t, 0.12, 0.34), wobble=wb, seed=72)
    tip_txt, tip_f = fit_text(d, data.get("tip", "Overnight Success"), "bold", 26, 17, 230)
    ttw, _ = tsize(d, tip_txt, tip_f)
    if t >= 0.22:
        d.text((W // 2 - ttw // 2, 344), tip_txt, font=tip_f, fill=(*theme["ink"], 255))

    # Underwater massive iceberg polygon
    bot_pts = [(236, water_y + 6), (484, water_y + 6), (618, 636), (512, 898), (208, 898), (102, 636), (236, water_y + 6)]
    sketch_polyline(d, bot_pts, theme["accent"], width=sw, progress=prog(t, 0.28, 0.56), wobble=wb, seed=73)

    layers = (data.get("hidden_layers") or [
        "1. Daily silent consistency",
        "2. 100+ failed experiments",
        "3. Deep systems & distribution",
    ])[:3]
    for i, lay in enumerate(layers):
        lp = ease_out_cubic(prog(t, 0.42 + i * 0.14, 0.58 + i * 0.14))
        if lp <= 0.02:
            continue
        ly = 508 + i * 124 + int(lerp(20, 0, lp))
        ltxt, lf = fit_text(d, lay, "bold", 26, 18, 430)
        lw, _ = tsize(d, ltxt, lf)
        d.text((W // 2 - lw // 2, ly), ltxt, font=lf, fill=(*theme["ink"], 255))
        if i < 2:
            sketch_line(d, (186, ly + 62), (W - 186, ly + 62), theme["faint"], width=2, progress=lp, wobble=1.2, seed=75 + i)

def render_pyramid_hierarchy(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """3-Tier Hand-Drawn Stacked Pyramid building from base to peak."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "The Mastery Pyramid"), "bold", 36, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 128), title, font=tf, fill=(*theme["ink"], 255))

    tiers = (data.get("tiers") or [
        {"name": "FOUNDATION", "desc": "Focus, Health & Daily Energy"},
        {"name": "SKILLS", "desc": "Writing, AI & Distribution"},
        {"name": "FREEDOM", "desc": "High-Leverage Solo Business"},
    ])[:3]
    # Draw bottom (tier 0), middle (tier 1), top (tier 2)
    polys = [
        [(68, 868), (652, 868), (558, 668), (162, 668), (68, 868)],
        [(168, 650), (552, 650), (458, 456), (262, 456), (168, 650)],
        [(268, 438), (452, 438), (W // 2, 232), (268, 438)],
    ]
    cols = [theme["muted"], theme["accent2"], theme["accent"]]
    text_ys = [730, 520, 344]
    max_ws = [440, 310, 175]

    for i in range(min(3, len(tiers))):
        tp = ease_out_cubic(prog(t, 0.08 + i * 0.24, 0.34 + i * 0.24))
        if tp <= 0.02:
            continue
        sketch_polyline(d, polys[i], cols[i], width=sw, progress=tp, wobble=wb, seed=80 + i)
        if tp > 0.45:
            tr = tiers[i]
            nm, nf = fit_text(d, tr.get("name", ""), "bold", 28 if i < 2 else 23, 16, max_ws[i])
            nw, _ = tsize(d, nm, nf)
            d.text((W // 2 - nw // 2, text_ys[i]), nm, font=nf, fill=(*cols[i], 255))
            ds, df = fit_text(d, tr.get("desc", ""), "reg", 21 if i < 2 else 17, 14, max_ws[i])
            dw, _ = tsize(d, ds, df)
            d.text((W // 2 - dw // 2, text_ys[i] + 38), ds, font=df, fill=(*theme["ink"], 255))

def render_quadrant_matrix(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """2x2 Hand-Drawn X/Y Axis Matrix with chalk highlight circling the winning quadrant."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "Where High Leverage Lives"), "bold", 35, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 122), title, font=tf, fill=(*theme["ink"], 255))

    cx, cy = W // 2, 540
    # X and Y axes with arrowheads
    sketch_arrow(d, (cx, 850), (cx, 220), theme["ink"], width=sw, progress=prog(t, 0.04, 0.24), wobble=wb, seed=91)
    sketch_arrow(d, (64, cy), (W - 64, cy), theme["ink"], width=sw, progress=prog(t, 0.10, 0.30), wobble=wb, seed=92)

    y_lbl = _clean(data.get("y_axis", "HIGH IMPACT")).upper()[:18]
    x_lbl = _clean(data.get("x_axis", "HIGH LEVERAGE")).upper()[:18]
    yw, _ = tsize(d, y_lbl, get_font("mono", 17))
    d.text((cx - yw // 2, 186), y_lbl, font=get_font("mono", 17), fill=(*theme["accent"], 255))
    xw, _ = tsize(d, x_lbl, get_font("mono", 17))
    d.text((W - 64 - xw, cy + 16), x_lbl, font=get_font("mono", 17), fill=(*theme["accent"], 255))

    # 4 Quadrants: TL, TR (winner), BL, BR
    quads = [
        (data.get("tl", "Hard Grind"), 206, 382, False),
        (data.get("tr", "SCALE ZONE"), 514, 382, True),
        (data.get("bl", "Time Waste"), 206, 696, False),
        (data.get("br", "Busy Work"), 514, 696, False),
    ]
    for i, (qlbl, qx, qy, is_win) in enumerate(quads):
        qp = ease_out_back(prog(t, 0.24 + i * 0.12, 0.40 + i * 0.12))
        if qp <= 0.02:
            continue
        lines = wrap_lines(d, qlbl, get_font("bold", 26 if is_win else 23), 220, 2)
        for li, ln in enumerate(lines):
            lw, _ = tsize(d, ln, get_font("bold", 26 if is_win else 23, ln))
            d.text((qx - lw // 2, qy - 24 + li * 34), ln, font=get_font("bold", 26 if is_win else 23, ln), fill=(*(theme["accent"] if is_win else theme["muted"]), 255))
        if is_win:
            sketch_ellipse(d, qx, qy, 126, 86, theme["accent"], width=sw + 1, progress=prog(t, 0.54, 0.78), wobble=wb, seed=96)
            if t >= 0.76:
                sketch_sparks(d, qx, qy, 134, theme["accent2"], prog(t, 0.76, 0.92))

def render_versus_chalk(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Split Chalkboard Comparison: Left/Top Old Way crossed out vs Right/Bottom New Way circled."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "Old Mindset vs New System"), "bold", 34, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 122), title, font=tf, fill=(*theme["ink"], 255))

    # Top block: OLD WAY (with animated red/bad hand-drawn strike)
    sketch_rect(d, 48, 194, W - 96, 316, theme["bad"], width=sw, progress=prog(t, 0.04, 0.22), wobble=wb, fill=theme["surface"], seed=101)
    d.text((78, 218), _clean(data.get("bad_title", "99% DO THIS")).upper()[:22], font=get_font("mono", 19), fill=(*theme["bad"], 255))
    bad_items = (data.get("bad_items") or ["Consume endlessly", "Wait for motivation", "Copy generic templates"])[:3]
    for i, it in enumerate(bad_items):
        iy = 266 + i * 74
        sketch_cross(d, 92, iy + 16, 18, theme["bad"], width=4, p=prog(t, 0.14 + i * 0.08, 0.26 + i * 0.08))
        txt, f = fit_text(d, it, "reg", 24, 17, W - 184)
        d.text((120, iy), txt, font=f, fill=(*theme["muted"], 255))

    # Hand-drawn arrow pointing down
    sketch_arrow(d, (W // 2, 518), (W // 2, 566), theme["accent"], width=sw, progress=prog(t, 0.34, 0.46), wobble=wb, seed=102)

    # Bottom block: NEW SYSTEM
    sketch_rect(d, 48, 574, W - 96, 342, theme["good"], width=sw, progress=prog(t, 0.40, 0.58), wobble=wb, fill=theme["surface"], seed=103)
    d.text((78, 598), _clean(data.get("good_title", "TOP 1% DO THIS")).upper()[:22], font=get_font("mono", 19), fill=(*theme["good"], 255))
    good_items = (data.get("good_items") or ["Create & ship daily", "Build repeatable systems", "Compound unique skills"])[:3]
    for i, it in enumerate(good_items):
        gp = prog(t, 0.52 + i * 0.10, 0.68 + i * 0.10)
        if gp <= 0.02:
            continue
        iy = 648 + i * 82
        sketch_check(d, 92, iy + 16, 20, theme["good"], width=5, p=gp)
        txt, f = fit_text(d, it, "bold", 25, 17, W - 184)
        d.text((122, iy), txt, font=f, fill=(*theme["ink"], 255))

def render_mindmap_hub(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Central hand-drawn hub circle with 4 radiating curved branches."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "4 Pillars Breakdown"), "bold", 34, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 120), title, font=tf, fill=(*theme["ink"], 255))

    cx, cy = W // 2, 540
    # Center hub
    sketch_ellipse(d, cx, cy, 118, 92, theme["accent"], width=sw + 1, progress=prog(t, 0.04, 0.22), wobble=wb, fill=theme["surface"], seed=110)
    hub_lines = wrap_lines(d, data.get("center", "CORE SYSTEM"), get_font("bold", 26), 190, 2)
    for li, hl in enumerate(hub_lines):
        hw, _ = tsize(d, hl, get_font("bold", 26, hl))
        d.text((cx - hw // 2, cy - 26 + li * 32), hl, font=get_font("bold", 26, hl), fill=(*theme["accent"], 255))

    branches = (data.get("branches") or [
        {"title": "Clarity", "sub": "Pick 1 sharp problem"},
        {"title": "Speed", "sub": "Automate boring steps"},
        {"title": "Proof", "sub": "Show real outcomes"},
        {"title": "Scale", "sub": "Repeat every week"},
    ])[:4]
    b_pos = [(164, 290), (556, 290), (164, 790), (556, 790)]
    starts = [(cx - 72, cy - 68), (cx + 72, cy - 68), (cx - 72, cy + 68), (cx + 72, cy + 68)]
    ends = [(210, 356), (510, 356), (210, 724), (510, 724)]
    cols = [theme["accent2"], theme["good"], theme["accent"], theme["accent2"]]

    for i, br in enumerate(branches):
        bp = ease_out_cubic(prog(t, 0.18 + i * 0.15, 0.36 + i * 0.15))
        if bp <= 0.02:
            continue
        sketch_arrow(d, starts[i], ends[i], cols[i], width=4, progress=bp, wobble=wb, curve=18 if i % 2 == 0 else -18, seed=112 + i)
        bx, by = b_pos[i]
        sketch_rect(d, bx - 126, by - 64, 252, 128, cols[i], width=4, progress=bp, wobble=wb, fill=theme["surface"], seed=116 + i)
        bt, btf = fit_text(d, br.get("title", ""), "bold", 24, 17, 224)
        btw, _ = tsize(d, bt, btf)
        d.text((bx - btw // 2, by - 42), bt, font=btf, fill=(*cols[i], 255))
        slines = wrap_lines(d, br.get("sub", ""), get_font("reg", 18), 220, 2)
        for li, sl in enumerate(slines):
            slw, _ = tsize(d, sl, get_font("reg", 18, sl))
            d.text((bx - slw // 2, by - 4 + li * 24), sl, font=get_font("reg", 18, sl), fill=(*theme["ink"], 255))

def render_equation_formula(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Visual Chalk Formula: [PART A] + [PART B] = [BIG CIRCLED PAYOFF]."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "The Simple Formula"), "bold", 34, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 126), title, font=tf, fill=(*theme["ink"], 255))

    # Box A
    sketch_rect(d, 74, 214, W - 148, 152, theme["accent2"], width=sw, progress=prog(t, 0.06, 0.24), wobble=wb, fill=theme["surface"], seed=121)
    a_t, af = fit_text(d, data.get("part_a", "Deep Skill"), "bold", 38, 22, W - 200)
    aw, _ = tsize(d, a_t, af)
    d.text((W // 2 - aw // 2, 250), a_t, font=af, fill=(*theme["accent2"], 255))
    a_s, asf = fit_text(d, data.get("sub_a", "Solve one painful problem"), "reg", 20, 15, W - 200)
    asw, _ = tsize(d, a_s, asf)
    d.text((W // 2 - asw // 2, 306), a_s, font=asf, fill=(*theme["muted"], 255))

    # Giant + sign
    op = _clean(data.get("operator", "+"))[:2] or "+"
    if t >= 0.24:
        ow, _ = tsize(d, op, get_font("bold", 56))
        d.text((W // 2 - ow // 2, 378), op, font=get_font("bold", 56), fill=(*theme["accent"], 255))

    # Box B
    sketch_rect(d, 74, 456, W - 148, 152, theme["ink"], width=sw, progress=prog(t, 0.28, 0.48), wobble=wb, fill=theme["surface"], seed=122)
    b_t, bf = fit_text(d, data.get("part_b", "AI Leverage"), "bold", 38, 22, W - 200)
    bw, _ = tsize(d, b_t, bf)
    d.text((W // 2 - bw // 2, 492), b_t, font=bf, fill=(*theme["ink"], 255))
    b_s, bsf = fit_text(d, data.get("sub_b", "Automate delivery at scale"), "reg", 20, 15, W - 200)
    bsw, _ = tsize(d, b_s, bsf)
    d.text((W // 2 - bsw // 2, 548), b_s, font=bsf, fill=(*theme["muted"], 255))

    # Giant = sign
    if t >= 0.50:
        ew, _ = tsize(d, "=", get_font("bold", 56))
        d.text((W // 2 - ew // 2, 616), "=", font=get_font("bold", 56), fill=(*theme["accent"], 255))

    # Payoff Result Ellipse
    rp = ease_out_cubic(prog(t, 0.54, 0.78))
    if rp > 0.02:
        sketch_ellipse(d, W // 2, 804, 286, 108, theme["accent"], width=sw + 2, progress=rp, wobble=wb, fill=theme["surface"], seed=123)
        res_t, rf = fit_text(d, data.get("result", "UNFAIR ADVANTAGE"), "bold", 42, 24, 480)
        rw, _ = tsize(d, res_t, rf)
        d.text((W // 2 - rw // 2, 764), res_t, font=rf, fill=(*theme["accent"], 255))
        res_s, rsf = fit_text(d, data.get("sub_result", "Results compound while you sleep"), "reg", 20, 15, 450)
        rsw, _ = tsize(d, res_s, rsf)
        d.text((W // 2 - rsw // 2, 824), res_s, font=rsf, fill=(*theme["ink"], 255))
        if rp > 0.75:
            sketch_sparks(d, W // 2, 804, 294, theme["accent2"], prog(t, 0.74, 0.92))

def render_growth_curve(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Hand-drawn X/Y Axes with exponential hockey-stick curve drawing stroke-by-stroke."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "The Compounding Curve"), "bold", 36, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 122), title, font=tf, fill=(*theme["ink"], 255))

    x0, y0, x1, y1 = 92, 820, 646, 248
    sketch_arrow(d, (x0, y0), (x0, y1), theme["ink"], width=sw, progress=prog(t, 0.04, 0.20), wobble=wb, seed=131)
    sketch_arrow(d, (x0, y0), (x1, y0), theme["ink"], width=sw, progress=prog(t, 0.08, 0.24), wobble=wb, seed=132)

    d.text((x0 + 16, y1 - 8), _clean(data.get("y_label", "RESULTS")).upper()[:16], font=get_font("mono", 18), fill=(*theme["accent"], 255))
    xl = _clean(data.get("x_label", "TIME & CONSISTENCY")).upper()[:20]
    xw, _ = tsize(d, xl, get_font("mono", 18))
    d.text((x1 - xw, y0 + 18), xl, font=get_font("mono", 18), fill=(*theme["muted"], 255))

    # Dashed linear expectation line
    if t >= 0.16:
        for di in range(0, 14, 2):
            u0, u1 = di / 14.0, (di + 1) / 14.0
            d.line([(lerp(x0, x1 - 40, u0), lerp(y0, y1 + 180, u0)), (lerp(x0, x1 - 40, u1), lerp(y0, y1 + 180, u1))], fill=(*theme["faint"], 210), width=3)

    # Exponential curve points
    curve_pts = []
    for i in range(41):
        u = i / 40.0
        px = lerp(x0 + 6, x1 - 24, u)
        py = lerp(y0 - 6, y1 + 24, u ** 3.1)
        curve_pts.append((px, py))
    cp = ease_in_out_cubic(prog(t, 0.20, 0.78))
    sketch_polyline(d, curve_pts, theme["accent"], width=sw + 2, progress=cp, wobble=1.1, seed=133)

    # Dip callout
    if t >= 0.42:
        d_lbl, df = fit_text(d, data.get("dip_label", "Most quit here"), "bold", 22, 16, 230)
        d.text((190, 690), d_lbl, font=df, fill=(*theme["bad"], 255))
        sketch_arrow(d, (280, 722), (310, 768), theme["bad"], width=4, progress=prog(t, 0.42, 0.56), wobble=wb, seed=134)

    # Breakthrough callout at top-right
    if t >= 0.68:
        p_lbl, pf = fit_text(d, data.get("peak_label", "BREAKTHROUGH!"), "bold", 26, 18, 280)
        d.text((280, 290), p_lbl, font=pf, fill=(*theme["good"], 255))
        sketch_arrow(d, (500, 326), (596, 296), theme["good"], width=4, progress=prog(t, 0.68, 0.84), wobble=wb, seed=135)
        sketch_ellipse(d, x1 - 24, y1 + 24, 22, 22, theme["good"], width=4, progress=prog(t, 0.74, 0.88), wobble=1.0, seed=136)

def render_funnel_filter(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """3-Stage Hand-Drawn Funnel narrowing Noise -> Process -> 1 High-Leverage Outcome."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "Filter Noise To Signal"), "bold", 36, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 124), title, font=tf, fill=(*theme["ink"], 255))

    stages = (data.get("stages") or [
        {"label": "100 IDEAS", "sub": "Raw research & trends"},
        {"label": "10 DRAFTS", "sub": "Tested hooks & scripts"},
        {"label": "1 VIRAL HIT", "sub": "High-retention winner"},
    ])[:3]
    traps = [
        [(62, 224), (658, 224), (584, 396), (136, 396), (62, 224)],
        [(144, 422), (576, 422), (502, 594), (218, 594), (144, 422)],
        [(226, 620), (494, 620), (434, 792), (286, 792), (226, 620)],
    ]
    cols = [theme["muted"], theme["accent2"], theme["accent"]]
    for i in range(min(3, len(stages))):
        sp = ease_out_cubic(prog(t, 0.06 + i * 0.22, 0.30 + i * 0.22))
        if sp <= 0.02:
            continue
        sketch_polyline(d, traps[i], cols[i], width=sw, progress=sp, wobble=wb, seed=140 + i)
        st = stages[i]
        ly = 276 + i * 198
        lt, lf = fit_text(d, st.get("label", ""), "bold", 30 if i < 2 else 26, 17, 460 - i * 110)
        lw, _ = tsize(d, lt, lf)
        d.text((W // 2 - lw // 2, ly), lt, font=lf, fill=(*cols[i], 255))
        ls, lsf = fit_text(d, st.get("sub", ""), "reg", 20, 14, 420 - i * 95)
        lsw, _ = tsize(d, ls, lsf)
        d.text((W // 2 - lsw // 2, ly + 42), ls, font=lsf, fill=(*theme["ink"], 255))

    if t >= 0.72:
        sketch_arrow(d, (W // 2, 804), (W // 2, 868), theme["good"], width=sw, progress=prog(t, 0.72, 0.84), wobble=wb, seed=145)
        out_t, of = fit_text(d, data.get("output", "PURE LEVERAGE"), "bold", 32, 20, W - 120)
        ow, _ = tsize(d, out_t, of)
        d.text((W // 2 - ow // 2, 882), out_t, font=of, fill=(*theme["good"], 255))

def render_step_ladder(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Ascending 4-Step Hand-Drawn Staircase with stick-figure climbing to the top."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "4 Levels Of Growth"), "bold", 36, 22, W - 92)
    tw, _ = tsize(d, title, tf)
    d.text(((W - tw) // 2, 122), title, font=tf, fill=(*theme["ink"], 255))

    steps = (data.get("steps") or [
        {"lvl": "LVL 1", "title": "Learn Basics"},
        {"lvl": "LVL 2", "title": "Ship Daily"},
        {"lvl": "LVL 3", "title": "Automate Flow"},
        {"lvl": "LVL 4", "title": "Own Audience"},
    ])[:4]

    # Staircase polyline bottom-left to top-right
    stair_pts = []
    step_w, step_h = 148, 138
    base_x, base_y = 62, 856
    for i in range(4):
        sx = base_x + i * step_w
        sy = base_y - i * step_h
        stair_pts.append((sx, sy))
        stair_pts.append((sx + step_w, sy))
        if i < 3:
            stair_pts.append((sx + step_w, sy - step_h))
    sketch_polyline(d, stair_pts, theme["accent"], width=sw + 1, progress=ease_out_cubic(prog(t, 0.04, 0.68)), wobble=wb, seed=151)

    for i, st in enumerate(steps):
        sp = prog(t, 0.12 + i * 0.16, 0.30 + i * 0.16)
        if sp <= 0.02:
            continue
        sx = base_x + i * step_w + 10
        sy = base_y - i * step_h
        d.text((sx, sy + 14), _clean(st.get("lvl", f"0{i+1}")).upper()[:8], font=get_font("mono", 16), fill=(*theme["accent"], 255))
        lines = wrap_lines(d, st.get("title", ""), get_font("bold", 21), step_w - 8, 2)
        for li, ln in enumerate(lines):
            d.text((sx, sy + 38 + li * 26), ln, font=get_font("bold", 21, ln), fill=(*theme["ink"], 255))

    # Stick-figure climbing smoothly up the stairs!
    climb_p = ease_in_out_cubic(prog(t, 0.16, 0.84))
    idx_f = climb_p * 3.0
    si = min(2, int(idx_f))
    fr = idx_f - si
    fx = lerp(base_x + si * step_w + 70, base_x + (si + 1) * step_w + 70, fr)
    fy = lerp(base_y - si * step_h - 62, base_y - (si + 1) * step_h - 62, fr) - int(math.sin(fr * math.pi) * 26)
    sketch_stickman(d, fx, fy, 0.72, theme["good"] if climb_p > 0.85 else theme["ink"], "celebrate" if climb_p > 0.88 else "climb", 1.0, width=4)

def render_notebook_list(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Minimalist Hand-Drawn Action Checklist ticking off live."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    title, tf = fit_text(d, data.get("title", "Your Daily Checklist"), "bold", 38, 24, W - 96)
    d.text((54, 126), title, font=tf, fill=(*theme["ink"], 255))
    tw, _ = tsize(d, title, tf)
    sketch_line(d, (54, 178), (54 + min(tw, W - 108), 178), theme["accent"], width=4, progress=prog(t, 0.04, 0.22), wobble=wb, seed=161)

    items = (data.get("items") or [
        {"title": "Write 1 clear idea every morning", "sub": "No distractions for first 45 mins"},
        {"title": "Turn it into a visual system", "sub": "Diagrams beat walls of text"},
        {"title": "Publish & track retention", "sub": "Double down on what holds attention"},
        {"title": "Repeat for 90 days straight", "sub": "Compounding kicks in silently"},
    ])[:4]
    for i, it in enumerate(items):
        ip = ease_out_back(prog(t, 0.08 + i * 0.16, 0.26 + i * 0.16))
        if ip <= 0.02:
            continue
        iy = 236 + i * 176 + int(lerp(24, 0, ip))
        sketch_rect(d, 54, iy, 52, 52, theme["accent"], width=4, progress=1.0, wobble=1.2, seed=162 + i)
        ck_p = prog(t, 0.18 + i * 0.16, 0.30 + i * 0.16)
        if ck_p > 0.02:
            sketch_check(d, 80, iy + 26, 28, theme["good"], width=5, p=ck_p)
        t_txt, tf2 = fit_text(d, it.get("title", ""), "bold", 27, 18, W - 180)
        d.text((130, iy + 2), t_txt, font=tf2, fill=(*theme["ink"], 255))
        s_txt, sf2 = fit_text(d, it.get("sub", ""), "reg", 20, 15, W - 180)
        d.text((130, iy + 40), s_txt, font=sf2, fill=(*theme["muted"], 255))
        sketch_line(d, (54, iy + 114), (W - 54, iy + 114), theme["faint"], width=2, progress=ip, wobble=0.9, seed=166 + i)

def render_sketch_cta(canvas: Image.Image, theme: dict[str, Any], data: dict[str, Any], t: float, fidx: int) -> None:
    """Double-framed hand-drawn manifesto takeaway + circled keyword + creator handle."""
    d = ImageDraw.Draw(canvas)
    wb, sw = theme["wobble"], theme["stroke_w"]
    sketch_rect(d, 48, 156, W - 96, 754, theme["accent"], width=sw, progress=prog(t, 0.04, 0.24), wobble=wb, fill=theme["surface"], seed=171)
    sketch_rect(d, 62, 170, W - 124, 726, theme["faint"], width=2, progress=prog(t, 0.10, 0.30), wobble=wb, seed=172)

    d.text((92, 206), _clean(data.get("tag", "FINAL NOTE")).upper()[:22], font=get_font("mono", 19), fill=(*theme["accent"], 255))
    manifesto = _clean(data.get("takeaway", "Save this framework and start building your 1-person system today."))
    mf = get_font("bold", 38, manifesto)
    mlines = wrap_lines(d, manifesto, mf, W - 184, 4)
    for i, ln in enumerate(mlines):
        lp = ease_out_cubic(prog(t, 0.14 + i * 0.09, 0.30 + i * 0.09))
        if lp <= 0.02:
            continue
        ly = 258 + i * 56 + int(lerp(18, 0, lp))
        d.text((92, ly), ln, font=mf, fill=(*theme["ink"], 255))
        if i == 0:
            tw, th = tsize(d, ln, mf)
            sketch_line(d, (92, ly + th + 6), (92 + tw, ly + th + 6), theme["accent"], width=4, progress=prog(t, 0.28, 0.46), wobble=wb, seed=173)

    # Circled Keyword CTA
    kw = _clean(data.get("keyword", "SYSTEM")).upper()[:14]
    if t >= 0.42:
        d.text((92, 560), _clean(data.get("cta_sub", "Comment this word for the full blueprint:")), font=get_font("reg", 22), fill=(*theme["muted"], 255))
        kf = get_font("bold", 48, kw)
        ktw, kth = tsize(d, kw, kf)
        d.text((W // 2 - ktw // 2, 624), kw, font=kf, fill=(*theme["accent"], 255))
        sketch_ellipse(d, W // 2, 624 + kth // 2 + 4, max(120, ktw // 2 + 46), 46, theme["accent"], width=sw, progress=prog(t, 0.48, 0.72), wobble=wb, seed=174)
        sketch_sparks(d, W // 2, 654, max(136, ktw // 2 + 60), theme["accent2"], prog(t, 0.70, 0.88))

    # Creator Handle footer
    hnd, hf = fit_text(d, data.get("handle", "@TechWadh"), "bold", 28, 19, W - 184)
    hw, _ = tsize(d, hnd, hf)
    d.text((W // 2 - hw // 2, 796), hnd, font=hf, fill=(*theme["ink"], 255))
    bio, bf = fit_text(d, data.get("bio", "Follow for daily visual breakdowns"), "reg", 20, 15, W - 184)
    bw, _ = tsize(d, bio, bf)
    d.text((W // 2 - bw // 2, 838), bio, font=bf, fill=(*theme["muted"], 255))

SKETCH_RENDERERS = {
    "sketch_hook": render_sketch_hook,
    "stickman_journey": render_stickman_journey,
    "flywheel_loop": render_flywheel_loop,
    "iceberg_depth": render_iceberg_depth,
    "pyramid_hierarchy": render_pyramid_hierarchy,
    "quadrant_matrix": render_quadrant_matrix,
    "versus_chalk": render_versus_chalk,
    "mindmap_hub": render_mindmap_hub,
    "equation_formula": render_equation_formula,
    "growth_curve": render_growth_curve,
    "funnel_filter": render_funnel_filter,
    "step_ladder": render_step_ladder,
    "notebook_list": render_notebook_list,
    "sketch_cta": render_sketch_cta,
}

SKETCH_SFX_EVENTS = {
    "sketch_hook": [(0.06, "chalk"), (0.30, "chalk"), (0.52, "tap")],
    "stickman_journey": [(0.12, "chalk"), (0.34, "chalk"), (0.54, "chalk"), (0.68, "tap")],
    "flywheel_loop": [(0.08, "chalk"), (0.28, "chalk"), (0.48, "chalk"), (0.74, "tap")],
    "iceberg_depth": [(0.08, "chalk"), (0.30, "chalk"), (0.56, "tap")],
    "pyramid_hierarchy": [(0.10, "chalk"), (0.34, "chalk"), (0.58, "chalk")],
    "quadrant_matrix": [(0.08, "chalk"), (0.56, "chalk"), (0.76, "tap")],
    "versus_chalk": [(0.08, "chalk"), (0.42, "chalk"), (0.62, "tap")],
    "mindmap_hub": [(0.08, "chalk"), (0.24, "tap"), (0.40, "tap"), (0.56, "tap")],
    "equation_formula": [(0.08, "chalk"), (0.32, "chalk"), (0.58, "chalk"), (0.76, "tap")],
    "growth_curve": [(0.08, "chalk"), (0.24, "chalk"), (0.72, "tap")],
    "funnel_filter": [(0.08, "chalk"), (0.30, "chalk"), (0.54, "chalk"), (0.74, "tap")],
    "step_ladder": [(0.10, "chalk"), (0.32, "tap"), (0.52, "tap"), (0.72, "tap")],
    "notebook_list": [(0.18, "tap"), (0.34, "tap"), (0.50, "tap"), (0.66, "tap")],
    "sketch_cta": [(0.08, "chalk"), (0.50, "chalk"), (0.72, "tap")],
}

# ---------------------------------------------------------------------------
# 5 Sketch Transitions (including Board Wipe!)
# ---------------------------------------------------------------------------

def apply_sketch_transition(prev_img: Image.Image, curr_img: Image.Image, p: float, kind: str) -> Image.Image:
    p = ease_out_cubic(clamp(p))
    if kind == "crossfade":
        return Image.blend(prev_img, curr_img, p)
    if kind == "slide_up":
        out = Image.new("RGBA", (W, H))
        dy = int(H * p)
        out.paste(prev_img, (0, -dy))
        out.paste(curr_img, (0, H - dy))
        return out
    if kind == "zoom_punch":
        scale = lerp(1.07, 1.0, p)
        nw, nh = int(W * scale), int(H * scale)
        z = curr_img.resize((nw, nh), Image.BILINEAR)
        crop = z.crop(((nw - W) // 2, (nh - H) // 2, (nw + W) // 2, (nh + H) // 2))
        return Image.blend(prev_img, crop, p)
    if kind == "wipe_erase":
        # Chalkboard horizontal eraser wipe reveal
        split_x = int(W * p)
        out = prev_img.copy()
        if split_x > 0:
            out.paste(curr_img.crop((0, 0, split_x, H)), (0, 0))
        return out
    # page_slide
    out = Image.new("RGBA", (W, H))
    dx = int(W * p)
    out.paste(prev_img, (-dx, 0))
    out.paste(curr_img, (W - dx, 0))
    return out

# ---------------------------------------------------------------------------
# Procedural Chalk / Pen Scratch + Board Wipe SFX
# ---------------------------------------------------------------------------

def synthesize_sketch_sfx(out_wav: Path, total_dur: float, events: list[tuple[float, str]]) -> None:
    sr = 44100
    n = max(1, int(total_dur * sr))
    buf = [0.0] * n
    rng = random.Random(77)

    for ts, kind in events:
        st = max(0, int(ts * sr))
        if kind == "chalk":
            # Organic chalk/pen stroke scratch on matte board
            L = int(0.24 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi) ** 1.2
                    raw = rng.uniform(-1, 1)
                    prev = prev * 0.65 + raw * 0.35
                    grit = 0.6 + 0.4 * math.sin(2 * math.pi * 24 * (i / sr))
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.13 * env * grit * prev))
        elif kind == "wipe":
            L = int(0.18 * sr)
            prev = 0.0
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    u = i / L
                    env = math.sin(u * math.pi) ** 1.6
                    prev = prev * 0.80 + rng.uniform(-1, 1) * 0.20
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.16 * env * prev))
        else:  # crisp chalk tap / pop
            L = int(0.05 * sr)
            for i in range(L):
                idx = st + i
                if 0 <= idx < n:
                    t = i / sr
                    env = math.exp(-t * 95.0)
                    buf[idx] = max(-0.95, min(0.95, buf[idx] + 0.22 * env * math.sin(2 * math.pi * 740 * t)))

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
        raise ValueError("No scenes provided in Minimal Sketch Studio spec")

    out_mp4 = Path(out_mp4).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    handle = str(spec.get("handle", "")).strip()
    title = str(spec.get("title", "")).strip()

    theme = sketch_themes.pick_sketch_theme(
        world=str(spec.get("sketch_world") or ""),
        recent_ids=recent_themes,
        explicit_id=spec.get("theme_id"),
        seed_text=f"{title} {scenes[0].get('caption', '')}",
    )
    trans_kind = str(spec.get("transition") or theme["transition"])

    plan = []
    cur_t = 0.0
    sfx_events: list[tuple[float, str]] = []
    audio_entries: list[tuple[Path | None, float]] = []

    for idx, sc in enumerate(scenes):
        stype = str(sc.get("type", "sketch_hook"))
        if stype not in SKETCH_RENDERERS:
            stype = "sketch_hook"
        apath = scene_audios[idx] if (scene_audios and idx < len(scene_audios)) else None
        dur = max(2.0, probe_duration(apath) + 0.22) if apath is not None else max(2.0, float(sc.get("duration", 4.0)))
        n_frames = max(12, int(round(dur * FPS)))
        actual_dur = n_frames / FPS
        if idx > 0:
            sfx_events.append((cur_t - 0.05, "wipe"))
        for nt, sk in SKETCH_SFX_EVENTS.get(stype, []):
            sfx_events.append((cur_t + nt * actual_dur, sk))
        plan.append((idx, stype, sc, n_frames, actual_dur))
        audio_entries.append((apath, actual_dur))
        cur_t += actual_dur

    total_dur = cur_t
    total_frames = sum(p[3] for p in plan)
    rw, rh = (540, 960) if preview else (OUT_W, OUT_H)

    with tempfile.TemporaryDirectory(prefix="sketch_studio_") as tmpdir:
        tmp = Path(tmpdir)
        sfx_wav = tmp / "sketch_sfx.wav"
        synthesize_sketch_sfx(sfx_wav, total_dur, sfx_events)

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
                "[1:a]volume=0.78[sfx];[2:a]volume=1.05[vo];[3:a]volume=0.09[bgm];[vo][sfx][bgm]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]",
                "-map", "0:v", "-map", "[a]",
            ]
        elif has_voice:
            cmd += ["-i", str(vo_wav)]
            cmd += [
                "-filter_complex",
                "[1:a]volume=0.78[sfx];[2:a]volume=1.05[vo];[vo][sfx]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]",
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
                renderer = SKETCH_RENDERERS[stype]
                caption = str(sc.get("caption", ""))
                data = sc.get("data", {})
                last_ui_this: Image.Image | None = None

                for fi in range(n_frames):
                    t_norm = fi / max(1, n_frames - 1)
                    overall_p = global_frame / max(1, total_frames - 1)
                    board = make_sketch_bg(theme)
                    renderer(board, theme, data, t_norm, global_frame)
                    last_ui_this = board

                    if prev_ui is not None and fi < TRANS_FRAMES:
                        composed = apply_sketch_transition(prev_ui, board, (fi + 1) / (TRANS_FRAMES + 1), trans_kind)
                    else:
                        composed = board.copy()

                    draw_sketch_hud(composed, theme, overall_p, idx, len(plan), handle, title)
                    if caption:
                        draw_sketch_captions(composed, theme, caption, t_norm)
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
            raise RuntimeError("FFmpeg render failed in sketch_studio")

    return {
        "version": VERSION,
        "theme_id": theme["id"],
        "sketch_world": theme["world"],
        "texture": theme["texture"],
        "hud_style": theme["hud_style"],
        "transition": trans_kind,
        "caption_style": theme["caption_style"],
        "total_themes": len(sketch_themes.SKETCH_THEMES),
        "total_engines": len(SKETCH_RENDERERS),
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
    title = str(plan_obj.get("title_en", "Visual Breakdown"))
    lines = "\n".join(str(s.get("caption_roman") or s.get("line", "")) for s in plan_obj.get("scenes", []))
    (job_dir / "caption.txt").write_text(f"{title}\n\n{lines}\n", encoding="utf-8")

def run_inforeel_job(job_dir: Path, preview: bool = False) -> None:
    job_dir = job_dir.resolve()
    status_file = job_dir / ("motion_preview.status" if preview else "render.status")
    progress_file = job_dir / ("sketch_studio_preview_progress.json" if preview else "sketch_studio_progress.json")
    lock_path = Path(tempfile.gettempdir()) / f"sketchstudio_{job_dir.name}.lock"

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
            hist_file = assets_dir / "sketch_studio_history.json"
            hist = read_json(hist_file, [])
            recent = [h.get("theme_id") for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]

            default_cycle = [
                "sketch_hook", "stickman_journey", "flywheel_loop", "iceberg_depth",
                "quadrant_matrix", "equation_formula", "growth_curve", "pyramid_hierarchy",
                "versus_chalk", "mindmap_hub", "funnel_filter", "step_ladder",
                "notebook_list", "sketch_cta",
            ]
            spec_scenes = []
            scene_audios: list[Path | None] = []
            for i, sc in enumerate(plan_obj["scenes"]):
                sk = sc.get("sketch") if isinstance(sc.get("sketch"), dict) else (sc.get("ui") if isinstance(sc.get("ui"), dict) else {})
                stype = str(sk.get("type") or "").strip()
                if stype not in SKETCH_RENDERERS:
                    stype = "sketch_cta" if i == len(plan_obj["scenes"]) - 1 else default_cycle[i % len(default_cycle)]
                data = sk.get("data") if isinstance(sk.get("data"), dict) else {}
                caption = str(sc.get("caption_roman") or sc.get("caption_en") or sc.get("line") or "").strip()
                spec_scenes.append({"type": stype, "duration": 4.0, "caption": caption, "data": data})
                scene_audios.append(find_scene_audio(job_dir, i + 1))

            spec = {
                "title": str(plan_obj.get("title_en", "")),
                "sketch_world": plan_obj.get("sketch_world"),
                "theme_id": plan_obj.get("theme_id"),
                "handle": handle,
                "scenes": spec_scenes,
            }
            out_mp4 = job_dir / ("sketch_studio_preview.mp4" if preview else "final.mp4")
            cover_jpg = None if preview else (job_dir / "cover.jpg")

            bgm = None
            if not preview:
                for name in ("bgm_calm.mp3", "bgm_tech.mp3", "bgm_upbeat.mp3", "bgm.mp3"):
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
                atomic_write(job_dir / "sketch_studio_layout.json", info)
                hist = [h for h in hist if isinstance(h, dict) and h.get("job") != job_dir.name]
                hist.append({"job": job_dir.name, "theme_id": info["theme_id"], "world": info["sketch_world"]})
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
        print(f"{VERSION} pillow themes={len(sketch_themes.SKETCH_THEMES)} engines={len(SKETCH_RENDERERS)}")
        return
    if len(sys.argv) < 3:
        print("Usage: python sketch_studio.py --job <job_dir> [--preview]")
        sys.exit(1)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    info = render_project(spec, Path(sys.argv[2]), preview="--preview" in sys.argv[3:])
    print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
