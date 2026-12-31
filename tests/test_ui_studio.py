#!/usr/bin/env python3
"""Verification test for Viral UI Studio 3.0 (120 Themes + 14 Concept Engines)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import ui_themes  # noqa: E402
import ui_studio  # noqa: E402


def test_120_themes_and_antirepeat() -> None:
    assert len(ui_themes.THEMES) >= 120, f"Expected >=120 themes, got {len(ui_themes.THEMES)}"
    assert len(ui_themes.FAMILIES) == 10
    seen: list[str] = []
    for i in range(12):
        t = ui_themes.pick_theme("coding_terminal", recent_ids=seen, seed_text=f"topic-{i}")
        assert t["id"] not in seen, "Repeated theme inside 12-theme family!"
        seen.append(t["id"])
    print(f"PASS {len(ui_themes.THEMES)} themes verified across {len(ui_themes.FAMILIES)} concept families (anti-repeat OK)")


def test_new_concept_engines() -> None:
    spec = {
        "title": "Android Termux Automation Hack",
        "concept_family": "coding_terminal",
        "handle": "@TechWadh",
        "scenes": [
            {
                "type": "kinetic_hook",
                "duration": 3.0,
                "caption": "Ab bina PC ke phone par pro reels banao!",
                "data": {"badge": "PHONE HACK", "headline": "No PC Needed Ever Again", "highlight": "PC", "subline": "100% Termux + Python Engine"},
            },
            {
                "type": "lockscreen_alerts",
                "duration": 3.2,
                "caption": "Har roz teen naye alerts — views, leads aur auto-DM!",
                "data": {
                    "date": "Thursday, 31 Dec",
                    "time": "10:15",
                    "alerts": [
                        {"app": "Termux", "time": "now", "title": "Render Complete (44s)", "body": "1080p 25FPS reel saved to Gallery"},
                        {"app": "Instagram", "time": "1m ago", "title": "210 New Comments", "body": "Keyword LINK triggered auto-reply"},
                        {"app": "Analytics", "time": "3m ago", "title": "Reach +410%", "body": "New dark terminal theme trending"},
                    ],
                },
            },
            {
                "type": "code_terminal",
                "duration": 3.4,
                "caption": "Sirf ek command chalao aur poora pipeline ready.",
                "data": {
                    "window_title": "termux — ~/TechWadh_Social21",
                    "commands": ["$ git pull origin main", "$ python build.py", "$ bash termux/update.sh", "120 themes loaded..."],
                    "result_title": "VIRAL UI STUDIO 3.0 READY",
                    "result_sub": "14 concept engines active",
                },
            },
            {
                "type": "editorial_quote",
                "duration": 3.2,
                "caption": "Same template repeat karne se retention gir jata hai.",
                "data": {"tag": "CREATOR INSIGHT", "big_stat": "120+", "quote": "Fresh themes and concept-matched visuals double average watch time.", "source": "Viral UI Studio 3.0"},
            },
            {
                "type": "step_timeline",
                "duration": 3.4,
                "caption": "Chaar simple steps mein apna channel autopilot pe lao.",
                "data": {
                    "title": "4-Step Creator Blueprint",
                    "steps": [
                        {"badge": "01", "title": "Pick Concept", "detail": "AI, Finance, Coding or Breaking News"},
                        {"badge": "02", "title": "Auto Theme Match", "detail": "Zero repetition across 120 themes"},
                        {"badge": "03", "title": "Fast Phone Render", "detail": "Under 60 seconds in 1080p"},
                        {"badge": "04", "title": "Publish & Scale", "detail": "Consistent viral output daily"},
                    ],
                },
            },
        ],
    }

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_v3_dark_concepts.mp4"
    cover_jpg = out_dir / "cover_v3.jpg"

    t0 = time.time()
    info = ui_studio.render_project(spec, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)

    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "json", str(out_mp4)],
        text=True,
    )
    codecs = {s.get("codec_name") for s in json.loads(probe).get("streams", [])}
    assert "h264" in codecs and "aac" in codecs, f"Missing codecs: {codecs}"
    assert out_mp4.stat().st_size > 40_000
    print(f"PASS Viral UI Studio 3.0 dark-concept demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Theme Used : {info['theme_id']} | Transition: {info['transition']} | Captions: {info['caption_style']}")


def main() -> None:
    test_120_themes_and_antirepeat()
    test_new_concept_engines()


if __name__ == "__main__":
    main()
