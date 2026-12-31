#!/usr/bin/env python3
"""Verification & Demo Renderer for Documentary Evidence Board 1.0."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "termux"))
import doc_studio  # noqa: E402


DEMO_SPEC = {
    "title": "The Fake AI App Scam Exposed",
    "case_id": "409",
    "doc_theme": "kraft_paper",
    "handle": "@TechWadh",
    "scenes": [
        {
            "type": "evidence_cutout",
            "duration": 3.6,
            "caption": "Ek fake AI app ne sirf 90 din mein Rs 1,200 crore kaise loot liye?",
            "data": {
                "source": "SPECIAL INVESTIGATION  |  EXHIBIT A",
                "headline": "RS 1,200 CRORE AI APP SCAM",
                "body": "Over 4.2 lakh users signed up for a fake AI trading bot before withdrawals suddenly froze.",
                "key_figure": "Rs 1,200 Cr",
                "key_label": "ESTIMATED USER LOSS",
                "note": "Red flags were visible in the app permissions from day one.",
                "stamp": "EXPOSED",
            },
        },
        {
            "type": "redaction_reveal",
            "duration": 3.8,
            "caption": "Leaked internal files se teen chaukane wale raaz bahar aaye.",
            "data": {
                "doc_code": "DECLASSIFIED  //  AUDIT #409",
                "title": "What The App Hid From Users",
                "redacted_lines": [
                    {"label": "EXHIBIT 01", "secret": "Zero real AI model — trades were fake charts"},
                    {"label": "EXHIBIT 02", "secret": "Hidden 34% exit fee buried in fine print"},
                    {"label": "EXHIBIT 03", "secret": "Founders shifted servers 48 hrs before shutdown"},
                ],
                "stamp": "DECLASSIFIED",
            },
        },
        {
            "type": "connection_web",
            "duration": 3.8,
            "caption": "Viral ads se lekar shell agencies tak — poora jaal aise bicha tha.",
            "data": {
                "title": "Connecting The Evidence",
                "nodes": [
                    {"tag": "BAIT", "title": "Fake AI Ads", "detail": "Promised 2% daily passive income", "link": "FUNNELED TO"},
                    {"tag": "COVER", "title": "Shell Gateways", "detail": "UPI & crypto routed via 18 accounts", "link": "PAID OUT TO"},
                    {"tag": "REALITY", "title": "App Vanished", "detail": "Play Store delisted, support dead", "link": ""},
                ],
            },
        },
        {
            "type": "money_trail",
            "duration": 3.6,
            "caption": "Follow the money — aapka paisa actually kahan gaya?",
            "data": {
                "badge": "FINANCIAL FORENSICS",
                "title": "Where Every Rupee Went",
                "total_label": "TOTAL INFLOW TRACKED",
                "total_value": "Rs 1,200 Cr",
                "hops": [
                    {"stage": "01  DEPOSITS", "actor": "4.2 Lakh Retail Users", "amount": "100% Inflow"},
                    {"stage": "02  PROMOTERS", "actor": "Paid Influencer Ads", "amount": "22% Spent"},
                    {"stage": "03  OFFSHORE", "actor": "Unlinked Crypto Wallets", "amount": "78% Siphoned"},
                ],
            },
        },
        {
            "type": "verdict_split",
            "duration": 3.8,
            "caption": "Unke claims aur asli proof mein zameen aasman ka farq tha.",
            "data": {
                "title": "Claim vs Reality Check",
                "claim_badge": "WHAT ADS CLAIMED",
                "claim": "100% SEBI-safe AI algorithm with guaranteed daily bank payouts.",
                "claim_stamp": "FALSE",
                "proof_badge": "WHAT AUDIT PROVED",
                "proof_points": [
                    "No SEBI registration existed anywhere",
                    "Charts were pre-recorded dummy animations",
                    "Early payouts came only from new deposits",
                ],
            },
        },
        {
            "type": "case_verdict_cta",
            "duration": 3.6,
            "caption": "Guaranteed AI returns hamesha red flag hote hain — comment karo SAFE!",
            "data": {
                "verdict": "Any app promising guaranteed daily AI profits is a scam. Always check official registry.",
                "handle": "@TechWadh",
                "cta_sub": "Follow for weekly tech & scam investigations",
                "keyword": "SAFE",
                "stamp": "CASE CLOSED",
            },
        },
    ],
}


def test_job_mode() -> None:
    with tempfile.TemporaryDirectory(prefix="doc_job_") as td:
        jdir = Path(td)
        plan = {
            "job": jdir.name,
            "title_en": "Audit Test",
            "case_id": "101",
            "doc_theme": "dark_warroom",
            "scenes": [
                {
                    "line": "पहला सबूत सामने आ गया है।",
                    "caption_roman": "Pehla saboot saamne aa gaya hai.",
                    "caption_en": "EXHIBIT A",
                    "visual": "Pinned newspaper cutout with yellow highlighter",
                    "doc": {"type": "evidence_cutout", "data": DEMO_SPEC["scenes"][0]["data"]},
                },
                {
                    "line": "सावधान रहें और शेयर करें।",
                    "caption_roman": "Saavdhan rahein aur share karein.",
                    "caption_en": "CASE CLOSED",
                    "visual": "Case closed verdict dossier card",
                    "doc": {"type": "case_verdict_cta", "data": DEMO_SPEC["scenes"][-1]["data"]},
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
        assert (jdir / "cover.jpg").is_file()
        assert (jdir / "doc_studio_layout.json").is_file()
        print("PASS Documentary --job mode (TTS sync + SFX mix + cover + audit)")


def main() -> None:
    assert len(doc_studio.DOC_THEMES) == 6
    assert len(doc_studio.DOC_RENDERERS) == 8
    test_job_mode()

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/sdcard/Movies/NewsReel/ui_studio_demo")
    if not out_dir.parent.exists():
        out_dir = ROOT / "ui_studio_demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "demo_doc_studio.mp4"
    cover_jpg = out_dir / "cover_doc.jpg"

    t0 = time.time()
    info = doc_studio.render_project(DEMO_SPEC, out_mp4, cover_jpg=cover_jpg, preview="--preview" in sys.argv)
    elapsed = round(time.time() - t0, 2)
    print(f"PASS Documentary Evidence Board 1.0 rendered in {elapsed}s")
    print(f"Output MP4 : {out_mp4}")
    print(f"Cover JPG  : {cover_jpg}")
    print(f"Details    : {json.dumps(info)}")


if __name__ == "__main__":
    main()
