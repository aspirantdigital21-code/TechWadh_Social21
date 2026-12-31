#!/usr/bin/env python3
"""Offline demo & verification test for Viral UI Studio 2.0 (termux/ui_studio.py).

Tests:
1. Full 9-scene Apple/SaaS interactive UI demo (1080x1920 @ 25 FPS) with smooth
   slide-fade transitions, drifting bokeh, progress HUD, chat_demo, comparison_split.
2. Full InfoReel --job pipeline test with synthetic per-scene TTS WAV files.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import ui_studio  # noqa: E402


DEMO_SPEC = {
    "title": "Gemini x YouTube Automation",
    "handle": "@TechWadh",
    "scenes": [
        {
            "type": "hero_metrics",
            "duration": 3.8,
            "caption": "Ab Gemini tumhara poora YouTube channel chala sakta hai!",
            "data": {
                "left_badge": "Gemini AI",
                "right_badge": "YouTube",
                "title": "Channel Growth",
                "badge": "LIVE SYNC",
                "metrics": [
                    {"label": "Monthly Views", "start": 35.0, "end": 47.1, "prefix": "", "suffix": "K", "delta": "+34.6%"},
                    {"label": "Est. Revenue", "start": 731, "end": 999, "prefix": "$", "suffix": "", "delta": "+36.7%"},
                ],
            },
        },
        {
            "type": "comparison_split",
            "duration": 3.8,
            "caption": "Roz 4 ghante manual kaam karne ki zaroorat ab khatam.",
            "data": {
                "title": "Manual vs AI Automation",
                "bad_badge": "BEFORE • MANUAL",
                "bad_items": ["4+ hours scripting & editing daily", "Missed uploads & low reach", "Guessing titles & thumbnails"],
                "good_badge": "AFTER • GEMINI STUDIO",
                "good_items": ["Full reel ready in 3 minutes", "Auto-scheduled at peak hours", "Data-backed viral hooks & SEO"],
            },
        },
        {
            "type": "app_search",
            "duration": 4.0,
            "caption": "Step 1: Cloud Console mein YouTube Data API enable karo.",
            "data": {
                "window_title": "console.cloud.google.com",
                "sidebar": ["Dashboard", "APIs & Tools", "Credentials", "Analytics"],
                "query": "YouTube Data API v3",
                "result_tag": "OFFICIAL API",
                "result_title": "YouTube Data API v3",
                "result_sub": "Manage videos, analytics & uploads",
                "btn_before": "ENABLE",
                "btn_after": "✓ Enabled",
                "toast": "YouTube Data API Enabled!",
            },
        },
        {
            "type": "form_create",
            "duration": 3.8,
            "caption": "Step 2: Apna naya Automation Workspace create karo.",
            "data": {
                "step": "STEP 2",
                "title": "Create New Project",
                "subtitle": "Connect your creator workspace",
                "fields": [
                    {"label": "Project Name", "value": "YT-Auto-Studio"},
                    {"label": "Channel Handle", "value": "@TechWadh"},
                ],
                "btn_before": "Create Project",
                "btn_after": "✓ Created",
                "toast": "Workspace Created!",
            },
        },
        {
            "type": "connect_modal",
            "duration": 3.8,
            "caption": "Step 3: Sirf zaroori channel permissions allow kar do.",
            "data": {
                "title": "Connect & Grant Access",
                "subtitle": "Choose what Gemini can automate",
                "items": [
                    "Read channel analytics & CTR",
                    "Draft viral titles & descriptions",
                    "Schedule weekly video uploads",
                    "Auto-reply to top comments",
                ],
                "btn_before": "Allow Access",
                "btn_after": "✓ Connected",
                "toast": "Channel Connected Securely!",
            },
        },
        {
            "type": "prompt_copy",
            "duration": 4.0,
            "caption": "Step 4: Ye ready-made prompt copy karke Gemini mein paste karo.",
            "data": {
                "card_title": "Automation Prompt",
                "prompt_lines": [
                    "1. Audit last 10 videos CTR & watch time",
                    "2. Write 3 viral hooks + title options",
                    "3. Schedule upload at peak viewer slot",
                ],
                "chat_title": "Gemini Agent",
                "paste_text": "Run YouTube Automation Workflow...",
            },
        },
        {
            "type": "chat_demo",
            "duration": 4.0,
            "caption": "Gemini seconds mein poora weekly content plan bana deta hai.",
            "data": {
                "window_title": "Gemini AI Assistant",
                "user_prompt": "Audit my last 5 videos & create this week's viral plan",
                "ai_badge": "AI STRATEGY",
                "ai_title": "Weekly Growth Blueprint",
                "ai_points": [
                    "Hook #1: Show live metrics in first 2 seconds",
                    "Best slot: Thu & Sun at 7:30 PM IST",
                    "Projected CTR boost: +42% with clean UI cards",
                ],
                "btn_label": "Apply Weekly Plan",
            },
        },
        {
            "type": "feature_cards",
            "duration": 3.8,
            "caption": "Bas! Har hafte scripts, SEO aur uploads auto-pilot pe.",
            "data": {
                "title": "Weekly Auto-Pilot",
                "cards": [
                    {"tag": "MON", "title": "Viral Script & Hook", "sub": "Trending topic research", "status": "Done", "color": "blue"},
                    {"tag": "WED", "title": "Thumbnail + SEO Tags", "sub": "High-CTR title variants", "status": "Done", "color": "purple"},
                    {"tag": "FRI", "title": "Auto Schedule & Post", "sub": "Peak audience time slot", "status": "Active", "color": "green"},
                    {"tag": "SUN", "title": "Analytics Report", "sub": "Retention & growth tips", "status": "Ready", "color": "amber"},
                ],
            },
        },
        {
            "type": "viral_cta",
            "duration": 4.0,
            "caption": "Poora setup guide chahiye? Follow karo aur comment karo YOUTUBE!",
            "data": {
                "initials": "TW",
                "handle": "@TechWadh",
                "bio": "Daily AI & Automation Reels",
                "cta_title": "Get Full Setup Guide in DM",
                "cta_sub": "Comment the keyword below:",
                "keyword": "YOUTUBE",
                "toast": "Setup Link Sent to DM!",
            },
        },
    ],
}


def test_job_mode() -> None:
    """Verifies InfoReel --job mode with synthetic per-scene WAV audio."""
    with tempfile.TemporaryDirectory(prefix="uistudio_job_") as td:
        jdir = Path(td)
        plan = {
            "job": jdir.name,
            "title_en": "AI Workflow Test",
            "scenes": [
                {
                    "line": "अब एआई आपका पूरा चैनल चला सकता है।",
                    "caption_roman": "Ab AI aapka poora channel chala sakta hai!",
                    "caption_en": "AI AUTOMATION",
                    "visual": "Hero metrics dashboard with growth curve",
                    "ui": {"type": "hero_metrics", "data": DEMO_SPEC["scenes"][0]["data"]},
                },
                {
                    "line": "फॉलो करें और कमेंट करें यूट्यूब।",
                    "caption_roman": "Follow karo aur comment karo YOUTUBE!",
                    "caption_en": "FOLLOW NOW",
                    "visual": "Viral follow and comment CTA card",
                    "ui": {"type": "viral_cta", "data": DEMO_SPEC["scenes"][-1]["data"]},
                },
            ],
        }
        (jdir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        (jdir / "brand.snapshot.json").write_text(json.dumps({"handle": "@TechWadh"}), encoding="utf-8")
        for i in (1, 2):
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2.2", str(jdir / f"s0{i}.wav")],
                check=True,
            )
        ui_studio.run_inforeel_job(jdir, preview=False)
        assert (jdir / "render.status").read_text().strip() == "OK"
        assert (jdir / "final.mp4").stat().st_size > 30_000
        assert (jdir / "cover.jpg").is_file()
        assert (jdir / "ui_studio_layout.json").is_file()
        print("PASS InfoReel --job mode (TTS sync + audio mix + cover + audit)")


def main() -> None:
    test_job_mode()
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_viral_ui_v2.mp4"
    cover_jpg = out_dir / "cover_v2.jpg"

    t0 = time.time()
    info = ui_studio.render_project(DEMO_SPEC, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)

    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-of", "json", str(out_mp4)],
        text=True,
    )
    streams = json.loads(probe).get("streams", [])
    assert any(s.get("codec_name") == "h264" for s in streams), f"Missing h264 stream: {streams}"
    assert any(s.get("codec_name") == "aac" for s in streams), f"Missing aac stream: {streams}"
    assert out_mp4.stat().st_size > 50_000, "Output MP4 unexpectedly small"

    print(f"PASS Viral UI Studio 2.0 demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Cover JPG  : {cover_jpg}")
    print(f"Details    : {json.dumps(info)}")


if __name__ == "__main__":
    main()
