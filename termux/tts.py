"""NewsReel 3.8 Studio Pro Voice Engine:
- Sarvam AI (Bulbul v3 / v4-flash — built for Indian Hindi speech)
- ElevenLabs API (multilingual v2 / flash)
- Microsoft Edge Neural TTS (Madhur / Swara — free & unlimited)
- Broadened auto-fallback: ANY network timeout, 4xx/5xx, or runtime error in
  Sarvam AI / ElevenLabs automatically falls back to Edge TTS so reels never stall.
"""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

CFG_PATH = Path("/sdcard/Movies/NewsReel/assets/voice.json")
DEFAULT_CFG = {
    "engine": "sarvam",  # "sarvam", "elevenlabs", "edge", or "native"
    "voice_speed": 1.12, # Unified speed multiplier (0.75 to 1.45) for ALL engines
    "sarvam_key": "",
    "sarvam_model": "bulbul:v3",
    "sarvam_speaker": "shubh",
    "sarvam_pace": 1.12,
    "elevenlabs_key": "",
    "elevenlabs_voice": "pNInz6obpgDQGcFmaJgB",
    "elevenlabs_model": "eleven_multilingual_v2",
    "edge_voice": "hi-IN-MadhurNeural",
    "edge_rate": "+12%",
}


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    if CFG_PATH.exists():
        try:
            loaded = json.loads(CFG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    return cfg


def write_status(status_file, msg):
    tmp = status_file.with_suffix(".tmp")
    tmp.write_text(msg, encoding="utf-8")
    os.replace(tmp, status_file)


def get_speed(cfg):
    try:
        sp = float(cfg.get("voice_speed") or cfg.get("sarvam_pace") or 1.12)
    except Exception:
        sp = 1.12
    return max(0.75, min(1.45, sp))


def run_sarvam(text, out_mp3, cfg):
    key = (cfg.get("sarvam_key") or "").strip()
    if not key:
        raise RuntimeError("Missing Sarvam AI API key")

    model = (cfg.get("sarvam_model") or DEFAULT_CFG["sarvam_model"]).strip()
    speaker = (cfg.get("sarvam_speaker") or DEFAULT_CFG["sarvam_speaker"]).strip()
    pace = round(get_speed(cfg), 2)

    url = "https://api.sarvam.ai/text-to-speech"
    payload = json.dumps({
        "text": text[:2400],
        "target_language_code": "en-IN" if cfg.get("narration_language")=="english" else "hi-IN",
        "model": model,
        "speaker": speaker,
        "pace": pace,
        "speech_sample_rate": 24000,
        "output_audio_codec": "mp3",
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "api-subscription-key": key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            audios = data.get("audios") or []
            if not audios:
                raise RuntimeError("Empty audio list from Sarvam AI")
            audio = base64.b64decode(audios[0])
            if len(audio) < 1000:
                raise RuntimeError("Empty audio bytes from Sarvam AI")
            tmp = out_mp3.with_suffix(".mp3.tmp")
            tmp.write_bytes(audio)
            os.replace(tmp, out_mp3)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Sarvam HTTP {e.code}: {body[:200]}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Sarvam network error: {e.reason}")


def run_elevenlabs(text, out_mp3, cfg):
    key = (cfg.get("elevenlabs_key") or "").strip()
    if not key:
        raise RuntimeError("Missing ElevenLabs API key")

    voice_id = (cfg.get("elevenlabs_voice") or DEFAULT_CFG["elevenlabs_voice"]).strip()
    model_id = (cfg.get("elevenlabs_model") or DEFAULT_CFG["elevenlabs_model"]).strip()
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.45,
            "similarity_boost": 0.78,
            "style": 0.15,
            "use_speaker_boost": True,
            "speed": round(max(0.7, min(1.2, get_speed(cfg))), 2),
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            audio = resp.read()
            if len(audio) < 1000:
                raise RuntimeError("Empty audio from ElevenLabs")
            tmp = out_mp3.with_suffix(".mp3.tmp")
            tmp.write_bytes(audio)
            os.replace(tmp, out_mp3)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {body[:200]}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"ElevenLabs network error: {e.reason}")


def edge_words(text_file, out_mp3, voice, rate, tmp):
    import asyncio
    import edge_tts
    words = []

    async def go():
        talk = edge_tts.Communicate(text_file.read_text(encoding="utf-8"), voice, rate=rate, boundary="WordBoundary")
        with tmp.open("wb") as media:
            async for chunk in talk.stream():
                if chunk["type"] == "audio":
                    media.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 1e7
                    words.append([start, start + chunk["duration"] / 1e7])

    asyncio.run(asyncio.wait_for(go(), 40))
    out_mp3.with_suffix(".words.json").write_text(json.dumps(words), encoding="utf-8")


def run_edge(text_file, out_mp3, cfg):
    voice = (cfg.get("edge_voice") or "hi-IN-MadhurNeural").strip()
    sp = get_speed(cfg)
    pct = int(round((sp - 1.0) * 100))
    rate = f"+{pct}%" if pct >= 0 else f"{pct}%"
    tmp = out_mp3.with_suffix(".mp3.tmp")
    try:
        edge_words(text_file, out_mp3, voice, rate, tmp)
    except Exception:  # old edge-tts: use the command line, captions use estimated timing
        subprocess.run(
            [
                "edge-tts",
                "--voice", voice,
                f"--rate={rate}",
                "--file", str(text_file),
                "--write-media", str(tmp),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=45,
        )
    if not tmp.exists() or tmp.stat().st_size < 1000:
        raise RuntimeError("Empty audio from Edge TTS")
    os.replace(tmp, out_mp3)


def main():
    if len(sys.argv) < 4:
        print("Usage: tts.py <text_file> <out_mp3> <status_file>", file=sys.stderr)
        sys.exit(2)

    text_file = Path(sys.argv[1])
    out_mp3 = Path(sys.argv[2])
    status_file = Path(sys.argv[3])
    out_mp3.with_suffix(".words.json").unlink(missing_ok=True)
    global CFG_PATH
    snap = text_file.parent / "voice.snapshot.json"
    if snap.exists(): CFG_PATH = snap
    cfg = load_cfg()
    engine = (cfg.get("engine") or "edge").strip().lower()
    text = text_file.read_text(encoding="utf-8").strip()

    try:
        if engine == "sarvam":
            try:
                try:
                    run_sarvam(text, out_mp3, cfg)
                except Exception:
                    time.sleep(3)
                    run_sarvam(text, out_mp3, cfg)
                write_status(status_file, "OK:sarvam")
                return
            except Exception as e:
                # Broadened fallback: network timeout, 4xx/5xx, key/quota, or any API error
                write_status(status_file.with_suffix(".err"), str(e)[:300])
                run_edge(text_file, out_mp3, cfg)
                write_status(status_file, "OK:edge_fallback_sarvam")
                return

        if engine == "elevenlabs":
            try:
                run_elevenlabs(text, out_mp3, cfg)
                write_status(status_file, "OK:elevenlabs")
                return
            except Exception as e:
                # Broadened fallback: network timeout, 4xx/5xx, key/quota, or any API error
                sys.stderr.write(f"[ElevenLabs fallback -> Edge] {e}\n")
                run_edge(text_file, out_mp3, cfg)
                write_status(status_file, "OK:edge_fallback_elevenlabs")
                return

        run_edge(text_file, out_mp3, cfg)
        write_status(status_file, "OK:edge")
    except Exception as err:
        write_status(status_file, "ERROR " + str(err)[:400])
        sys.exit(1)


if __name__ == "__main__":
    main()
