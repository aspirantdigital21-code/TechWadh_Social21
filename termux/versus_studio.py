import os
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps
from versus_themes import VERSUS_THEMES

W, H = 1080, 1920
FPS = 30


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


F_XL = get_font(78)
F_LG = get_font(56)
F_MD = get_font(40)
F_SM = get_font(30)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def load_asset(path, target_size=(680, 680)):
    if not path or not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    img = ImageOps.contain(img, target_size, Image.Resampling.LANCZOS)
    return img


def render_beat_frame(beat, side_labels, theme, t_local, duration, bg_cache):
    side = beat.get("side", "left")
    bg_col = theme["bg_left"] if side == "left" else theme["bg_right"]
    accent = theme["accent_left"] if side == "left" else theme["accent_right"]
    label_active = side_labels[0] if side == "left" else side_labels[1]

    if side in bg_cache and bg_cache[side] is not None:
        img = bg_cache[side].copy()
    else:
        img = Image.new("RGB", (W, H), bg_col)

    d = ImageDraw.Draw(img)

    # Top Versus Pill Switcher
    d.rounded_rectangle([120, 85, 960, 170], radius=42, fill=(15, 23, 42), outline=(71, 85, 105), width=3)
    pill_box = [130, 95, 530, 160] if side == "left" else [550, 95, 950, 160]
    d.rounded_rectangle(pill_box, radius=32, fill=accent)
    d.text((210, 106), side_labels[0].upper(), font=F_SM, fill=(15, 23, 42) if side == "left" else (203, 213, 225))
    d.text((640, 106), side_labels[1].upper(), font=F_SM, fill=(15, 23, 42) if side == "right" else (203, 213, 225))

    # Category Chip
    category = beat.get("category", "COMPARISON").upper()
    d.rounded_rectangle([320, 215, 760, 275], radius=16, fill=theme["badge_bg"])
    d.text((370, 228), category, font=F_SM, fill=theme["badge_text"])

    # Spring-in Animation
    prog = ease_out(t_local / 0.45)
    y_offset = int((1.0 - prog) * 90)

    # Center Card + Visual Asset
    card_top = 380 + y_offset
    card_bottom = 1180 + y_offset
    d.rounded_rectangle(
        [100, card_top, 980, card_bottom],
        radius=36,
        fill=(24, 32, 48),
        outline=accent,
        width=6,
    )

    asset = beat.get("_asset")
    if asset:
        ax = (W - asset.width) // 2
        ay = card_top + (800 - asset.height) // 2
        img.paste(asset, (ax, ay), asset)
    else:
        d.text((220, card_top + 330), label_active.upper(), font=F_XL, fill=accent)

    # Title + Sub-metric
    title = beat.get("title", "")
    sub = beat.get("sub", "")
    d.text((100, 1280 + y_offset), title, font=F_XL, fill=(255, 255, 255))
    if sub:
        d.rounded_rectangle([100, 1390 + y_offset, 520, 1465 + y_offset], radius=16, fill=accent)
        d.text((130, 1406 + y_offset), sub, font=F_MD, fill=(15, 23, 42))

    # Bottom Progress Bar
    bar_w = int(880 * min(1.0, t_local / max(0.1, duration)))
    d.rounded_rectangle([100, 1730, 980, 1752], radius=11, fill=(51, 65, 85))
    if bar_w > 0:
        d.rounded_rectangle([100, 1730, 100 + bar_w, 1752], radius=11, fill=accent)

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
    for b in beats:
        b["_asset"] = load_asset(b.get("image"))

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
        output_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    for b in beats:
        dur = float(b.get("duration", 3.0))
        frames = int(dur * FPS)
        for i in range(frames):
            t_local = i / FPS
            frame = render_beat_frame(b, side_labels, theme, t_local, dur, bg_cache)
            proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    print(f"Rendered Versus Studio video: {output_mp4}")


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python versus_studio.py sample_versus.json [output.mp4]")
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else "versus_output.mp4"
        render_versus_video(sys.argv[1], out)
