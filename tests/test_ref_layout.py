#!/usr/bin/env python3
"""Executable tests for InfoReel 4.3 reference layout, caption boundaries, text-card math."""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "termux"))

passed = 0
failed = 0

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}  {detail}")

def test_option_b_layout():
    from ref_video import compute_option_b_layout
    for label, w, h in [("landscape", 1920, 1080), ("portrait", 1080, 1920), ("square", 1080, 1080)]:
        lay = compute_option_b_layout(w, h, 1.0)
        check(f"layout orient {label}", lay["orientation"] == label)
        check(f"layout ai+ref+safe {label}",
              lay["ai_panel"]["height"] + lay["ref_panel"]["height"] + 70 + 150 + 270 <= 1920 + 5)
        check(f"layout ai min height {label}", lay["ai_panel"]["height"] >= 480 - 2)

def test_ref_window():
    from render import ref_window
    meta = {"selected_duration": 20.0, "reel_start": 7.0}
    a, b = ref_window(meta, 39.7)
    check("ref window continuous", abs(b - a - 20.0) < 0.01 and abs(a - 7.0) < 0.01)
    try:
        ref_window({"selected_duration": 50.0, "reel_start": 0}, 30.0)
        check("ref longer than reel raises", False, "should raise")
    except ValueError:
        check("ref longer than reel raises", True)

def test_ass_split():
    from render import _split_ass_line_at_ref, stamp
    line = f"Dialogue: 0,{stamp(1.0)},{stamp(5.0)},KaraokeSub,,0,0,0,,hello"
    parts = _split_ass_line_at_ref(line, 2.0, 4.0)
    check("ass split count", len(parts) == 3, str(parts))
    styles = [p.split(",")[3] for p in parts]
    check("ass split styles", styles == ["KaraokeSub", "KaraokeSubRef", "KaraokeSub"], str(styles))
    outside = _split_ass_line_at_ref(line, 6.0, 8.0)
    check("ass outside unchanged", len(outside) == 1 and "KaraokeSub," in outside[0])

def test_text_card_math():
    script = """const vm=require('vm'),fs=require('fs');let x={};vm.createContext(x);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),x);console.log(JSON.stringify([[1080,1920],[1080,600],[1080,480],[540,960]].map(([w,h])=>x.cardMetrics(w,h))));"""
    metrics=json.loads(subprocess.check_output(["node","-e",script,str(ROOT/"src/pipeline.js")],text=True))
    for (W,H),m in zip([(1080,1920),(1080,600),(1080,480),(540,960)],metrics):
        check(f"textcard width {W}x{H}",m["textWidth"]<=W-2*m["margin"]+1)
        check(f"textcard font {W}x{H}",22<=m["fontSize"]<=92)

def test_timeline_partial_scene():
    from render import scene_windows
    scenes=scene_windows([0,4,9,14],[4,5,5,6],7,19.96)
    check("partial mid-scene has both slots",any(x["ref"] and x["normal"] for x in scenes))
    check("pre-ref scene normal only",scenes[0]["normal"] and not scenes[0]["ref"])
    check("one-frame normal remainder",scenes[-1]["ref"] and scenes[-1]["normal"] and scenes[-1]["ref_last"]==149)

def test_download_blocked_pattern():
    # Unit: private URL should not be treated as supported without network
    from ref_video import download_reference
    with tempfile.TemporaryDirectory() as td:
        try:
            download_reference(Path(td),{"url":"https://example.com/private/drm/video"})
            check("blocked URL rejected",False)
        except ValueError: check("blocked URL rejected",True)

if __name__ == "__main__":
    test_option_b_layout()
    test_ref_window()
    test_ass_split()
    test_text_card_math()
    test_timeline_partial_scene()
    test_download_blocked_pattern()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
