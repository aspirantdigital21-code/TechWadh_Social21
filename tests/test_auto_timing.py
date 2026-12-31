#!/usr/bin/env python3
"""Regression: AUTO timing with reel_start=null must not TypeError; audio-only timeline works."""
import json
import struct
import subprocess
import sys
import tempfile
import wave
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

def write_silent_wav(path, duration=2.5, rate=24000):
    n = int(rate * duration)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * n)

def make_job(tmp, n_scenes=6, ref_start=None):
    job = Path(tmp)
    scenes = []
    for i in range(n_scenes):
        line = "यह एक परीक्षण पंक्ति है नंबर " + str(i + 1)
        if i == 2:
            line = "सीसीटीवी फुटेज में साफ दिख रहा है पूरा वाकया"
        scenes.append({
            "line": line,
            "caption_en": "TEST " + str(i + 1),
            "visual": "test visual scene " + str(i + 1) + " detailed enough",
            "search_query": "test query",
            "icon": "newspaper",
            "subject": "", "subject_type": "", "type": "event", "brand": "", "logos": [], "label": "TEST"
        })
        write_silent_wav(job / f"s{i+1:02}.wav", 2.0 + i * 0.15)
    plan = {
        "job": job.name, "title_en": "TEST REEL", "category": "TEST", "mood": "calm",
        "scenes": scenes, "reference_anchor": 3,
        "social": {"youtube": {"title": "t", "description": "d" * 60, "hashtags": "#a", "tags": "t", "first_comment": "c"}}
    }
    (job / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    # Approved reference with null reel_start (AUTO)
    ref = {
        "approved": True,
        "selected_duration": 5.0,
        "reel_start": ref_start,
        "timing_mode": "narration" if ref_start is None else "manual",
        "orientation": "landscape",
        "layout": {
            "ai_panel": {"x": 0, "y": 70, "width": 1080, "height": 600, "aspect_ratio": 1.8},
            "ref_panel": {"x": 0, "y": 670, "width": 1080, "height": 680},
            "caption_panel": {"x": 40, "y": 1500, "width": 1000, "height": 270},
        },
    }
    (job / "reference.json").write_text(json.dumps(ref), encoding="utf-8")
    # Minimal processed clip so load_reference_video accepts
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-f", "lavfi", "-i", "color=c=red:s=1080x680:d=5:r=25",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(job / "ref_processed.mp4")
    ], check=True, capture_output=True)
    return job

def test_audio_only_with_null_reel_start():
    from render import write_timeline, ref_window
    with tempfile.TemporaryDirectory() as tmp:
        job = make_job(tmp, ref_start=None)
        write_timeline(job, audio_only=True)
        data = json.loads((job / "timeline.json").read_text())
        check("audio_only no error", "error" not in data, str(data)[:200])
        check("audio_only scenes", len(data.get("scenes", [])) >= 5)
        check("audio_only total > 0", float(data.get("total") or 0) > 5)
        check("audio_only ref null", data.get("ref_start") is None and data.get("audio_only") is True)

def test_float_none_would_have_failed():
    """Document the old bug: float(None) TypeError."""
    try:
        float(None)
        check("float(None) raises", False)
    except TypeError:
        check("float(None) raises", True)

def test_ref_window_null_require():
    from render import ref_window
    meta = {"selected_duration": 5.0, "reel_start": None}
    a, b = ref_window(meta, 20.0, require_placement=False)
    check("ref_window null optional", a is None and b is None)
    try:
        ref_window(meta, 20.0, require_placement=True)
        check("ref_window null required raises", False)
    except ValueError:
        check("ref_window null required raises", True)

def test_full_timeline_after_placement():
    from render import write_timeline
    with tempfile.TemporaryDirectory() as tmp:
        job = make_job(tmp, ref_start=4.0)
        write_timeline(job, audio_only=False)
        data = json.loads((job / "timeline.json").read_text())
        check("full timeline no error", "error" not in data, str(data)[:200])
        check("full timeline has ref window", data.get("ref_start") is not None and data.get("ref_end") is not None)
        # Mid-scene overlap should produce dual slots
        dual = [s for s in data["scenes"] if s.get("ref") and s.get("normal")]
        check("mid-scene dual slots possible", bool(dual), str(data))

def test_html_video_detection():
    from fetch import extract_videos
    html = """
    <html><head>
    <meta property="og:video" content="https://cdn.example.com/clip.mp4"/>
    <script type="application/ld+json">
    {"@type":"VideoObject","contentUrl":"https://cdn.example.com/ld.mp4","embedUrl":"https://youtube.com/embed/abc"}
    </script>
    </head><body>
    <video src="https://cdn.example.com/v.webm"></video>
    <source src="/relative/clip.mp4" type="video/mp4"/>
    <iframe src="https://www.youtube.com/embed/xyz"></iframe>
    <a href="https://publisher.example.com/story" title="Read more original">x</a>
    </body></html>
    """
    vids = extract_videos(html, "https://news.example.com/article")
    kinds = {v["kind"] for v in vids}
    urls = [v["url"] for v in vids]
    check("og:video found", any("clip.mp4" in u for u in urls), str(urls))
    check("jsonld found", any("ld.mp4" in u for u in urls))
    check("iframe found", any("youtube" in u for u in urls))
    check("relative resolved", any(u.startswith("https://news.example.com/") and u.endswith(".mp4") for u in urls), str(urls))
    check("kinds present", "og_video" in kinds or "jsonld_content" in kinds, str(kinds))

def test_hindi_anchor_scoring_logic():
    result=subprocess.run(["node",str(ROOT/"tests/test_reference.js"),"--anchor"],capture_output=True,text=True)
    check("actual JS Hindi anchor scoring",result.returncode==0,result.stdout+result.stderr)

if __name__ == "__main__":
    test_float_none_would_have_failed()
    test_ref_window_null_require()
    test_audio_only_with_null_reel_start()
    test_full_timeline_after_placement()
    test_html_video_detection()
    test_hindi_anchor_scoring_logic()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
