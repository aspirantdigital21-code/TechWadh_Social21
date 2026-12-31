#!/usr/bin/env python3
"""Integration-style tests: moving pattern ref clip, orientations, caption split, muted audio."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "termux"))

passed = failed = 0

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}  {detail}")

def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *args], check=True, capture_output=True, text=True, timeout=90)

def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, check=True, timeout=30,
    ).stdout
    return json.loads(out)

def test_moving_pattern_process():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job = Path(td)
        src = job / "move.mp4"
        # Moving test pattern (not solid color) for continuity/blur checks
        ff("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=25:d=10","-f","lavfi","-i","sine=frequency=3000:duration=10",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src))
        for blur in (True, False):
            cfg = {"input": str(src), "start_time": 1, "end_time": 8, "blur": blur, "crop": [5, 5, 90, 90]}
            r = process(job, cfg)
            check(f"moving pattern blur={blur}", r["status"] == "OK" and Path(r["processed_path"]).exists())
            info = probe(r["processed_path"])
            streams = info.get("streams") or []
            has_audio = any(s.get("codec_type") == "audio" for s in streams)
            check(f"ref audio muted blur={blur}", not has_audio)
            dur = float((info.get("format") or {}).get("duration") or 0)
            check(f"duration ~7s blur={blur}", 6.5 < dur < 7.5, str(dur))

def test_orientations_probe():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job = Path(td)
        for label, w, h in [("landscape", 1280, 720), ("portrait", 720, 1280), ("square", 800, 800)]:
            src = job / f"{label}.mp4"
            ff("-f", "lavfi", "-i", f"testsrc2=s={w}x{h}:r=25:d=5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(src))
            r = process(job, {"input": str(src), "start_time": 0, "end_time": 4, "blur": True, "crop": [0, 0, 100, 100]})
            check(f"orient {label}", r.get("orientation") == label, str(r.get("orientation")))
            check(f"preview {label}", Path(r["preview_video"]).exists())

def test_ass_boundary_short_interval():
    from render import _split_ass_line_at_ref, stamp
    # Very short boundary interval
    line = f"Dialogue: 0,{stamp(0.0)},{stamp(3.0)},KaraokeSub,,0,0,0,,नमस्ते दुनिया"
    parts = _split_ass_line_at_ref(line, 1.4, 1.55)
    check("short interval split count", len(parts) >= 2, str(parts))
    styles = [p.split(",")[3] for p in parts if p.startswith("Dialogue:")]
    check("short interval has Ref style", "KaraokeSubRef" in styles, str(styles))

def test_clip_longer_than_reel():
    from render import ref_window
    try:
        ref_window({"selected_duration": 25.0, "reel_start": 0}, 20.0)
        check("clip>reel raises", False)
    except ValueError as e:
        check("clip>reel raises", "chhoti" in str(e).lower() or "lambi" in str(e).lower() or "Clip" in str(e))

def test_manual_out_of_range():
    from render import ref_window
    try:
        ref_window({"selected_duration": 10.0, "reel_start": 15.0}, 20.0)
        # 15+10=25 > 20 — should raise rather than silently shift
        check("manual OOR raises rather than shifts", False)
    except ValueError:
        check("manual OOR raises rather than shifts", True)

if __name__ == "__main__":
    test_moving_pattern_process()
    test_orientations_probe()
    test_ass_boundary_short_interval()
    test_clip_longer_than_reel()
    test_manual_out_of_range()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
