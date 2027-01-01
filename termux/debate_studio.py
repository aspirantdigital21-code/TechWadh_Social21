#!/usr/bin/env python3
import argparse, json, math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 15

THEMES = {
    "midnight_studio": {"bg": (10, 14, 24), "bg2": (18, 28, 48), "card": (20, 27, 42), "fg": (245, 248, 255), "muted": (150, 165, 190), "speaker_a": (0, 212, 255), "speaker_b": (255, 77, 148)},
    "podcast_noir":    {"bg": (12, 12, 14), "bg2": (28, 24, 34), "card": (24, 24, 28), "fg": (250, 250, 252), "muted": (160, 160, 170), "speaker_a": (255, 196, 0), "speaker_b": (124, 92, 255)},
    "crimson_clash":   {"bg": (18, 10, 14), "bg2": (42, 14, 24), "card": (30, 18, 24), "fg": (255, 245, 247), "muted": (185, 150, 160), "speaker_a": (255, 82, 82), "speaker_b": (56, 189, 248)},
    "emerald_room":    {"bg": (8, 18, 16),  "bg2": (14, 38, 32), "card": (16, 30, 26), "fg": (240, 253, 250), "muted": (140, 180, 170), "speaker_a": (16, 185, 129), "speaker_b": (251, 191, 36)},
}

def _has_devanagari(text: str) -> bool:
    return any("\u0900" <= ch <= "\u097F" for ch in (text or ""))

def _load_font(size: int, bold: bool = False, text: str = ""):
    if _has_devanagari(text):
        for path in [
            "/system/fonts/NotoSansDevanagari-VF.ttf",
            "/system/fonts/NotoSansDevanagariUI-VF.ttf",
            "/system/fonts/MiSansDevanagariVF.ttf",
        ]:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    pass
    candidates = [
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/DroidSans-Bold.ttf" if bold else "/system/fonts/DroidSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()

def _make_bg(theme):
    img = Image.new("RGB", (W, H), theme["bg"])
    d = ImageDraw.Draw(img)
    c1, c2 = theme["bg"], theme.get("bg2", theme["bg"])
    for y in range(0, H, 4):
        t = y / H
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        d.rectangle([0, y, W, y + 4], fill=(r, g, b))
    # Subtle studio glow circles
    d.ellipse([-180, 120, 460, 760], outline=theme["speaker_a"], width=2)
    d.ellipse([W - 460, 120, W + 180, 760], outline=theme["speaker_b"], width=2)
    return img

def _wrap_text(draw, text, font, max_w):
    words = (text or "").split()
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:5]

def _draw_waveform(d, cx, cy, color, phase, active):
    bars = 11
    gap = 16
    bw = 8
    start_x = cx - ((bars - 1) * gap) // 2
    for i in range(bars):
        bx = start_x + i * gap
        if active:
            h = 18 + int(42 * abs(math.sin(phase * 5.2 + i * 0.65)))
        else:
            h = 10 + int(6 * abs(math.sin(i * 0.9)))
        d.rounded_rectangle([bx - bw // 2, cy - h // 2, bx + bw // 2, cy + h // 2], radius=4, fill=color)

def render_debate_frame(base_bg, theme, active_speaker, speaker_a_name, speaker_b_name, caption, engine, topic_label, progress, phase):
    img = base_bg.copy()
    d = ImageDraw.Draw(img)

    f_badge = _load_font(28, bold=True, text=engine + topic_label)
    f_name = _load_font(34, bold=True, text=speaker_a_name + " " + speaker_b_name)
    f_init_a = _load_font(56, bold=True, text=speaker_a_name[:1])
    f_init_b = _load_font(56, bold=True, text=speaker_b_name[:1])
    f_cap = _load_font(40, bold=True, text=caption)

    # Top progress bar
    d.rounded_rectangle([48, 44, W - 48, 56], radius=6, fill=(40, 48, 66))
    pw = int((W - 96) * max(0.02, min(1.0, progress)))
    pcol = theme["speaker_a"] if active_speaker.lower() == "a" else theme["speaker_b"]
    d.rounded_rectangle([48, 44, 48 + pw, 56], radius=6, fill=pcol)

    # Header pill
    d.rounded_rectangle([60, 86, W - 60, 158], radius=36, fill=theme["card"], outline=pcol, width=2)
    header_txt = f"●  {topic_label.upper()[:32]}  ·  {engine.replace('_', ' ').upper()}"
    d.text((W // 2, 122), header_txt, fill=theme["fg"], font=f_badge, anchor="mm")

    # Speaker cards
    cards = [
        ("a", [48, 220, W // 2 - 18, 700], speaker_a_name, theme["speaker_a"], f_init_a),
        ("b", [W // 2 + 18, 220, W - 48, 700], speaker_b_name, theme["speaker_b"], f_init_b),
    ]
    for key, box, name, accent, f_init in cards:
        is_active = (active_speaker.lower() == key)
        outline = accent if is_active else (45, 55, 75)
        width = 7 if is_active else 2
        d.rounded_rectangle(box, radius=36, fill=theme["card"], outline=outline, width=width)
        cx = (box[0] + box[2]) // 2
        pulse = int(6 * math.sin(phase * 6.0)) if is_active else 0
        if is_active:
            d.ellipse([cx - 78 - pulse, 272 - pulse, cx + 78 + pulse, 428 + pulse], outline=accent, width=3)
        d.ellipse([cx - 64, 286, cx + 64, 414], fill=accent if is_active else (35, 42, 58))
        d.text((cx, 350), name[:1].upper(), fill=theme["bg"] if is_active else theme["fg"], font=f_init, anchor="mm")
        d.text((cx, 476), name[:16], fill=theme["fg"] if is_active else theme["muted"], font=f_name, anchor="mm")
        tag = "SPEAKING" if is_active else "LISTENING"
        d.text((cx, 520), tag, fill=accent if is_active else theme["muted"], font=f_badge, anchor="mm")
        _draw_waveform(d, cx, 608, accent if is_active else (70, 80, 100), phase, is_active)

    # Caption studio card
    d.rounded_rectangle([48, 780, W - 48, 1280], radius=36, fill=theme["card"], outline=pcol, width=3)
    active_name = speaker_a_name if active_speaker.lower() == "a" else speaker_b_name
    d.rounded_rectangle([88, 822, 88 + max(200, int(d.textlength(active_name, font=f_badge)) + 48), 876], radius=27, fill=pcol)
    d.text((88 + max(200, int(d.textlength(active_name, font=f_badge)) + 48) // 2, 849), active_name, fill=theme["bg"], font=f_badge, anchor="mm")

    lines = _wrap_text(d, caption, f_cap, W - 180)
    y = 955
    for ln in lines:
        d.text((W // 2, y), ln, fill=theme["fg"], font=f_cap, anchor="mm")
        y += 68

    # Subtle bottom branding bar
    d.text((W // 2, H - 90), "DEBATE / PODCAST STUDIO  ·  HD", fill=theme["muted"], font=f_badge, anchor="mm")
    return img

def _audio_duration(path: Path) -> float:
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path)
        ], text=True).strip()
        return max(1.0, float(out))
    except Exception:
        return 3.5

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    args = ap.parse_args()
    job_dir = Path(args.job)
    out_mp4 = job_dir / "debate_final.mp4"

    inp = json.loads((job_dir / "input.json").read_text(encoding="utf-8")) if (job_dir / "input.json").exists() else {}
    plan = json.loads((job_dir / "plan.json").read_text(encoding="utf-8")) if (job_dir / "plan.json").exists() else {}
    scenes = plan.get("scenes") or []

    speaker_a = str(inp.get("speaker_a") or "Aarav").strip()
    speaker_b = str(inp.get("speaker_b") or "Priya").strip()
    topic_label = str(plan.get("title_en") or inp.get("topic") or "DEBATE STUDIO").strip()
    theme = THEMES.get("midnight_studio")
    engines = ["split_versus", "rebuttal_card", "quote_clash", "fact_check", "counter_point", "verdict_bar"]

    # Collect audio segments
    turns = []
    for i, sc in enumerate(scenes):
        wav = job_dir / f"v_{i+1}.wav"
        mp3 = job_dir / f"v_{i+1}.mp3"
        aud = wav if wav.exists() else (mp3 if mp3.exists() else None)
        dur = _audio_duration(aud) if aud else 3.5
        sp = "a" if i % 2 == 0 else "b"
        txt = str(sc.get("line") or sc.get("caption_en") or "").strip()
        turns.append((sp, txt, aud, dur, engines[i % len(engines)]))

    if not turns:
        print("ERROR: no scenes found", file=sys.stderr)
        sys.exit(1)

    total_dur = sum(t[3] for t in turns)
    total_frames = max(1, int(round(total_dur * FPS)))

    # Concat audio into single track
    aud_list = job_dir / "_debate_audio.txt"
    aud_lines = []
    for _, _, aud, _, _ in turns:
        if aud and aud.exists():
            aud_lines.append(f"file '{aud}'")
    aud_list.write_text("\n".join(aud_lines) + "\n", encoding="utf-8")
    merged_aud = job_dir / "_debate_audio.m4a"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(aud_list),
        "-c:a", "aac", "-b:a", "128k", str(merged_aud)
    ], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    base_bg = _make_bg(theme)
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
    ]
    if merged_aud.exists():
        cmd += ["-i", str(merged_aud), "-c:a", "copy", "-shortest"]
    cmd += [
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    frame_idx = 0
    for sp, txt, _, dur, eng in turns:
        nf = max(1, int(round(dur * FPS)))
        for _ in range(nf):
            prog = frame_idx / max(1, total_frames)
            img = render_debate_frame(base_bg, theme, sp, speaker_a, speaker_b, txt, eng, topic_label, prog, frame_idx / FPS)
            proc.stdin.write(img.tobytes())
            frame_idx += 1

    proc.stdin.close()
    proc.wait()

    print("JOB RENDERED:", json.dumps({
        "mp4": str(out_mp4),
        "frames": frame_idx,
        "turns": len(turns),
        "speakers": [speaker_a, speaker_b]
    }))

if __name__ == "__main__":
    main()
