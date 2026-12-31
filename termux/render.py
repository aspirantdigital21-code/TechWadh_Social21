"""NewsReel 4.0 Studio Pro Renderer:
- SPEED BOOST: Pre-renders static 1080x1920 composite (blurred bg + fg + dark gradient scrim
  + optional channel logo) ONCE per scene before zoompan (~30-50% faster renders)
- Auto Silence Trimming (silenceremove) for crisp, high-retention pacing
- Varied Camera Moves (5 distinct Ken Burns / punch-zoom / pan patterns)
- Smooth xfade scene transitions (smoothleft / slideleft / fadeblack) + acrossfade audio
- Word-by-word Kinetic Karaoke Hindi/Devanagari captions + Punchy English badge
- Category Tag Badge (BREAKING / EXPOSED / TECH / UPDATE) + Kinetic Title Card
- Channel Watermark (assets/logo.png or @handle from assets/brand.json)
- Scene-Cut SFX (optional assets/boom.mp3 on Scene 1 + assets/whoosh.mp3 on cuts)
- Mood-based auto-ducked BGM (assets/bgm_<mood>.mp3 fallback to assets/bgm.mp3)
- Voice mastering chain (highpass + acompressor + loudnorm) + cover.jpg + caption.txt
"""
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import urllib.request
import struct
import subprocess
import sys
import tempfile
import zlib
import premium

ASSETS_DIR = Path("/sdcard/Movies/NewsReel/assets")
BRAND_CFG = ASSETS_DIR / "brand.json"


def run(*args):
    return subprocess.run(list(map(str, args)), check=True, capture_output=True,
                          text=True).stdout


def probe(path):
    return json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format",
                          "-of", "json", path))


def validate(path, expected):
    info = probe(path)
    streams = info["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    audio = next(s for s in streams if s["codec_type"] == "audio")
    if (video["width"], video["height"], video["codec_name"], audio["codec_name"]) != (1080, 1920, "h264", "aac"):
        raise ValueError("Unexpected output stream format")
    for stream in (audio, video):
        if abs(float(stream["duration"]) - expected) > max(1.0, expected * 0.04):
            raise ValueError(f"Output timing mismatch: got {stream['duration']}, expected {expected:.2f}")
    run("ffmpeg", "-v", "error", "-xerror", "-i", path, "-f", "null", "-")


def load_brand(job=None):
    brand = {"handle": "", "default_category": "BREAKING"}
    cfg_path = job / "brand.snapshot.json" if job and (job / "brand.snapshot.json").exists() else BRAND_CFG
    if cfg_path.exists():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                brand.update(data)
        except Exception:
            pass
    return brand


def stamp(seconds):
    ticks = max(0, int(round(seconds * 100)))
    return f"{ticks//360000}:{ticks//6000%60:02}:{ticks//100%60:02}.{ticks%100:02}"


def clean_ass(text):
    return " ".join(str(text or "").split()).translate(str.maketrans({"\\": "", "{": "", "}": ""}))


def wrap_english(text, max_chars=22, max_lines=3):
    words = text.upper().split()
    lines, cur, cur_len = [], [], 0
    for w in words:
        add = len(w) if not cur else len(w) + 1
        if cur and cur_len + add > max_chars:
            lines.append(" ".join(cur))
            cur, cur_len = [w], len(w)
        else:
            cur.append(w)
            cur_len += add
    if cur:
        lines.append(" ".join(cur))
    return r"\N".join(lines[:max_lines])


def fallback_visual_caption(scene):
    # Keep approved editorial wording separate from the generic illustration.
    # Names/facts are text, not an attempt to depict a refused likeness.
    return str(scene.get("label") or scene.get("caption_en") or "").strip()

def short_english_caption(scene):
    raw = clean_ass(scene.get("caption_en") or scene.get("caption") or "")
    if raw:
        return " ".join(raw.split()[:5]).upper()
    return ""


def highlight_numbers(text):
    def repl(m):
        return r"{\c&H0026D7FF&}" + m.group(0) + r"{\c&H00FFFFFF&}"
    return re.sub(r"(?:₹|\$|RS\.?\s*)?\d+(?:[.,]\d+)?%?", repl, text)


def make_gradient_scrim_png(out_path, height=1920):
    """Pure-Python 1xH RGBA PNG: subtle top vignette + smooth dark bottom gradient scrim."""
    def png_chunk(chunk_type, data):
        chunk = chunk_type + data
        return struct.pack(">I", len(data)) + chunk + struct.pack(">I", zlib.crc32(chunk) & 0xFFFFFFFF)

    rows = bytearray()
    top_end = int(height * 0.14)
    bot_start = int(height * 0.66)
    for y in range(height):
        alpha = 0
        if y < top_end:
            ratio = 1.0 - (y / float(top_end))
            alpha = int(75 * (ratio ** 1.8))
        elif y >= bot_start:
            ratio = (y - bot_start) / float(max(1, height - 1 - bot_start))
            alpha = int(155 * (ratio ** 1.5))
        # Filter byte 0 + single RGBA pixel (0, 0, 0, alpha)
        rows.extend((0, 0, 0, 0, max(0, min(255, alpha))))

    ihdr = struct.pack(">IIBBBBB", 1, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(rows), 6)
    png = b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", ihdr) + png_chunk(b"IDAT", idat) + png_chunk(b"IEND", b"")
    Path(out_path).write_bytes(png)


THEMES = {"TECH": "&H00FFD638&", "AI": "&H00FC84C0&", "MONEY": "&H0078E634&",
          "CRIME": "&H004040FF&", "FACT": "&H0000A5FF&", "LIFE": "&H00A0E060&"}
TRANSITIONS = {"CRIME": ["fade", "wipeleft", "smoothleft"], "TECH": ["smoothleft", "pixelize", "slideup"],
               "AI": ["smoothleft", "circleopen", "slideup"], "FACT": ["slideleft", "smoothup", "radial"]}


def word_times(audio_file):
    path = audio_file.with_suffix(".words.json")
    if audio_file.suffix != ".mp3" or not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        first = data[0][0]
        return [(a - first, b - first) for a, b in data]
    except Exception:
        return None


def build_karaoke_events(line_text, speech_sec, accent="&H0026D7FF&", words_at=None):
    """Split Hindi/Hinglish spoken line into 3-word chunks with active-word gold pop highlight."""
    words = clean_ass(line_text).split()
    if not words:
        return []

    weights = [max(2, len(w)) for w in words]
    total_w = float(sum(weights))
    # Map each word to its proportional (start, end) window inside speech_sec
    t = 0.0
    timed = []
    for w, wt in zip(words, weights):
        dur = (wt / total_w) * max(0.3, speech_sec)
        timed.append((w, t, t + dur))
        t += dur
    if words_at and len(words_at) == len(words):
        timed = [(w, a, b) for w, (a, b) in zip(words, words_at)]

    # Group into chunks of 3 words (or 4 if last word would be orphaned)
    chunks = []
    i = 0
    while i < len(timed):
        rem = len(timed) - i
        take = 4 if rem == 4 else min(3, rem)
        chunks.append(timed[i:i + take])
        i += take

    events = []
    for chunk in chunks:
        c_start = chunk[0][1]
        c_end = chunk[-1][2]
        for k, (_, w_start, w_end) in enumerate(chunk):
            line_str = " \\h".join(
                "{\\c" + accent + "\\fscx106\\fscy106}" + w + "{\\r}" if j == k else w
                for j, (w, _, _) in enumerate(chunk))
            events.append(
                f"Dialogue: 2,{stamp(w_start)},{stamp(w_end)},KaraokeSub,,0,0,0,,{line_str}")
    return events


ICONS = {
    "bank": "m 50 4 l 96 28 96 38 4 38 4 28 m 12 44 l 26 44 26 78 12 78 m 43 44 l 57 44 57 78 43 78 m 74 44 l 88 44 88 78 74 78 m 4 84 l 96 84 96 96 4 96",
    "shield": "m 50 4 l 90 18 b 90 60 76 82 50 96 b 24 82 10 60 10 18",
    "warning": "m 50 6 l 98 92 2 92 m 45 36 l 45 66 55 66 55 36 m 45 74 l 45 84 55 84 55 74",
    "money": "m 18 8 l 82 8 82 20 66 20 b 70 24 72 28 73 32 l 82 32 82 44 73 44 b 68 58 56 62 44 62 l 76 94 56 94 22 60 22 50 42 50 b 50 50 56 48 58 44 l 18 44 18 32 58 32 b 56 24 50 20 40 20 l 18 20",
    "phone": "m 28 4 l 72 4 72 96 28 96 m 35 14 l 35 78 65 78 65 14 m 44 83 l 44 90 56 90 56 83",
    "lock": "m 26 44 l 26 30 b 26 -2 74 -2 74 30 l 74 44 62 44 62 30 b 62 14 38 14 38 30 l 38 44 m 14 44 l 86 44 86 96 14 96",
    "fire": "m 52 2 b 60 28 88 40 84 66 b 82 86 68 98 50 98 b 30 98 16 84 16 66 b 16 50 28 40 34 30 b 36 42 40 46 46 48 b 40 32 44 16 52 2",
    "chart": "m 8 58 l 28 58 28 94 8 94 m 40 36 l 60 36 60 94 40 94 m 72 10 l 92 10 92 94 72 94",
    "question": "m 22 34 b 22 -6 80 -4 80 32 b 80 52 58 54 58 70 l 42 70 b 42 46 64 46 64 32 b 64 14 38 14 38 34 m 41 78 l 59 78 59 96 41 96",
    "check": "m 6 54 l 20 40 40 60 80 18 94 32 40 88",
    "bolt": "m 58 2 l 18 56 44 56 36 98 82 40 54 40",
}
ICON_WORDS = (("warning", "down shock halt attack scam alert"), ("lock", "secur privacy data password"),
              ("bank", "bank"), ("money", "money rupee price salary loan"), ("phone", "phone app mobile"),
              ("question", "safe? comment"), ("chart", "growth market record"), ("fire", "viral trend"))


FONT_DIR = Path.home() / ".newsreel" / "iconfont"
ICON_URL = "https://raw.githubusercontent.com/google/material-design-icons/master/font/MaterialIcons-Regular."


def material_glyph(name):
    try:
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        for ext in ("ttf", "codepoints"):
            path = FONT_DIR / f"MaterialIcons-Regular.{ext}"
            if not path.exists():
                with urllib.request.urlopen(ICON_URL + ext, timeout=20) as res:
                    data = res.read()
                path.write_bytes(data)
        table = dict(line.split() for line in
                     (FONT_DIR / "MaterialIcons-Regular.codepoints").read_text().splitlines() if line.strip())
        return chr(int(table[name], 16)) if name in table else None
    except Exception:
        return None


def calm_spot(img):
    """Pick the least busy place for the badge."""
    spots = [(130, 430), (950, 430), (130, 760), (950, 760), (130, 1150), (950, 1150)]
    try:
        raw = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(img), "-vf",
                                       "scale=108:192,format=gray", "-frames:v", "1", "-f", "rawvideo", "-"])

        def busy(spot):
            x, y = spot[0] // 10, spot[1] // 10
            return sum(abs(raw[r * 108 + c] - raw[r * 108 + c - 1])
                       for r in range(y - 9, y + 9) for c in range(max(1, x - 9), min(108, x + 9)))
        return min(spots, key=busy)
    except Exception:
        return spots[0]


def icon_events(scene, total_sec, accent):
    name = str(scene.get("icon") or "").lower()
    glyph = material_glyph(name)
    x, y = scene.get("_spot") or (130, 430)
    if name not in ICONS:
        text = str(scene.get("caption_en") or "").lower()
        name = next((n for n, words in ICON_WORDS if any(w in text for w in words.split())), "bolt")
    start, end = 0.35, max(0.8, total_sec - 0.1)
    if title_hold := scene.get("_hold"):
        start = min(title_hold, end - 0.3)
    pop = r"\fscx62\fscy62\fad(300,200)"
    circle = "m 80 0 b 124 0 160 36 160 80 b 160 124 124 160 80 160 b 36 160 0 124 0 80 b 0 36 36 0 80 0"
    head = f"Dialogue: 2,{stamp(start)},{stamp(end)},PunchBadge,,0,0,0,,"
    disc = head + (r"{\an5\pos(%d,%d)" % (x, y)) + r"\bord0\shad0\c&H140E0A&\1a&H60&" + pop + r"\p1}" + circle
    ring = head + (r"{\an5\pos(%d,%d)" % (x, y)) + r"\bord2\blur0.6\shad0\1a&HFF&\3c" + accent + pop + r"\p1}" + circle
    art = head + (r"{\an5\pos(%d,%d)" % (x, y)) + r"\bord0\shad0\c" + accent + pop + r"\p1}" + ICONS[name]
    if glyph:
        art = head + ("{\\an5\\pos(%d,%d)\\bord0\\shad0\\fnMaterial Icons\\fs92\\c" % (x, y)) + accent + pop + "}" + glyph
    # BorderStyle 3 would draw a box behind drawings, so use the plain karaoke style for them
    return "".join(e.replace(",PunchBadge,", ",KaraokeSub,") + "\n" for e in (disc, ring, art))


def write_platform_files(job, plan, title, summary, tags):
    social = plan.get("social") if isinstance(plan.get("social"), dict) else {}
    defaults = {"title": title, "description": summary, "hashtags": tags,
                "tags": ", ".join(t.lstrip("#") for t in tags.split()),
                "first_comment": summary}
    for platform in ("youtube", "instagram", "facebook"):
        data = social.get(platform) if isinstance(social.get(platform), dict) else {}
        parts = [f"{key.replace('_', ' ').upper()}:\n{str(data.get(key) or value).strip()}"
                 for key, value in defaults.items()]
        (job / f"{platform}.txt").write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def brand_pill(name, total_sec, accent):
    width = 120 + 21 * len(name)
    left, top, h = 1040 - width, 56, 72
    head = f"Dialogue: 4,0:00:00.00,{stamp(total_sec)},KaraokeSub,,0,0,0,,"
    pill = (f"m 36 0 l {width - 36} 0 b {width + 12} 0 {width + 12} {h} {width - 36} {h} "
            f"l 36 {h} b -12 {h} -12 0 36 0")
    dot = "m 28 0 b 65 0 65 56 28 56 b -9 56 -9 0 28 0"
    letter = (name.lstrip("@")[:1] or "R").upper()
    parts = [
        f"{{\\an7\\pos({left},{top})\\bord2\\shad0\\c&H201610&\\1a&H40&\\3c{accent}\\3a&H50&\\p1}}{pill}",
        f"{{\\an7\\pos({left + 8},{top + 8})\\bord0\\shad0\\c{accent}\\p1}}{dot}",
        f"{{\\an5\\pos({left + 36},{top + 36})\\fnDejaVu Sans\\fs34\\bord0\\shad0\\c&H201610&}}{letter}",
        f"{{\\an4\\pos({left + 80},{top + 36})\\fnDejaVu Sans\\fs32\\fsp1\\bord0\\shad0\\c&HFFFFFF&}}{name.lstrip('@')}",
    ]
    return "".join(head + p + "\n" for p in parts)


def _ass_time_to_sec(s):
    """Parse ASS H:MM:SS.CS -> seconds."""
    try:
        h, m, rest = s.split(":")
        sec, cs = rest.split(".")
        return int(h) * 3600 + int(m) * 60 + int(sec) + int(cs) / 100.0
    except Exception:
        return 0.0


def _split_ass_line_at_ref(line, t0, t1):
    """If a KaraokeSub dialogue overlaps the ref interval, emit pieces with KaraokeSub / KaraokeSubRef."""
    # Dialogue: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
    if not line.startswith("Dialogue:") or ",KaraokeSub," not in line:
        return [line]
    parts = line.split(",", 9)
    if len(parts) < 10:
        return [line]
    start = _ass_time_to_sec(parts[1])
    end = _ass_time_to_sec(parts[2])
    if end <= t0 or start >= t1:
        return [line]  # fully outside ref
    if start >= t0 and end <= t1:
        parts[3] = "KaraokeSubRef"
        return [",".join(parts)]
    out = []
    # piece before ref
    if start < t0:
        p = parts[:]
        p[2] = stamp(t0)
        out.append(",".join(p))
    # piece inside ref
    mid_s, mid_e = max(start, t0), min(end, t1)
    if mid_e > mid_s:
        p = parts[:]
        p[1] = stamp(mid_s)
        p[2] = stamp(mid_e)
        p[3] = "KaraokeSubRef"
        out.append(",".join(p))
    # piece after ref
    if end > t1:
        p = parts[:]
        p[1] = stamp(t1)
        out.append(",".join(p))
    return out or [line]


def build_ass(scene, total_sec, speech_sec, title_text=None, category_tag=None, handle_text="",
              accent="&H0026D7FF&", follow=None, ai_mark=False, words=None,
              hide_punch=False, sub_margin_v=420, hide_icon=False,
              ref_caption_interval=None, ref_margin_v=170):
    """ref_caption_interval: (t0, t1) in scene-local seconds when reserved bottom caption panel is active.
    Karaoke / overlays switch margin at those exact boundaries instead of the whole scene.
    """
    baked = scene.get("_baked")  # caption pehle se image mein hai
    en_punch = "" if (baked or hide_punch) else short_english_caption(scene)
    ref_style = (
        f"Style: KaraokeSubRef,Noto Sans Devanagari,82,&H00FFFFFF,&H0026D7FF,&H00000000,&HBB000000,"
        f"1,0,0,0,100,100,0,0,1,4,3,2,90,90,{int(ref_margin_v)},1\n"
        if ref_caption_interval else ""
    )

    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: PunchBadge,DejaVu Sans,48,&H0026D7FF,&H00FFFFFF,&H30140E0A,&H80000000,1,0,0,0,100,100,3,0,3,16,0,8,70,70,230,1
Style: KaraokeSub,Noto Sans Devanagari,82,&H00FFFFFF,&H0026D7FF,&H00000000,&HBB000000,1,0,0,0,100,100,0,0,1,4,3,2,90,90,{int(sub_margin_v)},1
{ref_style}Style: TitleCard,DejaVu Sans,76,&H00FFFFFF,&H0026D7FF,&H00000000,&HBB000000,1,0,0,0,100,100,2.5,0,1,7,4,8,70,70,240,1
Style: CatTag,DejaVu Sans,34,&H00FFFFFF,&H0026D7FF,&H001818D8,&H001818D8,1,0,0,0,100,100,2.5,0,3,10,0,8,70,70,155,1
Style: HandleTag,DejaVu Sans,30,&H55FFFFFF,&H00FFFFFF,&H66000000,&H00000000,1,0,0,0,100,100,1,0,1,3,2,9,50,45,65,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    # Word-by-word kinetic Hindi/Devanagari captions
    karaoke_lines = build_karaoke_events(scene.get("line", ""), speech_sec, accent, words)
    if karaoke_lines:
        if ref_caption_interval:
            # Split each dialogue line so style (margin) changes at exact ref boundaries
            t0, t1 = ref_caption_interval
            fixed = []
            for line in karaoke_lines:
                fixed.extend(_split_ass_line_at_ref(line, t0, t1))
            karaoke_lines = fixed
        ass += "\n".join(karaoke_lines) + "\n"

    # English badge on top: slides down, then an accent line grows under it.
    # On scene 1 it waits until the title card has gone.
    begin = min(2.8, total_sec) if title_text else 0.0
    if en_punch and total_sec - begin > 0.4:
        wrapped = wrap_english(en_punch, max_chars=24, max_lines=2)
        line_y = 318 + (62 if r"\N" in wrapped else 0)
        anim = r"{\an8\move(540,185,540,230,0,260)\fad(160,140)\fsp12\t(0,320,\fsp3)}"
        ass += f"Dialogue: 1,{stamp(begin)},{stamp(total_sec)},PunchBadge,,0,0,0,,{anim}{highlight_numbers(wrapped)}\n"
        bar = (r"{\an8\pos(540,%d)\bord0\shad0\c" % line_y) + accent + r"\fscx0\t(180,560,\fscx100)\fad(0,140)\p1}m 0 0 l 260 0 260 7 0 7"
        ass += f"Dialogue: 1,{stamp(begin)},{stamp(total_sec)},PunchBadge,,0,0,0,,{bar}\n"

    if not hide_icon:
        ass += icon_events(scene, total_sec, accent)

    # Scene 1: Category Pill Badge + Kinetic Title Card (supports up to 3 lines without truncation)
    if category_tag:
        cat_clean = clean_ass(category_tag).upper()[:18]
        cat_end = min(total_sec, 2.8)
        ass += f"Dialogue: 3,0:00:00.00,{stamp(cat_end)},CatTag,,0,0,0,,{{\\fad(150,300)}}  {cat_clean}  \n"

    if title_text:
        t_wrapped = wrap_english(clean_ass(title_text), max_chars=18, max_lines=3)
        t_lines = t_wrapped.count(r"\N") + 1
        bar_y = 468 if t_lines >= 3 else 435
        fs_override = r"\fs64" if t_lines >= 3 else ""
        ass += (f"Dialogue: 3,0:00:00.00,{stamp(min(total_sec, 2.7))},TitleCard,,0,0,0,,"
                f"{{\\an7\\pos(330,{bar_y})\\bord0\\shad0\\c&H26D7FF&\\fscx0\\t(0,450,\\fscx100)\\p1}}m 0 0 l 420 0 420 8 0 8\n")
        t_end = min(total_sec, 2.8)
        ass += f"Dialogue: 3,0:00:00.00,{stamp(t_end)},TitleCard,,0,0,0,,{{{fs_override}\\fad(180,350)}}{t_wrapped}\n"

    # Optional text @handle watermark (top-right)
    if handle_text:
        h_clean = clean_ass(handle_text)[:30]
        ass += brand_pill(h_clean, total_sec, accent)

    if ai_mark:
        ass += f"Dialogue: 4,0:00:00.00,{stamp(total_sec)},HandleTag,,0,0,0,,{{\\an7}}AI GENERATED IMAGE\n"

    # Final scene CTA placed safely above subtitle zone & bottom platform UI
    if follow:
        ass += (f"Dialogue: 5,{stamp(max(0, total_sec - 1.5))},{stamp(total_sec)},TitleCard,,0,0,0,,"
                f"{{\\an8\\pos(540,1280)\\fs56\\fad(150,0)\\c{accent}}}FOLLOW FOR MORE\\N{clean_ass(follow)[:30]}\n")

    return ass


def quote_card(ass, quote, total_sec, follow, keys=None):
    """Last scene: only the handle and one clean card, nothing on top of each other."""
    skip = re.compile(r"^(\d{1,2}[:.]\d{2}.*|(january|february|march|april|may|june|july|august|september|october|november|december)\s+\d.*|सुप्रभात|शुभ रात्रि|good (morning|night))$", re.I)
    lines = [clean_ass(x) for x in str(quote).split("\n") if x.strip() and not skip.match(x.strip())]
    if not lines:
        return ass
    head = "".join(l + "\n" for l in ass.split("\n") if l and (not l.startswith("Dialogue:") or ",HandleTag," in l or "pos(130,400)" in l))
    size = 66 if len(lines) <= 7 else 54
    body = "\\N".join(lines)
    picked = [clean_ass(k) for k in (keys or []) if str(k).strip()]
    if not picked:
        picked = sorted(set(re.findall(r"[\u0900-\u097F]{4,}", " ".join(lines))), key=len, reverse=True)[:2]
    for k in picked[:3]:
        body = body.replace(k, "{\\c&H3C3CF0&}" + k + "{\\c&HFFFFFF&}", 1)
    head += (f"Dialogue: 1,0:00:00.30,{stamp(total_sec)},KaraokeSub,,0,0,0,,"
             "{\\an7\\pos(0,0)\\bord0\\shad0\\blur18\\c&H000000&\\1a&H70&\\fad(400,0)\\p1}"
             "m 60 560 l 1020 560 1020 1180 60 1180\n")
    head += (f"Dialogue: 3,0:00:00.30,{stamp(total_sec)},KaraokeSub,,90,90,0,,"
             f"{{\\an5\\pos(540,860)\\q0\\fs{size}\\bord7\\fad(400,0)}}{body}\n")
    if follow:
        head += (f"Dialogue: 3,{stamp(max(0, total_sec - 1.5))},{stamp(total_sec)},KaraokeSub,,0,0,0,,"
                 f"{{\\an5\\pos(540,1420)\\fad(150,0)}}FOLLOW {clean_ass(follow)[:30]}\n")
    return head


def quote_event(quote, total_sec):
    text = clean_ass(quote)[:220]
    if not text:
        return ""
    return (f"Dialogue: 3,0:00:00.60,{stamp(total_sec)},KaraokeSub,,90,90,0,,"
            f"{{\\an5\\pos(540,760)\\q0\\fs68\\bord6\\fad(500,0)}}{text}\n")


def checked_stats(job, scene, smart=False):
    stats = scene.get("stats") if scene.get("type") == "data" else None
    if not isinstance(stats, list):
        return []
    try:
        article = (job / "article.txt").read_text(encoding="utf-8")
        article += " ".join(map(str, json.loads((job / "plan.json").read_text(encoding="utf-8")).get("facts") or []))
        article = article.replace(",", "")
    except OSError:
        article = ""
    out = []
    for item in stats[:4]:
        if not isinstance(item, dict):
            continue
        value = str(item.get("value") or "").strip()
        digits = re.findall(r"\d+", value.replace(",", ""))
        # a long article with digits must contain the same digits
        if len(article) > 200 and re.search(r"\d", article) and not all(
                re.search(rf"(?<!\d){d}(?!\d)", article) for d in digits):
            continue
        if value:
            label=str(item.get("label") or "").strip()
            if smart:
                # Preserve all significant characters. Unusable optional cards are
                # omitted whole, never silently sliced (e.g. "6 Girls / 3 Bo").
                if len(value)<=120 and len(label)<=160 and label:out.append((value,label.upper()))
            else:out.append((value[:14],label[:32].upper()))
    return premium.fit_stats(out) if smart else out


def stats_events(stats, total_sec, accent):
    text = ""
    for i, (value, label) in enumerate(stats):
        text += (f"Dialogue: 3,{stamp(min(0.3 + i * 0.6, max(0, total_sec - 0.5)))},{stamp(total_sec)},TitleCard,,0,0,0,,"
                 f"{{\\an5\\q0\\pos(540,{620 + i * 190})\\fscx60\\fscy60\\t(0,220,\\fscx110\\fscy110)\\fad(100,0)}}"
                 f"{{\\c{accent}\\fs120}}{clean_ass(value)} \\N{{\\c&HFFFFFF&\\fs44}}{clean_ass(label)}\n")
    return text


def find_image(job, name):
    for ext in (".png", ".jpg", ".jpeg", ".webp", ".img"):
        p = job / (name + ext)
        if p.exists() and p.stat().st_size > 1000:
            return p
    raise FileNotFoundError(f"Missing scene image for {name}")


def find_audio(job, name):
    for ext in (".mp3", ".wav"):
        p = job / (name + ext)
        if p.exists() and p.stat().st_size > 1000:
            return p
    raise FileNotFoundError(f"Missing scene audio for {name}")


def pick_bgm(plan):
    mood = re.sub(r"[^a-z0-9_-]", "", str(plan.get("mood") or "").strip().lower())
    candidates = []
    if mood:
        candidates.append(ASSETS_DIR / f"bgm_{mood}.mp3")
    candidates.append(ASSETS_DIR / "bgm.mp3")
    for p in candidates:
        if p.exists() and p.stat().st_size > 1000:
            return p
    return None


def write_social_caption(job, plan, label):
    title = str(plan.get("title_en") or plan.get("title") or "News Update").strip()
    summary = " ".join(s["line"].strip() for s in plan["scenes"][:2])
    tags = "#Shorts #Reels #GenZ #Hinglish #Facts #India"
    if label == "Inshorts":
        tags += " #Inshorts"
    text = f"{title}\n\n{summary}\n\n{tags}\n"
    (job / "caption.txt").write_text(text, encoding="utf-8")
    write_platform_files(job, plan, title, summary, tags)
    credits = []
    # Attribute the actual article/publisher even for normal reels.
    sources = []
    if label: sources.append(label)
    if (job/"photo.json").exists(): credits.append("Source: user-provided photo")
    for name in ("source_url.txt",):
        if (job/name).exists(): sources.append((job/name).read_text().strip())
    try:
        m=json.loads((job/"article.meta.json").read_text())
        sources.extend(m.get(k) for k in ("original_url","page_url","resolved_url") if m.get(k))
    except (OSError,ValueError): pass
    for url in dict.fromkeys(sources):
        if url: credits.append("Article source: "+str(url))
    ref = None
    try:
        ref = json.loads((job/"reference.json").read_text())
    except Exception:
        pass
    for i in range(1, len(plan["scenes"]) + 1):
        for suffix in ("", "r"):
            if suffix and not (ref and ref.get("approved")): continue
            name = f"s{i:02}{suffix}"
            note = job / f"{name}.credit.txt"
            if note.exists() and (job/f"{name}.jpg").exists() and not (job/f"{name}.png").exists():
                credits.append(f"{name}: " + note.read_text(encoding="utf-8").strip())
            provenance = job/f"{name}.generated.json"
            if provenance.exists() and any((job/f"{name}{ext}").exists() for ext in (".png",".jpg",".jpeg",".webp")):
                try:
                    origin=json.loads(provenance.read_text())
                    provider={"gemini":"Google Gemini","chatgpt":"ChatGPT"}.get(origin.get("provider"))
                    if provider:credits.append(f"{name}: AI-generated {'symbolic illustration' if origin.get('symbolic') else 'illustration'} ({provider})")
                except (OSError,ValueError,TypeError):pass
            fallback=job/f"{name}.fallback"
            if fallback.exists() and fallback.read_text().strip()=="local_card" and (job/f"{name}.png").exists():
                credits.append(f"{name}: InfoReel editorial illustration (not source footage)")
    if ref and ref.get("approved"):
        source = ref.get("source_url") or ref.get("source_title") or "User-provided local footage"
        credits.append("Reference footage: " + str(source))
    if credits:
        for name in ("caption", "youtube", "instagram", "facebook"):
            with (job / f"{name}.txt").open("a", encoding="utf-8") as out:
                out.write("\nSOURCE / PHOTO CREDITS:\n" + "\n".join(credits) + "\n")


def export_cover(img_path, title_text, out_path, scrim_png):
    t_wrapped = wrap_english(clean_ass(title_text or "NEWS UPDATE"), max_chars=16, max_lines=3)
    cover_fs = 76 if t_wrapped.count(r"\N") >= 2 else 90
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: CoverTitle,DejaVu Sans,{cover_fs},&H00FFFFFF,&H0026D7FF,&H00000000,&HCC000000,1,0,0,0,100,100,2,0,1,8,5,5,70,70,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
Dialogue: 0,0:00:00.00,0:00:01.00,CoverTitle,,0,0,0,,{t_wrapped}
"""
    Path("cover.ass").write_text(ass, encoding="utf-8")
    fc = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"
        "eq=contrast=1.12:brightness=-0.06:saturation=1.18,vignette=PI/4[base];"
        "[1:v]scale=1080:1920[scrim];"
        "[base][scrim]overlay=0:0,ass=cover.ass[vout]"
    )
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", img_path, "-i", scrim_png,
        "-filter_complex", fc, "-map", "[vout]", "-frames:v", "1", "-q:v", "2", out_path)


def prepare_clean_audio(audio_file, out_wav, pad_sec):
    """Trim leading/trailing dead silence + apply broadcast mastering chain, return (speech_sec, total_sec)."""
    trimmed = out_wav.with_suffix(".trim.wav")
    af_trim = (
        "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB:"
        "stop_periods=-1:stop_duration=0.14:stop_threshold=-42dB,"
        "highpass=f=80,"
        "acompressor=threshold=-18dB:ratio=3:attack=20:release=180,"
        "loudnorm=I=-14:TP=-1.5:LRA=11"
    )
    if word_times(audio_file):  # keep inner pauses so word timing stays true
        af_trim = af_trim.replace(":stop_periods=-1:stop_duration=0.14:stop_threshold=-42dB", "")
    try:
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", audio_file,
            "-af", af_trim, "-ar", "48000", "-ac", "1", trimmed)
        speech_sec = float(probe(trimmed)["format"]["duration"])
        if speech_sec < 0.35:
            raise ValueError("Trimmed audio too short")
    except Exception:
        # Fallback without silenceremove if clip is unusually quiet
        af_safe = (
            "highpass=f=80,"
            "acompressor=threshold=-18dB:ratio=3:attack=20:release=180,"
            "loudnorm=I=-14:TP=-1.5:LRA=11"
        )
        run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", audio_file,
            "-af", af_safe, "-ar", "48000", "-ac", "1", trimmed)
        speech_sec = float(probe(trimmed)["format"]["duration"])

    if not (1.0 / FPS) < speech_sec < 120:
        raise ValueError(f"Invalid audio duration ({speech_sec:.2f}s) for {audio_file.name}")

    total_sec = math.ceil((speech_sec + pad_sec) * FPS - 1e-6) / FPS
    pad_sec = total_sec - speech_sec
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", trimmed,
        "-af", f"apad=pad_dur={pad_sec:.4f}", "-t", f"{total_sec:.4f}",
        "-ar", "48000", "-ac", "1", out_wav)
    return speech_sec, total_sec


def prerender_composite(img_path, scrim_png, logo_png, out_png):
    """SPEED BOOST: Pre-render 1080x1920 blurred-bg + fg + color grade + scrim + logo ONCE."""
    img_path = str(img_path)
    inputs = ["-i", img_path, "-i", scrim_png]
    fc = (
        "[0:v]split=2[bg0][fg0];"
        "[bg0]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        "gblur=sigma=28,eq=brightness=-0.05:saturation=1.08[bg];"
        "[fg0]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,"
        "eq=contrast=1.05:saturation=1.08[graded];"
        "[1:v]scale=1080:1920[scrim];"
        "[graded][scrim]overlay=0:0"
    )
    if logo_png and logo_png.exists() and logo_png.stat().st_size > 500:
        inputs.extend(["-i", logo_png])
        fc += (
            "[withscrim];"
            "[2:v]scale=110:-1,format=rgba,colorchannelmixer=aa=0.85[logo];"
            "[withscrim][logo]overlay=W-w-36:44[vout]"
        )
    else:
        fc += "[vout]"

    run("ffmpeg", "-nostdin", "-v", "error", "-y", *inputs,
        "-filter_complex", fc, "-map", "[vout]", "-frames:v", "1", out_png)


def camera_move(index, frames):
    """5 varied cinematic camera moves so scenes feel dynamic and non-repetitive."""
    fmax = max(1, frames)
    mode = (index - 1) % 5
    if mode == 0:
        # Scene 1 Hook: energetic micro-punch zoom-in
        return f"1+0.11*pow(on/{fmax},0.75)", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"
    if mode == 1:
        # Smooth pull-out + gentle horizontal drift
        return f"1.10-0.09*on/{fmax}", f"iw/2-iw/zoom/2+16*sin(on/{fmax}*3.14159)", "ih/2-ih/zoom/2"
    if mode == 2:
        # Diagonal pan (top-left -> bottom-right)
        return "1.09", f"iw*0.03+iw*0.03*(on/{fmax})", f"ih*0.03+ih*0.03*(on/{fmax})"
    if mode == 3:
        # Classic slow push-in
        return f"1+0.09*on/{fmax}", "iw/2-iw/zoom/2", "ih/2-ih/zoom/2"
    # Slow upward drift / tilt
    return "1.08", "iw/2-iw/zoom/2", f"ih*0.055-ih*0.035*(on/{fmax})"



def load_reference_video(job):
    ref_json = job / "reference.json"
    if not ref_json.exists():
        return None
    meta = json.loads(ref_json.read_text(encoding="utf-8"))
    if not meta.get("approved"):
        return None
    meta["path"] = job / "ref_processed.mp4"
    if not meta["path"].exists():
        raise ValueError("Approved reference clip missing: ref_processed.mp4")
    return meta


FPS = 25
XFADE, MID_PAD, END_PAD = 6 / FPS, 0.28, 0.14


def clean_scene_audio(job, count, folder):
    out = []
    for n in range(1, count + 1):
        wav = folder / f"s{n:02}_clean.wav"
        speech, total = prepare_clean_audio(find_audio(job, f"s{n:02}"), wav, MID_PAD if n < count else END_PAD)
        out.append((wav, speech, total))
    return out


def frame_count(seconds):
    return int(round(float(seconds) * FPS))


def scene_times(durations):
    """Integer frame clock shared by planning and real rendering."""
    frames = [frame_count(d) for d in durations]
    overlap = frame_count(XFADE) if all(d > XFADE + .45 for d in durations) else 0
    starts, pos = [], 0
    for n in frames:
        starts.append(pos / FPS)
        pos += n - overlap
    return starts, (pos + overlap) / FPS, bool(overlap)


def scene_windows(starts, durations, a=None, b=None):
    af, bf = (frame_count(a), frame_count(b)) if a is not None and b is not None else (0, 0)
    result = []
    for start, duration in zip(starts, durations):
        st, count = frame_count(start), frame_count(duration)
        first, last = max(0, min(count, af-st)), max(0, min(count, bf-st))
        inside = max(0,last-first) if b is not None else 0
        result.append(dict(start=st/FPS,duration=count/FPS,start_frame=st,frames=count,
                           ref=inside>0,normal=inside<count,
                           ref_first=first if inside else 0,ref_last=last if inside else 0))
    return result


def ref_window(meta, total, *, require_placement=True):
    """Approved clip window on the reel. Never freezes or loops.
    If reel_start is None/missing and require_placement is False, returns None,None
    so callers can compute audio-only timelines before placement is known.
    Manual placement is never silently shifted: out-of-range values raise.
    """
    length = frame_count(meta["selected_duration"]) / FPS
    if length > total + 1e-6:
        raise ValueError(f"Clip {length:.1f}s ki hai, reel sirf {total:.1f}s ki. Clip chhoti karo.")
    raw = meta.get("reel_start", None)
    if raw is None:
        if not require_placement:
            return None, None
        raise ValueError("reel_start not set yet (AUTO timing still pending)")
    start = frame_count(raw) / FPS
    if not math.isfinite(float(raw)) or float(raw) < 0 or start + length > total + 1e-6:
        raise ValueError(
            f"Manual placement {start:.2f}s + clip {length:.1f}s reel {total:.1f}s ke bahar hai. "
            "Trim or choose a valid start."
        )
    return start, (frame_count(start) + frame_count(length)) / FPS


def write_timeline(job, audio_only=False):
    """Write timeline.json from trimmed scene audio.
    audio_only=True: compute scene starts/durations without requiring reel_start
    (used by AUTO narration placement before placement is persisted).
    """
    try:
        count = len(json.loads((job / "plan.json").read_text(encoding="utf-8"))["scenes"])
        with tempfile.TemporaryDirectory() as temp:
            durations = [a[2] for a in clean_scene_audio(job, count, Path(temp))]
        starts, total, _ = scene_times(durations)
        ref = None if audio_only else load_reference_video(job)
        if not ref:
            data = {"total": total, "ref_start": None, "ref_end": None, "scenes": scene_windows(starts,durations),
                    "fps":FPS, "audio_only": True}
        else:
            a, b = ref_window(ref, total)
            data = {"total": total, "ref_start": a, "ref_end": b,
                    "scenes": scene_windows(starts,durations,a,b), "fps":FPS, "audio_only":False}
    except Exception as err:
        data = {"error": str(err)[-300:]}
    tmp = job / "timeline.part"
    tmp.write_text(json.dumps(data), encoding="utf-8")
    tmp.replace(job / "timeline.json")


def panel_canvas(img, panel, out, fit=False):
    """AI image cover-cropped into the upper panel of a dark 1080x1920 canvas."""
    w, h, y = int(panel["width"]), int(panel["height"]), int(panel["y"])
    framing=(f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x0B1020" if fit
             else f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}")
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", img, "-vf",
        f"{framing},pad=1080:1920:0:{y}:color=0x0B1020,setsar=1",
        "-frames:v", "1", out)


def editorial_source(job,label=""):
    """Display a real recorded article host, never a guessed publisher."""
    from urllib.parse import urlparse
    urls=[]
    try:
        m=json.loads((job/"article.meta.json").read_text(encoding="utf-8"))
        urls.extend(m.get(k) for k in ("resolved_url","page_url","original_url") if m.get(k))
    except (OSError,ValueError,AttributeError):pass
    try:urls.append((job/"source_url.txt").read_text(encoding="utf-8").strip())
    except OSError:pass
    for url in urls:
        try:
            u=urlparse(str(url));host=u.hostname
            if u.scheme in ("http","https") and host:return host.removeprefix("www.")[:90]
        except ValueError:pass
    if label:return label
    if (job/"photo.json").exists():return "User-provided photo"
    return ""


def render(job):
    source = job / "source-label.txt"
    label = "Inshorts" if source.exists() and source.read_text().strip() == "Inshorts" else ""
    plan = json.loads((job / "plan.json").read_text(encoding="utf-8"))
    scenes = plan["scenes"]
    if not 4 <= len(scenes) <= 16:
        raise ValueError("Expected 4 to 16 scenes")
    ref_info = load_reference_video(job)
    studio_cfg = premium.settings(job)
    smart = studio_cfg["smart_layout"]
    intro_sec = premium.intro_duration(job)
    layout_report=[]
    intro_visual=None

    brand = load_brand(job)
    title_text = str(plan.get("title_en") or plan.get("title") or "").strip()
    category_tag = str(plan.get("category") or brand.get("default_category") or "BREAKING").strip()
    handle_text = str(brand.get("handle") or "").strip()
    source_credit=editorial_source(job,label) if smart else ""
    logo_png = job / "logo.snapshot.png" if (job/"job_settings.json").exists() else ASSETS_DIR / "logo.png"
    bgm_path = pick_bgm(plan)
    boom_sfx = ASSETS_DIR / "boom.mp3"
    whoosh_sfx = ASSETS_DIR / "whoosh.mp3"

    write_social_caption(job, plan, label)

    xfade_dur = XFADE
    mid_pad = 0.28   # Gives clean tail for 0.25s xfade without clipping speech
    end_pad = 0.14

    with tempfile.TemporaryDirectory() as temp:
        previous = Path.cwd()
        os.chdir(temp)
        try:
            scrim_png = Path("scrim.png")
            make_gradient_scrim_png(scrim_png)
            if smart and logo_png.is_file() and logo_png.stat().st_size > 500:
                # fixed local filename, no path interpolation into FFmpeg filter
                run("ffmpeg","-nostdin","-v","error","-y","-i",logo_png,"-vf",
                    "scale=128:56:force_original_aspect_ratio=decrease","-frames:v","1","studio_logo.png")

            # Step 1: audio first, so the timeline is exact
            audio = clean_scene_audio(job, len(scenes), Path("."))
            scene_audio, speech_durs, scene_durs = (list(x) for x in zip(*audio))
            starts, total_duration, use_xfade = scene_times(scene_durs)
            ref_a, ref_b = ref_window(ref_info, total_duration) if ref_info else (0.0, 0.0)
            windows = scene_windows(starts, scene_durs, ref_a, ref_b) if ref_info else scene_windows(starts, scene_durs)

            # Step 2: Render each scene using pre-rendered static composite (SPEED BOOST)
            segments = []
            cut_timestamps = []
            elapsed = 0.0

            for index, (scene, clean_wav, sp_sec, sec) in enumerate(
                zip(scenes, scene_audio, speech_durs, scene_durs), 1
            ):
                name = f"s{index:02}"
                window = windows[index-1]
                win_a,win_b = window["ref_first"]/FPS,window["ref_last"]/FPS
                is_ref_scene, normal = window["ref"], window["normal"]
                panel_png = None
                if is_ref_scene:
                    panel_png = Path(f"{name}_panel.png")
                    panel_canvas(find_image(job, name + "r"), ref_info["layout"]["ai_panel"], panel_png, fit=smart)
                img = find_image(job, name if normal else name + "r")
                if index == 1:
                    intro_visual=img
                    intro_name=name if normal else name+"r"
                if index == 1 and not intro_sec:
                    try:
                        export_cover(img, title_text, job / "cover.jpg", scrim_png)
                    except Exception as cov_err:
                        (job / "cover_error.log").write_text(str(cov_err), encoding="utf-8")

                fallback_path = job / f"{name if normal else name+'r'}.fallback"
                is_fallback = fallback_path.exists()
                local_card = is_fallback and fallback_path.read_text().strip()=="local_card"
                if is_fallback:
                    scene = dict(scene, caption_en=fallback_visual_caption(scene))
                scene_stats = checked_stats(job, scene, smart)
                has_logo = bool(logo_png.exists() and logo_png.stat().st_size > 500)

                if index == 1 and not intro_sec and not smart:
                    scene = dict(scene, _hold=2.8)

                sub_margin_v = 420
                comp_png = Path(f"{name}_comp.png")
                scan=premium.ocr_image(img) if smart else {"status":"legacy","boxes":0}
                quote=plan.get("quote") if index==len(scenes) else None
                card_stats=len(scene_stats) if not is_ref_scene and not quote else 0
                visual_label=premium.image_label(job,name if normal else name+"r")
                if visual_label=="STORY VISUAL":visual_label=""
                if is_ref_scene and visual_label:visual_label="AI / ILLUSTRATIVE PANEL + SOURCE"
                presentation="reference panel" if not normal else "classic"
                generated_clear=visual_label=="AI ILLUSTRATION" and scan.get("status")=="clear" and not is_ref_scene
                if normal:
                    if smart:
                        # Compose a sharp full image against ambient side fill once.
                        # Layout and motion happen before ASS. No caption is baked into zoompan.
                        panel_top,panel_h=premium.panel_dims(1080,1920,card_stats)
                        presentation=premium.compose_still(img,comp_png,1080,panel_h,allow_cover=generated_clear and not card_stats)
                    else:
                        prerender_composite(img, scrim_png, logo_png if has_logo else None, comp_png)
                        scene = dict(scene, _spot=calm_spot(comp_png))
                else:
                    comp_png = panel_png
                if smart:
                    contract=premium.layout_contract(card_stats,bool(quote),is_ref_scene)
                    layout_report.append({"scene":index,"ocr":scan,"reserved_caption_lane":[1500,1770],"ref":is_ref_scene,
                        "stats":bool(card_stats),"stat_count":card_stats,"stat_candidate_count":len(scene.get("stats") or []) if isinstance(scene.get("stats"),list) else 0,
                        "stat_style":"comparison" if premium.comparison_values(scene,scene_stats,category_tag) else "timeline" if premium.timeline_dates(scene,scene_stats) else "cards","presentation":presentation,
                        "quote":bool(quote and not is_ref_scene),"regions":contract,"provenance":visual_label})
                baked = bool(normal and index > 1 and scene.get("label") and img.suffix.lower() == ".png"
                             and not scene_stats and (not is_fallback or local_card))
                # Caption margin changes only at exact ref start/end, not the whole scene.
                ref_margin_v = 170
                ref_interval = None
                if is_ref_scene:
                    if not normal:
                        sub_margin_v = ref_margin_v  # fully covered
                    else:
                        ref_interval = (max(0.0, win_a), min(sec, win_b))

                scene = dict(scene, _baked=baked)
                ass_text = "" if smart else (
                    build_ass(
                        scene,
                        total_sec=sec,
                        speech_sec=sp_sec,
                        title_text=(title_text if index == 1 and not intro_sec else None),
                        category_tag=(category_tag if index == 1 and not intro_sec else None),
                        handle_text=(handle_text if not has_logo else ""),
                        accent=THEMES.get(category_tag.upper(), "&H0026D7FF&"),
                        follow=((handle_text or None) if index == len(scenes) and not is_ref_scene else None),
                        ai_mark=False,
                        words=word_times(find_audio(job, name)),
                        hide_punch=bool(scene_stats) or (is_ref_scene and normal and baked),
                        sub_margin_v=sub_margin_v,
                        hide_icon=is_ref_scene,
                        ref_caption_interval=ref_interval,
                        ref_margin_v=ref_margin_v,
                    ) + ("" if is_ref_scene else stats_events(scene_stats, sec, THEMES.get(category_tag.upper(), "&H0026D7FF&")))
                )
                if smart:
                    # All editorial overlays occupy independent header, stats, or footer lanes.
                    ass_text=premium.smart_ass(scene,sec,sp_sec,
                        title=title_text if index==1 and not intro_sec and not is_ref_scene else None,
                        category=category_tag,handle=handle_text if not has_logo else "",has_logo=has_logo,visual_label=visual_label,
                        accent_colour=premium.accent(category_tag),words=word_times(find_audio(job,name)),
                        stats=scene_stats,quote=plan.get("quote") if index==len(scenes) else None,
                        follow=handle_text if index==len(scenes) else None,reference=is_ref_scene,
                        credit=source_credit,closing=index==len(scenes))
                elif index == len(scenes) and plan.get("quote"):
                    ass_text = quote_card(ass_text, plan["quote"], sec, handle_text, plan.get("quote_keys"))
                Path("caption.ass").write_text(ass_text, encoding="utf-8")

                segment = Path(f"{name}.mp4")
                if True:
                    frames = window["frames"]
                    if smart:
                        zoom_expr,x_expr,y_expr,motion=premium.motion_policy(index,frames,scan,category_tag,card_stats,is_ref_scene or not normal,allow_motion=generated_clear)
                        layout_report[-1]["motion"]=motion
                        if normal:
                            base=f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1080x{panel_h}:fps=25,pad=1080:1920:0:{panel_top}:color=0x101820,setsar=1"
                        else:base=f"zoompan=z=1:x=0:y=0:d={frames}:s=1080x1920:fps=25"
                    else:
                        zoom_expr, x_expr, y_expr = camera_move(index, frames)
                        if baked:
                            zoom_expr=f"min({zoom_expr},1.04)"
                        elif scene.get("type")!="data":
                            zoom_expr=(f"({zoom_expr})*(1+0.22*gte(on,{frames // 2}))" if frames>100 else f"({zoom_expr})*(1+0.09*mod(floor(on/50),2))")
                        if index==1:zoom_expr+="+0.18*max(0,1-on/10)"
                        if not normal:zoom_expr,x_expr,y_expr="1","0","0"
                        base=f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s=1080x1920:fps=25"
                    swap=bool(is_ref_scene and normal)
                    if swap:
                        base+=(f"[z];movie={panel_png}[pn];[z][pn]overlay=0:0:"
                               f"enable='gte(t,{win_a-0.0001:.6f})*lt(t,{win_b-0.0001:.6f})'")
                    if smart:
                        base+=f",ass=caption.ass:fontsdir={FONT_DIR}"
                        if has_logo and Path("studio_logo.png").is_file():
                            base+="[imgbase];movie=studio_logo.png[logo];[imgbase][logo]overlay=W-w-58:10"
                        rgb=premium.PALETTE.get(category_tag.upper(),"EBCF85")
                        vf=(f"{base}[base];color=c=0x{rgb}:s=1080x4:r=25[bar];"
                            f"[base][bar]overlay=x='-w+min(W,W*({elapsed:.3f}+t)/{total_duration:.3f})':y=0:shortest=1")
                    else:
                        vf=(f"{base}[base];color=c=0xFFD726:s=1080x8:r=25[bar];"
                            f"[base][bar]overlay=x='-w+min(W,W*({elapsed:.3f}+t)/{total_duration:.3f})':y=0:shortest=1,"
                            f"ass=caption.ass:fontsdir={FONT_DIR}")
                    if not use_xfade and not ref_info:
                        fade_out_st = max(0.08, sec - 0.08)
                        vf += f",fade=t=in:st=0:d=0.08,fade=t=out:st={fade_out_st:.3f}:d=0.08"

                    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-filter_threads", "1",
                        "-i", comp_png, "-i", clean_wav,
                        "-vf", vf,
                        "-map", "0:v", "-map", "1:a",
                        "-t", f"{sec:.4f}",
                        "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "1", segment)
                segments.append(segment)

                if index < len(scenes):
                    elapsed += sec - (xfade_dur if use_xfade else 0.0)
                    cut_timestamps.append(elapsed)
                else:
                    elapsed += sec

            # Step 3: Join scenes with smooth xfade transitions (fallback to concat if unsupported)
            joined = Path("joined.mp4")
            if use_xfade:
                try:
                    transitions = ["smoothleft", "fade", "slideleft", "smoothright", "smoothup"]
                    inputs = []
                    for seg in segments:
                        inputs.extend(["-i", seg])
                    v_chains = []
                    a_chains = []
                    prev_v = "[0:v]"
                    prev_a = "[0:a]"
                    offset = scene_durs[0] - xfade_dur
                    for i in range(1, len(segments)):
                        picks = TRANSITIONS.get(str(plan.get("category", "")).upper(), transitions)
                        tr = "fade" if smart else picks[(i - 1) % len(picks)]
                        if ref_info and ref_a - XFADE <= offset < ref_b:
                            tr = "fade"
                        next_v = f"[v{i}]" if i < len(segments) - 1 else "[vout]"
                        next_a = f"[a{i}]" if i < len(segments) - 1 else "[aout]"
                        v_chains.append(
                            f"{prev_v}[{i}:v]xfade=transition={tr}:duration={xfade_dur:.2f}:offset={offset:.3f}{next_v}"
                        )
                        a_chains.append(
                            f"{prev_a}[{i}:a]acrossfade=d={xfade_dur:.2f}:c1=tri:c2=nofade{next_a}"
                        )
                        prev_v, prev_a = next_v, next_a
                        offset += scene_durs[i] - xfade_dur

                    fc_join = ";".join(v_chains + a_chains)
                    run("ffmpeg", "-nostdin", "-v", "error", "-y", *inputs,
                        "-filter_complex", fc_join,
                        "-map", "[vout]", "-map", "[aout]",
                        "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "20",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "1", joined)
                except Exception:
                    if ref_info:
                        raise RuntimeError("Transition join failed; reference clock cannot safely fall back to concat")
                    use_xfade = False
                    total_duration = sum(scene_durs)

            if not use_xfade:
                Path("list.txt").write_text("\n".join(f"file '{s}'" for s in segments), encoding="utf-8")
                run("ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1",
                    "-i", "list.txt", "-c", "copy", joined)

            # Step 4: Mix optional Mood BGM (sidechain ducked) + optional Boom & Whoosh SFX
            has_bgm = bgm_path is not None
            has_boom = boom_sfx.exists() and boom_sfx.stat().st_size > 500 and not smart
            has_whoosh = whoosh_sfx.exists() and whoosh_sfx.stat().st_size > 500 and len(cut_timestamps) > 0 and not smart

            pending = job / "encoding.mp4"
            cues = []
            for n, sc in enumerate(scenes):
                kind = {"warning": "alert", "lock": "alert", "money": "cash", "bank": "cash"}.get(str(sc.get("icon")))
                sound = ASSETS_DIR / f"sfx_{kind}.mp3"
                if not smart and kind and str(plan.get("category", "")).upper() != "QUOTE" and sound.exists() and (n == 0 or n - 1 < len(cut_timestamps)):
                    cues.append((sound, 0.0 if n == 0 else cut_timestamps[n - 1]))
            if has_bgm or has_boom or has_whoosh or cues:
                inputs = ["-i", joined]
                fc_parts = []
                mix_labels = ["[0:a]"]
                in_idx = 1

                if has_bgm:
                    inputs.extend(["-stream_loop", "-1", "-i", bgm_path])
                    fc_parts.append(
                        f"[{in_idx}:a]volume={0.13 if smart else 0.22}[bgm];"
                        f"[bgm][0:a]sidechaincompress=threshold=0.03:ratio=6:attack=50:release=350[ducked]"
                    )
                    mix_labels.append("[ducked]")
                    in_idx += 1

                if has_boom:
                    inputs.extend(["-i", boom_sfx])
                    fc_parts.append(f"[{in_idx}:a]volume=0.45,atrim=0:2.0[boom]")
                    mix_labels.append("[boom]")
                    in_idx += 1

                if has_whoosh:
                    inputs.extend(["-i", whoosh_sfx])
                    for wi, cut_t in enumerate(cut_timestamps):
                        delay_ms = max(0, int(round((cut_t - 0.10) * 1000)))
                        wlbl = f"[wh{wi}]"
                        fc_parts.append(f"[{in_idx}:a]volume=0.35,atrim=0:0.65,adelay={delay_ms}|{delay_ms}{wlbl}")
                        mix_labels.append(wlbl)
                    in_idx += 1

                for ci, (sound, at) in enumerate(cues):
                    inputs.extend(["-i", sound])
                    ms = int(at * 1000)
                    fc_parts.append(f"[{in_idx}:a]volume=0.18,atrim=0:1.2,adelay={ms}|{ms}[cue{ci}]")
                    mix_labels.append(f"[cue{ci}]")
                    in_idx += 1

                fc_parts.append(
                    f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.84:level=false[aout]"
                )
                run("ffmpeg", "-nostdin", "-v", "error", "-y", *inputs,
                    "-filter_complex", ";".join(fc_parts),
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-ac", "1",
                    "-movflags", "+faststart", pending)
            else:
                run("ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-i", joined, "-c", "copy", "-movflags", "+faststart", pending)

            if ref_info:
                composed = job / "encoding_ref.mp4"
                panel = ref_info["layout"]["ref_panel"]
                run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", pending, "-i", ref_info["path"],
                    "-filter_complex",
                    f"[1:v]setpts=PTS-STARTPTS+{ref_a:.3f}/TB[r];[0:v][r]overlay={int(panel['x'])}:{int(panel['y'])}:"
                    f"eof_action=pass:enable='gte(t,{ref_a-0.0001:.6f})*lt(t,{ref_b-0.0001:.6f})'[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-threads", "2", "-preset", "veryfast",
                    "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", composed)
                composed.replace(pending)
            if intro_sec:
                # Intro added AFTER timing/SFX/reference composition, so reference timing
                # and all narration remain synchronized on the body timeline.
                total_duration+=premium.prepend(job,pending,plan,intro_visual,brand,
                    visual_label=premium.image_label(job,intro_name),credit=source_credit,
                    logo=logo_png if logo_png.is_file() and logo_png.stat().st_size > 500 else None,cover=job/"cover.jpg")
            validate(pending, total_duration)
            (job/"studio_layout.json").write_text(json.dumps({"version":3,"renderer_version":premium.VERSION,
                "profile":studio_cfg["profile"],"smart":smart,"intro_seconds":intro_sec,
                "final_duration":total_duration,"scenes":layout_report,
                "quality_check":"reserved regions validated" if smart else "classic layout selected"},indent=2),encoding="utf-8")
            pending.replace(job / "final.mp4")
        finally:
            os.chdir(previous)


def main(job):
    lockname = hashlib.sha256(str(job).encode()).hexdigest() + ".lock"
    with (Path(tempfile.gettempdir()) / lockname).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        status = job / "render.status"

        def mark(message):
            temp = status.with_suffix(".tmp")
            temp.write_text(message, encoding="utf-8")
            temp.replace(status)

        mark("RUNNING")
        try:
            render(job)
            mark("OK")
        except Exception as error:
            detail = getattr(error, "stderr", "") or str(error)
            mark("ERROR " + detail[-1800:])
            raise


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--timeline":
        # --timeline <job> [--audio-only]
        job = Path(sys.argv[2]).resolve()
        audio_only = len(sys.argv) >= 4 and sys.argv[3] == "--audio-only"
        write_timeline(job, audio_only=audio_only)
    else:
        main(Path(sys.argv[1]).resolve())
