#!/usr/bin/env python3
"""Offline demo & verification test for Viral UI Studio (termux/ui_studio.py).

Renders a complete 7-scene Apple/SaaS-style interactive UI explainer reel
(1080x1920 @ 25 FPS) directly on Termux/Linux so you can visually inspect the
quality before full AutoJs6 integration.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import ui_studio  # noqa: E402


DEMO_SPEC = {
    "title": "Gemini x YouTube Automation",
    "scenes": [
        {
            "type": "hero_metrics",
            "duration": 4.2,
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
            "type": "app_search",
            "duration": 4.4,
            "caption": "Step 1: Cloud Console mein jaakar YouTube API enable karo.",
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
            "duration": 4.2,
            "caption": "Step 2: Apna naya Automation Project create karo.",
            "data": {
                "step": "STEP 2",
                "title": "Create New Project",
                "subtitle": "Connect your creator workspace",
                "fields": [
                    {"label": "Project Name", "value": "YT-Auto-Studio"},
                    {"label": "Channel Handle", "value": "@TechWadhSocial"},
                ],
                "btn_before": "Create Project",
                "btn_after": "✓ Created",
                "toast": "Workspace Created!",
            },
        },
        {
            "type": "connect_modal",
            "duration": 4.2,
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
            "duration": 4.5,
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
            "type": "feature_cards",
            "duration": 4.2,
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
            "duration": 4.3,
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


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_viral_ui.mp4"
    cover_jpg = out_dir / "cover.jpg"

    t0 = time.time()
    info = ui_studio.render_project(DEMO_SPEC, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)

    # Verify with ffprobe
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-of", "json", str(out_mp4)],
        text=True,
    )
    streams = json.loads(probe).get("streams", [])
    assert any(s.get("codec_name") == "h264" for s in streams), f"Missing h264 stream: {streams}"
    assert any(s.get("codec_name") == "aac" for s in streams), f"Missing aac stream: {streams}"
    assert out_mp4.stat().st_size > 50_000, "Output MP4 unexpectedly small"

    print(f"PASS Viral UI Studio demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Cover JPG  : {cover_jpg}")
    print(f"Details    : {json.dumps(info)}")


if __name__ == "__main__":
    main()
