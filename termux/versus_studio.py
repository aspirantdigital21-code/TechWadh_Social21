import os
import json
import shutil
import subprocess
import tempfile
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from versus_themes import VERSUS_THEMES

W, H = 1080, 1920
FPS = 30
WORK_DIR = os.path.join(BASE_DIR, "_versus_cache")
os.makedirs(WORK_DIR, exist_ok=True)


def get_font(size):
    candidates = [
        "/system/fonts/Roboto-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


F_XL = get_font(74)
F_LG = get_font(54)
F_MD = get_font(40)
F_SM = get_font(30)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def auto_fetch_image(query, out_path):
    """Auto-fetch image using project's existing termux/imgsearch.py if available."""
    if os.path.exists(out_path):
        return out_path
    imgsearch_py = os.path.join(BASE_DIR, "imgsearch.py")
    if not os.path.exists(imgsearch_py) or not query:
        return None
    try:
        # Try calling imgsearch.py CLI with common flags/args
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

    # Direct fallback to edge-tts if installed in Termux
    if shutil.which("edge-tts"):
        try:
            cmd = ["edge-tts", "--voice", "hi-IN-MadhurNeural", "--text", text, "--write-media", out_audio]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
            if res.returncode == 0 and os.path.exists(out_audio) and os.path.getsize(out_audio) > 500:
                return out_audio
        except Exception:
            pass
    return None


def get_audio_duration(audio_path, default_dur=3.0):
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
        val = float(res.stdout.strip())
        return max(1.8, val + 0.35)
    except Exception:
        return default_dur


def load_asset(path, target_size=(760, 720)):
    if not path or not os.path.exists(path):
        return None
    try:
        img = Image.open(path).convert("RGBA")
        return ImageOps.contain(img, target_size, Image.Resampling.LANCZOS)
    except Exception:
        return None


def make_gradient_bg(color_top, color_bottom):
    base = Image.new("RGB", (W, H), color_top)
    draw = ImageDraw.Draw(base)
    for y in range(0, H, 8):
        ratio = y / float(H)
        r = int(color_top[0] * (1 - ratio) + color_bottom[0] * ratio)
        g = int(color_top[1] * (1 - ratio) + color_bottom[1] * ratio)
        b = int(color_top[2] * (1 - ratio) + color_bottom[2] * ratio)
        draw.rectangle([0, y, W, y + 8], fill=(r, g, b))
    return base


def render_beat_frame(beat, side_labels, theme, t_local, duration, bg_cache):
    side = beat.get("side", "left")
    bg_col = theme["bg_left"] if side == "left" else theme["bg_right"]
    accent = theme["accent_left"] if side == "left" else theme["accent_right"]
    label_active = side_labels[0] if side == "left" else side_labels[1]

    if side in bg_cache and bg_cache[side] is not None:
        img = bg_cache[side].copy()
    else:
        darker = tuple(max(0, c - 14) for c in bg_col)
        bg = make_gradient_bg(bg_col, darker)
        bg_cache[side] = bg
        img = bg.copy()

    d = ImageDraw.Draw(img)

    # Top Versus Pill Switcher
    d.rounded_rectangle([110, 80, 970, 168], radius=44, fill=(15, 23, 42), outline=(71, 85, 105), width=3)
    pill_box = [120, 90, 535, 158] if side == "left" else [545, 90, 960, 158]
    d.rounded_rectangle(pill_box, radius=34, fill=accent)
    d.text((205, 104), side_labels[0].upper(), font=F_SM, fill=(15, 23, 42) if side == "left" else (203, 213, 225))
    d.text((645, 104), side_labels[1].upper(), font=F_SM, fill=(15, 23, 42) if side == "right" else (203, 213, 225))

    # Category Chip
    category = beat.get("category", "COMPARISON").upper()
    d.rounded_rectangle([300, 215, 780, 275], radius=16, fill=theme["badge_bg"])
    d.text((350, 228), category, font=F_SM, fill=theme["badge_text"])

    # Spring-in Animation
    prog = ease_out(t_local / 0.45)
    y_offset = int((1.0 - prog) * 85)

    # Center Showcase Card
    card_top = 370 + y_offset
    card_bottom = 1170 + y_offset
    d.rounded_rectangle(
        [95, card_top, 985, card_bottom],
        radius=36,
        fill=(22, 30, 46),
        outline=accent,
        width=6,
    )

    asset = beat.get("_asset")
    if asset:
        ax = (W - asset.width) // 2
        ay = card_top + (800 - asset.height) // 2
        img.paste(asset, (ax, ay), asset)
    else:
        # Clean typographic visual card when offline/no image returned
        d.text((190, card_top + 290), label_active.upper(), font=F_XL, fill=accent)
        d.text((190, card_top + 400), beat.get("title", "").upper(), font=F_LG, fill=(241, 245, 249))

    # Title + Sub-metric
    title = beat.get("title", "")
    sub = beat.get("sub", "")
    d.text((95, 1270 + y_offset), title, font=F_XL, fill=(255, 255, 255))
    if sub:
        d.rounded_rectangle([95, 1380 + y_offset, 540, 1458 + y_offset], radius=16, fill=accent)
        d.text((125, 1396 + y_offset), sub, font=F_MD, fill=(15, 23, 42))

    # Voiceover Caption Bar
    vo = beat.get("vo", "")
    if vo:
        short_vo = vo if len(vo) <= 68 else vo[:65] + "..."
        d.rounded_rectangle([95, 1525, 985, 1650], radius=20, fill=(15, 23, 42), outline=(51, 65, 85), width=2)
        d.text((130, 1568), short_vo, font=F_SM, fill=(226, 232, 240))

    # Bottom Progress Bar
    bar_w = int(890 * min(1.0, t_local / max(0.1, duration)))
    d.rounded_rectangle([95, 1730, 985, 1752], radius=11, fill=(51, 65, 85))
    if bar_w > 0:
        d.rounded_rectangle([95, 1730, 95 + bar_w, 1752], radius=11, fill=accent)

    return img


def render_versus_video(script_json_path, output_mp4="versus_output.mp4"):
    with open(script_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    theme_name = data.get("theme", "tech_grid")
    theme = VERSUS_THEMES.get(theme_name, VERSUS_THEMES["tech_grid"])
    side_labels = [data.get("left_label", "SIDE A"), data.get("right_label", "SIDE B")]

    bg_cache = {}
    for side, key in [("left", "left_bg"), ("right", "right_bg")]:
        bg_path = data.get(key)
        if bg_path and os.path.exists(bg_path):
            bg_cache[side] = Image.open(bg_path).convert("RGB").resize((W, H))

    beats = data.get("beats", [])
    temp_dir = tempfile.mkdtemp(prefix="versus_")
    segment_files = []

    print(f"[Versus Studio] Processing {len(beats)} beats automatically...")
    for idx, b in enumerate(beats):
        # 1. Auto-fetch image from script query/title if no manual image path given
        img_path = b.get("image")
        if not img_path or not os.path.exists(img_path):
            query = b.get("image_query") or f"{b.get('title', '')} {b.get('category', '')}".strip()
            auto_img = os.path.join(WORK_DIR, f"beat_{idx}_{abs(hash(query)) % 99999}.png")
            img_path = auto_fetch_image(query, auto_img)
        b["_asset"] = load_asset(img_path)

        # 2. Auto-generate TTS voiceover from script 'vo'
        vo_text = b.get("vo", "")
        vo_audio = os.path.join(temp_dir, f"vo_{idx}.mp3")
        audio_path = auto_generate_tts(vo_text, vo_audio)
        dur = get_audio_duration(audio_path, float(b.get("duration", 3.0)))

        seg_mp4 = os.path.join(temp_dir, f"seg_{idx}.mp4")
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
            "-i", "-",
        ]
        if audio_path and os.path.exists(audio_path):
            cmd += ["-i", audio_path, "-c:a", "aac", "-shortest"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", seg_mp4]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        frames = int(dur * FPS)
        for i in range(frames):
            t_local = i / FPS
            frame = render_beat_frame(b, side_labels, theme, t_local, dur, bg_cache)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        proc.wait()
        segment_files.append(seg_mp4)
        print(f"  - Beat {idx + 1}/{len(beats)} ready ({dur:.1f}s)")

    # Concatenate all beats into final MP4
    concat_list = os.path.join(temp_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as cf:
        for seg in segment_files:
            cf.write(f"file '{seg}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", output_mp4],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(temp_dir, ignore_errors=True)
    print(f"Rendered Versus Studio video: {output_mp4}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python termux/versus_studio.py termux/sample_versus.json [output.mp4]")
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else "versus_output.mp4"
        render_versus_video(sys.argv[1], out)
