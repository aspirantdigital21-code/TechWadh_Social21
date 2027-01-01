import os
import re
import json
import math
import random
import shutil
import subprocess
import tempfile
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from versus_themes import VERSUS_THEMES
except Exception:
    VERSUS_THEMES = {"geo_map": {"accent": (250, 204, 21)}}

from versus_map_helper import build_flag_map_canvas

W, H = 1080, 1920
FPS = 24
WORK_DIR = os.path.join(BASE_DIR, "_versus_cache")
os.makedirs(WORK_DIR, exist_ok=True)

_FONT_CACHE = {}


def get_font(size):
    size = int(size)
    if size in _FONT_CACHE:
        return _FONT_CACHE[size]
    candidates = [
        "/system/fonts/Roboto-Black.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size)
                _FONT_CACHE[size] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _FONT_CACHE[size] = f
    return f


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_out_back(x):
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return 3.0 * x * x - 2.0 * x * x * x


def auto_fetch_image(query, out_path):
    """Auto-fetch image using project's existing termux/imgsearch.py if available."""
    if os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
        return out_path
    imgsearch_py = os.path.join(BASE_DIR, "imgsearch.py")
    if not os.path.exists(imgsearch_py) or not query:
        return None
    try:
        for cmd in [
            [sys.executable, imgsearch_py, query, out_path],
            [sys.executable, imgsearch_py, "--query", query, "--out", out_path],
        ]:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=25)
            if res.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 1000:
                return out_path
    except Exception:
        pass
    return None


def auto_generate_tts(text, out_audio):
    """Auto-generate voiceover using project's termux/tts.py or edge-tts fallback."""
    if not text:
        return None
    tts_py = os.path.join(BASE_DIR, "tts.py")
    if os.path.exists(tts_py):
        try:
            for cmd in [
                [sys.executable, tts_py, text, out_audio],
                [sys.executable, tts_py, "--text", text, "--out", out_audio],
            ]:
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
                if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
                    return out_audio
        except Exception:
            pass
    if shutil.which("edge-tts"):
        try:
            cmd = ["edge-tts", "--voice", "hi-IN-MadhurNeural", "--text", text, "--write-media", out_audio]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
                return out_audio
        except Exception:
            pass
    return None


def get_audio_duration(audio_path, default_dur=2.5):
    if not audio_path or not os.path.exists(audio_path):
        return default_dur
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
        )
        return max(1.8, float(res.stdout.strip()) + 0.18)
    except Exception:
        return default_dur


def load_cutout(path, target_size=(740, 740)):
    if not path or not os.path.exists(path):
        return None
    try:
        img = Image.open(path).convert("RGBA")
        img = ImageOps.contain(img, target_size, Image.Resampling.LANCZOS)
        pad = 36
        canvas = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
        shadow_mask = img.split()[3].filter(ImageFilter.GaussianBlur(radius=12))
        shadow_img = Image.new("RGBA", img.size, (0, 0, 0, 165))
        canvas.paste(shadow_img, (pad, pad + 16), shadow_mask)
        canvas.paste(img, (pad, pad), img)
        return canvas
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Smart Side Matching & Plan.json -> Viral Beat Conversion
# ---------------------------------------------------------------------------

KNOWN_ALIASES = {
    "uttar pradesh": ["uttar pradesh", "up", "u.p."],
    "maharashtra": ["maharashtra", "mh"],
    "madhya pradesh": ["madhya pradesh", "mp", "m.p."],
    "united states": ["united states", "usa", "us", "u.s.", "america", "american"],
    "usa": ["usa", "us", "u.s.", "united states", "america", "american"],
    "india": ["india", "indian", "bharat"],
    "united kingdom": ["united kingdom", "uk", "u.k.", "britain", "british"],
    "uk": ["uk", "u.k.", "united kingdom", "britain", "british"],
    "uae": ["uae", "u.a.e.", "dubai", "emirates"],
    "new york": ["new york", "nyc", "ny"],
    "delhi": ["delhi", "new delhi"],
}


def _build_aliases(label):
    low = label.lower().strip()
    aliases = {low}
    if low in KNOWN_ALIASES:
        aliases.update(KNOWN_ALIASES[low])
    words = [w for w in re.findall(r"[a-z0-9]+", low) if len(w) >= 3]
    if len(words) >= 2:
        acronym = "".join(w[0] for w in words)
        if len(acronym) >= 2:
            aliases.add(acronym)
    aliases.update(words)
    return aliases


def _match_side(text, left_aliases, right_aliases):
    if not text:
        return None
    low = text.lower()
    tokens = set(re.findall(r"[a-z0-9\.]+", low))
    l_hit = any((a in tokens if len(a) <= 3 else a in low) for a in left_aliases)
    r_hit = any((a in tokens if len(a) <= 3 else a in low) for a in right_aliases)
    if l_hit and not r_hit:
        return "left"
    if r_hit and not l_hit:
        return "right"
    return None


def _parse_side_labels(data):
    left = str(data.get("left_label") or "").strip()
    right = str(data.get("right_label") or "").strip()
    if left and right:
        return [left, right]

    candidates = [str(data.get("title_en") or "")]
    for sc in data.get("scenes") or []:
        candidates.append(str(sc.get("caption_en") or ""))

    for text in candidates:
        parts = re.split(r"\bvs\.?\b", text, flags=re.IGNORECASE)
        if len(parts) >= 2:
            def _clean(p):
                p = re.sub(
                    r"\b(comparison|showdown|battle|face[- ]?off|clash|compared|state|city|country)\b",
                    "",
                    p,
                    flags=re.IGNORECASE,
                )
                return re.sub(r"[^A-Za-z0-9\s\-&]", "", p).strip()

            l_clean = _clean(parts[0])
            r_clean = _clean(parts[1])
            if l_clean and r_clean:
                return [l_clean, r_clean]
    return ["India", "USA"]


def _convert_plan_scenes_to_beats(data, side_labels):
    scenes = data.get("scenes") or []
    if not scenes:
        return []

    left_aliases = _build_aliases(side_labels[0])
    right_aliases = _build_aliases(side_labels[1])
    raw_beats = []

    for idx, sc in enumerate(scenes):
        mot = sc.get("motion") or {}
        layout = str(mot.get("layout") or "").lower()
        caption = str(sc.get("caption_en") or "").strip()
        headline = str(mot.get("headline") or "").strip()
        label = str(sc.get("label") or "").strip()
        vo = str(sc.get("line") or "").strip()
        items = mot.get("items") or []
        steps = mot.get("steps") or []

        # Skip pure generic intro/outro hero cards when we have real scenes
        is_edge_hero = (idx == 0 or idx == len(scenes) - 1) and layout == "hero" and not items and not steps
        if is_edge_hero:
            continue

        # Case 1: Scene has items (>= 2)
        if len(items) >= 2:
            i0_val = str(items[0].get("value") or items[0].get("label") or "").strip()
            i0_lbl = str(items[0].get("label") or "").strip()
            i1_val = str(items[1].get("value") or items[1].get("label") or "").strip()
            i1_lbl = str(items[1].get("label") or "").strip()

            s0 = _match_side(f"{i0_lbl} {i0_val}", left_aliases, right_aliases)
            s1 = _match_side(f"{i1_lbl} {i1_val}", left_aliases, right_aliases)
            scene_side = _match_side(f"{caption} {headline} {label}", left_aliases, right_aliases)

            # Subcase 1A: True Left vs Right comparison (opposite sides, or explicit comparison without single-side lock)
            if (s0 and s1 and s0 != s1) or (layout == "comparison" and not (s0 and s0 == s1) and not scene_side):
                if s0 == "right" and s1 == "left":
                    left_val, right_val = i1_val, i0_val
                else:
                    left_val, right_val = i0_val, i1_val

                raw_beats.append({
                    "side": "left",
                    "title": left_val,
                    "kicker": caption if len(caption.split()) <= 2 else "",
                    "vo": vo,
                    "image_query": f"{side_labels[0]} {left_val} transparent PNG",
                    "duration": 2.5,
                })
                raw_beats.append({
                    "side": "right",
                    "title": right_val,
                    "kicker": "",
                    "vo": "",
                    "image_query": f"{side_labels[1]} {right_val} transparent PNG",
                    "duration": 2.5,
                })
                continue

            # Subcase 1B: Single-side metric scene (e.g., UP: 19.98 Cr + 1st Rank, or Maharashtra: ~12.87 Cr + 3rd)
            resolved_side = scene_side or s0 or s1 or ("left" if len(raw_beats) % 2 == 0 else "right")
            kicker_txt = f"{i1_val} {i1_lbl}".strip() if len(f"{i1_val} {i1_lbl}".split()) <= 2 else i1_val
            raw_beats.append({
                "side": resolved_side,
                "title": i0_val,
                "kicker": kicker_txt,
                "vo": vo,
                "image_query": f"{side_labels[0 if resolved_side == 'left' else 1]} {caption} transparent PNG",
                "duration": 2.6,
            })
            continue

        # Case 2: Steps containing "Side: Value" (e.g., ["India: TCS", "USA: Apple"])
        colon_steps = [st for st in steps if ":" in str(st)]
        if len(colon_steps) >= 2:
            matched_steps = []
            for st in colon_steps[:2]:
                prefix, val = str(st).split(":", 1)
                st_side = _match_side(prefix, left_aliases, right_aliases)
                matched_steps.append((st_side, val.strip()))
            if matched_steps[0][0] != matched_steps[1][0]:
                s_a = matched_steps[0][0] or "left"
                s_b = matched_steps[1][0] or ("right" if s_a == "left" else "left")
                raw_beats.append({
                    "side": s_a,
                    "title": matched_steps[0][1],
                    "kicker": caption if len(caption.split()) <= 2 else "",
                    "vo": vo,
                    "image_query": f"{side_labels[0 if s_a == 'left' else 1]} {matched_steps[0][1]} transparent PNG",
                    "duration": 2.5,
                })
                raw_beats.append({
                    "side": s_b,
                    "title": matched_steps[1][1],
                    "kicker": "",
                    "vo": "",
                    "image_query": f"{side_labels[0 if s_b == 'left' else 1]} {matched_steps[1][1]} transparent PNG",
                    "duration": 2.5,
                })
                continue

        # Case 3: General single beat fallback
        resolved_side = _match_side(f"{caption} {headline} {label}", left_aliases, right_aliases)
        if not resolved_side:
            resolved_side = "left" if len(raw_beats) % 2 == 0 else "right"
        raw_beats.append({
            "side": resolved_side,
            "title": caption or headline or label,
            "kicker": "",
            "vo": vo,
            "image_query": f"{side_labels[0 if resolved_side == 'left' else 1]} {caption} transparent PNG",
            "duration": 2.5,
        })

    # If filtering dropped too much, fall back to keeping all scenes
    if len(raw_beats) < 2:
        raw_beats = []
        for idx, sc in enumerate(scenes):
            raw_beats.append({
                "side": "left" if idx % 2 == 0 else "right",
                "title": str(sc.get("caption_en") or "").strip(),
                "kicker": "",
                "vo": str(sc.get("line") or "").strip(),
                "image_query": f"{sc.get('caption_en', '')} transparent PNG",
                "duration": 2.5,
            })

    # Assign varied viral typography styles & dynamic anchor positions
    style_cycle = ["brush", "outline", "split", "brush", "outline"]
    pos_cycle = ["bottom", "top", "split", "bottom", "top"]
    for i, b in enumerate(raw_beats):
        if b.get("kicker"):
            b["style"] = "split"
            b["pos"] = "split"
        else:
            b["style"] = style_cycle[i % len(style_cycle)]
            b["pos"] = pos_cycle[i % len(pos_cycle)]
    return raw_beats


# ---------------------------------------------------------------------------
# Auto-Fit Wrapping & Viral Kinetic Typography Pre-Rendering
# ---------------------------------------------------------------------------

def _fit_wrapped_text(text, max_width=900, max_lines=2, start_size=88, min_size=44):
    """Auto-wrap into <= max_lines and auto-shrink font so text NEVER clips edges."""
    clean = re.sub(r"\s+", " ", str(text or "").strip()).upper()
    if not clean:
        return [], get_font(start_size)

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def _measure(s, font):
        bb = tmp.textbbox((0, 0), s, font=font, stroke_width=6)
        return bb[2] - bb[0]

    def _wrap_for_font(font):
        words = clean.split(" ")
        if _measure(clean, font) <= max_width or len(words) == 1:
            return [clean]
        # Try balanced 2-line split minimizing max line width
        if max_lines >= 2:
            best = None
            best_w = 10 ** 9
            for k in range(1, len(words)):
                l1 = " ".join(words[:k])
                l2 = " ".join(words[k:])
                mw = max(_measure(l1, font), _measure(l2, font))
                if mw < best_w:
                    best_w = mw
                    best = [l1, l2]
            if best:
                return best
        return [clean]

    for sz in range(start_size, min_size - 1, -4):
        font = get_font(sz)
        lines = _wrap_for_font(font)
        if all(_measure(ln, font) <= max_width for ln in lines):
            return lines, font

    font = get_font(min_size)
    return _wrap_for_font(font), font


def _build_torn_brush_overlay(text, seed=1, start_size=82, max_width=880):
    """Pre-render jagged torn-edge yellow highlighter tape + heavy dark text + comic sparks."""
    lines, font = _fit_wrapped_text(text, max_width=max_width, max_lines=2, start_size=start_size, min_size=42)
    if not lines:
        return None, None

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    line_metrics = []
    max_lw = 0
    total_lh = 0
    line_gap = 12
    for ln in lines:
        bb = tmp.textbbox((0, 0), ln, font=font)
        lw = bb[2] - bb[0]
        lh = bb[3] - bb[1]
        line_metrics.append((ln, lw, lh, bb[0], bb[1]))
        max_lw = max(max_lw, lw)
        total_lh += lh
    total_lh += line_gap * max(0, len(lines) - 1)

    pad_x, pad_y = 48, 28
    extra_margin = 36
    bw = max_lw + pad_x * 2
    bh = total_lh + pad_y * 2
    cw = bw + extra_margin * 2
    ch = bh + extra_margin * 2

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    rng = random.Random(seed * 131 + len(text))

    x0, y0 = extra_margin, extra_margin
    x1, y1 = x0 + bw, y0 + bh

    # Build torn highlighter brush polygon (subtle wavy top/bottom + jagged torn left/right ends)
    pts = []
    # Top edge
    steps_x = max(8, bw // 45)
    for i in range(steps_x + 1):
        t = i / steps_x
        px = x0 + bw * t
        py = y0 + rng.uniform(-4.5, 4.5)
        pts.append((px, py))
    # Jagged right end
    steps_y = 6
    for i in range(1, steps_y):
        t = i / steps_y
        jag = rng.uniform(-16, 12) if i % 2 == 1 else rng.uniform(2, 16)
        pts.append((x1 + jag, y0 + bh * t))
    # Bottom edge
    for i in range(steps_x, -1, -1):
        t = i / steps_x
        px = x0 + bw * t
        py = y1 + rng.uniform(-4.5, 4.5)
        pts.append((px, py))
    # Jagged left end
    for i in range(steps_y - 1, 0, -1):
        t = i / steps_y
        jag = rng.uniform(-16, -2) if i % 2 == 1 else rng.uniform(-8, 12)
        pts.append((x0 + jag, y0 + bh * t))

    # Drop shadow under brush tape
    shadow_pts = [(px + 6, py + 10) for px, py in pts]
    d.polygon(shadow_pts, fill=(0, 0, 0, 145))
    # Vibrant highlighter yellow fill
    d.polygon(pts, fill=(250, 204, 21, 252))

    # Draw heavy dark text centered inside the tape
    cur_y = y0 + pad_y
    for ln, lw, lh, ox, oy in line_metrics:
        tx = x0 + (bw - lw) // 2 - ox
        ty = cur_y - oy
        d.text((tx, ty), ln, font=font, fill=(12, 18, 32, 255))
        cur_y += lh + line_gap

    # Build white comic spark rays (\ | /) at top-right corner
    sparks = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    sx, sy = x1 + 4, y0 + 2
    spark_rays = [
        ((sx - 18, sy - 10), (sx - 28, sy - 30)),
        ((sx + 2, sy - 14), (sx + 10, sy - 36)),
        ((sx + 14, sy + 2), (sx + 34, sy - 12)),
    ]
    for p1, p2 in spark_rays:
        sd.line([p1, p2], fill=(0, 0, 0, 140), width=9)
        sd.line([p1, p2], fill=(255, 255, 255, 255), width=5)

    return canvas, sparks


def _build_outlined_text_overlay(text, start_size=92, max_width=920):
    """Pre-render heavy white uppercase text with thick black outline + drop shadow."""
    lines, font = _fit_wrapped_text(text, max_width=max_width, max_lines=2, start_size=start_size, min_size=46)
    if not lines:
        return None

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    stroke_w = 10
    line_gap = 16
    metrics = []
    max_lw = 0
    total_lh = 0
    for ln in lines:
        bb = tmp.textbbox((0, 0), ln, font=font, stroke_width=stroke_w)
        lw = bb[2] - bb[0]
        lh = bb[3] - bb[1]
        metrics.append((ln, lw, lh, bb[0], bb[1]))
        max_lw = max(max_lw, lw)
        total_lh += lh
    total_lh += line_gap * max(0, len(lines) - 1)

    pad = 34
    cw = max_lw + pad * 2
    ch = total_lh + pad * 2
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    cur_y = pad
    for ln, lw, lh, ox, oy in metrics:
        tx = pad + (max_lw - lw) // 2 - ox
        ty = cur_y - oy
        # Heavy shadow pass
        d.text((tx + 6, ty + 10), ln, font=font, fill=(0, 0, 0, 210), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 210))
        # Crisp white + black outline pass
        d.text((tx, ty), ln, font=font, fill=(255, 255, 255, 255), stroke_width=stroke_w, stroke_fill=(10, 14, 24, 255))
        cur_y += lh + line_gap

    return canvas


def _prepare_beat_overlays(beat, idx):
    """Pre-render typography overlays once per beat for silky-fast 24fps rendering."""
    title = str(beat.get("title") or "").strip()
    kicker = str(beat.get("kicker") or "").strip()
    style = beat.get("style", "brush")

    beat["_brush_main"] = None
    beat["_sparks_main"] = None
    beat["_outline_main"] = None
    beat["_brush_kicker"] = None
    beat["_sparks_kicker"] = None

    if style == "split" and kicker:
        # Reference 00:10 look: Torn yellow badge + sparks at top, heavy white outlined title at bottom
        beat["_brush_kicker"], beat["_sparks_kicker"] = _build_torn_brush_overlay(kicker, seed=idx + 11, start_size=72, max_width=780)
        beat["_outline_main"] = _build_outlined_text_overlay(title, start_size=90, max_width=920)
    elif style == "outline":
        beat["_outline_main"] = _build_outlined_text_overlay(title, start_size=92, max_width=920)
    else:
        beat["_brush_main"], beat["_sparks_main"] = _build_torn_brush_overlay(title, seed=idx + 3, start_size=82, max_width=880)


# ---------------------------------------------------------------------------
# Camera Motion & Whip-Slide Transitions
# ---------------------------------------------------------------------------

def apply_camera_motion(bg_img, t_local, duration, side):
    """
    Viral 3-phase map camera:
      1. 0.00-0.38s: Fast ease-out zoom-in punch (1.00 -> 1.11)
      2. Middle: Smooth kinetic drift + gentle pan (1.11 -> 1.18)
      3. Last 0.24s: Subtle zoom-out pull-back (1.18 -> 1.08) before switching
    """
    dur = max(0.5, duration)
    if t_local < 0.38:
        p = ease_out_cubic(t_local / 0.38)
        zoom = 1.00 + 0.11 * p
    elif t_local > dur - 0.24:
        p = ease_in_out((t_local - (dur - 0.24)) / 0.24)
        zoom = 1.18 - 0.10 * p
    else:
        mid_span = max(0.1, dur - 0.62)
        p = (t_local - 0.38) / mid_span
        zoom = 1.11 + 0.07 * p

    overall_p = ease_in_out(t_local / dur)
    cw, ch = int(W / zoom), int(H / zoom)
    pan_dir = -1 if side == "left" else 1
    dx = int(pan_dir * (W - cw) * 0.32 * (overall_p - 0.5))
    left = max(0, min(W - cw, (W - cw) // 2 + dx))
    top = max(0, min(H - ch, (H - ch) // 2))
    return bg_img.crop((left, top, left + cw, top + ch)).resize((W, H), Image.Resampling.BILINEAR)


def _paste_wipe_left_to_right(dst, overlay, x, y, progress):
    if overlay is None or progress <= 0.0:
        return
    if progress >= 0.99:
        dst.paste(overlay, (x, y), overlay)
        return
    cut_w = max(1, int(overlay.width * ease_out_cubic(progress)))
    cropped = overlay.crop((0, 0, cut_w, overlay.height))
    dst.paste(cropped, (x, y), cropped)


def _paste_pop_scale(dst, overlay, cx, cy, progress):
    if overlay is None or progress <= 0.0:
        return
    if progress >= 0.99:
        dst.paste(overlay, (cx - overlay.width // 2, cy - overlay.height // 2), overlay)
        return
    sc = 0.72 + 0.28 * ease_out_back(progress)
    nw = max(1, int(overlay.width * sc))
    nh = max(1, int(overlay.height * sc))
    scaled = overlay.resize((nw, nh), Image.Resampling.BILINEAR)
    y_slide = int((1.0 - ease_out_cubic(progress)) * 36)
    dst.paste(scaled, (cx - nw // 2, cy - nh // 2 + y_slide), scaled)


def render_beat_frame(beat, side_labels, theme, t_local, duration, bg_cache, prev_frame=None, prev_side=None):
    side = beat.get("side", "left")
    label_active = side_labels[0] if side == "left" else side_labels[1]

    # 1. Satellite 3D Sticker Map Camera Background
    base_map = bg_cache.get(side)
    if base_map is None:
        base_map = build_flag_map_canvas(label_active, W, H, side=side)
        bg_cache[side] = base_map
    cam_frame = apply_camera_motion(base_map, t_local, duration, side)

    # 2. Directional Whip-Slide Transition from previous beat (first 0.25s = 6 frames)
    trans_dur = 0.25
    if prev_frame is not None and t_local < trans_dur:
        tp = ease_out_cubic(t_local / trans_dur)
        slide_dir = -1 if (prev_side == "left" and side == "right") else 1
        if prev_side == side:
            slide_dir = -1
        shift = int(W * tp)
        comp = Image.new("RGB", (W, H))
        if slide_dir == -1:
            # New map slides in from Right -> Left
            comp.paste(prev_frame, (-shift, 0))
            comp.paste(cam_frame, (W - shift, 0))
        else:
            # New map slides in from Left -> Right
            comp.paste(prev_frame, (shift, 0))
            comp.paste(cam_frame, (shift - W, 0))
        img = comp.convert("RGBA")
    else:
        img = cam_frame.convert("RGBA")

    # 3. Optional Cutout PNG Overlay (preserved intact if available)
    asset = beat.get("_asset")
    if asset:
        pop = ease_out_cubic(max(0.0, (t_local - 0.14) / 0.36))
        if pop > 0.01:
            if pop < 0.99:
                scale = 0.74 + 0.26 * pop
                aw = max(1, int(asset.width * scale))
                ah = max(1, int(asset.height * scale))
                scaled = asset.resize((aw, ah), Image.Resampling.BILINEAR)
            else:
                scaled = asset
                aw, ah = asset.width, asset.height
            ax = (W - aw) // 2
            ay = int(490 + (1.0 - pop) * 65 + (760 - ah) // 2)
            img.paste(scaled, (ax, ay), scaled)

    # 4. Staggered Viral Kinetic Typography (Dynamic Top / Bottom / Split Anchors)
    pos = beat.get("pos", "bottom")
    brush_kicker = beat.get("_brush_kicker")
    sparks_kicker = beat.get("_sparks_kicker")
    brush_main = beat.get("_brush_main")
    sparks_main = beat.get("_sparks_main")
    outline_main = beat.get("_outline_main")

    # Top kicker badge (split style) starts at 0.20s
    if brush_kicker is not None and t_local >= 0.20:
        kp = (t_local - 0.20) / 0.26
        kx = (W - brush_kicker.width) // 2
        ky = 310
        _paste_wipe_left_to_right(img, brush_kicker, kx, ky, kp)
        if sparks_kicker is not None and t_local >= 0.36:
            sp = min(1.0, (t_local - 0.36) / 0.16)
            _paste_pop_scale(img, sparks_kicker, kx + brush_kicker.width // 2, ky + brush_kicker.height // 2, sp)

    # Main Title reveal (staggered later if kicker exists)
    title_start = 0.42 if brush_kicker is not None else 0.22
    if t_local >= title_start:
        tp_txt = (t_local - title_start) / 0.28
        if pos == "top":
            anchor_y = 360
        elif pos == "split":
            anchor_y = 1430
        else:
            anchor_y = 1390

        if brush_main is not None:
            bx = (W - brush_main.width) // 2
            by = anchor_y - brush_main.height // 2
            _paste_wipe_left_to_right(img, brush_main, bx, by, tp_txt)
            if sparks_main is not None and t_local >= title_start + 0.18:
                sp = min(1.0, (t_local - (title_start + 0.18)) / 0.16)
                _paste_pop_scale(img, sparks_main, bx + brush_main.width // 2, by + brush_main.height // 2, sp)
        elif outline_main is not None:
            _paste_pop_scale(img, outline_main, W // 2, anchor_y, tp_txt)

    return img.convert("RGB")


def render_versus_video(script_json_path, output_mp4="versus_output.mp4"):
    with open(script_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    theme_name = data.get("theme", "geo_map")
    theme = VERSUS_THEMES.get(theme_name, VERSUS_THEMES["geo_map"])
    side_labels = _parse_side_labels(data)

    print(f"[Versus Studio] Preparing 3D satellite map canvases for {side_labels[0]} vs {side_labels[1]}...")
    bg_cache = {}
    for side, label, key in [("left", side_labels[0], "left_bg"), ("right", side_labels[1], "right_bg")]:
        manual_bg = data.get(key)
        if manual_bg and os.path.exists(manual_bg):
            bg_cache[side] = Image.open(manual_bg).convert("RGB").resize((W, H))
        else:
            bg_cache[side] = build_flag_map_canvas(label, W, H, side=side)

    beats = data.get("beats", [])
    if not beats and data.get("scenes"):
        beats = _convert_plan_scenes_to_beats(data, side_labels)

    temp_dir = tempfile.mkdtemp(prefix="versus_")
    segment_files = []
    prev_last_frame = None
    prev_side = None

    print(f"[Versus Studio] Rendering {len(beats)} beats with satellite 3D map + kinetic transitions...")
    for idx, b in enumerate(beats):
        img_path = b.get("image")
        if not img_path or not os.path.exists(img_path):
            query = b.get("image_query") or f"{b.get('title', '')} transparent PNG".strip()
            auto_img = os.path.join(WORK_DIR, f"beat_{idx}_{abs(hash(query)) % 99999}.png")
            img_path = auto_fetch_image(query, auto_img)
        b["_asset"] = load_cutout(img_path)
        _prepare_beat_overlays(b, idx)

        vo_text = b.get("vo", "")
        vo_audio = os.path.join(temp_dir, f"vo_{idx}.mp3")
        audio_path = auto_generate_tts(vo_text, vo_audio)
        dur = get_audio_duration(audio_path, float(b.get("duration", 2.5)))

        seg_mp4 = os.path.join(temp_dir, f"seg_{idx}.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
        ]
        if audio_path and os.path.exists(audio_path):
            cmd += ["-i", audio_path, "-af", "apad", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest"]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", seg_mp4]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        frames = max(1, int(dur * FPS))
        last_frame = None
        try:
            for i in range(frames):
                frame = render_beat_frame(
                    b, side_labels, theme, i / FPS, dur, bg_cache,
                    prev_frame=prev_last_frame, prev_side=prev_side,
                )
                last_frame = frame
                proc.stdin.write(frame.tobytes())
        except BrokenPipeError:
            pass
        try:
            proc.stdin.close()
        except Exception:
            pass
        err_bytes = proc.stderr.read()
        proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg failed on beat {idx + 1}: {err_bytes.decode(errors='ignore')[-400:]}")

        prev_last_frame = last_frame
        prev_side = b.get("side", "left")
        segment_files.append(seg_mp4)
        print(f"  - Beat {idx + 1}/{len(beats)} [{b.get('side')}] '{b.get('title')}' ready ({dur:.1f}s)")

    out_dir = os.path.dirname(os.path.abspath(output_mp4))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    if segment_files:
        concat_list = os.path.join(temp_dir, "concat.txt")
        with open(concat_list, "w", encoding="utf-8") as cf:
            for seg in segment_files:
                cf.write(f"file '{seg}'\n")
        res = subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", output_mp4],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if res.returncode != 0:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", output_mp4,
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    shutil.rmtree(temp_dir, ignore_errors=True)
    print(f"Rendered Versus Studio map video: {output_mp4}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python versus_studio.py <plan.json> [output.mp4]")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) >= 3 else "versus_output.mp4"
    render_versus_video(sys.argv[1], out)
