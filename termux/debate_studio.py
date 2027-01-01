# Dual-Voice Debate / Podcast Studio 1.0
# Step 2: Turn-by-turn TTS (Sarvam / ElevenLabs / Edge fallback) + Silence Stitching + FFmpeg 720x1280 -> 1080x1920 MP4
import asyncio, base64, json, math, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from debate_themes import DEBATE_THEMES, get_debate_theme

VERSION = "1.0.0"
W, H = 720, 1280
FPS = 12
CONTROLS_PATH = Path("/sdcard/Movies/NewsReel/assets/mode_controls.json")

DEFAULT_VOICES = {
    "sarvam":     {"male": "shubh", "female": "priya"},
    "elevenlabs": {"male": "adam",  "female": "rachel"},
    "edge":       {"male": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural"},
}

ENGINES = [
    "split_versus", "rebuttal_card", "quote_clash", "stat_showdown",
    "verdict_poll", "hot_take", "fact_check", "counter_point",
    "timeline_clash", "summary_takeaway"
]

def load_controls(mode_key: str = "debate_studio") -> dict:
    try:
        if CONTROLS_PATH.exists():
            data = json.loads(CONTROLS_PATH.read_text(encoding="utf-8") or "{}")
            return data.get(mode_key) or {}
    except Exception:
        pass
    return {}

def resolve_speaker_voice(slot: str, gender: str = "male", controls: dict | None = None) -> tuple[str, str]:
    c = controls or load_controls("debate_studio")
    sp = c.get(slot) or {}
    global_prov = (c.get("voice_provider") or "auto").lower()
    prov = (sp.get("provider") or global_prov or "auto").lower()
    voice = sp.get("voice") or "auto"

    if prov == "auto":
        if os.environ.get("SARVAM_API_KEY"):
            prov = "sarvam"
        elif os.environ.get("ELEVENLABS_API_KEY"):
            prov = "elevenlabs"
        else:
            prov = "edge"

    if voice == "auto":
        voice = DEFAULT_VOICES.get(prov, DEFAULT_VOICES["edge"]).get(gender, "hi-IN-MadhurNeural")
    return prov, voice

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
        "/system/fonts/Roboto-Medium.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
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

def _draw_waveform(d: ImageDraw.ImageDraw, cx: int, y: int, color: str, phase: float, active: bool):
    bars = 14
    bw, gap = 8, 6
    total_w = bars * bw + (bars - 1) * gap
    x0 = cx - total_w // 2
    for i in range(bars):
        amp = (0.35 + 0.65 * abs(math.sin(phase * 4.5 + i * 0.7))) if active else 0.14
        bh = int(12 + 54 * amp)
        bx = x0 + i * (bw + gap)
        d.rounded_rectangle([bx, y - bh // 2, bx + bw, y + bh // 2], radius=4, fill=color)

def render_debate_frame(theme: dict, active_speaker: str, speaker_a_name: str, speaker_b_name: str,
                        caption: str, engine: str = "split_versus", phase: float = 0.0) -> Image.Image:
    img = Image.new("RGB", (W, H), theme["bg"])
    d = ImageDraw.Draw(img)
    f_title = _load_font(34, bold=True, text=engine)
    f_name = _load_font(28, bold=True, text=speaker_a_name + " " + speaker_b_name)
    f_cap = _load_font(32, bold=True, text=caption)

    # Top Header
    d.rounded_rectangle([40, 60, W - 40, 130], radius=18, fill=theme["card"])
    d.text((W // 2, 95), f"DEBATE · {engine.replace('_', ' ').upper()}", fill=theme["muted"], font=f_title, anchor="mm")

    # Speaker A & Speaker B Cards
    cards = [
        ("a", [48, 220, W // 2 - 18, 640], speaker_a_name, theme["speaker_a"]),
        ("b", [W // 2 + 18, 220, W - 48, 640], speaker_b_name, theme["speaker_b"]),
    ]
    for key, box, name, accent in cards:
        is_active = (active_speaker.lower() == key)
        outline = accent if is_active else theme["card"]
        width = 6 if is_active else 2
        d.rounded_rectangle(box, radius=28, fill=theme["card"], outline=outline, width=width)
        cx = (box[0] + box[2]) // 2
        d.ellipse([cx - 58, 275, cx + 58, 391], fill=accent if is_active else theme["bg"], outline=accent, width=4)
        d.text((cx, 333), name[:1].upper(), fill=theme["bg"] if is_active else theme["fg"], font=_load_font(48, True, text=name[:1]), anchor="mm")
        d.text((cx, 440), name, fill=theme["fg"] if is_active else theme["muted"], font=f_name, anchor="mm")
        _draw_waveform(d, cx, 540, accent if is_active else theme["muted"], phase, is_active)

    # Caption Area
    d.rounded_rectangle([48, 720, W - 48, 1080], radius=24, fill=theme["card"])
    active_col = theme["speaker_a"] if active_speaker.lower() == "a" else theme["speaker_b"]
    d.rounded_rectangle([48, 720, 60, 1080], radius=6, fill=active_col)
    words, lines, cur = caption.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if len(test) > 26 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    y_txt = 900 - (len(lines) - 1) * 24
    for ln in lines[:6]:
        d.text((W // 2 + 6, y_txt), ln, fill=theme["fg"], font=f_cap, anchor="mm")
        y_txt += 48

    return img

# ---------- TTS Providers with Auto-Fallback to Edge ----------
def _tts_sarvam(text: str, voice: str, out_wav: Path) -> bool:
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        return False
    url = "https://api.sarvam.ai/text-to-speech"
    payload = json.dumps({
        "inputs": [text],
        "target_language_code": "hi-IN",
        "speaker": voice,
        "model": "bulbul:v2",
    }).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload,
        headers={"Content-Type": "application/json", "api-subscription-key": api_key},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        audios = data.get("audios") or []
        if not audios:
            return False
        out_wav.write_bytes(base64.b64decode(audios[0]))
        return out_wav.exists() and out_wav.stat().st_size > 200

def _tts_edge(text: str, voice: str, out_mp3: Path) -> bool:
    import time, edge_tts
    for attempt in range(3):
        try:
            async def _run():
                await edge_tts.Communicate(text=text, voice=voice).save(str(out_mp3))
            asyncio.run(_run())
            if out_mp3.exists() and out_mp3.stat().st_size > 200:
                return True
        except Exception:
            time.sleep(0.8 * (attempt + 1))
    return False

def _to_wav_24k(src: Path, dst: Path) -> bool:
    cmd = ["ffmpeg", "-y", "-i", str(src), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(dst)]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0 and dst.exists()

def synthesize_turn(text: str, provider: str, voice: str, gender: str, out_wav: Path) -> str:
    tmp_raw = out_wav.with_suffix(".raw.mp3")
    if provider == "sarvam":
        try:
            if _tts_sarvam(text, voice, out_wav):
                norm = out_wav.with_suffix(".norm.wav")
                if _to_wav_24k(out_wav, norm):
                    norm.replace(out_wav)
                return f"sarvam:{voice}"
        except Exception:
            pass
    # Fallback to Edge TTS
    edge_voice = voice if provider == "edge" else DEFAULT_VOICES["edge"].get(gender, "hi-IN-MadhurNeural")
    if _tts_edge(text, edge_voice, tmp_raw) and _to_wav_24k(tmp_raw, out_wav):
        tmp_raw.unlink(missing_ok=True)
        return f"edge:{edge_voice}"
    # Final silent fallback (keeps pipeline alive offline)
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "2.0", str(out_wav)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return "silence:2.0s"

def get_audio_duration(path: Path) -> float:
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(path)]
    try:
        out = subprocess.check_output(cmd, text=True).strip()
        return max(0.8, float(out))
    except Exception:
        return 2.0

def render_debate_video(turns: list[dict], out_mp4: Path, theme_id: str | None = None,
                        speaker_a_name: str = "Aarav", speaker_b_name: str = "Priya") -> dict:
    """
    turns = [{"speaker": "a"|"b", "text": "...", "engine": "split_versus"}, ...]
    """
    c = load_controls("debate_studio")
    theme = get_debate_theme(theme_id or c.get("theme"))
    pa, va = resolve_speaker_voice("speaker_a", "male", c)
    pb, vb = resolve_speaker_voice("speaker_b", "female", c)

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        silence_wav = tdir / "gap.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "0.25", str(silence_wav)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

        concat_list = tdir / "audio_list.txt"
        audio_lines, turn_meta = [], []
        used_providers = []

        for idx, tr in enumerate(turns):
            sp = tr.get("speaker", "a").lower()
            prov, voice, gender = (pa, va, "male") if sp == "a" else (pb, vb, "female")
            twav = tdir / f"turn_{idx:02d}.wav"
            used = synthesize_turn(tr["text"], prov, voice, gender, twav)
            used_providers.append(used)
            dur = get_audio_duration(twav)
            turn_meta.append((sp, tr["text"], tr.get("engine", ENGINES[idx % len(ENGINES)]), dur))
            audio_lines.append(f"file '{twav}'")
            if idx < len(turns) - 1:
                audio_lines.append(f"file '{silence_wav}'")

        concat_list.write_text("\n".join(audio_lines), encoding="utf-8")
        master_wav = tdir / "master.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(master_wav)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

        # Render frames synced to exact turn durations
        frame_idx = 0
        for sp, txt, eng, dur in turn_meta:
            n_frames = max(1, int(round(dur * FPS)))
            for f in range(n_frames):
                img = render_debate_frame(theme, sp, speaker_a_name, speaker_b_name, txt, eng, phase=frame_idx / FPS)
                img.save(tdir / f"f_{frame_idx:05d}.png")
                frame_idx += 1
            # Add 0.25s idle gap frames
            for _ in range(int(round(0.25 * FPS))):
                img = render_debate_frame(theme, sp, speaker_a_name, speaker_b_name, txt, eng, phase=0.0)
                img.save(tdir / f"f_{frame_idx:05d}.png")
                frame_idx += 1

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y", "-framerate", str(FPS),
            "-i", str(tdir / "f_%05d.png"),
            "-i", str(master_wav),
            "-vf", "scale=1080:1920:flags=lanczos",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest",
            str(out_mp4)
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return {
            "mp4": str(out_mp4),
            "frames": frame_idx,
            "turns": len(turns),
            "providers": used_providers,
        }

def self_test():
    c = load_controls("debate_studio")
    t = get_debate_theme(c.get("theme"))
    pa, va = resolve_speaker_voice("speaker_a", "male", c)
    pb, vb = resolve_speaker_voice("speaker_b", "female", c)
    img = render_debate_frame(t, "a", "Host", "Expert", "AI jobs ko replace nahi, upgrade karega!", "split_versus", 0.6)
    print(f"DEBATE STUDIO READY: {VERSION} themes={len(DEBATE_THEMES)} engines={len(ENGINES)} spA={pa}:{va} spB={pb}:{vb} size={img.size}")

if __name__ == "__main__":
    if "--demo" in sys.argv:
        demo_turns = [
            {"speaker": "a", "text": "Kya AI 2027 mein software engineers ki jobs khatam kar dega?", "engine": "split_versus"},
            {"speaker": "b", "text": "Nahi! AI coding fast karega, par architecture aur judgment insaan hi karenge.", "engine": "rebuttal_card"},
        ]
        res = render_debate_video(demo_turns, Path("/sdcard/Movies/NewsReel/debate_demo.mp4"))
        print("DEMO RENDERED:", res)
    elif "--job" in sys.argv:
        idx = sys.argv.index("--job")
        job_dir = Path(sys.argv[idx + 1])
        turns = []
        for i in range(1, 30):
            tfile = job_dir / f"s{i:02d}.tts.txt"
            if tfile.exists():
                turns.append({
                    "speaker": "a" if i % 2 == 1 else "b",
                    "text": tfile.read_text(encoding="utf-8").strip(),
                    "engine": ENGINES[(i - 1) % len(ENGINES)],
                })
        if not turns:
            print("ERR: no sXX.tts.txt turns found in", job_dir)
            sys.exit(1)
        res = render_debate_video(turns, job_dir / "debate_final.mp4")
        print("JOB RENDERED:", json.dumps(res))
    else:
        self_test()
