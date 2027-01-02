import hashlib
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
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from versus_themes import VERSUS_THEMES
except Exception:
    VERSUS_THEMES = {"geo_map": {"accent": (250, 204, 21)}}

from versus_map_helper import (
    build_flag_map_canvas,
    build_versus_map_rig,
    normalize_map_style,
)

try:
    from versus_cutout import (
        BAD_IMG_WORDS,
        fetch_commons_scored_photo,
        fetch_transparent_wikimedia_png,
        is_bad_thumbnail,
        is_landmark_query,
        is_mismatched_celebration_photo,
        is_mismatched_market_photo,
        is_rejected_biography,
        is_rejected_corporate_building,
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
        "shinkansen_map", "route", "corridor", "network", "headquarters",
    )

    def looks_like_map_or_diagram(_img):
        return False

    def is_rejected_biography(_t, _d, _q):
        return False

    def is_rejected_corporate_building(_t, _u, _d, _q):
        return False

    def is_mismatched_market_photo(_t, _u, _q):
        return False

    def is_mismatched_celebration_photo(_t, _u, _q):
        return False

W, H = 1080, 1920
FPS = 24
WORK_DIR = os.path.join(BASE_DIR, "_versus_cache")
TTS_CACHE_DIR = os.path.join(WORK_DIR, "tts")
os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(TTS_CACHE_DIR, exist_ok=True)
WHOOSH_SFX = os.path.join(BASE_DIR, "intro_whoosh.wav")
STYLE_CFG_PATHS = (
    "/sdcard/Movies/NewsReel/assets/versus_map_style.json",
    os.path.join(BASE_DIR, "versus_map_style.json"),
)

HEADERS = {"User-Agent": "TechWadhVersusStudio/9.2 (contact: local-render)"}
_FONT_CACHE = {}


def _make_top_scrim(height=200, max_alpha=145):
    scrim = Image.new("RGBA", (W, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(scrim)
    for y in range(height):
        p = 1.0 - (y / float(max(1, height - 1)))
        a = int(max_alpha * (p * p))
        d.line([(0, y), (W, y)], fill=(6, 10, 20, a))
    return scrim


_TOP_SCRIM = _make_top_scrim(200, 145)


def resolve_map_style(script_json_path, data, cli_style=None):
    if cli_style:
        return normalize_map_style(cli_style)
    env_style = os.environ.get("VERSUS_MAP_STYLE", "").strip()
    if env_style:
        return normalize_map_style(env_style)
    if data.get("map_style"):
        return normalize_map_style(data.get("map_style"))

    try:
        job_dir = os.path.dirname(os.path.abspath(script_json_path))
        input_json = os.path.join(job_dir, "input.json")
        if os.path.exists(input_json):
            with open(input_json, "r", encoding="utf-8") as f:
                inp = json.load(f)
            if inp.get("map_style"):
                return normalize_map_style(inp.get("map_style"))
    except Exception:
        pass

    for cfg_path in STYLE_CFG_PATHS:
        try:
            if os.path.exists(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg.get("map_style"):
                    return normalize_map_style(cfg.get("map_style"))
        except Exception:
            continue

    return "dark_vector"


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
# Pure-Python Devanagari -> Hinglish Transliterator (Crisp Android Captions)
# ---------------------------------------------------------------------------

_DEV_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o",
}
_DEV_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh",
    "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "ड़": "r", "ढ़": "rh", "फ़": "f",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o",
}
_DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _devanagari_to_hinglish(text):
    s = str(text or "").translate(_DEV_DIGITS)
    if not any("\u0900" <= ch <= "\u097f" for ch in s):
        return re.sub(r"\s+", " ", s).strip()

    out = []
    n = len(s)
    i = 0
    while i < n:
        ch = s[i]
        if i + 1 < n and s[i + 1] == "़" and (ch + "़") in _DEV_CONSONANTS:
            cons = _DEV_CONSONANTS[ch + "़"]
            i += 2
        elif ch in _DEV_CONSONANTS:
            cons = _DEV_CONSONANTS[ch]
            i += 1
        elif ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
            i += 1
            continue
        elif ch in ("ं", "ँ"):
            out.append("n")
            i += 1
            continue
        elif ch == "ः":
            out.append("h")
            i += 1
            continue
        elif ch in ("।", "॥"):
            out.append(" ")
            i += 1
            continue
        elif ch in ("्", "़"):
            i += 1
            continue
        else:
            out.append(ch)
            i += 1
            continue

        if i < n and s[i] == "्":
            out.append(cons)
            i += 1
        elif i < n and s[i] in _DEV_MATRAS:
            out.append(cons + _DEV_MATRAS[s[i]])
            i += 1
        else:
            at_end = (i >= n) or (not ("\u0900" <= s[i] <= "\u097f")) or (s[i] in ("।", "॥"))
            out.append(cons if at_end else cons + "a")

    res = "".join(out)
    res = re.sub(r"[^A-Za-z0-9\s\-'&₹$]", " ", res)
    return re.sub(r"\s+", " ", res).strip()


# ---------------------------------------------------------------------------
# Audio Engine: Custom BGM Override + Procedural BGM + Pop SFX
# ---------------------------------------------------------------------------

def _ensure_pop_sfx():
    out = os.path.join(WORK_DIR, "sfx_pop_v1.wav")
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return out
    sr = 44100
    n = int(sr * 0.095)
    samples = []
    for i in range(n):
        t = i / float(sr)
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
    custom_candidates = [
        os.environ.get("VERSUS_BGM_PATH", "").strip(),
        os.path.join(BASE_DIR, "versus_bgm.mp3"),
        os.path.join(BASE_DIR, "versus_bgm.wav"),
        os.path.expanduser("~/.newsreel/versus_bgm.mp3"),
        os.path.expanduser("~/.newsreel/versus_bgm.wav"),
        "/sdcard/Movies/NewsReel/versus_bgm.mp3",
    ]
    for p in custom_candidates:
        if p and os.path.exists(p) and os.path.getsize(p) > 5000:
            return p, True

    out = os.path.join(WORK_DIR, "versus_bgm_v1.wav")
    if os.path.exists(out) and os.path.getsize(out) > 20000:
        return out, False
    sr = 22050
    bpm = 116.0
    beat_sec = 60.0 / bpm
    total_beats = 16
    total_sec = beat_sec * total_beats
    n = int(sr * total_sec)
    bass_notes = [55.0, 55.0, 55.0, 55.0, 43.65, 43.65, 43.65, 43.65,
                  65.41, 65.41, 65.41, 65.41, 49.00, 49.00, 49.00, 49.00]
    rng = random.Random(21)
    buf = bytearray(n * 2)
    for i in range(n):
        t = i / float(sr)
        b_idx = int(t / beat_sec) % total_beats
        b_pos = (t % beat_sec) / beat_sec
        half_pos = (t % (beat_sec * 0.5)) / (beat_sec * 0.5)

        kick_freq = 48.0 + 95.0 * math.exp(-b_pos * 28.0)
        kick = math.sin(2.0 * math.pi * kick_freq * (b_pos * beat_sec)) * math.exp(-b_pos * 10.5) * 0.42
        bf = bass_notes[b_idx]
        bass_env = math.exp(-half_pos * 5.2)
        bass = (math.sin(2.0 * math.pi * bf * t) + 0.35 * math.sin(4.0 * math.pi * bf * t)) * bass_env * 0.24
        hat_env = math.exp(-half_pos * 34.0)
        hat = rng.uniform(-1.0, 1.0) * hat_env * (0.06 if (int(t / (beat_sec * 0.5)) % 2 == 1) else 0.025)
        pad = math.sin(2.0 * math.pi * (bf * 4.0) * t) * 0.045

        s = max(-0.95, min(0.95, kick + bass + hat + pad))
        struct.pack_into("<h", buf, i * 2, int(s * 32767))

    with wave.open(out, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(buf)
    return out, False


# ---------------------------------------------------------------------------
# Cutout-First & Relevance-Guarded Element Fetcher
# ---------------------------------------------------------------------------

def _fetch_wikimedia_image(query, out_path, fallback_query=None):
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
                f"&generator=search&gsrsearch={enc}&gsrlimit=6"
                "&prop=pageimages|description&piprop=thumbnail&pithumbsize=800"
            )
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=7) as resp:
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
                if is_rejected_corporate_building(p_title, thumb, p_desc, clean_q):
                    continue
                if is_mismatched_market_photo(p_title, thumb, clean_q):
                    continue
                if is_mismatched_celebration_photo(p_title, thumb, clean_q):
                    continue
                ireq = urllib.request.Request(thumb, headers=HEADERS)
                with urllib.request.urlopen(ireq, timeout=8) as ir:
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
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=14)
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


def load_premium_element(path, side="left", query="", target_size=(520, 345)):
    if not path or not os.path.exists(path):
        return None, False
    if _HAS_CUTOUT_ENGINE:
        return prepare_versus_subject(path, query=query, side=side, max_size=(600, 420))
    try:
        img = Image.open(path).convert("RGBA")
        photo = ImageOps.fit(img.convert("RGB"), target_size, Image.Resampling.LANCZOS).convert("RGBA")
        return photo, False
    except Exception:
        return None, False


# ---------------------------------------------------------------------------
# Bulletproof Voice Engine: Reuse Job Voices + Sequential Cached TTS (ZERO MUTE!)
# ---------------------------------------------------------------------------

def _find_existing_job_voice(job_dir, idx, total_beats):
    """
    AutoJs6 already generates Voice 1/N..N/N in the job folder before launching
    versus_studio.py! Reusing those avoids duplicate Edge-TTS rate-limiting.
    """
    if not job_dir or not os.path.isdir(job_dir):
        return None
    # Check both 0-based and 1-based naming conventions used by InfoReel/AutoJs6
    candidates = [
        f"voice_{idx}.mp3", f"voice_{idx + 1}.mp3",
        f"v{idx}.mp3", f"v{idx + 1}.mp3",
        f"vo_{idx}.mp3", f"vo_{idx + 1}.mp3",
        f"scene_{idx}.mp3", f"scene_{idx + 1}.mp3",
        f"audio_{idx}.mp3", f"audio_{idx + 1}.mp3",
        f"s{idx}.mp3", f"s{idx + 1}.mp3",
        f"voice_{idx}.wav", f"voice_{idx + 1}.wav",
        f"v{idx}.wav", f"v{idx + 1}.wav",
        f"scene_{idx}.wav", f"scene_{idx + 1}.wav",
    ]
    # Prefer 1-based match if index 0 doesn't exist (e.g., voice_1..voice_8)
    has_zero = any(
        os.path.exists(os.path.join(job_dir, f"{pref}0.{ext}"))
        for pref in ("voice_", "v", "vo_", "scene_", "audio_", "s")
        for ext in ("mp3", "wav")
    )
    if has_zero:
        ordered = [c for c in candidates if re.search(rf"(?<!\d){idx}\.", c)]
    else:
        ordered = [c for c in candidates if re.search(rf"(?<!\d){idx + 1}\.", c)]

    for name in ordered:
        p = os.path.join(job_dir, name)
        if os.path.exists(p) and os.path.getsize(p) > 800:
            return p
    return None


def _trim_silence_and_pace(src_audio, out_audio, tempo=1.0):
    """Trim leading/trailing silence from TTS so captions & voice sync to the exact millisecond."""
    if not src_audio or not os.path.exists(src_audio):
        return None
    afilters = [
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB",
        "areverse",
        "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB",
        "areverse",
    ]
    if abs(tempo - 1.0) > 0.02:
        afilters.append(f"atempo={tempo:.2f}")
    try:
        res = subprocess.run(
            [
                "ffmpeg", "-y", "-i", src_audio,
                "-af", ",".join(afilters),
                "-c:a", "libmp3lame", "-q:a", "4", "-ar", "44100", out_audio,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=15,
        )
        if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
            return out_audio
    except Exception:
        pass
    return src_audio


def auto_generate_tts(text, out_audio, force_voice=None):
    """
    Sequential, cached, multi-fallback TTS generator (ZERO silent beats!):
      1. Local hash cache in _versus_cache/tts/
      2. edge-tts (4 retries with progressive backoff)
      3. termux/tts.py helper
      4. gTTS / Google Translate TTS fallback (never leaves a beat MUTE!)
    """
    clean_text = re.sub(r"\s+", " ", str(text or "").strip())
    if not clean_text:
        return None

    locked_voice = (force_voice or os.environ.get("VERSUS_TTS_VOICE", "hi-IN-MadhurNeural")).strip() or "hi-IN-MadhurNeural"
    tts_rate = os.environ.get("VERSUS_TTS_RATE", "+18%").strip() or "+18%"
    tts_pitch = os.environ.get("VERSUS_TTS_PITCH", "+2Hz").strip() or "+2Hz"

    cache_key = hashlib.md5(f"v92|{locked_voice}|{tts_rate}|{tts_pitch}|{clean_text}".encode("utf-8")).hexdigest()
    cached_mp3 = os.path.join(TTS_CACHE_DIR, f"{cache_key}.mp3")
    if os.path.exists(cached_mp3) and os.path.getsize(cached_mp3) > 800:
        shutil.copy2(cached_mp3, out_audio)
        return out_audio

    has_edge = bool(shutil.which("edge-tts"))
    tts_py = os.path.join(BASE_DIR, "tts.py")
    raw_tmp = out_audio + ".raw.mp3"

    # 1. Try edge-tts (up to 4 sequential retries — no parallel burst throttling!)
    if has_edge:
        for attempt in range(4):
            try:
                cmd = [
                    "edge-tts",
                    "--voice", locked_voice,
                    "--rate", tts_rate,
                    "--pitch", tts_pitch,
                    "--text", clean_text,
                    "--write-media", raw_tmp,
                ]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=22)
                if res.returncode == 0 and os.path.exists(raw_tmp) and os.path.getsize(raw_tmp) > 800:
                    trimmed = _trim_silence_and_pace(raw_tmp, out_audio, tempo=1.0)
                    try:
                        shutil.copy2(trimmed, cached_mp3)
                    except Exception:
                        pass
                    return trimmed
            except Exception:
                pass
            time.sleep(0.7 * (attempt + 1))

    # 2. Fallback to local termux/tts.py
    if os.path.exists(tts_py):
        for cmd in [
            [sys.executable, tts_py, clean_text, raw_tmp],
            [sys.executable, tts_py, "--text", clean_text, "--out", raw_tmp],
        ]:
            try:
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=22)
                if res.returncode == 0 and os.path.exists(raw_tmp) and os.path.getsize(raw_tmp) > 800:
                    trimmed = _trim_silence_and_pace(raw_tmp, out_audio, tempo=1.12)
                    try:
                        shutil.copy2(trimmed, cached_mp3)
                    except Exception:
                        pass
                    return trimmed
            except Exception:
                pass

    # 3. Last-resort Google Translate TTS HTTP fallback (zero dependencies, guarantees non-mute!)
    try:
        lang = "hi" if any("\u0900" <= ch <= "\u097f" for ch in clean_text) else "en"
        q = urllib.parse.quote(clean_text[:180])
        g_url = f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl={lang}&q={q}"
        req = urllib.request.Request(g_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read()
        if len(raw) > 800:
            with open(raw_tmp, "wb") as f:
                f.write(raw)
            trimmed = _trim_silence_and_pace(raw_tmp, out_audio, tempo=1.14)
            try:
                shutil.copy2(trimmed, cached_mp3)
            except Exception:
                pass
            return trimmed
    except Exception:
        pass

    print(f"  [WARN] All TTS engines failed for: {clean_text[:45]}...")
    return None


def get_audio_duration(audio_path, default_dur=2.2, min_dur=0.5):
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
        return max(min_dur, float(res.stdout.strip()))
    except Exception:
        return default_dur


def get_media_duration(media_path, default_dur=30.0):
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", media_path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
        )
        return float(res.stdout.strip())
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
            cap_rom = str(sc.get("caption_rom") or "").strip()
            q = str(sc.get("search_query") or sc.get("image_query") or f"{title} {place_label}").strip()
            beats.append({
                "side": side,
                "title": title,
                "kicker": kicker,
                "vo": vo,
                "caption_rom": cap_rom,
                "image_query": q,
                "duration": float(sc.get("duration") or 2.4),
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
                    "duration": 2.4,
                })
                raw_beats.append({
                    "side": "right",
                    "title": right_val,
                    "kicker": caption if len(caption.split()) <= 3 else "",
                    "vo": "",
                    "image_query": f"{right_val} {side_labels[1]}",
                    "duration": 2.4,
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
                "duration": 2.4,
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
            "duration": 2.4,
        })

    if len(raw_beats) < 2:
        raw_beats = [
            {
                "side": "left" if i % 2 == 0 else "right",
                "title": str(sc.get("caption_en") or "").strip(),
                "kicker": "",
                "vo": str(sc.get("line") or "").strip(),
                "image_query": f"{sc.get('caption_en', '')}",
                "duration": 2.4,
            }
            for i, sc in enumerate(scenes)
        ]

    style_cycle = ["brush", "outline", "brush", "outline"]
    for i, b in enumerate(raw_beats):
        b.setdefault("style", style_cycle[i % len(style_cycle)])
    return raw_beats


# ---------------------------------------------------------------------------
# Bold Reference-Style Typography + Balanced Synced Captions + Round HUD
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


def _build_torn_brush_overlay(text, seed=1, start_size=58, max_width=860):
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

    pad_x, pad_y = 38, 18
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


def _build_outlined_text_overlay(text, start_size=64, max_width=880, fill_rgb=(255, 255, 255)):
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
        d.text((tx, ty), ln, font=font, fill=(*fill_rgb, 255), stroke_width=stroke_w, stroke_fill=(10, 14, 24, 255))
        cur_y += lh + line_gap

    return canvas


def _build_synced_caption_frames(caption_text, chunk_size=3):
    clean = re.sub(r"\s+", " ", str(caption_text or "").strip())
    if not clean:
        return []
    words = [w.upper() for w in clean.split(" ") if w.strip()]
    if not words:
        return []

    font = get_font(38)
    stroke_w = 6
    gap = 16
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))

    if chunk_size == 3 and len(words) >= 4 and len(words) % 3 == 1:
        head = words[:-4]
        chunks = [head[i:i + 3] for i in range(0, len(head), 3)]
        chunks.append(words[-4:-2])
        chunks.append(words[-2:])
    else:
        chunks = [words[i:i + chunk_size] for i in range(0, len(words), chunk_size)]

    sprites = []
    for ch_words in chunks:
        w_info = []
        total_w = 0
        max_h = 0
        for w in ch_words:
            bb = tmp.textbbox((0, 0), w, font=font, stroke_width=stroke_w)
            ww, wh = bb[2] - bb[0], bb[3] - bb[1]
            w_info.append((w, ww, wh, bb[0], bb[1]))
            total_w += ww
            max_h = max(max_h, wh)
        total_w += gap * max(0, len(ch_words) - 1)

        pad_x, pad_y = 26, 13
        cw, ch_h = total_w + pad_x * 2, max_h + pad_y * 2

        for active_i in range(len(ch_words)):
            canvas = Image.new("RGBA", (cw + 8, ch_h + 10), (0, 0, 0, 0))
            d = ImageDraw.Draw(canvas)
            d.rounded_rectangle([4, 4, 4 + cw, 4 + ch_h], radius=18, fill=(8, 12, 22, 205))
            cur_x = 4 + pad_x
            for j, (w, ww, wh, ox, oy) in enumerate(w_info):
                tx = cur_x - ox
                ty = 4 + pad_y + (max_h - wh) // 2 - oy
                col = (250, 204, 21, 255) if j == active_i else (255, 255, 255, 255)
                d.text((tx + 2, ty + 3), w, font=font, fill=(0, 0, 0, 220), stroke_width=stroke_w, stroke_fill=(0, 0, 0, 220))
                d.text((tx, ty), w, font=font, fill=col, stroke_width=stroke_w, stroke_fill=(10, 14, 24, 255))
                cur_x += ww + gap
            sprites.append(canvas)
    return sprites


def _build_round_pill(round_idx, total_rounds, side="left"):
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    txt = f"ROUND {round_idx} / {total_rounds}"
    font = get_font(26)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px, py = 22, 8
    pw, ph = tw + px * 2, th + py * 2
    canvas = Image.new("RGBA", (pw + 6, ph + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle([3, 3, 3 + pw, 3 + ph], radius=ph // 2, fill=(10, 16, 30, 232), outline=(*accent, 225), width=2)
    d.text((3 + px - bb[0], 3 + py - bb[1]), txt, font=font, fill=(255, 255, 255, 255))
    return canvas


def _draw_round_hud_fast(img_rgb, round_pill, overall_progress, side="left", show_pill=True):
    img_rgb.paste(_TOP_SCRIM, (0, 0), _TOP_SCRIM)
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    d = ImageDraw.Draw(img_rgb)

    bar_x0, bar_x1, bar_y = 90, W - 90, 96
    bar_h = 8
    d.rounded_rectangle([bar_x0, bar_y, bar_x1, bar_y + bar_h], radius=4, fill=(90, 102, 122))
    fill_w = int((bar_x1 - bar_x0) * max(0.02, min(1.0, overall_progress)))
    if fill_w > 4:
        d.rounded_rectangle([bar_x0, bar_y, bar_x0 + fill_w, bar_y + bar_h], radius=4, fill=accent)

    if show_pill and round_pill is not None:
        img_rgb.paste(round_pill, ((W - round_pill.width) // 2, 115), round_pill)


def _place_short_code(label):
    words = [re.sub(r"[^A-Za-z0-9]", "", w) for w in str(label or "").split()]
    words = [w for w in words if w]
    if not words:
        return "VS"
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    return words[0][:3].upper()


def _make_flag_badge(flag_img, label, side="left", size=(330, 220)):
    accent = (56, 189, 248) if side == "right" else (250, 204, 21)
    bw, bh = size
    pad = 24
    canvas = Image.new("RGBA", (bw + pad * 2, bh + pad * 2 + 62), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    sh = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad, pad + 10, pad + bw, pad + bh + 10], radius=24, fill=200)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
    sh_l = Image.new("RGBA", canvas.size, (0, 0, 0, 255))
    sh_l.putalpha(sh)
    canvas.alpha_composite(sh_l)

    if flag_img is not None:
        card = ImageOps.fit(flag_img.convert("RGB"), (bw, bh), Image.Resampling.LANCZOS).convert("RGBA")
    else:
        c1 = (249, 115, 22) if side == "left" else (14, 165, 233)
        c2 = (234, 88, 12) if side == "left" else (37, 99, 235)
        card = Image.new("RGBA", (bw, bh), (*c1, 255))
        cd = ImageDraw.Draw(card)
        cd.rectangle([0, bh // 2, bw, bh], fill=(*c2, 255))
        code = _place_short_code(label)
        f_big = get_font(74 if len(code) >= 3 else 88)
        bb = cd.textbbox((0, 0), code, font=f_big)
        tx = (bw - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (bh - (bb[3] - bb[1])) // 2 - bb[1]
        cd.text((tx + 4, ty + 6), code, font=f_big, fill=(0, 0, 0, 120))
        cd.text((tx, ty), code, font=f_big, fill=(255, 255, 255, 255))

    mask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, bw, bh], radius=24, fill=255)
    card.putalpha(mask)
    canvas.paste(card, (pad, pad), card)
    d.rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=24, outline=(*accent, 250), width=6)

    lbl = str(label or "").strip().upper()
    f_lbl = get_font(34 if len(lbl) <= 12 else 28)
    bb = d.textbbox((0, 0), lbl, font=f_lbl, stroke_width=5)
    lw = bb[2] - bb[0]
    lx = (canvas.width - lw) // 2 - bb[0]
    ly = pad + bh + 16 - bb[1]
    d.text((lx, ly), lbl, font=f_lbl, fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(10, 14, 24, 255))
    return canvas


def _build_vs_emblem():
    size = 156
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    d.ellipse([8, 12, size - 8, size - 4], fill=(0, 0, 0, 165))
    d.ellipse([8, 8, size - 8, size - 8], fill=(250, 204, 21, 255), outline=(255, 255, 255, 255), width=6)
    f = get_font(62)
    bb = d.textbbox((0, 0), "VS", font=f)
    d.text(((size - (bb[2] - bb[0])) // 2 - bb[0], (size - (bb[3] - bb[1])) // 2 - bb[1] - 2), "VS", font=f, fill=(10, 16, 28, 255))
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
        beat["_outline_main"] = _build_outlined_text_overlay(title, start_size=64, max_width=880)
    else:
        beat["_brush_main"], beat["_sparks_main"] = _build_torn_brush_overlay(title, seed=idx + 3, start_size=58, max_width=860)

    raw_cap = str(beat.get("caption_rom") or "").strip()
    if not raw_cap:
        raw_cap = _devanagari_to_hinglish(beat.get("vo") or "")
    beat["_caption_sprites"] = _build_synced_caption_frames(raw_cap, chunk_size=3)


# ---------------------------------------------------------------------------
# Fast RGB-Direct Whip-Zoom Camera + Pre-Blurred Intro/Outro
# ---------------------------------------------------------------------------

def _get_fly_timing(side, prev_side):
    if prev_side is not None and prev_side != side:
        return 0.54
    return 0.44


def _crop_master_camera(master, cx, cy, crop_w, crop_h):
    mw, mh = master.size
    crop_w = max(120.0, min(float(mw), crop_w))
    crop_h = max(200.0, min(float(mh), crop_h))
    x0 = max(0.0, min(mw - crop_w, cx - crop_w / 2.0))
    y0 = max(0.0, min(mh - crop_h, cy - crop_h / 2.0))
    return master.crop((int(x0), int(y0), int(x0 + crop_w), int(y0 + crop_h))).resize((W, H), Image.Resampling.BILINEAR)


def _render_hi_res_hold(hi_canvas, side, hold_p, snap_zoom=1.0):
    hw, hh = hi_canvas.size
    scale = (1.0 - 0.075 * hold_p) * snap_zoom
    cw = max(W, min(hw, int(hw * scale)))
    ch = max(H, min(hh, int(hh * scale)))
    pan_dir = -1 if side == "left" else 1
    dx = int(pan_dir * (hw - cw) * 0.28 * (hold_p - 0.5))
    left = max(0, min(hw - cw, (hw - cw) // 2 + dx))
    top = max(0, min(hh - ch, (hh - ch) // 2))
    return hi_canvas.crop((left, top, left + cw, top + ch)).resize((W, H), Image.Resampling.BILINEAR)


def _build_preblurred_wide_bg(rig, bg_cache, map_style="dark_vector"):
    if rig and rig.get("ok") and rig.get("master") is not None:
        master = rig["master"]
        wc = rig["cams"]["wide"]
        base = _crop_master_camera(master, wc["cx"], wc["cy"], wc["w"] * 1.04, wc["h"] * 1.04)
    else:
        base_map = bg_cache.get("left") or Image.new("RGB", (W, H), (11, 18, 32))
        base = base_map.resize((W, H), Image.Resampling.BILINEAR)
    blurred = base.filter(ImageFilter.GaussianBlur(radius=10))
    tint_col = (15, 23, 42) if map_style == "clean_editorial" else (5, 10, 22)
    tint_alpha = 0.52 if map_style == "clean_editorial" else 0.58
    return Image.blend(blurred, Image.new("RGB", (W, H), tint_col), tint_alpha)


def _render_flyover_background(rig, bg_cache, side, prev_side, t_local, duration):
    hi_map = (rig.get("hi_res") or {}).get(side) if rig else None

    if rig and rig.get("ok") and rig.get("master") is not None:
        master = rig["master"]
        cams = rig["cams"]
        dst_cam = cams[side]
        wide_cam = cams["wide"]
        src_cam = cams[prev_side] if (prev_side in cams) else wide_cam

        dst_cy = dst_cam["cy"] - dst_cam["h"] * 0.05
        src_cy = src_cam["cy"] - src_cam["h"] * 0.05 if (prev_side in cams) else wide_cam["cy"]

        fly_dur = _get_fly_timing(side, prev_side)

        if t_local < fly_dur:
            p = ease_in_out(t_local / fly_dur)
            arc = math.sin(math.pi * p) if (prev_side in cams and prev_side != side) else (1.0 - p) * 0.42
            cx = src_cam["cx"] + (dst_cam["cx"] - src_cam["cx"]) * p
            cy = src_cy + (dst_cy - src_cy) * p
            base_w = src_cam["w"] + (dst_cam["w"] - src_cam["w"]) * p
            base_h = src_cam["h"] + (dst_cam["h"] - src_cam["h"]) * p
            w_zoom = base_w + (wide_cam["w"] - base_w) * (arc * 0.90)
            h_zoom = base_h + (wide_cam["h"] - base_h) * (arc * 0.90)
            rem = fly_dur - t_local
            if rem < 0.08 and hi_map is not None:
                dive = 1.0 - (rem / 0.08)
                w_zoom *= (1.0 - 0.16 * dive)
                h_zoom *= (1.0 - 0.16 * dive)
            return _crop_master_camera(master, cx, cy, w_zoom, h_zoom)

        t_land = t_local - fly_dur
        hold_p = ease_in_out(t_land / max(0.2, duration - fly_dur))
        if hi_map is not None:
            snap = 1.0 + 0.04 * (1.0 - ease_out_cubic(min(1.0, t_land / 0.14)))
            return _render_hi_res_hold(hi_map, side, hold_p, snap_zoom=snap)

        zoom_factor = 1.0 - 0.065 * hold_p
        pan_dir = -1 if side == "left" else 1
        drift_x = dst_cam["cx"] + pan_dir * (dst_cam["w"] * 0.025) * (hold_p - 0.5)
        return _crop_master_camera(master, drift_x, dst_cy, dst_cam["w"] * zoom_factor, dst_cam["h"] * zoom_factor)

    base_map = bg_cache[side]
    p = ease_in_out(t_local / max(0.1, duration))
    return _render_hi_res_hold(base_map, side, p)


def _paste_wipe_left_to_right(dst_rgb, overlay, x, y, progress):
    if overlay is None or progress <= 0.0:
        return
    if progress >= 0.99:
        dst_rgb.paste(overlay, (x, y), overlay)
        return
    cut_w = max(1, int(overlay.width * ease_out_cubic(progress)))
    cropped = overlay.crop((0, 0, cut_w, overlay.height))
    dst_rgb.paste(cropped, (x, y), cropped)


def _paste_pop_scale(dst_rgb, overlay, cx, cy, progress, y_offset=0):
    if overlay is None or progress <= 0.0:
        return
    if progress >= 0.99:
        dst_rgb.paste(overlay, (cx - overlay.width // 2, cy - overlay.height // 2 + int(y_offset)), overlay)
        return
    sc = 0.76 + 0.24 * ease_out_back(progress)
    nw = max(1, int(overlay.width * sc))
    nh = max(1, int(overlay.height * sc))
    scaled = overlay.resize((nw, nh), Image.Resampling.BILINEAR)
    y_slide = int((1.0 - ease_out_cubic(progress)) * 26)
    dst_rgb.paste(scaled, (cx - nw // 2, cy - nh // 2 + y_slide + int(y_offset)), scaled)


def _render_intro_frame(wide_bg_blurred, intro_assets, t_local, duration):
    bg = wide_bg_blurred.copy()
    left_badge = intro_assets["left_badge"]
    right_badge = intro_assets["right_badge"]
    vs_emblem = intro_assets["vs_emblem"]
    title_ov = intro_assets["title_ov"]
    sub_ov = intro_assets["sub_ov"]

    p_slide = ease_out_back(min(1.0, t_local / 0.34))
    lx = int(-260 + (285 + 260) * p_slide)
    rx = int(W + 260 - (W + 260 - (W - 285)) * p_slide)
    bg.paste(left_badge, (lx - left_badge.width // 2, 820 - left_badge.height // 2), left_badge)
    bg.paste(right_badge, (rx - right_badge.width // 2, 820 - right_badge.height // 2), right_badge)

    if t_local >= 0.16:
        _paste_pop_scale(bg, vs_emblem, W // 2, 790, min(1.0, (t_local - 0.16) / 0.26))
    if t_local >= 0.08 and title_ov is not None:
        _paste_pop_scale(bg, title_ov, W // 2, 500, min(1.0, (t_local - 0.08) / 0.26))
    if t_local >= 0.34 and sub_ov is not None:
        _paste_pop_scale(bg, sub_ov, W // 2, 1170, min(1.0, (t_local - 0.34) / 0.24))

    return bg


def _render_outro_frame(wide_bg_blurred, outro_assets, t_local, duration):
    bg = wide_bg_blurred.copy()
    left_badge = outro_assets["left_badge"]
    right_badge = outro_assets["right_badge"]
    vs_emblem = outro_assets["vs_emblem"]
    cta_top = outro_assets["cta_top"]
    cta_pill = outro_assets["cta_pill"]

    p_in = min(1.0, t_local / 0.28)
    _paste_pop_scale(bg, left_badge, 285, 840, p_in)
    _paste_pop_scale(bg, right_badge, W - 285, 840, p_in)
    if t_local >= 0.12:
        _paste_pop_scale(bg, vs_emblem, W // 2, 810, min(1.0, (t_local - 0.12) / 0.24))
    if t_local >= 0.06 and cta_top is not None:
        _paste_pop_scale(bg, cta_top, W // 2, 515, min(1.0, (t_local - 0.06) / 0.24))
    if t_local >= 0.28 and cta_pill is not None:
        _paste_pop_scale(bg, cta_pill, W // 2, 1210, min(1.0, (t_local - 0.28) / 0.24))

    return bg


def render_beat_frame(beat, rig, bg_cache, t_local, duration, beat_idx, total_beats, round_pill, vo_start_s, vo_dur_s, prev_side=None):
    side = beat.get("side", "left")
    fly_dur = _get_fly_timing(side, prev_side)
    pop_t = fly_dur

    img = _render_flyover_background(rig, bg_cache, side, prev_side, t_local, duration)

    overall_p = (beat_idx + (t_local / max(0.1, duration))) / float(max(1, total_beats))
    _draw_round_hud_fast(img, round_pill, overall_p, side=side, show_pill=(t_local >= pop_t))

    asset = beat.get("_asset")
    if asset is not None and t_local >= pop_t:
        t_after = t_local - pop_t
        ep = min(1.0, t_after / 0.22)
        bob_y = math.sin(t_after * 3.8) * 6.0 if ep >= 0.99 else 0.0
        _paste_pop_scale(img, asset, W // 2, 468, ep, y_offset=bob_y)

    kicker_pill = beat.get("_kicker_pill")
    brush_main = beat.get("_brush_main")
    sparks_main = beat.get("_sparks_main")
    outline_main = beat.get("_outline_main")

    if kicker_pill is not None and t_local >= pop_t + 0.04:
        kp = min(1.0, (t_local - (pop_t + 0.04)) / 0.16)
        _paste_pop_scale(img, kicker_pill, W // 2, 1275, kp)

    if t_local >= pop_t + 0.08:
        tp_txt = min(1.0, (t_local - (pop_t + 0.08)) / 0.20)
        anchor_y = 1370
        if brush_main is not None:
            bx = (W - brush_main.width) // 2
            by = anchor_y - brush_main.height // 2
            _paste_wipe_left_to_right(img, brush_main, bx, by, tp_txt)
            if sparks_main is not None and t_local >= pop_t + 0.22:
                sp = min(1.0, (t_local - (pop_t + 0.22)) / 0.14)
                _paste_pop_scale(img, sparks_main, bx + brush_main.width // 2, by + brush_main.height // 2, sp)
        elif outline_main is not None:
            _paste_pop_scale(img, outline_main, W // 2, anchor_y, tp_txt)

    # Exact 1:1 Voice-to-Caption sync: starts at vo_start_s and finishes exactly at vo_start_s + vo_dur_s!
    cap_sprites = beat.get("_caption_sprites") or []
    if cap_sprites and t_local >= vo_start_s:
        cap_p = max(0.0, min(0.999, (t_local - vo_start_s) / max(0.25, vo_dur_s)))
        sp_idx = int(cap_p * len(cap_sprites))
        cap_img = cap_sprites[sp_idx]
        cx = (W - cap_img.width) // 2
        cy = 1505 - cap_img.height // 2
        img.paste(cap_img, (cx, cy), cap_img)

    return img


def _encode_segment(frames_iter, total_frames, seg_mp4, audio_path=None, vo_delay_ms=0, whoosh_path=None, whoosh_vol=0.28, pop_path=None, pop_delay_ms=560):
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
        delay_f = f",adelay={int(vo_delay_ms)}|{int(vo_delay_ms)}" if vo_delay_ms > 0 else ""
        filter_parts.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo{delay_f},apad[vo]")
        mix_labels.append("[vo]")
        in_idx += 1
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        filter_parts.append(f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo[vo]")
        mix_labels.append("[vo]")
        in_idx += 1

    if whoosh_path and os.path.exists(whoosh_path):
        cmd += ["-i", whoosh_path]
        filter_parts.append(
            f"[{in_idx}:a]atrim=0:0.50,afade=t=out:st=0.24:d=0.26,volume={whoosh_vol:.2f},"
            f"aresample=44100,aformat=channel_layouts=stereo[whoosh]"
        )
        mix_labels.append("[whoosh]")
        in_idx += 1

    if pop_path and os.path.exists(pop_path):
        cmd += ["-i", pop_path]
        filter_parts.append(
            f"[{in_idx}:a]aresample=44100,aformat=channel_layouts=stereo,"
            f"volume=0.35,adelay={int(pop_delay_ms)}|{int(pop_delay_ms)}[pop]"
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
        "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-crf", "22", seg_mp4,
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for frame in frames_iter:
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
        raise RuntimeError(f"ffmpeg failed on {os.path.basename(seg_mp4)}: {err_bytes.decode(errors='ignore')[-400:]}")


def render_versus_video(script_json_path, output_mp4="versus_output.mp4", cli_style=None):
    t0_all = time.time()
    job_dir = os.path.dirname(os.path.abspath(script_json_path))
    with open(script_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    side_labels = _parse_side_labels(data)
    map_style = resolve_map_style(script_json_path, data, cli_style=cli_style)
    print(f"[Versus Studio v9.2 Audio-Lock] Style='{map_style}' · {side_labels[0]} vs {side_labels[1]}...")

    rig = build_versus_map_rig(side_labels[0], side_labels[1], W, H, map_style=map_style)
    bg_cache = {}
    if not rig.get("ok"):
        for side, label, key in [("left", side_labels[0], "left_bg"), ("right", side_labels[1], "right_bg")]:
            manual_bg = data.get(key)
            if manual_bg and os.path.exists(manual_bg):
                bg_cache[side] = Image.open(manual_bg).convert("RGB").resize((1240, 2204))
            else:
                bg_cache[side] = build_flag_map_canvas(label, 1240, 2204, side=side, map_style=map_style)

    beats = data.get("beats", [])
    if not beats and data.get("scenes"):
        beats = _convert_plan_scenes_to_beats(data, side_labels)

    has_whoosh = os.path.exists(WHOOSH_SFX) and os.path.getsize(WHOOSH_SFX) > 1000
    pop_sfx = _ensure_pop_sfx()
    bgm_path, is_custom_bgm = _ensure_bgm_loop()

    flags = rig.get("flags") or {}
    left_badge = _make_flag_badge(flags.get("left"), side_labels[0], side="left")
    right_badge = _make_flag_badge(flags.get("right"), side_labels[1], side="right")
    vs_emblem = _build_vs_emblem()
    wide_bg_blurred = _build_preblurred_wide_bg(rig, bg_cache, map_style=map_style)

    temp_dir = tempfile.mkdtemp(prefix="versus_")
    segment_files = []

    custom_hook_vo = str(data.get("intro_hook") or "").strip()
    if not custom_hook_vo:
        custom_hook_vo = f"{side_labels[0]} वर्सेस {side_labels[1]} — कौन जीतेगा?"
    custom_hook_tag = str(data.get("intro_hook_en") or "").strip() or "KAUN JEETEGA?"

    # --- 1. PARALLEL IMAGE FETCHING (fast) ---
    def _prep_beat_image(args_pair):
        idx, b = args_pair
        side = b.get("side", "left")
        place_label = side_labels[0] if side == "left" else side_labels[1]
        title = str(b.get("title") or "").strip()

        img_path = b.get("image")
        query = b.get("image_query") or f"{title} {place_label}".strip()
        if not img_path or not os.path.exists(img_path):
            auto_img = os.path.join(WORK_DIR, f"elem9_{abs(hash(query)) % 999999}.png")
            img_path = auto_fetch_image(query, auto_img, fallback_query=title, strip_places=side_labels)
        asset_img, is_cutout = load_premium_element(img_path, side=side, query=query)
        return idx, asset_img, is_cutout

    with ThreadPoolExecutor(max_workers=4) as ex:
        img_futs = [ex.submit(_prep_beat_image, (i, b)) for i, b in enumerate(beats)]
        for f in img_futs:
            idx, asset_img, is_cutout = f.result()
            beats[idx]["_asset"] = asset_img
            beats[idx]["_is_cutout"] = is_cutout

    # --- 2. SEQUENTIAL BULLETPROOF VOICE PREP (reuses AutoJs6 job voices -> ZERO Edge-TTS 429 MUTE!) ---
    intro_vo_path = os.path.join(temp_dir, "vo_intro.mp3")
    outro_vo_path = os.path.join(temp_dir, "vo_outro.mp3")
    intro_audio = auto_generate_tts(custom_hook_vo, intro_vo_path)

    total_beats = len(beats)
    reused_count = 0
    for idx, b in enumerate(beats):
        vo_out = os.path.join(temp_dir, f"vo_{idx}.mp3")
        existing = _find_existing_job_voice(job_dir, idx, total_beats)
        if existing:
            audio_path = _trim_silence_and_pace(existing, vo_out, tempo=1.12)
            reused_count += 1
        else:
            audio_path = auto_generate_tts(b.get("vo", ""), vo_out)
        b["_audio_path"] = audio_path

    outro_audio = auto_generate_tts("आप किसको चुनेंगे? कमेंट में बताओ!", outro_vo_path)
    print(f"  [Prefetch] Media + Voices ready in {time.time() - t0_all:.1f}s (reused {reused_count}/{total_beats} job voices)")

    # --- 3. VIRAL SPOKEN-HOOK INTRO (NEVER chops intro VO!) ---
    intro_vo_dur = get_audio_duration(intro_audio, 1.45, min_dur=0.8) if intro_audio else 1.45
    intro_dur = max(1.50, intro_vo_dur + 0.22)
    intro_assets = {
        "left_badge": left_badge,
        "right_badge": right_badge,
        "vs_emblem": vs_emblem,
        "title_ov": _build_outlined_text_overlay(f"{side_labels[0]} vs {side_labels[1]}", start_size=68, max_width=920),
        "sub_ov": _build_torn_brush_overlay(custom_hook_tag, seed=7, start_size=50, max_width=780)[0],
    }
    intro_mp4 = os.path.join(temp_dir, "seg_intro.mp4")
    intro_frames = max(1, int(intro_dur * FPS))
    _encode_segment(
        (_render_intro_frame(wide_bg_blurred, intro_assets, i / FPS, intro_dur) for i in range(intro_frames)),
        intro_frames,
        intro_mp4,
        audio_path=intro_audio,
        vo_delay_ms=60,
        whoosh_path=WHOOSH_SFX if has_whoosh else None,
        whoosh_vol=0.38,
        pop_path=pop_sfx,
        pop_delay_ms=160,
    )
    segment_files.append(intro_mp4)
    print(f"  - Intro Hook ({'VO' if intro_audio else 'MUTE'}): '{custom_hook_tag}' ({intro_dur:.2f}s)")

    # --- 4. PING-PONG COMPARISON BEATS (1:1 Locked Voice + Caption Sync!) ---
    prev_side = None
    total_rounds = max(1, (total_beats + 1) // 2)
    round_pill_cache = {}

    for idx, b in enumerate(beats):
        side = b.get("side", "left")
        place_label = side_labels[0] if side == "left" else side_labels[1]
        title = str(b.get("title") or "").strip()
        _prepare_beat_overlays(b, idx, place_label)

        cur_round = min(total_rounds, (idx // 2) + 1)
        rp_key = (cur_round, side)
        if rp_key not in round_pill_cache:
            round_pill_cache[rp_key] = _build_round_pill(cur_round, total_rounds, side=side)
        round_pill = round_pill_cache[rp_key]

        audio_path = b.get("_audio_path")
        vo_dur = get_audio_duration(audio_path, float(b.get("duration", 2.2)), min_dur=1.20)

        fly_dur = _get_fly_timing(side, prev_side)
        # Lock voice start & caption start to EXACT landing moment (pop_t = fly_dur)
        vo_start_s = fly_dur
        vo_delay_ms = int(vo_start_s * 1000) if (audio_path and os.path.exists(audio_path)) else 0
        dur = max(fly_dur + 1.40, vo_start_s + vo_dur + 0.14)

        seg_mp4 = os.path.join(temp_dir, f"seg_{idx}.mp4")
        use_whoosh = has_whoosh and (idx == 0 or side != prev_side)
        use_pop = bool(b.get("_asset") is not None and pop_sfx and os.path.exists(pop_sfx))
        pop_delay_ms = int(fly_dur * 1000)
        frames = max(1, int(dur * FPS))

        _encode_segment(
            (
                render_beat_frame(
                    b, rig, bg_cache, i / FPS, dur, idx, total_beats,
                    round_pill, vo_start_s=vo_start_s, vo_dur_s=vo_dur, prev_side=prev_side,
                )
                for i in range(frames)
            ),
            frames,
            seg_mp4,
            audio_path=audio_path,
            vo_delay_ms=vo_delay_ms,
            whoosh_path=WHOOSH_SFX if use_whoosh else None,
            whoosh_vol=0.28,
            pop_path=pop_sfx if use_pop else None,
            pop_delay_ms=pop_delay_ms,
        )

        prev_side = side
        segment_files.append(seg_mp4)
        vis_tag = "CUTOUT" if (b.get("_asset") is not None and b.get("_is_cutout")) else ("CARD" if b.get("_asset") is not None else "NO-IMG")
        has_aud = "VO" if (audio_path and os.path.exists(audio_path)) else "MUTE"
        print(f"  - Beat {idx + 1}/{total_beats} [{side}] '{title}' ({vis_tag}, {has_aud}, vo={vo_dur:.2f}s, seg={dur:.2f}s)")

    # --- 5. CRISP OUTRO CTA (NEVER chops outro VO mid-word!) ---
    outro_vo_dur = get_audio_duration(outro_audio, 2.0, min_dur=1.2) if outro_audio else 2.0
    outro_dur = max(2.10, outro_vo_dur + 0.30)
    outro_assets = {
        "left_badge": left_badge,
        "right_badge": right_badge,
        "vs_emblem": vs_emblem,
        "cta_top": _build_outlined_text_overlay("WHO WINS?", start_size=76, max_width=860, fill_rgb=(250, 204, 21)),
        "cta_pill": _build_torn_brush_overlay("COMMENT YOUR PICK!", seed=19, start_size=50, max_width=820)[0],
    }
    outro_mp4 = os.path.join(temp_dir, "seg_outro.mp4")
    outro_frames = max(1, int(outro_dur * FPS))
    _encode_segment(
        (_render_outro_frame(wide_bg_blurred, outro_assets, i / FPS, outro_dur) for i in range(outro_frames)),
        outro_frames,
        outro_mp4,
        audio_path=outro_audio,
        vo_delay_ms=80,
        whoosh_path=WHOOSH_SFX if has_whoosh else None,
        whoosh_vol=0.32,
        pop_path=pop_sfx,
        pop_delay_ms=200,
    )
    segment_files.append(outro_mp4)
    print(f"  - Outro CTA ({'VO' if outro_audio else 'MUTE'}): {outro_dur:.2f}s")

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
                    "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-crf", "22",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", merged_raw,
                ],
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

        total_dur = get_media_duration(merged_raw, 30.0)
        fade_st = max(0.2, total_dur - 0.65)
        bgm_vol = 0.12 if is_custom_bgm else 0.14
        tmp_out = output_mp4 + ".tmp.mp4"

        if bgm_path and os.path.exists(bgm_path):
            bgm_res = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", merged_raw,
                    "-stream_loop", "-1", "-i", bgm_path,
                    "-filter_complex",
                    f"[0:a]aresample=44100,aformat=channel_layouts=stereo[main];"
                    f"[1:a]aresample=44100,aformat=channel_layouts=stereo,volume={bgm_vol:.2f}[bgm];"
                    f"[main][bgm]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                    f"afade=t=out:st={fade_st:.2f}:d=0.60[aout]",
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
    print(f"Rendered Versus Studio v9.2 Audio-Lock ({map_style}) in {time.time() - t0_all:.1f}s -> {output_mp4}")


if __name__ == "__main__":
    args = sys.argv[1:]
    cli_style = None
    pos = []
    i = 0
    while i < len(args):
        if args[i] in ("--map-style", "--style") and i + 1 < len(args):
            cli_style = args[i + 1]
            i += 2
        else:
            pos.append(args[i])
            i += 1
    if not pos:
        print("Usage: python versus_studio.py <plan.json> [output.mp4] [--map-style dark_vector|clean_editorial|dof_satellite]")
        sys.exit(1)
    out = pos[1] if len(pos) >= 2 else "versus_output.mp4"
    render_versus_video(pos[0], out, cli_style=cli_style)
