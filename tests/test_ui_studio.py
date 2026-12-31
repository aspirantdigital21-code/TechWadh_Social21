#!/usr/bin/env python3
"""Verification test for Viral UI Studio 4.0 (21 Structural Engines + 120 Themes)."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import ui_themes  # noqa: E402
import ui_studio  # noqa: E402


def test_registry() -> None:
    assert len(ui_themes.THEMES) == 120
    assert len(ui_studio.SCENE_RENDERERS) == 21
    huds = {t["hud_style"] for t in ui_themes.THEMES.values()}
    assert huds == {"saas_bar", "minimal_none", "editorial_masthead", "cyber_telemetry"}
    print(f"PASS {len(ui_themes.THEMES)} themes, 4 HUD worlds, {len(ui_studio.SCENE_RENDERERS)} structural engines verified")


def test_7_new_structural_engines() -> None:
    spec = {
        "title": "Why Structural Variety Wins",
        "category": "TECH",
        "concept_family": "startup_brand",
        "handle": "@TechWadh",
        "scenes": [
            {
                "type": "split_headline",
                "duration": 3.2,
                "caption": "Ab har reel ek naye layout mein dikhegi, zero template feel!",
                "data": {
                    "kicker": "VIRAL UI STUDIO 4.0",
                    "headline": "Break The Box Template",
                    "subline": "21 completely different visual structures",
                    "points": [
                        "Full-bleed split screens & Bento grids",
                        "Live animated charts, gauges & node flows",
                        "Authentic DM threads & swipeable card decks",
                    ],
                },
            },
            {
                "type": "bento_grid",
                "duration": 3.2,
                "caption": "Apple keynote jaisa asymmetric Bento Grid sirf 1 tap mein.",
                "data": {
                    "title": "Engine Upgrade v4.0",
                    "tiles": [
                        {"kicker": "ENGINES", "big": "21 Layouts", "sub": "From Bento to Node Flows"},
                        {"kicker": "THEMES", "big": "120+", "sub": "Auto anti-repeat"},
                        {"kicker": "HUD WORLDS", "big": "4 Styles", "sub": "No repeated bars"},
                        {"kicker": "SPEED", "big": "Under 60s", "sub": "1080p directly on Android"},
                    ],
                },
            },
            {
                "type": "bar_chart",
                "duration": 3.2,
                "caption": "Data dikhana ho toh rising bar chart se instant trust banta hai.",
                "data": {
                    "badge": "RETENTION DATA",
                    "title": "Average Watch Time Boost",
                    "bars": [
                        {"label": "Static Slide", "value": 28, "display": "28%"},
                        {"label": "Same Card", "value": 52, "display": "52%"},
                        {"label": "Multi-Layout", "value": 91, "display": "91%", "winner": True},
                    ],
                    "footnote": "Varied visual rhythm keeps viewers hooked",
                },
            },
            {
                "type": "radial_gauge",
                "duration": 3.2,
                "caption": "Score ya impact dikhane ke liye animated radial ring gauge.",
                "data": {
                    "title": "Viewer Retention Score",
                    "subtitle": "Measured across 20+ tech explainers",
                    "percent": 92,
                    "unit_label": "COMPLETION RATE",
                    "stats": [
                        {"label": "Render Speed", "value": "55 sec"},
                        {"label": "Visual Variety", "value": "21 Modes"},
                    ],
                },
            },
            {
                "type": "node_flow",
                "duration": 3.4,
                "caption": "Complex AI system ya money flow ko glowing node diagram se samjhao.",
                "data": {
                    "title": "Automated Reel Architecture",
                    "nodes": [
                        {"tag": "STEP 1", "title": "Drop Any Topic", "sub": "Tech, Finance, AI or News"},
                        {"tag": "STEP 2", "title": "1-Call AI Director", "sub": "Picks non-repeating engines"},
                        {"tag": "STEP 3", "title": "Termux Render", "sub": "Voice + SFX + 1080p MP4"},
                        {"tag": "STEP 4", "title": "Viral Post Ready", "sub": "Cover + captions included"},
                    ],
                },
            },
            {
                "type": "dm_thread",
                "duration": 3.4,
                "caption": "Real WhatsApp ya Instagram DM chat style storytelling ke liye.",
                "data": {
                    "contact": "TechWadh AI",
                    "status": "Active now",
                    "messages": [
                        {"side": "left", "text": "Bhai ye animations After Effects mein banaye?"},
                        {"side": "right", "text": "Nahi bhai, seedha Android phone par!"},
                        {"side": "left", "text": "Har video alag style mein kaise aa raha hai?"},
                        {"side": "right", "text": "21 structural engines + 120 themes auto-rotate hote hain."},
                    ],
                },
            },
            {
                "type": "swipe_stack",
                "duration": 3.8,
                "caption": "Aur 3 tips ya myths ke liye swiping card deck animation!",
                "data": {
                    "title": "3 Rules For Viral Reels",
                    "cards": [
                        {"tag": "RULE 01", "headline": "Break The Pattern", "detail": "Never show the same centered card twice in a row."},
                        {"tag": "RULE 02", "headline": "Show Real Data", "detail": "Use rising bars, gauges and diagrams to hold attention."},
                        {"tag": "RULE 03", "headline": "Keep It Under 55s", "detail": "Tight pacing doubles replay rate on Shorts & Reels."},
                    ],
                },
            },
        ],
    }

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_v4_structural.mp4"
    cover_jpg = out_dir / "cover_v4.jpg"

    t0 = time.time()
    info = ui_studio.render_project(spec, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)

    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "json", str(out_mp4)],
        text=True,
    )
    codecs = {s.get("codec_name") for s in json.loads(probe).get("streams", [])}
    assert "h264" in codecs and "aac" in codecs
    assert out_mp4.stat().st_size > 40_000
    print(f"PASS Viral UI Studio 4.0 structural demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Theme Used : {info['theme_id']} | HUD: {info['hud_style']} | Transition: {info['transition']}")


if __name__ == "__main__":
    test_registry()
    test_7_new_structural_engines()
