import io
import os
import re
import json
import math
import time
import wave
import struct
import random
import shutil
import subprocess
import tempfile
import sys
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from versus_themes import VERSUS_THEMES
except Exception:
    VERSUS_THEMES = {"geo_map": {"accent": (250, 204, 21)}}

from versus_map_helper import build_flag_map_canvas, build_versus_map_rig

try:
    from versus_cutout import (
        BAD_IMG_WORDS,
        fetch_commons_scored_photo,
        fetch_transparent_wikimedia_png,
        is_bad_thumbnail,
        is_landmark_query,
        is_rejected_biography,
        looks_like_map_or_diagram,
        prepare_versus_subject,
    )
    _HAS_CUTOUT_ENGINE = True
except Exception:
    _HAS_CUTOUT_ENGINE = False
    BAD_IMG_WORDS = (
        "flag_of_", "locator_map", "map_of_", "_map.", "_map_", "route_map",
        "railway_map", "line_map", "diagram", "chart", "coat_of_arms", "emblem",
        "seal_of_", "location_", ".svg", "network_map", "system_map",
        "shinkansen_map", "route", "corridor", "network",
    )

    def looks_like_map_or_diagram(_img):
        return False

    def is_rejected_biography(_t, _d, _q):
        return False

W, H = 1080, 1920
FPS = 24
WORK_DIR = os.path.join(BASE_DIR, "_versus_cache")
os.makedirs(WORK_DIR, exist_ok=True)
WHOOSH_SFX = os.path.join(BASE_DIR, "intro_whoosh.wav")

HEADERS = {"User-Agent": "TechWadhVersusStudio/5.0 (contact: local-render)"}
_FONT_CACHE = {}
_DIM_LAYER = Image.new("RGBA", (W, H), (4, 8, 18, 30))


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


# ---------------------------------------------------------------------------
# Procedural Audio Engine: Copyright-Free Rhythmic BGM + Pop SFX
# ---------------------------------------------------------------------------

def _ensure_pop_sfx():
    """Generate a crisp 95ms Reels-style woody pop SFX (cached WAV, zero deps)."""
    out = os.path.join(WORK_DIR, "sfx_pop_v1.wav")
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return out
    sr = 44100
    n = int(sr * 0.095)
    samples = []
    for i in range(n):
        t = i / float(sr)
        # Rising pitch pop 260Hz -> 780Hz with fast exponential decay
        freq = 260.0 + 520.0 * (1.0 - math.exp(-t * 36.0))
        env = math.sin(min(1.0, t / 0.008) * math.pi * 0.5) * math.exp(-t * 34.0)
        val = int(max(-1.0, min(1.0, math.sin(2.0 * math.pi * freq * t) * env * 0.85)) * 32767)
        samples.append(val)
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return out


def _ensure_bgm_loop():
    """
    Generate a clean, subtle 116 BPM modern Reels bass-pulse + soft shaker groove
    (~8.28s seamless 16-beat loop). Keeps energy high under Hindi VO without clashing.
    """
    out = os.path.join(WORK_DIR, "versus_bgm_v1.wav")
    if os.path.exists(out) and os.path.getsize(out) > 20000:
        return out
    sr = 22050
    bpm = 116.0
    beat_sec = 60.0 / bpm
    total_beats = 16
    total_sec = beat_sec * total_beats
    n = int(sr * total_sec)
    # Subtle pentatonic sub-bass progression (A1, F1, C2, G1)
    bass_notes = [55.0, 55.0, 55.0, 55.0, 43.65, 43.65, 43.65, 43.65,
                  65.41, 65.41, 65.41, 65.41, 49.00, 49.00, 49.00, 49.00]
    rng = random.Random(21)
    buf = bytearray(n * 2)
    for i in range(n):
        t = i / float(sr)
        b_idx = int(t / beat_sec) % total_beats
        b_pos = (t % beat_sec) / beat_sec  # 0..1 within beat
        half_pos = (t % (beat_sec * 0.5)) / (beat_sec * 0.5)

        # Soft punchy kick on every beat
        kick_freq = 48.0 + 95.0 * math.exp(-b_pos * 28.0)
        kick = math.sin(2.0 * math.pi * kick_freq * (b_pos * beat_sec)) * math.exp(-b_pos * 10.5) * 0.42

        # Warm rhythmic bass pluck on off-beats
        bf = bass_notes[b_idx]
        bass_env = math.exp(-half_pos * 5.2)
        bass = (math.sin(2.0 * math.pi * bf * t) + 0.35 * math.sin(4.0 * math.pi * bf * t)) * bass_env * 0.24

        # Soft closed hi-hat tick on 8th notes
        hat_env = math.exp(-half_pos * 34.0)
        hat = rng.uniform(-1.0, 1.0) * hat_env * (0.06 if (int(t / (beat_sec * 0.5)) % 2 == 1) else 0.025)

        # Subtle warm pad shimmer
        pad = math.sin(2.0 * math.pi * (bf * 4.0) * t) * 0.045

        s = max(-0.95, min(0.95, kick + bass + hat + pad))
        struct.pack_into("<h", buf, i * 2, int(s * 32767))

    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)
    return out


# ---------------------------------------------------------------------------
# Cutout-First & Relevance-Guarded Element Fetcher
# ---------------------------------------------------------------------------

def _fetch_wikimedia_image(query, out_path, fallback_query=None):
    """
    Relevance-guarded Wikipedia photo fetcher:
      - Requests Wikidata short descriptions (`prop=pageimages|description`)
      - Rejects human biographies/portraits when query is food/vehicle/object
      - Rejects maps, diagrams, expos, and logos
    """
    queries = []
    for raw_q in (query, fallback_query):
        cq = re.sub(
            r"\b(transparent|png|cutout|vector|icon|isolated)\b",
            "",
            str(raw_q or ""),
            flags=re.IGNORECASE,
        ).strip()
        if cq and cq not in queries:
            queries.append(cq)

    for clean_q in queries:
        try:
            enc = urllib.parse.quote(clean_q)
            url = (
                "https://en.wikipedia.org/w/api.php?action=query&format=json"
                f"&generator=search&gsrsearch={enc}&gsrlimit=8"
                "&prop=pageimages|description&piprop=thumbnail&pithumbsize=800"
            )
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            pages = (data.get("query") or {}).get("pages") or {}
            sorted_pages = sorted(pages.values(), key=lambda p: p.get("index", 99))
            for p in sorted_pages:
                p_title = str(p.get("title") or "")
                p_desc = str(p.get("description") or "")
                if is_rejected_biography(p_title, p_desc, clean_q):
                    continue
                thumb = (p.get("thumbnail") or {}).get("source")
                if not thumb:
                    continue
                low_u = thumb.lower()
                if any(bad in low_u for bad in BAD_IMG_WORDS):
                    continue
                ireq = urllib.request.Request(thumb, headers=HEADERS)
                with urllib.request.urlopen(ireq, timeout=10) as ir:
                    raw = ir.read()
                if len(raw) > 3000:
                    img = Image.open(io.BytesIO(raw)).convert("RGBA")
                    if looks_like_map_or_diagram(img):
                        continue
                    img.save(out_path, "PNG")
                    return out_path
        except Exception:
            continue
    return None


def auto_fetch_image(query, out_path, fallback_query=None, strip_places=None):
    """
    High-accuracy cutout-first fetcher:
      1. Direct transparent PNG from Wikimedia Commons (object nouns stripped)
      2. Biography/map-guarded Wikipedia photo (checks Wikidata description!)
      3. Relevance-scored Wikimedia Commons photo
      4. Project's imgsearch.py fallback (with visual map guard)
    """
    if os.path.exists(out_path) and os.path.getsize(out_path) > 2500:
        if not looks_like_map_or_diagram(out_path):
            return out_path
        try:
            os.remove(out_path)
        except Exception:
            pass

    if _HAS_CUTOUT_ENGINE and query and not is_landmark_query(query):
        cut_hit = fetch_transparent_wikimedia_png(
            query, out_path, fallback_query=fallback_query, strip_places=strip_places
        )
        if cut_hit and os.path.exists(cut_hit) and os.path.getsize(cut_hit) > 2500:
            return cut_hit

    wiki_hit = _fetch_wikimedia_image(query, out_path, fallback_query=fallback_query)
    if wiki_hit and os.path.exists(wiki_hit) and os.path.getsize(wiki_hit) > 2500:
        return wiki_hit

    if _HAS_CUTOUT_ENGINE:
        cm_hit = fetch_commons_scored_photo(query, out_path, fallback_query=fallback_query)
        if cm_hit and os.path.exists(cm_hit) and os.path.getsize(cm_hit) > 2500:
            return cm_hit

    imgsearch_py = os.path.join(BASE_DIR, "imgsearch.py")
    if os.path.exists(imgsearch_py) and query:
        try:
            for cmd in [
                [sys.executable, imgsearch_py, query, out_path],
                [sys.executable, imgsearch_py, "--query", query, "--out", out_path],
            ]:
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=18)
                if res.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 2500:
                    if looks_like_map_or_diagram(out_path):
                        try:
                            os.remove(out_path)
                        except Exception:
                            pass
                        break
                    return out_path
        except Exception:
            pass
    return None


def load_premium_element(path, side="left", query="", target_size=(540, 360)):
    if not path or not os.path.exists(path):
        return None, False
    if _HAS_CUTOUT_ENGINE:
        return prepare_versus_subject(path, query=query, side=side, max_size=(620, 440))
    try:
        img = Image.open(path).convert("RGBA")
        photo = ImageOps.fit(img.convert("RGB"), target_size, Image.Resampling.LANCZOS).convert("RGBA")
        return photo, False
    except Exception:
        return None, False


def auto_generate_tts(text, out_audio):
    """
    Consistent, energetic Reels TTS:
      - LOCKED to ONE single voice across all beats & retries (fixes mid-video male->female switch!)
      - Energetic +15% speaking rate & +2Hz pitch for viral Shorts/Reels pacing
      - 3x retry with backoff so NO beat ever goes silent
    """
    clean_text = re.sub(r"\s+", " ", str(text or "").strip())
    if not clean_text:
        return None

    locked_voice = os.environ.get("VERSUS_TTS_VOICE", "hi-IN-MadhurNeural").strip() or "hi-IN-MadhurNeural"
    tts_rate = os.environ.get("VERSUS_TTS_RATE", "+15%").strip() or "+15%"
    tts_pitch = os.environ.get("VERSUS_TTS_PITCH", "+2Hz").strip() or "+2Hz"
    has_edge = bool(shutil.which("edge-tts"))
    tts_py = os.path.join(BASE_DIR, "tts.py")

    for attempt in range(3):
        # Prefer edge-tts directly with locked voice + energetic rate
        if has_edge:
            try:
                cmd = [
                    "edge-tts",
                    "--voice", locked_voice,
                    "--rate", tts_rate,
                    "--pitch", tts_pitch,
                    "--text", clean_text,
                    "--write-media", out_audio,
                ]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
                if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
                    return out_audio
            except Exception:
                pass

        # Fallback to project tts.py ONLY if edge-tts CLI is unavailable/failed
        if os.path.exists(tts_py):
            for cmd in [
                [sys.executable, tts_py, clean_text, out_audio],
                [sys.executable, tts_py, "--text", clean_text, "--out", out_audio],
            ]:
                try:
                    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
                    if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
                        return out_audio
                except Exception:
                    pass

        time.sleep(0.9 * (attempt + 1))

    print(f"  [WARN] TTS failed after 3 retries for: {clean_text[:45]}...")
    return None


def get_audio_duration(audio_path, default_dur=2.6):
    if not audio_path or not os.path.exists(audio_path):
        return default_dur
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", audio_path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
        )
        return max(1.85, float(res.stdout.strip()) + 0.14)
    except Exception:
        return default_dur


# ---------------------------------------------------------------------------
# Smart Side Matching & Plan.json -> Beats
# ---------------------------------------------------------------------------

KNOWN_ALIASES = {
    "uttar pradesh": ["uttar pradesh", "up", "u.p."],
    "maharashtra": ["maharashtra", "mh"],
    "madhya pradesh": ["madhya pradesh", "mp", "m.p."],
    "himachal pradesh": ["himachal pradesh", "himachal", "hp"],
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

    native_count = sum(1 for sc in scenes if str(sc.get("side") or "").lower() in ("left", "right"))
    if native_count >= max(2, len(scenes) // 2):
        beats = []
        style_cycle = ["brush", "outline", "brush", "outline"]
        for i, sc in enumerate(scenes):
            side = str(sc.get("side") or "").lower()
            if side not in ("left", "right"):
                side = "left" if i % 2 == 0 else "right"
            place_label = side_labels[0] if side == "left" else side_labels[1]
            title = str(sc.get("caption_en") or sc.get("title") or "").strip()
            kicker = str(sc.get("kicker") or sc.get("label") or "").strip()
            vo = str(sc.get("line") or sc.get("vo") or "").strip()
            q = str(sc.get("search_query") or sc.get("image_query") or f"{title} {place_label}").strip()
            beats.append({
                "side": side,
                "title": title,
                "kicker": kicker,
                "vo": vo,
                "image_query": q,
                "duration": float(sc.get("duration") or 2.6),
                "style": style_cycle[i % len(style_cycle)],
            })
        return beats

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

        is_edge_hero = (idx == 0 or idx == len(scenes) - 1) and layout == "hero" and not items and not steps
        if is_edge_hero:
            continue

        if len(items) >= 2:
            i0_val = str(items[0].get("value") or items[0].get("label") or "").strip()
            i0_lbl = str(items[0].get("label") or "").strip()
            i1_val = str(items[1].get("value") or items[1].get("label") or "").strip()
            i1_lbl = str(items[1].get("label") or "").strip()

            s0 = _match_side(f"{i0_lbl} {i0_val}", left_aliases, right_aliases)
            s1 = _match_side(f"{i1_lbl} {i1_val}", left_aliases, right_aliases)
            scene_side = _match_side(f"{caption} {headline} {label}", left_aliases, right_aliases)

            if (s0 and s1 and s0 != s1) or (layout == "comparison" and not (s0 and s0 == s1) and not scene_side):
                if s0 == "right" and s1 == "left":
                    left_val, right_val = i1_val, i0_val
                else:
                    left_val, right_val = i0_val, i1_val

                raw_beats.append({
                    "side": "left",
                    "title": left_val,
                    "kicker": caption if len(caption.split()) <= 3 else "",
                    "vo": vo,
                    "image_query": f"{left_val} {side_labels[0]}",
                    "duration": 2.6,
                })
                raw_beats.append({
                    "side": "right",
                    "title": right_val,
                    "kicker": caption if len(caption.split()) <= 3 else "",
                    "vo": "",
                    "image_query": f"{right_val} {side_labels[1]}",
                    "duration": 2.6,
                })
                continue

            resolved_side = scene_side or s0 or s1 or ("left" if len(raw_beats) % 2 == 0 else "right")
            kicker_txt = f"{i1_val} {i1_lbl}".strip() if len(f"{i1_val} {i1_lbl}".split()) <= 3 else i1_val
            raw_beats.append({
                "side": resolved_side,
                "title": i0_val,
                "kicker": kicker_txt,
                "vo": vo,
                "image_query": f"{side_labels[0 if resolved_side == 'left' else 1]} {caption}",
                "duration": 2.6,
            })
            continue

        resolved_side = _match_side(f"{caption} {headline} {label}", left_aliases, right_aliases)
        if not resolved_side:
            resolved_side = "left" if len(raw_beats) % 2 == 0 else "right"
        raw_beats.append({
            "side": resolved_side,
            "title": caption or headline or label,
            "kicker": "",
            "vo": vo,
            "image_query": f"{caption} {side_labels[0 if resolved_side == 'left' else 1]}",
            "duration": 2.6,
        })

    if len(raw_beats) < 2:
        raw_beats = [
            {
                "side": "left" if i % 2 == 0 else "right",
                "title": str(sc.get("caption_en") or "").strip(),
                "kicker": "",
                "vo": str(sc.get("line") or "").strip(),
                "image_query": f"{sc.get('caption_en', '')}",
                "duration": 2.6,
            }
            for i, sc in enumerate(scenes)
        ]

    style_cycle = ["brush", "outline", "brush", "outline"]
    for i, b in enumerate(raw_beats):
        b.setdefault("style", style_cycle[i % len(style_cycle)])
    return raw_beats


# ---------------------------------------------------------------------------
# Bold Reference-Style Kinetic Typography
# ---------------------------------------------------------------------------

def _fit_wrapped_text(text, max_width=880, max_lines=2, start_size=64, min_size=36):
    clean = re.sub(r"\s+", " ", str(text or "").strip()).upper()
    if not clean:
        return [], get_font(start_size)

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    def _measure(s, font):
        bb = tmp.textbbox((0, 0), s, font=font, stroke_width=7)
        return bb[2] - bb[0]

    def _wrap_for_font(font):
        words = clean.split(" ")
        if _measure(clean, font) <= max_width or len(words) == 1:
            return [clean]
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

    for sz in range(start_size, min_size - 1, -3):
        font = get_font(sz)
        lines = _wrap_for_font(font)
        if all(_measure(ln, font) <= max_width for ln in lines):
            return lines, font

    font = get_font(min_size)
    return _wrap_for_font(font), font


def _build_kicker_pill(text, side="left"):
    clean = str(text or "").strip().upper()
    if not clean:
        return None
    font = get_font(28)
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), clean, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pad_x, pad_y = 22, 10
    w, h = tw + pad_x * 2, th + pad_y * 2
    canvas = Image.new("RGBA", (w + 8, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([4, 4, 4 + w, 4 + h], radius=h // 2, fill=(12, 18, 32, 232), outline=(*accent, 230), width=3)
    d.text((4 + pad_x - bb[0], 4 + pad_y - bb[1]), clean, font=font, fill=(*accent, 255))
    return canvas


def _build_torn_brush_overlay(text, seed=1, start_size=60, max_width=860):
    lines, font = _fit_wrapped_text(text, max_width=max_width, max_lines=2, start_size=start_size, min_size=36)
    if not lines:
        return None, None

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    line_metrics = []
    max_lw = 0
    total_lh = 0
    line_gap = 10
    for ln in lines:
        bb = tmp.textbbox((0, 0), ln, font=font)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        line_metrics.append((ln, lw, lh, bb[0], bb[1]))
        max_lw = max(max_lw, lw)
        total_lh += lh
    total_lh += line_gap * max(0, len(lines) - 1)

    pad_x, pad_y = 38, 20
    extra_margin = 30
    bw, bh = max_lw + pad_x * 2, total_lh + pad_y * 2
    cw, ch = bw + extra_margin * 2, bh + extra_margin * 2

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    rng = random.Random(seed * 131 + len(text))

    x0, y0 = extra_margin, extra_margin
    x1, y1 = x0 + bw, y0 + bh

    pts = []
    steps_x = max(8, bw // 42)
    for i in range(steps_x + 1):
        pts.append((x0 + bw * (i / steps_x), y0 + rng.uniform(-3.5, 3.5)))
    for i in range(1, 6):
        jag = rng.uniform(-12, 8) if i % 2 == 1 else rng.uniform(2, 12)
        pts.append((x1 + jag, y0 + bh * (i / 6.0)))
    for i in range(steps_x, -1, -1):
        pts.append((x0 + bw * (i / steps_x), y1 + rng.uniform(-3.5, 3.5)))
    for i in range(5, 0, -1):
        jag = rng.uniform(-12, -2) if i % 2 == 1 else rng.uniform(-6, 10)
        pts.append((x0 + jag, y0 + bh * (i / 6.0)))

    d.polygon([(px + 6, py + 9) for px, py in pts], fill=(0, 0, 0, 165))
    d.polygon(pts, fill=(250, 204, 21, 255))

    cur_y = y0 + pad_y
    for ln, lw, lh, ox, oy in line_metrics:
        d.text((x0 + (bw - lw) // 2 - ox, cur_y - oy), ln, font=font, fill=(10, 16, 28, 255))
        cur_y += lh + line_gap

    sparks = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sparks)
    sx, sy = x1 + 2, y0 + 2
    for p1, p2 in [
        ((sx - 14, sy - 8), (sx - 24, sy - 26)),
        ((sx + 2, sy - 10), (sx + 9, sy - 30)),
        ((sx + 10, sy + 2), (sx + 28, sy - 10)),
    ]:
        sd.line([p1, p2], fill=(0, 0, 0, 155), width=8)
        sd.line([p1, p2], fill=(255, 255, 255, 255), width=5)

    return canvas, sparks


def _build_outlined_text_overlay(text, start_size=66, max_width=880):
    lines, font = _fit_wrapped_text(text, max_width=max_width, max_lines=2, start_size=start_size, min_size=38)
    if not lines:
        return None

    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    stroke_w = 9
    line_gap = 12
    metrics = []
    max_lw = 0
    total_lh = 0
    for ln in lines:
        bb = tmp.textbbox((0, 0), ln, font=font, stroke_width=stroke_w)
        lw, lh = bb[2] - bb[0], bb[3] - bb[1]
        metrics.append((ln, lw, lh, bb[0], bb[1]))
        max_lw = max(max_lw, lw)
        total_lh += lh
    total_lh += line_gap * max(0, len(lines) - 1)

    pad = 28
    canvas = Image.new("RGBA", (max_lw + pad * 2, total_lh + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    cur_y = pad
    for ln, lw, lh, ox, oy in metrics:
        tx = pad + (max_lw - lw) // 2 - ox
        ty = cur_y - oy
        d.text((tx + 6, ty + 9), ln, font=font, fill=(0, 0, 0, 220), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 220))
        d.text((tx, ty), ln, font=font, fill=(255, 255, 255, 255), stroke_width=stroke_w, stroke_fill=(10, 14, 24, 255))
        cur_y += lh + line_gap

    return canvas


def _prepare_beat_overlays(beat, idx, place_label):
    title = str(beat.get("title") or "").strip()
    kicker = str(beat.get("kicker") or "").strip()
    side = beat.get("side", "left")
    style = beat.get("style", "brush")

    beat["_kicker_pill"] = _build_kicker_pill(kicker, side=side) if kicker else None
    beat["_brush_main"] = None
    beat["_sparks_main"] = None
    beat["_outline_main"] = None

    if style == "outline":
        beat["_outline_main"] = _build_outlined_text_overlay(title, start_size=66, max_width=880)
    else:
        beat["_brush_main"], beat["_sparks_main"] = _build_torn_brush_overlay(title, seed=idx + 3, start_size=60, max_width=860)


# ---------------------------------------------------------------------------
# Hybrid 2-Layer Razor-Sharp Fly-Over Camera
# ---------------------------------------------------------------------------

def _crop_master_camera(master, cx, cy, crop_w, crop_h):
    mw, mh = master.size
    crop_w = max(120.0, min(float(mw), crop_w))
    crop_h = max(200.0, min(float(mh), crop_h))
    x0 = max(0.0, min(mw - crop_w, cx - crop_w / 2.0))
    y0 = max(0.0, min(mh - crop_h, cy - crop_h / 2.0))
    return master.crop((int(x0), int(y0), int(x0 + crop_w), int(y0 + crop_h))).resize((W, H), Image.Resampling.BILINEAR)


def _render_hi_res_hold(hi_canvas, side, hold_p):
    """
    Smooth slow zoom-in on supersampled 1240x2204 canvas.
    Because source is 1240x2204, cropping down to 1080x1920 NEVER upscales -> razor sharp!
    """
    hw, hh = hi_canvas.size
    # Zoom from full canvas (1.0x) down to ~0.90x (still >= 1116px wide!)
    scale = 1.0 - 0.085 * hold_p
    cw = max(W, int(hw * scale))
    ch = max(H, int(hh * scale))
    pan_dir = -1 if side == "left" else 1
    dx = int(pan_dir * (hw - cw) * 0.35 * (hold_p - 0.5))
    left = max(0, min(hw - cw, (hw - cw) // 2 + dx))
    top = max(0, min(hh - ch, (hh - ch) // 2))
    return hi_canvas.crop((left, top, left + cw, top + ch)).resize((W, H), Image.Resampling.BILINEAR)


def _render_flyover_background(rig, bg_cache, side, prev_side, t_local, duration):
    hi_map = (rig.get("hi_res") or {}).get(side) if rig else None

    if rig and rig.get("ok") and rig.get("master") is not None:
        master = rig["master"]
        cams = rig["cams"]
        dst_cam = cams[side]
        wide_cam = cams["wide"]
        src_cam = cams[prev_side] if (prev_side in cams) else wide_cam

        dst_cy = dst_cam["cy"] - dst_cam["h"] * 0.06
        src_cy = src_cam["cy"] - src_cam["h"] * 0.06 if (prev_side in cams) else wide_cam["cy"]

        fly_dur = 0.58
        blend_start = 0.42

        if t_local < fly_dur:
            p = ease_in_out(t_local / fly_dur)
            arc = math.sin(math.pi * p) if prev_side in cams and prev_side != side else (1.0 - p) * 0.35
            cx = src_cam["cx"] + (dst_cam["cx"] - src_cam["cx"]) * p
            cy = src_cy + (dst_cy - src_cy) * p
            base_w = src_cam["w"] + (dst_cam["w"] - src_cam["w"]) * p
            base_h = src_cam["h"] + (dst_cam["h"] - src_cam["h"]) * p
            w_zoom = base_w + (wide_cam["w"] - base_w) * (arc * 0.80)
            h_zoom = base_h + (wide_cam["h"] - base_h) * (arc * 0.80)
            fly_frame = _crop_master_camera(master, cx, cy, w_zoom, h_zoom)
            if hi_map is not None and t_local >= blend_start:
                alpha = ease_in_out((t_local - blend_start) / (fly_dur - blend_start))
                hi_frame = _render_hi_res_hold(hi_map, side, 0.0)
                return Image.blend(fly_frame, hi_frame, alpha)
            return fly_frame

        hold_p = ease_in_out((t_local - fly_dur) / max(0.2, duration - fly_dur))
        if hi_map is not None:
            return _render_hi_res_hold(hi_map, side, hold_p)

        zoom_factor = 1.0 - 0.07 * hold_p
        pan_dir = -1 if side == "left" else 1
        drift_x = dst_cam["cx"] + pan_dir * (dst_cam["w"] * 0.025) * (hold_p - 0.5)
        return _crop_master_camera(master, drift_x, dst_cy, dst_cam["w"] * zoom_factor, dst_cam["h"] * zoom_factor)

    base_map = bg_cache[side]
    p = ease_in_out(t_local / max(0.1, duration))
    return _render_hi_res_hold(base_map, side, p)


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
    sc = 0.76 + 0.24 * ease_out_back(progress)
    nw = max(1, int(overlay.width * sc))
    nh = max(1, int(overlay.height * sc))
    scaled = overlay.resize((nw, nh), Image.Resampling.BILINEAR)
    y_slide = int((1.0 - ease_out_cubic(progress)) * 26)
    dst.paste(scaled, (cx - nw // 2, cy - nh // 2 + y_slide), scaled)


def render_beat_frame(beat, rig, bg_cache, t_local, duration, prev_side=None):
    side = beat.get("side", "left")

    # 1. Hybrid 2-Layer Razor-Sharp Satellite Map with Fly-Over Camera
    cam_frame = _render_flyover_background(rig, bg_cache, side, prev_side, t_local, duration)
    img = cam_frame.convert("RGBA")

    if t_local >= 0.56:
        img.alpha_composite(_DIM_LAYER)

    # 2. Bigger Tilted Die-Cut Sticker / Collage Card ABOVE the map (pops in right after landing)
    asset = beat.get("_asset")
    if asset is not None and t_local >= 0.56:
        ep = min(1.0, (t_local - 0.56) / 0.24)
        _paste_pop_scale(img, asset, W // 2, 470, ep)

    # 3. Bold Kicker + Viral Typography BELOW the map (clean safe zone)
    kicker_pill = beat.get("_kicker_pill")
    brush_main = beat.get("_brush_main")
    sparks_main = beat.get("_sparks_main")
    outline_main = beat.get("_outline_main")

    if kicker_pill is not None and t_local >= 0.62:
        kp = min(1.0, (t_local - 0.62) / 0.18)
        _paste_pop_scale(img, kicker_pill, W // 2, 1380, kp)

    if t_local >= 0.66:
        tp_txt = min(1.0, (t_local - 0.66) / 0.22)
        anchor_y = 1485
        if brush_main is not None:
            bx = (W - brush_main.width) // 2
            by = anchor_y - brush_main.height // 2
            _paste_wipe_left_to_right(img, brush_main, bx, by, tp_txt)
            if sparks_main is not None and t_local >= 0.82:
                sp = min(1.0, (t_local - 0.82) / 0.14)
                _paste_pop_scale(img, sparks_main, bx + brush_main.width // 2, by + brush_main.height // 2, sp)
        elif outline_main is not None:
            _paste_pop_scale(img, outline_main, W // 2, anchor_y, tp_txt)

    return img.convert("RGB")


def render_versus_video(script_json_path, output_mp4="versus_output.mp4"):
    with open(script_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    side_labels = _parse_side_labels(data)
    print(f"[Versus Studio] Building razor-sharp 2-layer map rig for {side_labels[0]} vs {side_labels[1]}...")

    rig = build_versus_map_rig(side_labels[0], side_labels[1], W, H)
    bg_cache = {}
    if not rig.get("ok"):
        for side, label, key in [("left", side_labels[0], "left_bg"), ("right", side_labels[1], "right_bg")]:
            manual_bg = data.get(key)
            if manual_bg and os.path.exists(manual_bg):
                bg_cache[side] = Image.open(manual_bg).convert("RGB").resize((1240, 2204))
            else:
                bg_cache[side] = build_flag_map_canvas(label, 1240, 2204, side=side)

    beats = data.get("beats", [])
    if not beats and data.get("scenes"):
        beats = _convert_plan_scenes_to_beats(data, side_labels)

    has_whoosh = os.path.exists(WHOOSH_SFX) and os.path.getsize(WHOOSH_SFX) > 1000
    pop_sfx = _ensure_pop_sfx()
    bgm_wav = _ensure_bgm_loop()

    temp_dir = tempfile.mkdtemp(prefix="versus_")
    segment_files = []
    prev_side = None

    print(f"[Versus Studio] Rendering {len(beats)} beats (sharp map + locked fast TTS + BGM + SFX + cutouts)...")
    for idx, b in enumerate(beats):
        side = b.get("side", "left")
        place_label = side_labels[0] if side == "left" else side_labels[1]
        title = str(b.get("title") or "").strip()

        img_path = b.get("image")
        query = b.get("image_query") or f"{title} {place_label}".strip()
        if not img_path or not os.path.exists(img_path):
            auto_img = os.path.join(WORK_DIR, f"elem5_{abs(hash(query)) % 999999}.png")
            img_path = auto_fetch_image(query, auto_img, fallback_query=title, strip_places=side_labels)
        asset_img, is_cutout = load_premium_element(img_path, side=side, query=query)
        b["_asset"] = asset_img
        _prepare_beat_overlays(b, idx, place_label)

        vo_text = b.get("vo", "")
        vo_audio = os.path.join(temp_dir, f"vo_{idx}.mp3")
        audio_path = auto_generate_tts(vo_text, vo_audio)
        dur = get_audio_duration(audio_path, float(b.get("duration", 2.6)))

        seg_mp4 = os.path.join(temp_dir, f"seg_{idx}.mp4")
        use_whoosh = has_whoosh and (idx == 0 or side != prev_side)
        use_pop = bool(b["_asset"] is not None and pop_sfx and os.path.exists(pop_sfx))

        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
        ]

        in_idx = 1
        filter_parts = []
        mix_labels = []

        if audio_path and os.path.exists(audio_path):
            cmd += ["-i", audio_path]
            filter_parts.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo,apad[vo]")
            mix_labels.append("[vo]")
            in_idx += 1
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
            filter_parts.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo[vo]")
            mix_labels.append("[vo]")
            in_idx += 1

        if use_whoosh:
            cmd += ["-i", WHOOSH_SFX]
            filter_parts.append(
                f"[{in_idx}:a]atrim=0:0.52,afade=t=out:st=0.26:d=0.26,volume=0.28,"
                f"aresample=44100,aformat=channel_layouts=stereo[whoosh]"
            )
            mix_labels.append("[whoosh]")
            in_idx += 1

        if use_pop:
            cmd += ["-i", pop_sfx]
            filter_parts.append(
                f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
                f"volume=0.35,adelay=560|560[pop]"
            )
            mix_labels.append("[pop]")
            in_idx += 1

        if len(mix_labels) > 1:
            filter_parts.append(
                f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0:normalize=0[aout]"
            )
            cmd += ["-filter_complex", ";".join(filter_parts), "-map", "0:v", "-map", "[aout]"]
        else:
            cmd += ["-filter_complex", filter_parts[0], "-map", "0:v", "-map", "[vo]"]

        cmd += [
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest",
            "-c:v", "libx264", "-profile:v", "main", "-level", "4.0",
            "-pix_fmt", "yuv420p", "-preset", "veryfast", seg_mp4,
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        frames = max(1, int(dur * FPS))
        try:
            for i in range(frames):
                frame = render_beat_frame(b, rig, bg_cache, i / FPS, dur, prev_side=prev_side)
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

        prev_side = side
        segment_files.append(seg_mp4)
        vis_tag = "CUTOUT" if (b["_asset"] is not None and is_cutout) else ("CARD" if b["_asset"] is not None else "NO-IMG")
        sfx_tag = "+SFX" if (use_whoosh or use_pop) else ""
        has_aud = ("VO" + sfx_tag) if (audio_path and os.path.exists(audio_path)) else "MUTE"
        print(f"  - Beat {idx + 1}/{len(beats)} [{side}] '{title}' ({vis_tag}, {has_aud}, {dur:.1f}s)")

    out_dir = os.path.dirname(os.path.abspath(output_mp4))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    if segment_files:
        concat_list = os.path.join(temp_dir, "concat.txt")
        with open(concat_list, "w", encoding="utf-8") as cf:
            for seg in segment_files:
                cf.write(f"file '{seg}'\n")

        merged_raw = os.path.join(temp_dir, "merged_raw.mp4")
        res = subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", merged_raw],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if res.returncode != 0:
            subprocess.run(
                [
                    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
                    "-c:v", "libx264", "-profile:v", "main", "-level", "4.0",
                    "-pix_fmt", "yuv420p", "-preset", "veryfast",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", merged_raw,
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        # Mix subtle rhythmic BGM bed continuously across entire video (stream-copy video = instant!)
        tmp_out = output_mp4 + ".tmp.mp4"
        if bgm_wav and os.path.exists(bgm_wav):
            bgm_res = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", merged_raw,
                    "-stream_loop", "-1", "-i", bgm_wav,
                    "-filter_complex",
                    "[0:a]aresample=44100,aformat=channel_layouts=stereo[main];"
                    "[1:a]aresample=44100,aformat=channel_layouts=stereo,volume=0.14[bgm];"
                    "[main][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]",
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
                    "-movflags", "+faststart",
                    tmp_out,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            if bgm_res.returncode != 0:
                shutil.copy2(merged_raw, tmp_out)
        else:
            shutil.copy2(merged_raw, tmp_out)

        os.replace(tmp_out, output_mp4)

    shutil.rmtree(temp_dir, ignore_errors=True)
    print(f"Rendered Versus Studio map video: {output_mp4}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python versus_studio.py <plan.json> [output.mp4]")
        sys.exit(1)
    out = sys.argv[2] if len(sys.argv) >= 3 else "versus_output.mp4"
    render_versus_video(sys.argv[1], out)
