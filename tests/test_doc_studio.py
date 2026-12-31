#!/usr/bin/env python3
"""Verification & Demo Renderer for Documentary Evidence Board 2.0 (120 Styles · 14 Engines)."""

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


DEMO_SPEC_V2 = {
    "title": "Inside The 2026 Data Leak",
    "case_id": "204",
    "doc_family": "tech_leak",
    "handle": "@TechWadh",
    "scenes": [
        {
            "type": "split_expose",
            "duration": 3.4,
            "caption": "2026 mein 120+ documentary styles ke saath har reel bilkul alag dikhegi!",
            "data": {
                "kicker": "DOCUMENTARY BOARD 2.0",
                "headline": "14 Investigative Layouts",
                "subline": "Not just color themes — real structural variety",
                "points": [
                    "120 contrast-verified styles across 6 worlds",
                    "5 placements, 5 HUDs & 5 scene transitions",
                    "Zero string overlap & crisp dark-mode highlighter",
                ],
            },
        },
        {
            "type": "suspect_dossier",
            "duration": 3.6,
            "caption": "Entity ya suspect profile dikhane ke liye split dossier card.",
            "data": {
                "header": "SUBJECT DOSSIER  //  FILE #204",
                "initials": "AX",
                "subject": "Apex Cloud App",
                "status": "UNDER AUDIT",
                "fields": [
                    {"k": "USERS IMPACTED", "v": "4.8 Lakh"},
                    {"k": "BREACH WINDOW", "v": "90 Days"},
                    {"k": "RISK LEVEL", "v": "CRITICAL"},
                ],
                "findings": [
                    "Unencrypted API keys exposed in public APK",
                    "Zero user alert sent for 60 straight days",
                    "Third-party trackers received raw phone logs",
                ],
                "stamp": "FLAGGED",
            },
        },
        {
            "type": "headline_stack",
            "duration": 3.6,
            "caption": "Vox style angled newspaper clippings ek ke baad ek stack hoti hain.",
            "data": {
                "title": "How The Story Blew Up",
                "headlines": [
                    {"outlet": "CYBER DESK", "date": "JAN 2026", "headline": "Researchers spot open database bucket"},
                    {"outlet": "TECH DAILY", "date": "FEB 2026", "headline": "4.8 lakh user records listed online"},
                    {"outlet": "CERT ALERT", "date": "MAR 2026", "headline": "Emergency advisory issued to Android users"},
                ],
            },
        },
        {
            "type": "bar_evidence",
            "duration": 3.4,
            "caption": "Forensic bar chart se 2023 se 2026 tak ka spike turant clear hota hai.",
            "data": {
                "badge": "FORENSIC DATA",
                "title": "Reported App Leaks (In Thousands)",
                "bars": [
                    {"label": "2023", "value": 18, "display": "18K"},
                    {"label": "2024", "value": 34, "display": "34K"},
                    {"label": "2025", "value": 61, "display": "61K"},
                    {"label": "2026", "value": 98, "display": "98K", "highlight": True},
                ],
                "footnote": "Source: Annual Cyber Incident Tracker",
            },
        },
        {
            "type": "leak_chat_log",
            "duration": 3.6,
            "caption": "Leaked chat transcript jisme smoking-gun message yellow highlight hota hai.",
            "data": {
                "header": "LEAKED TRANSCRIPT  //  EX-04",
                "sub": "Internal Dev Channel Logs",
                "messages": [
                    {"side": "left", "sender": "DEV-01", "time": "01:12", "text": "Our S3 bucket is still public!"},
                    {"side": "right", "sender": "LEAD", "time": "01:14", "text": "Patch it quietly after the launch."},
                    {"side": "left", "sender": "DEV-01", "time": "01:15", "text": "Should we notify affected users?"},
                    {"side": "right", "sender": "LEAD", "time": "01:16", "text": "No — keep it off public logs.", "smoking_gun": True},
                ],
            },
        },
        {
            "type": "bento_dossier",
            "duration": 3.4,
            "caption": "Aur asymmetric Bento Dossier mein saare key facts ek saath pin ho jate hain.",
            "data": {
                "title": "Case Breakdown At A Glance",
                "tiles": [
                    {"tag": "EXPOSED DATA", "big": "4.8 Lakh", "sub": "Phone & email records"},
                    {"tag": "DELAY", "big": "60 Days", "sub": "Silent cover-up"},
                    {"tag": "FINE", "big": "Rs 15 Cr", "sub": "Proposed penalty"},
                    {"tag": "PROTECTION", "big": "Revoke Access", "sub": "Check Android app permissions today"},
                ],
            },
        },
    ],
}


def test_registry_and_job() -> None:
    assert len(doc_themes.DOC_THEMES) == 120, f"Expected 120 themes, got {len(doc_themes.DOC_THEMES)}"
    assert len(doc_studio.DOC_RENDERERS) == 14
    with tempfile.TemporaryDirectory(prefix="doc_job2_") as td:
        jdir = Path(td)
        plan = {
            "job": jdir.name,
            "title_en": "Audit v2 Test",
            "case_id": "204",
            "doc_family": "scam_exposed",
            "scenes": [
                {
                    "line": "पहला सबूत सामने आ गया है।",
                    "caption_roman": "2026 ka pehla saboot saamne aa gaya hai.",
                    "caption_en": "EXHIBIT A",
                    "visual": "Evidence cutout with tight red circle",
                    "doc": {
                        "type": "evidence_cutout",
                        "data": {"source": "TEST", "headline": "2 CRORE GAP FOUND", "body": "Audit checked.", "key_figure": "2", "key_label": "COUNT", "note": "Tight circle test", "stamp": "VERIFIED"},
                    },
                },
                {
                    "line": "सावधान रहें और शेयर करें।",
                    "caption_roman": "Saavdhan rahein aur share karein.",
                    "caption_en": "CASE CLOSED",
                    "visual": "Case closed verdict dossier card",
                    "doc": {"type": "case_verdict_cta", "data": {"verdict": "Always check permissions.", "handle": "@TechWadh", "cta_sub": "Follow for updates", "keyword": "SAFE", "stamp": "CASE CLOSED"}},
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
        doc_studio.run_inforeel_job(jdir, preview=False)
        assert (jdir / "render.status").read_text().strip() == "OK"
        assert (jdir / "final.mp4").stat().st_size > 30_000
        layout = json.loads((jdir / "doc_studio_layout.json").read_text())
        assert layout["version"] == "2.0.0"
        print(f"PASS 120 styles, 14 engines, & --job v2.0 verified (theme={layout['theme_id']}, hud={layout['hud_style']})")


def main() -> None:
    test_registry_and_job()

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_doc_v2.mp4"
    cover_jpg = out_dir / "cover_doc_v2.jpg"

    t0 = time.time()
    info = doc_studio.render_project(DEMO_SPEC_V2, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)
    print(f"PASS Documentary Evidence Board 2.0 demo rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Style Used : {info['theme_id']} | Placement: {info['placement']} | HUD: {info['hud_style']} | Transition: {info['transition']}")


if __name__ == "__main__":
    main()
