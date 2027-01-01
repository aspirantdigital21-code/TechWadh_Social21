import re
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
from versus_map_helper import build_flag_map_canvas

W, H = 1080, 1920
FPS = 24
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


F_XL = get_font(82)
F_LG = get_font(56)
F_MD = get_font(44)
F_SM = get_font(32)


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return 3 * x * x - 2 * x * x * x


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
        return max(1.8, float(res.stdout.strip()) + 0.35)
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


def apply_camera_motion(bg_img, t_local, duration, side):
    """Fast crop-first map zoom-in + subtle horizontal pan."""
    p = ease_in_out(t_local / max(0.1, duration))
    zoom = 1.02 + 0.12 * p
    cw, ch = int(W / zoom), int(H / zoom)
    pan_dir = -1 if side == "left" else 1
    dx = int(pan_dir * (W - cw) * 0.28 * (p - 0.5))
    left = max(0, min(W - cw, (W - cw) // 2 + dx))
    top = max(0, min(H - ch, (H - ch) // 2))
    return bg_img.crop((left, top, left + cw, top + ch)).resize((W, H), Image.Resampling.BILINEAR)


def draw_shadow_text(draw, xy, text, font, fill=(255, 255, 255), shadow=(0, 0, 0), offset=6):
    x, y = xy
    draw.text((x + offset, y + offset), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def render_beat_frame(beat, side_labels, theme, t_local, duration, bg_cache):
    side = beat.get("side", "left")
    label_active = side_labels[0] if side == "left" else side_labels[1]

    # 1. Clean Animated Flag-Map Camera Background (NO top pill UI, NO bottom progress bar)
    base_map = bg_cache.get(side)
    if base_map is None:
        base_map = build_flag_map_canvas(label_active, W, H)
        bg_cache[side] = base_map
    img = apply_camera_motion(base_map, t_local, duration, side).convert("RGBA")
    d = ImageDraw.Draw(img)

    # 2. Direct Cutout PNG Overlay directly on top of the map (spring scale-in)
    pop = ease_out_cubic(t_local / 0.42)
    asset = beat.get("_asset")
    if asset:
        if pop < 0.99:
            scale = 0.76 + 0.24 * pop
            aw = max(1, int(asset.width * scale))
            ah = max(1, int(asset.height * scale))
            scaled = asset.resize((aw, ah), Image.Resampling.BILINEAR)
        else:
            scaled = asset
            aw, ah = asset.width, asset.height
        ax = (W - aw) // 2
        ay = int(480 + (1.0 - pop) * 65 + (780 - ah) // 2)
        img.paste(scaled, (ax, ay), scaled)

    # 3. Bold Kinetic Title (Reference Style: Yellow brush-highlight strip + white shadow sub-text)
    title = beat.get("title", "").upper()
    sub = beat.get("sub", "").upper()
    title_y = int(1290 + (1.0 - pop) * 50)

    if title:
        bbox = d.textbbox((0, 0), title, font=F_XL)
        tw = bbox[2] - bbox[0]
        tx = max(60, (W - tw) // 2)
        d.rounded_rectangle(
            [tx - 32, title_y - 16, tx + tw + 32, title_y + 96],
            radius=14,
            fill=(250, 204, 21, 248),
        )
        d.text((tx, title_y), title, font=F_XL, fill=(15, 23, 42, 255))

    if sub:
        sbbox = d.textbbox((0, 0), sub, font=F_MD)
        sw = sbbox[2] - sbbox[0]
        sx = (W - sw) // 2
        draw_shadow_text(d, (sx, title_y + 122), sub, F_MD, fill=(255, 255, 255, 255))

    return img.convert("RGB")


def render_versus_video(script_json_path, output_mp4="versus_output.mp4"):
    with open(script_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    theme_name = data.get("theme", "geo_map")
    theme = VERSUS_THEMES.get(theme_name, VERSUS_THEMES["geo_map"])
    side_labels = [data.get("left_label", ""), data.get("right_label", "")]
    if not side_labels[0] or not side_labels[1]:
        t = str(data.get("title_en") or "")
        m = re.split(r"\bvs\.?\b", t, flags=re.IGNORECASE)
        if len(m) >= 2:
            side_labels = [
                re.sub(r"\bcomparison\b", "", m[0], flags=re.IGNORECASE).strip() or "India",
                re.sub(r"\bcomparison\b", "", m[1], flags=re.IGNORECASE).strip() or "USA",
            ]
        else:
            side_labels = ["India", "USA"]

    print(f"[Versus Studio] Preparing map canvases for {side_labels[0]} vs {side_labels[1]}...")
    bg_cache = {}
    for side, label, key in [("left", side_labels[0], "left_bg"), ("right", side_labels[1], "right_bg")]:
        manual_bg = data.get(key)
        if manual_bg and os.path.exists(manual_bg):
            bg_cache[side] = Image.open(manual_bg).convert("RGB").resize((W, H))
        else:
            bg_cache[side] = build_flag_map_canvas(label, W, H)

    beats = data.get("beats", [])
    if not beats and data.get("scenes"):
        beats = []
        for idx, sc in enumerate(data["scenes"]):
            mot = sc.get("motion") or {}
            items = mot.get("items") or []
            if len(items) >= 2:
                # Split comparison into left + right beats
                left_val = str(items[0].get("value") or items[0].get("label") or "")
                right_val = str(items[1].get("value") or items[1].get("label") or "")
                beats.append({
                    "side": "left",
                    "title": left_val,
                    "sub": f"{sc.get('caption_en', '')} · {side_labels[0]}".strip(" ·"),
                    "vo": sc.get("line", ""),
                    "image_query": f"{side_labels[0]} {left_val} transparent PNG",
                    "duration": 3.0,
                })
                beats.append({
                    "side": "right",
                    "title": right_val,
                    "sub": f"{sc.get('caption_en', '')} · {side_labels[1]}".strip(" ·"),
                    "vo": "",
                    "image_query": f"{side_labels[1]} {right_val} transparent PNG",
                    "duration": 2.6,
                })
            else:
                beats.append({
                    "side": "left" if idx % 2 == 0 else "right",
                    "title": sc.get("caption_en", ""),
                    "sub": sc.get("label", ""),
                    "vo": sc.get("line", ""),
                    "image_query": f"{sc.get('caption_en', '')} {side_labels[idx % 2]} transparent PNG",
                    "duration": 3.0,
                })
    temp_dir = tempfile.mkdtemp(prefix="versus_")
    segment_files = []

    print(f"[Versus Studio] Rendering {len(beats)} beats with clean map animation...")
    for idx, b in enumerate(beats):
        img_path = b.get("image")
        if not img_path or not os.path.exists(img_path):
            query = b.get("image_query") or f"{b.get('title', '')} transparent PNG".strip()
            auto_img = os.path.join(WORK_DIR, f"beat_{idx}_{abs(hash(query)) % 99999}.png")
            img_path = auto_fetch_image(query, auto_img)
        b["_asset"] = load_cutout(img_path)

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
            cmd += ["-i", audio_path, "-af", "apad", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest"]
        else:
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-c:a", "aac", "-ar", "44100", "-ac", "2", "-shortest"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", seg_mp4]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        frames = int(dur * FPS)
        try:
            for i in range(frames):
                frame = render_beat_frame(b, side_labels, theme, i / FPS, dur, bg_cache)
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
        segment_files.append(seg_mp4)
        print(f"  - Beat {idx + 1}/{len(beats)} ready ({dur:.1f}s)")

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
    print(f"Rendered Versus Studio map video: {output_mp4}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python termux/versus_studio.py termux/sample_versus.json [output.mp4]")
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else "versus_output.mp4"
        render_versus_video(sys.argv[1], out)
