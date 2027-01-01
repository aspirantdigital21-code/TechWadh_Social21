#!/usr/bin/env python3
import argparse, json, math, os, random, subprocess, sys, wave, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30

# Ultra-premium dark studio palette
BG_TOP = (7, 10, 20)
BG_BOT = (12, 16, 30)
BLUE = (56, 189, 248)       # Left: Cool Blue
BLUE_DIM = (22, 60, 88)
PINK = (244, 114, 182)      # Right: Soft Magenta/Pink
PINK_DIM = (88, 30, 62)
FG = (248, 250, 255)
MUTED = (148, 163, 184)
GLASS_BG = (18, 24, 42, 190)
GLASS_BORDER = (255, 255, 255, 45)
OK = (52, 211, 153)
WARN = (251, 191, 36)

def _has_dev(t: str) -> bool:
    return any("\u0900" <= c <= "\u097F" for c in (t or ""))

def _font(size: int, bold: bool = False, text: str = ""):
    if _has_dev(text):
        for p in [
            "/system/fonts/NotoSansDevanagari-VF.ttf",
            "/system/fonts/NotoSansDevanagariUI-VF.ttf",
            "/system/fonts/MiSansDevanagariVF.ttf",
        ]:
            if os.path.exists(p):
                try: return ImageFont.truetype(p, size)
                except Exception: pass
    for p in [
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
    ]:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size)
            except Exception: pass
    return ImageFont.load_default()

def _find_audio(job_dir: Path, idx: int):
    for pat in [f"v_{idx}.wav", f"v_{idx}.mp3", f"s{idx:02d}.wav", f"s{idx:02d}.mp3", f"turn_{idx:02d}.wav", f"turn_{idx:02d}.mp3", f"audio_{idx}.wav", f"audio_{idx}.mp3"]:
        p = job_dir / pat
        if p.exists() and p.stat().st_size > 200:
            return p
    return None

def _to_wav_pcm(src: Path, dst: Path):
    subprocess.run(["ffmpeg", "-y", "-i", str(src), "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)

def _wav_duration_and_env(wav_path: Path, fps: int):
    if not wav_path or not wav_path.exists():
        return 3.5, [0.22] * int(3.5 * fps)
    try:
        with wave.open(str(wav_path), "rb") as w:
            sr, n = w.getframerate(), w.getnframes()
            raw = w.readframes(n)
        dur = max(1.0, n / float(sr))
        samples = struct.unpack(f"<{n}h", raw) if len(raw) == n * 2 else []
        nf = max(1, int(round(dur * fps)))
        step = max(1, len(samples) // nf)
        env = []
        for i in range(nf):
            chunk = samples[i * step:(i + 1) * step]
            if chunk:
                rms = math.sqrt(sum(s * s for s in chunk) / len(chunk)) / 32768.0
                env.append(min(1.0, rms * 3.8))
            else:
                env.append(0.1)
        return dur, env
    except Exception:
        return 3.5, [0.25] * int(3.5 * fps)

def _make_studio_bg():
    img = Image.new("RGB", (W, H), BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        t = y / H
        d.rectangle([0, y, W, y + 4], fill=(
            int(BG_TOP[0] + (BG_BOT[0] - BG_TOP[0]) * t),
            int(BG_TOP[1] + (BG_BOT[1] - BG_TOP[1]) * t),
            int(BG_TOP[2] + (BG_BOT[2] - BG_TOP[2]) * t),
        ))
    # Volumetric dual-color studio glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-260, 140, 560, 960], fill=(*BLUE, 45))
    gd.ellipse([W - 560, 140, W + 260, 960], fill=(*PINK, 45))
    glow = glow.filter(ImageFilter.GaussianBlur(110))
    img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
    return img

def _make_particles(count=28):
    rng = random.Random(42)
    return [(rng.randint(40, W - 40), rng.randint(80, H - 200), rng.uniform(1.5, 4.0), rng.uniform(0.3, 1.0), rng.choice([BLUE, PINK, (255, 255, 255)])) for _ in range(count)]

def _draw_avatar_presence(layer, cx, cy, r, accent, is_active, amp, phase):
    d = ImageDraw.Draw(layer)
    breathe = math.sin(phase * 2.2) * 4.0
    cy_b = cy + breathe
    if is_active:
        for k in range(3):
            pr = r + 14 + k * 16 + int(amp * 18)
            alpha = max(12, 95 - k * 28)
            d.ellipse([cx - pr, cy_b - pr, cx + pr, cy_b + pr], outline=(*accent, alpha), width=3)
    # Frosted dark metallic orb with stylized silhouette
    d.ellipse([cx - r, cy_b - r, cx + r, cy_b + r], fill=(18, 25, 44, 240), outline=(*accent, 220 if is_active else 90), width=5 if is_active else 2)
    ir = int(r * 0.82)
    d.ellipse([cx - ir, cy_b - ir, cx + ir, cy_b + ir], fill=(*accent, 42 if is_active else 16))
    fg_col = (240, 248, 255, 245) if is_active else (140, 155, 180, 160)
    bob = int(amp * 7) if is_active else 0
    hr = int(r * 0.31)
    d.ellipse([cx - hr, cy_b - int(r * 0.40) - bob, cx + hr, cy_b + int(r * 0.22) - bob], fill=fg_col)
    sw = int(r * 0.58)
    d.pieslice([cx - sw, cy_b + int(r * 0.20) - bob, cx + sw, cy_b + int(r * 1.08) - bob], 180, 360, fill=fg_col)

def _draw_waveform(d, cx, cy, color, amp, phase, active):
    bars, gap, bw = 13, 15, 7
    sx = cx - ((bars - 1) * gap) // 2
    for i in range(bars):
        falloff = 1.0 - abs(i - bars // 2) / (bars // 2 + 1)
        if active:
            h = int(12 + (54 * amp + 14 * abs(math.sin(phase * 7.5 + i * 0.7))) * (0.4 + 0.6 * falloff))
        else:
            h = int(7 + 4 * abs(math.sin(i * 0.6 + phase)))
        bx = sx + i * gap
        d.rounded_rectangle([bx - bw // 2, cy - h // 2, bx + bw // 2, cy + h // 2], radius=4, fill=color)

def _draw_curved_divider(overlay, active_sp, phase):
    d = ImageDraw.Draw(overlay)
    pts = []
    mid_x = W // 2 - 36  # Shifted slightly left for Shorts/Reels safe zone
    for y in range(180, 960, 18):
        curve = math.sin((y - 180) / 780.0 * math.pi) * 24 * math.sin(phase * 1.1)
        pts.append((mid_x + curve, y))
    col = (*BLUE, 155) if active_sp == "a" else (*PINK, 155)
    d.line(pts, fill=col, width=4)
    d.line(pts, fill=(255, 255, 255, 190), width=1)

def _draw_chunked_subtitle(d, text, word_idx, accent, safe_cx, cy, max_w):
    words = (text or "").split()
    if not words:
        return
    c_size = 4
    c_start = (word_idx // c_size) * c_size
    chunk = words[c_start:c_start + c_size]
    f = _font(52, bold=True, text=text)
    space = 18
    widths = [int(d.textlength(w, font=f)) for w in chunk]
    total_w = sum(widths) + space * max(0, len(chunk) - 1)
    if total_w > max_w:
        f = _font(42, bold=True, text=text)
        widths = [int(d.textlength(w, font=f)) for w in chunk]
        total_w = sum(widths) + space * max(0, len(chunk) - 1)
    x = safe_cx - total_w // 2
    for i, w in enumerate(chunk):
        abs_i = c_start + i
        ww = widths[i]
        if abs_i == word_idx:
            d.rounded_rectangle([x - 12, cy - 38, x + ww + 12, cy + 38], radius=18, fill=(*accent, 235))
            d.text((x + ww // 2, cy), w, fill=(10, 14, 24), font=f, anchor="mm")
        else:
            d.text((x + ww // 2, cy), w, fill=FG, font=f, anchor="mm")
        x += ww + space

def render_frame(base_bg, particles, sp, name_a, name_b, text, hook_text, key_point, is_hook, score_a, score_b, amp, prog, word_idx, phase, slide_t):
    frame = base_bg.copy().convert("RGBA")

    # Subtle ambient particles
    pd = ImageDraw.Draw(frame)
    for px, py, pr, speed, pcol in particles:
        ny = (py - phase * 18 * speed) % (H - 180)
        pd.ellipse([px - pr, ny - pr, px + pr, ny + pr], fill=(*pcol, 55))

    # Safe zone leaving right edge open for Shorts/Reels UI
    safe_l, safe_r = 42, W - 120
    safe_cx = (safe_l + safe_r) // 2
    safe_w = safe_r - safe_l
    pcol = BLUE if sp == "a" else PINK

    # Split-screen side layers (active sharp + push-in, inactive dimmed + gentle blur)
    for key, cx, name, accent in [
        ("a", safe_l + safe_w // 4, name_a, BLUE),
        ("b", safe_l + (safe_w * 3) // 4, name_b, PINK),
    ]:
        active = (sp == key)
        side_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _draw_avatar_presence(side_layer, cx, 470, 108 if active else 94, accent, active, amp if active else 0.05, phase)
        sd = ImageDraw.Draw(side_layer)
        fn = _font(36, bold=True, text=name)
        sd.text((cx, 632), name[:14], fill=(*FG, 245 if active else 120), font=fn, anchor="mm")
        _draw_waveform(sd, cx, 712, (*accent, 235 if active else 70), amp if active else 0.08, phase, active)
        if not active:
            side_layer = side_layer.filter(ImageFilter.GaussianBlur(2.2))
        frame = Image.alpha_composite(frame, side_layer)

    # Soft curved glowing divider
    div_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _draw_curved_divider(div_layer, sp, phase)
    frame = Image.alpha_composite(frame, div_layer)

    # Glass UI overlay
    ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)

    # Minimal top status bar + live score divider
    d.rounded_rectangle([safe_l, 48, safe_r, 58], radius=5, fill=(45, 55, 78, 180))
    d.rounded_rectangle([safe_l, 48, safe_l + int(safe_w * max(0.02, min(1.0, prog))), 58], radius=5, fill=(*pcol, 240))

    f_top = _font(28, bold=True, text=name_a + name_b)
    d.rounded_rectangle([safe_l, 84, safe_r, 146], radius=31, fill=GLASS_BG, outline=GLASS_BORDER, width=2)
    d.text((safe_l + 28, 115), f"{name_a[:10]}  {score_a}", fill=(*BLUE, 255), font=f_top, anchor="lm")
    d.text((safe_r - 28, 115), f"{score_b}  {name_b[:10]}", fill=(*PINK, 255), font=f_top, anchor="rm")
    tot = max(1, score_a + score_b)
    bl, br = safe_cx - 105, safe_cx + 105
    d.rounded_rectangle([bl, 108, br, 122], radius=7, fill=(*PINK, 220))
    d.rounded_rectangle([bl, 108, max(bl + 12, bl + int((br - bl) * (score_a / tot if (score_a + score_b) > 0 else 0.5))), 122], radius=7, fill=(*BLUE, 240))

    # Hook full-impact glass card (first 2 seconds)
    if is_hook and hook_text:
        fh = _font(60, bold=True, text=hook_text)
        d.rounded_rectangle([safe_l + 10, 380, safe_r - 10, 720], radius=38, fill=(14, 20, 38, 228), outline=(*WARN, 230), width=4)
        hw = hook_text.split()
        mid = max(1, len(hw) // 2)
        d.text((safe_cx, 495), " ".join(hw[:mid]), fill=FG, font=fh, anchor="mm")
        d.text((safe_cx, 585), " ".join(hw[mid:]), fill=WARN, font=fh, anchor="mm")
    elif key_point:
        # Floating glass key-point pill in center
        fk = _font(32, bold=True, text=key_point)
        kw = min(safe_w - 80, int(d.textlength(key_point, font=fk)) + 64)
        d.rounded_rectangle([safe_cx - kw // 2, 825, safe_cx + kw // 2, 895], radius=35, fill=GLASS_BG, outline=(*pcol, 175), width=2)
        d.text((safe_cx, 860), key_point, fill=FG, font=fk, anchor="mm")

    # Modern Hindi subtitle glass panel (clean spacing, bottom kept clear for Shorts UI)
    d.rounded_rectangle([safe_l, 955, safe_r, 1235], radius=36, fill=GLASS_BG, outline=(*pcol, 165), width=3)
    _draw_chunked_subtitle(d, text, word_idx, pcol, safe_cx, 1095, safe_w - 64)

    frame = Image.alpha_composite(frame, ui).convert("RGB")

    # Smooth subtle camera push-in on speaker switch
    if slide_t < 0.32:
        zf = 1.0 + 0.045 * (1.0 - slide_t / 0.32)
        nw, nh = int(W * zf), int(H * zf)
        frame = frame.resize((nw, nh), Image.BILINEAR).crop(((nw - W)//2, (nh - H)//2, (nw + W)//2, (nh + H)//2))
    return frame

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    args = ap.parse_args()
    job_dir = Path(args.job)
    out_mp4 = job_dir / "debate_final.mp4"
    tmp_mp4 = job_dir / "_tmp_debate.mp4"

    inp = json.loads((job_dir / "input.json").read_text(encoding="utf-8")) if (job_dir / "input.json").exists() else {}
    plan = json.loads((job_dir / "plan.json").read_text(encoding="utf-8")) if (job_dir / "plan.json").exists() else {}
    scenes = plan.get("scenes") or []
    sp_map = plan.get("speakers") or {}
    name_a = str(inp.get("speaker_a") or sp_map.get("a") or "Grok").strip()
    name_b = str(inp.get("speaker_b") or sp_map.get("b") or "Claude").strip()
    hook_text = str(plan.get("hook_text") or plan.get("title_en") or "").strip()

    tmp_wavs, turns = [], []
    for i, sc in enumerate(scenes):
        src = _find_audio(job_dir, i + 1)
        wav = job_dir / f"_pcm_{i+1}.wav"
        if src:
            _to_wav_pcm(src, wav)
            tmp_wavs.append(wav)
        dur, env = _wav_duration_and_env(wav if wav.exists() else None, FPS)
        sp = str(sc.get("speaker") or ("a" if i % 2 == 0 else "b")).lower()
        txt = str(sc.get("line") or sc.get("caption_en") or "").strip()
        kp = str(sc.get("caption_en") or sc.get("label") or "").strip()
        delta = sc.get("points_delta") or {}
        turns.append({"sp": sp, "txt": txt, "kp": kp, "dur": dur, "env": env, "da": int(delta.get("a", 0)), "db": int(delta.get("b", 0))})

    if not turns:
        print("ERROR: no scenes found", file=sys.stderr)
        sys.exit(1)

    merged_aud = job_dir / "_voice_norm.m4a"
    if tmp_wavs:
        alist = job_dir / "_alist.txt"
        alist.write_text("\n".join(f"file '{w}'" for w in tmp_wavs) + "\n", encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alist),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", str(merged_aud)
        ], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    base_bg = _make_studio_bg()
    particles = _make_particles()
    total_frames = sum(max(1, int(round(t["dur"] * FPS))) for t in turns)

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
    ]
    if merged_aud.exists():
        cmd += ["-i", str(merged_aud), "-c:a", "copy", "-shortest"]
    cmd += [
        "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-preset", "veryfast",
        "-b:v", "9M", "-maxrate", "12M", "-bufsize", "16M",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp_mp4)
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    frame_idx, score_a, score_b = 0, 0, 0
    for ti, t in enumerate(turns):
        score_a += t["da"]
        score_b += t["db"]
        words = t["txt"].split() or [""]
        nf = max(1, int(round(t["dur"] * FPS)))
        for fi in range(nf):
            prog = frame_idx / max(1, total_frames)
            slide_t = fi / float(FPS)
            amp = t["env"][min(fi, len(t["env"]) - 1)]
            widx = min(len(words) - 1, int((fi / float(nf)) * len(words)))
            is_hook = (ti == 0 and slide_t < 2.0 and bool(hook_text))
            img = render_frame(base_bg, particles, t["sp"], name_a, name_b, t["txt"], hook_text, t["kp"], is_hook,
                               score_a, score_b, amp, prog, widx, frame_idx / FPS, slide_t)
            proc.stdin.write(img.tobytes())
            frame_idx += 1

    proc.stdin.close()
    proc.wait()
    if tmp_mp4.exists() and tmp_mp4.stat().st_size > 10000:
        tmp_mp4.replace(out_mp4)
    print("JOB RENDERED:", json.dumps({"mp4": str(out_mp4), "frames": frame_idx, "fps": FPS, "speakers": [name_a, name_b]}))

if __name__ == "__main__":
    main()
