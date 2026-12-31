#!/usr/bin/env python3
"""Verification & Demo Renderer for Documentary Evidence Board 2.0 (120 Themes · 14 Engines)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import doc_themes  # noqa: E402
import doc_studio  # noqa: E402


DEMO_V2_SPEC = {
    "title": "Documentary 2.0 Structural Showcase",
    "category": "EXPOSED",
    "case_id": "204",
    "doc_world": "cyber_dossier",
    "handle": "@TechWadh",
    "scenes": [
        {
            "type": "split_dossier",
            "duration": 3.4,
            "caption": "2026 ke sabse bade data leak mein 14 naye structural exhibits!",
            "data": {
                "kicker": "DOCUMENTARY 2.0  //  120 THEMES",
                "headline": "ZERO TEMPLATE REPETITION",
                "subline": "14 structural layouts + varied placements",
                "points": [
                    "Full-bleed 50/50 split screens & forensic bars",
                    "Asymmetric subject dossiers & leaked chats",
                    "Cascading headline stacks & corkboard bento",
                ],
            },
        },
        {
            "type": "bar_evidence",
            "duration": 3.2,
            "caption": "Claim sirf 18% ka tha, lekin real audit mein 91% gap nikla!",
            "data": {
                "badge": "FORENSIC AUDIT DATA",
                "title": "Claimed vs Actual Numbers",
                "bars": [
                    {"label": "Claimed", "value": 18, "display": "18%"},
                    {"label": "Disclosed", "value": 42, "display": "42%"},
                    {"label": "Actual", "value": 91, "display": "91%", "highlight": True},
                ],
                "footnote": "Verified across 2026 public filings",
            },
        },
        {
            "type": "suspect_profile",
            "duration": 3.6,
            "caption": "Subject dossier mein saari key details ek glance mein dikhti hain.",
            "data": {
                "doc_tag": "ENTITY DOSSIER  //  #204",
                "initials": "AX",
                "name": "Apex Shell Corp",
                "role": "PRIMARY SHELL ENTITY",
                "meta": [
                    {"k": "REGISTERED", "v": "Jan 2025"},
                    {"k": "ACCOUNTS", "v": "18 Linked"},
                    {"k": "STATUS", "v": "Frozen"},
                ],
                "findings": [
                    {"tag": "EXHIBIT 01", "text": "Zero employees listed on payroll"},
                    {"tag": "EXHIBIT 02", "text": "Routed Rs 420 Cr in just 90 days"},
                    {"tag": "EXHIBIT 03", "text": "Directors resigned 48 hrs before raid"},
                ],
                "stamp": "FLAGGED",
            },
        },
        {
            "type": "leaked_chat",
            "duration": 3.6,
            "caption": "Intercepted chat logs ne poori kahani ek second mein clear kar di.",
            "data": {
                "header": "INTERCEPTED LOG  //  14 DEC 2026",
                "messages": [
                    {"side": "left", "sender": "ANALYST", "text": "Users are noticing the payout delay."},
                    {"side": "right", "sender": "LEAD", "text": "Hold withdrawals 10 more days."},
                    {"side": "left", "sender": "ANALYST", "text": "What about the audit report?"},
                    {"side": "right", "sender": "LEAD", "text": "Wipe the old dashboard tonight.", "smoking_gun": True},
                ],
            },
        },
        {
            "type": "evidence_grid",
            "duration": 3.4,
            "caption": "Corkboard bento grid mein chaaro major numbers ek saath!",
            "data": {
                "title": "Case #204 At A Glance",
                "exhibits": [
                    {"tag": "TOTAL LOSS", "big": "Rs 1,200 Cr", "sub": "Tracked across 18 UPI & crypto routes"},
                    {"tag": "VICTIMS", "big": "4.2 Lakh", "sub": "Retail users"},
                    {"tag": "DURATION", "big": "90 Days", "sub": "Peak run"},
                    {"tag": "VERDICT", "big": "Zero Audit", "sub": "No independent verification existed"},
                ],
            },
        },
        {
            "type": "headline_stack",
            "duration": 3.6,
            "caption": "Teen alag mahino ki headlines — kaise hype se collapse tak pahuncha!",
            "data": {
                "kicker": "PRESS TIMELINE  //  2026",
                "headlines": [
                    {"paper": "TECH DAILY  -  FEB 2026", "headline": "Viral AI App Hits 4 Lakh Downloads In 30 Days"},
                    {"paper": "FINANCE WIRE  -  MAY 2026", "headline": "Withdrawals Frozen As Users Flood Support"},
                    {"paper": "SPECIAL AUDIT  -  AUG 2026", "headline": "Forensic Probe Exposes Fake Charts & Shell Transfers"},
                ],
                "stamp": "CONFIRMED",
            },
        },
    ],
}


def test_registry_and_fixes() -> None:
    assert len(doc_themes.DOC_THEMES) == 120
    assert len(doc_themes.WORLDS) == 10
    assert len(doc_studio.DOC_RENDERERS) == 14
    huds = {t["hud_style"] for t in doc_themes.DOC_THEMES.values()}
    assert huds == {"dossier_header", "minimal_exhibit", "press_masthead", "classified_stamp"}
    placements = {t["placement"] for t in doc_themes.DOC_THEMES.values()}
    assert placements == {"centered", "left_heavy", "right_heavy", "staggered"}
    print("PASS 120 documentary themes, 4 HUD worlds, 4 placement profiles & 14 engines verified")


def main() -> None:
    test_registry_and_fixes()
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_doc_v2.mp4"
    cover_jpg = out_dir / "cover_doc_v2.jpg"

    t0 = time.time()
    info = doc_studio.render_project(DEMO_V2_SPEC, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)
    assert out_mp4.stat().st_size > 40_000
    print(f"PASS Documentary 2.0 structural demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Theme Used : {info['theme_id']} | Placement: {info['placement']} | HUD: {info['hud_style']} | Transition: {info['transition']}")


if __name__ == "__main__":
    main()
