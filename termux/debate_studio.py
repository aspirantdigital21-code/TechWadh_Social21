#!/usr/bin/env python3
import argparse, json, math, os, subprocess, sys, wave, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30

THEMES = {
    "midnight_studio": {"bg": (8, 12, 22), "bg2": (18, 26, 46), "card": (20, 27, 44), "fg": (248, 250, 255), "muted": (148, 163, 184), "a": (0, 212, 255), "b": (255, 77, 148), "ok": (16, 185, 129), "warn": (251, 191, 36)},
    "crimson_clash":   {"bg": (18, 8, 14), "bg2": (38, 14, 24), "card": (28, 18, 26), "fg": (255, 245, 247), "muted": (185, 150, 160), "a": (255, 82, 82), "b": (56, 189, 248), "ok": (16, 185, 129), "warn": (251, 191, 36)},
}

def _has_dev(t: str) -> bool:
    return any("\u0900" <= c <= "\u097F" for c in (t or ""))

def _font(size: int, bold: bool = False, text: str = ""):
    if _has_dev(text):
        for p in ["/system/fonts/NotoSansDevanagari-VF.ttf", "/system/fonts/NotoSansDevanagariUI-VF.ttf", "/system/fonts/MiSansDevanagariVF.ttf"]:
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
        return 3.5, [0.2] * int(3.5 * fps)
    try:
        with wave.open(str(wav_path), "rb") as w:
            sr = w.getframerate()
            n = w.getnframes()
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

def _make_bg(theme):
    img = Image.new("RGB", (W, H), theme["bg"])
    d = ImageDraw.Draw(img)
    c1, c2 = theme["bg"], theme["bg2"]
    for y in range(0, H, 4):
        t = y / H
        d.rectangle([0, y, W, y + 4], fill=(int(c1[0]+(c2[0]-c1[0])*t), int(c1[1]+(c2[1]-c1[1])*t), int(c1[2]+(c2[2]-c1[2])*t)))
    return img

def _draw_avatar(d, cx, cy, r, accent, is_active, amp, is_left):
    # Pulsing halo
    if is_active:
        pr = r + int(10 + 16 * amp)
        d.ellipse([cx - pr, cy - pr, cx + pr, cy + pr], outline=accent, width=4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent if is_active else (35, 44, 62))
    # Minimal stylized head + shoulders avatar
    fg = (12, 16, 26) if is_active else (200, 210, 230)
    bob = int(amp * 6) if is_active else 0
    hr = int(r * 0.34)
    d.ellipse([cx - hr, cy - int(r * 0.42) - bob, cx + hr, cy + int(r * 0.26) - bob], fill=fg)
    sw = int(r * 0.62)
    d.pieslice([cx - sw, cy + int(r * 0.20) - bob, cx + sw, cy + int(r * 1.15) - bob], 180, 360, fill=fg)

def _draw_real_waveform(d, cx, cy, color, amp, phase, active):
    bars = 13
    gap = 16
    bw = 9
    sx = cx - ((bars - 1) * gap) // 2
    for i in range(bars):
        center_falloff = 1.0 - abs(i - bars // 2) / (bars // 2 + 1)
        if active:
            h = int(14 + (58 * amp + 14 * abs(math.sin(phase * 8.0 + i * 0.8))) * (0.45 + 0.55 * center_falloff))
        else:
            h = int(8 + 5 * abs(math.sin(i * 0.7)))
        bx = sx + i * gap
        d.rounded_rectangle([bx - bw // 2, cy - h // 2, bx + bw // 2, cy + h // 2], radius=4, fill=color)

def _draw_stamp(d, cx, cy, label, color):
    f = _font(32, bold=True, text=label)
    tw = int(d.textlength(label, font=f)) + 56
    d.rounded_rectangle([cx - tw // 2, cy - 30, cx + tw // 2, cy + 30], radius=14, fill=(14, 22, 34), outline=color, width=5)
    d.text((cx, cy), label, fill=color, font=f, anchor="mm")

def _draw_chunked_caption(d, text, word_idx, accent, fg, safe_cx, cy, max_w):
    words = (text or "").split()
    if not words:
        return
    # Show 4-word chunk centered around active word
    chunk_size = 4
    c_start = (word_idx // chunk_size) * chunk_size
    chunk = words[c_start:c_start + chunk_size]
    f = _font(54, bold=True, text=text)
    space = 18
    widths = [int(d.textlength(w, font=f)) for w in chunk]
    total_w = sum(widths) + space * max(0, len(chunk) - 1)
    # Scale down slightly if needed
    if total_w > max_w:
        f = _font(44, bold=True, text=text)
        widths = [int(d.textlength(w, font=f)) for w in chunk]
        total_w = sum(widths) + space * max(0, len(chunk) - 1)
    x = safe_cx - total_w // 2
    for i, w in enumerate(chunk):
        abs_i = c_start + i
        ww = widths[i]
        if abs_i == word_idx:
            d.rounded_rectangle([x - 12, cy - 38, x + ww + 12, cy + 38], radius=18, fill=accent)
            d.text((x + ww // 2, cy), w, fill=(10, 14, 22), font=f, anchor="mm")
        else:
            d.text((x + ww // 2, cy), w, fill=fg, font=f, anchor="mm")
        x += ww + space

def render_frame(base_bg, theme, sp, name_a, name_b, text, hook_text, is_hook, score_a, score_b, engine, stamp, amp, prog, word_idx, phase, slide_t):
    img = base_bg.copy()
    d = ImageDraw.Draw(img)

    # Safe center shifted slightly left to leave right edge clear for Shorts/Reels buttons
    safe_l, safe_r = 44, W - 128
    safe_cx = (safe_l + safe_r) // 2
    safe_w = safe_r - safe_l
    pcol = theme["a"] if sp == "a" else theme["b"]

    # Top progress bar
    d.rounded_rectangle([safe_l, 48, safe_r, 60], radius=6, fill=(38, 48, 68))
    pw = int(safe_w * max(0.02, min(1.0, prog)))
    d.rounded_rectangle([safe_l, 48, safe_l + pw, 60], radius=6, fill=pcol)

    # Live Score Bar (real visual, no template junk text)
    f_score = _font(32, bold=True, text=name_a + name_b)
    d.rounded_rectangle([safe_l, 88, safe_r, 154], radius=33, fill=theme["card"], outline=(50, 62, 85), width=2)
    d.text((safe_l + 30, 121), f"{name_a[:10]}  {score_a}", fill=theme["a"], font=f_score, anchor="lm")
    d.text((safe_r - 30, 121), f"{score_b}  {name_b[:10]}", fill=theme["b"], font=f_score, anchor="rm")
    tot = max(1, score_a + score_b)
    bar_l, bar_r = safe_cx - 120, safe_cx + 120
    d.rounded_rectangle([bar_l, 113, bar_r, 129], radius=8, fill=theme["b"])
    split_x = bar_l + int((bar_r - bar_l) * (score_a / tot if (score_a + score_b) > 0 else 0.5))
    d.rounded_rectangle([bar_l, 113, max(bar_l + 12, split_x), 129], radius=8, fill=theme["a"])

    # Hook full-impact overlay in first 2 seconds
    if is_hook and hook_text:
        fh = _font(64, bold=True, text=hook_text)
        d.rounded_rectangle([safe_l, 420, safe_r, 760], radius=40, fill=theme["card"], outline=theme["warn"], width=6)
        words = hook_text.split()
        mid = max(1, len(words) // 2)
        d.text((safe_cx, 540), " ".join(words[:mid]), fill=theme["fg"], font=fh, anchor="mm")
        d.text((safe_cx, 635), " ".join(words[mid:]), fill=theme["warn"], font=fh, anchor="mm")
    else:
        # Enlarged center speaker cards with slide-in easing
        slide_px = int((1.0 - min(1.0, slide_t * 4.5)) * 28)
        card_gap = 22
        cw = (safe_w - card_gap) // 2
        y1, y2 = 240, 860
        for key, x1, name, accent, is_left in [
            ("a", safe_l - (slide_px if sp == "a" else 0), name_a, theme["a"], True),
            ("b", safe_l + cw + card_gap + (slide_px if sp == "b" else 0), name_b, theme["b"], False),
        ]:
            active = (sp == key)
            d.rounded_rectangle([x1, y1, x1 + cw, y2], radius=38, fill=theme["card"],
                                outline=accent if active else (46, 56, 78), width=8 if active else 2)
            cx = x1 + cw // 2
            _draw_avatar(d, cx, y1 + 190, 92, accent, active, amp, is_left)
            fn = _font(38, bold=True, text=name)
            d.text((cx, y1 + 350), name[:14], fill=theme["fg"] if active else theme["muted"], font=fn, anchor="mm")
            _draw_real_waveform(d, cx, y1 + 470, accent if active else (68, 80, 102), amp, phase, active)

        # Stamp overlay (FACT CHECK / VERIFIED / ROUND WIN)
        if stamp:
            scol = theme["ok"] if "VERIFIED" in stamp.upper() or "WIN" in stamp.upper() else theme["warn"]
            _draw_stamp(d, safe_cx, 930, f"✓ {stamp}" if "VERIFIED" in stamp.upper() else stamp, scol)

    # Word-by-word bold highlighted captions (center-lower safe zone, bottom kept clear)
    d.rounded_rectangle([safe_l, 1020, safe_r, 1280], radius=36, fill=(14, 20, 34), outline=pcol, width=4)
    _draw_chunked_caption(d, text, word_idx, pcol, theme["fg"], safe_cx, 1150, safe_w - 64)

    # Zoom punch on start of each turn (1.06x -> 1.0x)
    if slide_t < 0.25:
        zf = 1.0 + 0.05 * (1.0 - slide_t / 0.25)
        nw, nh = int(W * zf), int(H * zf)
        img = img.resize((nw, nh), Image.BILINEAR).crop(((nw - W)//2, (nh - H)//2, (nw + W)//2, (nh + H)//2))
    return img

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    args = ap.parse_args()
    job_dir = Path(args.job)
    out_mp4 = job_dir / "debate_final.mp4"

    inp = json.loads((job_dir / "input.json").read_text(encoding="utf-8")) if (job_dir / "input.json").exists() else {}
    plan = json.loads((job_dir / "plan.json").read_text(encoding="utf-8")) if (job_dir / "plan.json").exists() else {}
    scenes = plan.get("scenes") or []
    sp_map = plan.get("speakers") or {}
    name_a = str(inp.get("speaker_a") or sp_map.get("a") or "Aarav").strip()
    name_b = str(inp.get("speaker_b") or sp_map.get("b") or "Priya").strip()
    hook_text = str(plan.get("hook_text") or "").strip()
    theme = THEMES.get("midnight_studio")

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
        delta = sc.get("points_delta") or {}
        turns.append({
            "sp": sp, "txt": txt, "dur": dur, "env": env,
            "engine": str(sc.get("engine") or "versus_card"),
            "stamp": str(sc.get("stamp") or "").strip(),
            "da": int(delta.get("a", 0)), "db": int(delta.get("b", 0)),
        })

    if not turns:
        print("ERROR: no scenes found", file=sys.stderr)
        sys.exit(1)

    # Concat voice audio + loudnorm
    merged_aud = job_dir / "_voice_norm.m4a"
    if tmp_wavs:
        alist = job_dir / "_alist.txt"
        alist.write_text("\n".join(f"file '{w}'" for w in tmp_wavs) + "\n", encoding="utf-8")
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alist),
            "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", str(merged_aud)
        ], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    base_bg = _make_bg(theme)
    total_frames = sum(max(1, int(round(t["dur"] * FPS))) for t in turns)

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
    ]
    if merged_aud.exists():
        cmd += ["-i", str(merged_aud), "-c:a", "copy", "-shortest"]
    cmd += [
        "-c:v", "libx264", "-preset", "veryfast",
        "-b:v", "9M", "-maxrate", "12M", "-bufsize", "16M",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)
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
            img = render_frame(base_bg, theme, t["sp"], name_a, name_b, t["txt"], hook_text, is_hook,
                               score_a, score_b, t["engine"], t["stamp"], amp, prog, widx, frame_idx / FPS, slide_t)
            proc.stdin.write(img.tobytes())
            frame_idx += 1

    proc.stdin.close()
    proc.wait()
    print("JOB RENDERED:", json.dumps({"mp4": str(out_mp4), "frames": frame_idx, "fps": FPS, "speakers": [name_a, name_b], "audio": merged_aud.exists()}))

if __name__ == "__main__":
    main()
