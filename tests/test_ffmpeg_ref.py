#!/usr/bin/env python3
"""FFmpeg-based executable tests: continuous ref overlay, blur, orientations."""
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

def run_ff(args):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", *args], check=True, capture_output=True, text=True, timeout=60)

def make_clip(path, w, h, dur=6, color="blue"):
    run_ff(["-f", "lavfi", "-i", f"color=c={color}:s={w}x{h}:d={dur}:r=25",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])

def test_process_orientations():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job = Path(td)
        for label, w, h in [("landscape", 1280, 720), ("portrait", 720, 1280), ("square", 720, 720)]:
            src = job / f"src_{label}.mp4"
            make_clip(src, w, h, 8)
            cfg = {"input": str(src), "start_time": 1, "end_time": 6, "panel_scale": 1, "blur": True, "crop": [0, 0, 100, 100]}
            try:
                result = process(job, cfg)
                check(f"process {label} status", result.get("status") == "OK", str(result)[:120])
                check(f"process {label} orient", result.get("orientation") == label, str(result.get("orientation")))
                check(f"process {label} preview", Path(result["preview_video"]).exists())
                check(f"process {label} duration", 4.5 < result["selected_duration"] < 5.5, str(result.get("selected_duration")))
            except Exception as e:
                check(f"process {label} status", False, str(e)[:200])

def test_blur_toggle():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job = Path(td)
        src = job / "src.mp4"
        make_clip(src, 1280, 720, 5)
        for blur in (True, False):
            cfg = {"input": str(src), "start_time": 0, "end_time": 4, "blur": blur, "crop": [0, 0, 100, 100]}
            r = process(job, cfg)
            check(f"blur={blur}", r.get("blur") is blur and r.get("status") == "OK")

def test_invalid_crop():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job = Path(td)
        src = job / "src.mp4"
        make_clip(src, 640, 360, 3)
        try:
            process(job, {"input": str(src), "crop": [90, 90, 50, 50]})
            check("invalid crop rejected", False)
        except Exception:
            check("invalid crop rejected", True)

def test_fit_fill():
    from ref_video import process
    with tempfile.TemporaryDirectory() as td:
        job=Path(td);src=job/"portrait.mp4"
        make_clip(src,360,640,2,"red")
        pixels={}
        for mode in ("fit","fill"):
            meta=process(job,dict(input=str(src),start_time=0,end_time=1,blur=False,fit_mode=mode))
            # Edge pixel: FIT is letterboxed, FILL shows red footage.
            pixels[mode]=subprocess.check_output(["ffmpeg","-v","error","-i",meta["processed_path"],"-frames:v","1","-vf","crop=2:2:0:100","-pix_fmt","rgb24","-f","rawvideo","-"])
        check("actual FIT letterbox and FILL cover",pixels["fit"][0]<80 and pixels["fill"][0]>180)

if __name__ == "__main__":
    test_process_orientations()
    test_blur_toggle()
    test_invalid_crop()
    test_fit_fill()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
