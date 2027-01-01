# Dual-Voice Debate / Podcast Studio 1.0
# Supports Sarvam AI, ElevenLabs, and Edge TTS (with auto-fallback to Edge TTS)
import json, math, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from debate_themes import DEBATE_THEMES, get_debate_theme

VERSION = "1.0.0"
W, H = 720, 1280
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

def _load_font(size: int, bold: bool = False):
    candidates = [
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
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
    f_title = _load_font(34, bold=True)
    f_name = _load_font(28, bold=True)
    f_cap = _load_font(32, bold=True)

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
        # Avatar circle
        d.ellipse([cx - 58, 275, cx + 58, 391], fill=accent if is_active else theme["bg"], outline=accent, width=4)
        d.text((cx, 333), name[:1].upper(), fill=theme["bg"] if is_active else theme["fg"], font=_load_font(48, True), anchor="mm")
        d.text((cx, 440), name, fill=theme["fg"] if is_active else theme["muted"], font=f_name, anchor="mm")
        _draw_waveform(d, cx, 540, accent if is_active else theme["muted"], phase, is_active)

    # Caption Area
    d.rounded_rectangle([48, 720, W - 48, 1080], radius=24, fill=theme["card"])
    active_col = theme["speaker_a"] if active_speaker.lower() == "a" else theme["speaker_b"]
    d.rounded_rectangle([48, 720, 60, 1080], radius=6, fill=active_col)
    # Simple wrap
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

def self_test():
    c = load_controls("debate_studio")
    t = get_debate_theme(c.get("theme"))
    pa, va = resolve_speaker_voice("speaker_a", "male", c)
    pb, vb = resolve_speaker_voice("speaker_b", "female", c)
    img = render_debate_frame(t, "a", "Host", "Expert", "AI jobs ko replace nahi, upgrade karega!", "split_versus", 0.6)
    print(f"DEBATE STUDIO READY: {VERSION} themes={len(DEBATE_THEMES)} engines={len(ENGINES)} spA={pa}:{va} spB={pb}:{vb} size={img.size}")

if __name__ == "__main__":
    self_test()
