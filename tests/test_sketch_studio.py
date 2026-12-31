#!/usr/bin/env python3
"""Verification & Demo Renderer for Minimal Sketch / Chalkboard Studio 1.0."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import sketch_themes  # noqa: E402
import sketch_studio  # noqa: E402


DEMO_SPEC = {
    "title": "The 1-Person AI Leverage Blueprint",
    "sketch_world": "obsidian_chalk",
    "handle": "@TechWadh",
    "scenes": [
        {
            "type": "sketch_hook",
            "duration": 3.2,
            "caption": "2027 mein hard work nahi, smart leverage jeetega!",
            "data": {
                "kicker": "DAN KOE STYLE  //  120 THEMES",
                "headline": "Build Systems Not Excuses",
                "highlight": "Systems",
                "subline": "14 stroke-by-stroke chalkboard & notebook engines",
            },
        },
        {
            "type": "stickman_journey",
            "duration": 3.4,
            "caption": "Time bechne ke trap se nikal kar automated system banao.",
            "data": {
                "title": "Escape The Time-For-Money Trap",
                "left_label": "STUCK",
                "left_sub": "8 hrs daily grind",
                "bridge_label": "AI SYSTEM",
                "right_label": "FREEDOM",
                "right_sub": "10X scalable output",
                "takeaway_tag": "CORE PRINCIPLE",
                "takeaway": "One repeatable workflow beats 100 random bursts of motivation.",
            },
        },
        {
            "type": "flywheel_loop",
            "duration": 3.4,
            "caption": "Teen steps ka compounding flywheel jo har hafte grow hota hai.",
            "data": {
                "title": "The 3-Step Creator Flywheel",
                "nodes": [
                    {"title": "1. LEARN", "sub": "Master 1 real AI skill"},
                    {"title": "2. BUILD", "sub": "Automate your delivery"},
                    {"title": "3. SHARE", "sub": "Publish visual breakdowns"},
                ],
                "center": "COMPOUND",
            },
        },
        {
            "type": "iceberg_depth",
            "duration": 3.4,
            "caption": "Log sirf 10% viral result dekhte hain, 90% system neeche hota hai.",
            "data": {
                "title": "The Creator Iceberg",
                "tip": "1M Views Reel",
                "hidden_layers": [
                    "1. Sharp 2-second hook psychology",
                    "2. Clean stroke-by-stroke visual clarity",
                    "3. 90 days of zero-excuse consistency",
                ],
            },
        },
        {
            "type": "quadrant_matrix",
            "duration": 3.4,
            "caption": "Busy work chhodo aur high-leverage scale zone par focus karo.",
            "data": {
                "title": "Where Real Growth Happens",
                "y_axis": "HIGH IMPACT",
                "x_axis": "HIGH LEVERAGE",
                "tl": "Manual Grind",
                "tr": "AI SCALE ZONE",
                "bl": "Scrolling Feeds",
                "br": "Low-Value Tasks",
            },
        },
        {
            "type": "growth_curve",
            "duration": 3.4,
            "caption": "Pehle 60 din flat lagte hain, par 90th day par curve explode hota hai!",
            "data": {
                "title": "Why 90% Quit Too Early",
                "y_label": "AUDIENCE & INCOME",
                "x_label": "90 DAYS CONSISTENCY",
                "dip_label": "Most quit at Day 30",
                "peak_label": "EXPONENTIAL JUMP!",
            },
        },
        {
            "type": "sketch_cta",
            "duration": 3.4,
            "caption": "Full blueprint chahiye toh comment mein SYSTEM likho!",
            "data": {
                "tag": "SAVE THIS FRAMEWORK",
                "takeaway": "Stop consuming 100 tips. Master 1 visual system and ship daily.",
                "cta_sub": "Comment this keyword for the free guide:",
                "keyword": "SYSTEM",
                "handle": "@TechWadh",
                "bio": "Daily Minimal Sketch & AI Explainers",
            },
        },
    ],
}


def test_registry_and_job() -> None:
    assert len(sketch_themes.SKETCH_THEMES) == 120
    assert len(sketch_themes.WORLDS) == 10
    assert len(sketch_studio.SKETCH_RENDERERS) == 14
    huds = {t["hud_style"] for t in sketch_themes.SKETCH_THEMES.values()}
    assert huds == {"sketch_minimal", "notebook_header", "chalk_tally", "blueprint_spec"}
    print("PASS 120 sketch themes, 10 board worlds, 4 HUD styles & 14 engines verified")

    with tempfile.TemporaryDirectory(prefix="sketch_job_") as td:
        jdir = Path(td)
        plan = {
            "job": jdir.name,
            "title_en": "Sketch Test",
            "sketch_world": "dot_notebook",
            "scenes": [
                {
                    "line": "पहला नियम समझो।",
                    "caption_roman": "Pehla rule samjho — 10X focus!",
                    "caption_en": "RULE 01",
                    "visual": "Minimal chalk thesis with circled focus",
                    "sketch": {"type": "sketch_hook", "data": DEMO_SPEC["scenes"][0]["data"]},
                },
                {
                    "line": "इसे सेव करो।",
                    "caption_roman": "Ise save karo aur follow karo!",
                    "caption_en": "SAVE NOW",
                    "visual": "Double framed sketch CTA",
                    "sketch": {"type": "sketch_cta", "data": DEMO_SPEC["scenes"][-1]["data"]},
                },
            ],
        }
        (jdir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        (jdir / "brand.snapshot.json").write_text(json.dumps({"handle": "@TechWadh"}), encoding="utf-8")
        for i in (1, 2):
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2.0", str(jdir / f"s0{i}.wav")],
                check=True,
            )
        sketch_studio.run_inforeel_job(jdir, preview=False)
        assert (jdir / "render.status").read_text().strip() == "OK"
        assert (jdir / "final.mp4").stat().st_size > 30_000
        assert (jdir / "cover.jpg").is_file()
        assert (jdir / "sketch_studio_layout.json").is_file()
        print("PASS Sketch --job mode (TTS sync + chalk SFX + cover + audit)")


def main() -> None:
    test_registry_and_job()
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_sketch_studio.mp4"
    cover_jpg = out_dir / "cover_sketch.jpg"

    t0 = time.time()
    info = sketch_studio.render_project(DEMO_SPEC, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)
    assert out_mp4.stat().st_size > 40_000
    print(f"PASS Minimal Sketch Studio 1.0 demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Theme Used : {info['theme_id']} | Texture: {info['texture']} | HUD: {info['hud_style']} | Transition: {info['transition']}")


if __name__ == "__main__":
    main()
