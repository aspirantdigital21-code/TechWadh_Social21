#!/usr/bin/env python3
"""120 Contrast-Verified Documentary Styles & Structural Placements (v2.0).

6 Concept Families x 4 Curated Palettes x 5 Structural Placement/HUD/Transition Variants = 120 styles.
Every style varies not just colors, but:
  - Board texture (graph_paper, cork_grid, dossier_lines, dot_press, scanlines)
  - Structural placement (center_pinned, left_ledger, right_offset, top_split, tilted_collage)
  - Top HUD style (file_header, classified_bar, newsroom_ticker, minimal_exhibit, timecode_rec)
  - Subtitle style (ink_box, yellow_marker, news_lower_third, floating_clean)
  - Scene transition (paper_slide_left, dossier_flip_up, zoom_focus, crossfade, hard_cut)
"""

from __future__ import annotations

import hashlib
from typing import Any

_BASE_FAMILIES: dict[str, list[dict[str, Any]]] = {
    "scam_exposed": [
        {
            "slug": "kraft_red", "mode": "light",
            "bg": (240, 232, 214), "grid": (205, 192, 168, 115), "vig": (42, 30, 18, 95),
            "paper": (255, 252, 245), "paper_sub": (245, 239, 226), "border": (196, 182, 158),
            "ink": (22, 19, 16), "muted": (96, 86, 74), "light_ink": (146, 136, 122),
            "accent": (214, 34, 34), "accent_soft": (254, 226, 226),
            "hl": (253, 224, 71), "good": (21, 128, 61), "good_soft": (220, 252, 231),
            "string": (214, 34, 34), "pin": (220, 38, 38),
        },
        {
            "slug": "alert_obsidian", "mode": "dark",
            "bg": (18, 16, 20), "grid": (239, 68, 68, 24), "vig": (0, 0, 0, 150),
            "paper": (30, 27, 34), "paper_sub": (40, 36, 46), "border": (82, 68, 84),
            "ink": (252, 248, 248), "muted": (186, 174, 184), "light_ink": (130, 118, 128),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (239, 68, 68), "pin": (248, 113, 113),
        },
        {
            "slug": "amber_warning", "mode": "light",
            "bg": (249, 242, 226), "grid": (217, 198, 158, 105), "vig": (62, 42, 14, 90),
            "paper": (255, 253, 248), "paper_sub": (247, 240, 224), "border": (216, 196, 154),
            "ink": (28, 22, 14), "muted": (110, 92, 68), "light_ink": (158, 140, 114),
            "accent": (217, 119, 6), "accent_soft": (254, 243, 199),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (217, 119, 6), "pin": (220, 38, 38),
        },
        {
            "slug": "crimson_file", "mode": "dark",
            "bg": (26, 14, 18), "grid": (248, 113, 113, 24), "vig": (0, 0, 0, 150),
            "paper": (42, 24, 30), "paper_sub": (54, 32, 40), "border": (96, 54, 66),
            "ink": (255, 246, 246), "muted": (212, 174, 180), "light_ink": (156, 120, 128),
            "accent": (251, 146, 60), "accent_soft": (124, 45, 18),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (248, 113, 113), "pin": (251, 146, 60),
        },
    ],
    "crime_noir": [
        {
            "slug": "warroom_slate", "mode": "dark",
            "bg": (20, 22, 28), "grid": (255, 255, 255, 20), "vig": (0, 0, 0, 145),
            "paper": (32, 36, 46), "paper_sub": (42, 47, 60), "border": (74, 82, 102),
            "ink": (248, 247, 242), "muted": (176, 182, 196), "light_ink": (122, 128, 144),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (239, 68, 68), "pin": (248, 113, 113),
        },
        {
            "slug": "midnight_evidence", "mode": "dark",
            "bg": (12, 14, 18), "grid": (148, 163, 184, 22), "vig": (0, 0, 0, 160),
            "paper": (24, 26, 34), "paper_sub": (34, 37, 48), "border": (66, 72, 92),
            "ink": (250, 250, 252), "muted": (168, 174, 190), "light_ink": (116, 122, 138),
            "accent": (239, 68, 68), "accent_soft": (127, 29, 29),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (239, 68, 68), "pin": (239, 68, 68),
        },
        {
            "slug": "police_folder", "mode": "light",
            "bg": (232, 234, 238), "grid": (148, 163, 184, 65), "vig": (15, 23, 42, 85),
            "paper": (252, 252, 254), "paper_sub": (238, 241, 246), "border": (192, 200, 214),
            "ink": (15, 23, 42), "muted": (82, 92, 110), "light_ink": (138, 148, 166),
            "accent": (185, 28, 28), "accent_soft": (254, 226, 226),
            "hl": (253, 224, 71), "good": (21, 128, 61), "good_soft": (220, 252, 231),
            "string": (185, 28, 28), "pin": (185, 28, 28),
        },
        {
            "slug": "smoke_amber", "mode": "dark",
            "bg": (22, 20, 18), "grid": (245, 158, 11, 22), "vig": (0, 0, 0, 150),
            "paper": (36, 33, 30), "paper_sub": (48, 44, 40), "border": (86, 78, 68),
            "ink": (252, 248, 242), "muted": (196, 186, 172), "light_ink": (142, 132, 118),
            "accent": (245, 158, 11), "accent_soft": (120, 53, 15),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (245, 158, 11), "pin": (239, 68, 68),
        },
    ],
    "finance_audit": [
        {
            "slug": "ledger_green", "mode": "light",
            "bg": (236, 242, 236), "grid": (166, 192, 174, 95), "vig": (18, 42, 28, 80),
            "paper": (254, 255, 253), "paper_sub": (241, 248, 243), "border": (190, 214, 198),
            "ink": (14, 30, 22), "muted": (76, 102, 88), "light_ink": (130, 156, 142),
            "accent": (5, 150, 105), "accent_soft": (209, 250, 229),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (220, 38, 38), "pin": (220, 38, 38),
        },
        {
            "slug": "vault_emerald", "mode": "dark",
            "bg": (10, 22, 20), "grid": (52, 211, 153, 22), "vig": (0, 0, 0, 145),
            "paper": (18, 36, 32), "paper_sub": (26, 48, 42), "border": (48, 86, 76),
            "ink": (240, 253, 248), "muted": (154, 196, 184), "light_ink": (102, 144, 132),
            "accent": (52, 211, 153), "accent_soft": (6, 78, 59),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (251, 191, 36), "pin": (251, 191, 36),
        },
        {
            "slug": "wallstreet_navy", "mode": "dark",
            "bg": (12, 18, 32), "grid": (96, 165, 250, 22), "vig": (0, 0, 0, 145),
            "paper": (22, 32, 54), "paper_sub": (30, 44, 72), "border": (56, 78, 118),
            "ink": (246, 250, 255), "muted": (156, 178, 212), "light_ink": (104, 126, 162),
            "accent": (251, 191, 36), "accent_soft": (120, 53, 15),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (96, 165, 250), "pin": (251, 191, 36),
        },
        {
            "slug": "audit_ivory", "mode": "light",
            "bg": (246, 243, 235), "grid": (196, 188, 172, 95), "vig": (36, 32, 24, 75),
            "paper": (255, 255, 252), "paper_sub": (245, 242, 234), "border": (208, 200, 184),
            "ink": (24, 24, 28), "muted": (96, 94, 88), "light_ink": (148, 144, 138),
            "accent": (29, 78, 216), "accent_soft": (219, 234, 254),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (29, 78, 216), "pin": (220, 38, 38),
        },
    ],
    "tech_leak": [
        {
            "slug": "cyber_dossier", "mode": "dark",
            "bg": (12, 18, 26), "grid": (56, 189, 248, 22), "vig": (0, 0, 0, 140),
            "paper": (20, 30, 44), "paper_sub": (28, 41, 58), "border": (56, 82, 112),
            "ink": (240, 249, 255), "muted": (148, 182, 208), "light_ink": (98, 132, 158),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (245, 158, 11), "pin": (245, 158, 11),
        },
        {
            "slug": "silicon_paper", "mode": "light",
            "bg": (238, 244, 252), "grid": (147, 197, 253, 75), "vig": (15, 23, 42, 70),
            "paper": (255, 255, 255), "paper_sub": (242, 247, 255), "border": (198, 216, 240),
            "ink": (15, 23, 42), "muted": (80, 98, 124), "light_ink": (136, 154, 180),
            "accent": (79, 70, 229), "accent_soft": (224, 231, 255),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (79, 70, 229), "pin": (220, 38, 38),
        },
        {
            "slug": "matrix_intel", "mode": "dark",
            "bg": (9, 15, 18), "grid": (16, 185, 129, 24), "vig": (0, 0, 0, 145),
            "paper": (16, 26, 30), "paper_sub": (24, 38, 44), "border": (44, 74, 80),
            "ink": (236, 253, 245), "muted": (142, 184, 174), "light_ink": (92, 132, 124),
            "accent": (16, 185, 129), "accent_soft": (6, 78, 59),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (34, 211, 238), "pin": (16, 185, 129),
        },
        {
            "slug": "violet_breach", "mode": "dark",
            "bg": (18, 14, 28), "grid": (168, 85, 247, 24), "vig": (0, 0, 0, 145),
            "paper": (30, 24, 46), "paper_sub": (42, 34, 62), "border": (74, 60, 104),
            "ink": (250, 245, 255), "muted": (188, 174, 216), "light_ink": (136, 122, 166),
            "accent": (192, 132, 252), "accent_soft": (88, 28, 135),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (244, 114, 182), "pin": (244, 114, 182),
        },
    ],
    "history_archive": [
        {
            "slug": "archive_sepia", "mode": "light",
            "bg": (228, 216, 194), "grid": (182, 166, 138, 110), "vig": (54, 38, 18, 115),
            "paper": (250, 244, 230), "paper_sub": (238, 228, 208), "border": (180, 164, 136),
            "ink": (32, 24, 16), "muted": (106, 90, 70), "light_ink": (150, 134, 114),
            "accent": (185, 28, 28), "accent_soft": (254, 226, 226),
            "hl": (252, 211, 77), "good": (15, 118, 110), "good_soft": (204, 251, 241),
            "string": (185, 28, 28), "pin": (194, 65, 12),
        },
        {
            "slug": "parchment_teal", "mode": "light",
            "bg": (238, 234, 222), "grid": (186, 178, 160, 100), "vig": (44, 38, 26, 95),
            "paper": (253, 250, 242), "paper_sub": (242, 238, 226), "border": (194, 186, 168),
            "ink": (24, 30, 28), "muted": (92, 102, 98), "light_ink": (142, 152, 148),
            "accent": (15, 118, 110), "accent_soft": (204, 251, 241),
            "hl": (253, 224, 71), "good": (15, 118, 110), "good_soft": (204, 251, 241),
            "string": (180, 83, 9), "pin": (180, 83, 9),
        },
        {
            "slug": "museum_charcoal", "mode": "dark",
            "bg": (24, 22, 20), "grid": (214, 198, 168, 22), "vig": (0, 0, 0, 150),
            "paper": (38, 35, 31), "paper_sub": (50, 46, 40), "border": (86, 78, 66),
            "ink": (250, 246, 238), "muted": (194, 184, 168), "light_ink": (140, 130, 116),
            "accent": (251, 191, 36), "accent_soft": (120, 53, 15),
            "hl": (253, 224, 71), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (251, 191, 36), "pin": (239, 68, 68),
        },
        {
            "slug": "vintage_rust", "mode": "light",
            "bg": (236, 224, 210), "grid": (194, 174, 156, 105), "vig": (64, 34, 20, 100),
            "paper": (252, 247, 240), "paper_sub": (242, 233, 222), "border": (196, 178, 160),
            "ink": (34, 22, 18), "muted": (112, 90, 80), "light_ink": (160, 138, 128),
            "accent": (194, 65, 12), "accent_soft": (255, 237, 213),
            "hl": (253, 224, 71), "good": (15, 118, 110), "good_soft": (204, 251, 241),
            "string": (194, 65, 12), "pin": (194, 65, 12),
        },
    ],
    "newsroom_press": [
        {
            "slug": "newsroom_ivory", "mode": "light",
            "bg": (247, 246, 242), "grid": (148, 163, 184, 52), "vig": (30, 41, 59, 65),
            "paper": (255, 255, 255), "paper_sub": (242, 244, 248), "border": (203, 213, 225),
            "ink": (15, 23, 42), "muted": (82, 94, 112), "light_ink": (142, 154, 172),
            "accent": (37, 99, 235), "accent_soft": (219, 234, 254),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (37, 99, 235), "pin": (220, 38, 38),
        },
        {
            "slug": "vox_editorial", "mode": "light",
            "bg": (244, 244, 240), "grid": (161, 161, 170, 58), "vig": (24, 24, 27, 70),
            "paper": (255, 255, 255), "paper_sub": (244, 244, 245), "border": (24, 24, 27),
            "ink": (9, 9, 11), "muted": (82, 82, 91), "light_ink": (140, 140, 150),
            "accent": (225, 29, 72), "accent_soft": (255, 228, 230),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (225, 29, 72), "pin": (225, 29, 72),
        },
        {
            "slug": "broadcast_dark", "mode": "dark",
            "bg": (14, 18, 28), "grid": (59, 130, 246, 22), "vig": (0, 0, 0, 145),
            "paper": (24, 30, 46), "paper_sub": (34, 42, 62), "border": (60, 74, 104),
            "ink": (248, 250, 252), "muted": (158, 172, 198), "light_ink": (108, 122, 148),
            "accent": (96, 165, 250), "accent_soft": (30, 58, 138),
            "hl": (250, 204, 21), "good": (52, 211, 153), "good_soft": (6, 78, 59),
            "string": (96, 165, 250), "pin": (248, 113, 113),
        },
        {
            "slug": "sports_press", "mode": "light",
            "bg": (240, 246, 252), "grid": (148, 163, 184, 58), "vig": (15, 23, 42, 70),
            "paper": (255, 255, 255), "paper_sub": (240, 246, 252), "border": (196, 212, 232),
            "ink": (12, 20, 36), "muted": (78, 96, 120), "light_ink": (134, 152, 176),
            "accent": (234, 88, 12), "accent_soft": (255, 237, 213),
            "hl": (253, 224, 71), "good": (5, 150, 105), "good_soft": (209, 250, 229),
            "string": (234, 88, 12), "pin": (234, 88, 12),
        },
    ],
}

# 5 Structural Placement, Texture, HUD, Caption & Transition Archetypes
# 24 base palettes x 5 variants = 120 unique documentary styles!
_STRUCTURAL_VARIANTS = [
    {
        "vslug": "pinned",
        "placement": "center_pinned",
        "texture": "graph_paper",
        "hud_style": "file_header",
        "caption_style": "ink_box",
        "transition": "paper_slide_left",
        "card_tilt": -1.6,
        "x_shift": 0,
    },
    {
        "vslug": "ledger",
        "placement": "left_ledger",
        "texture": "dossier_lines",
        "hud_style": "classified_bar",
        "caption_style": "yellow_marker",
        "transition": "dossier_flip_up",
        "card_tilt": 0.0,
        "x_shift": -14,
    },
    {
        "vslug": "collage",
        "placement": "right_offset",
        "texture": "cork_grid",
        "hud_style": "newsroom_ticker",
        "caption_style": "news_lower_third",
        "transition": "zoom_focus",
        "card_tilt": 1.8,
        "x_shift": 14,
    },
    {
        "vslug": "editorial",
        "placement": "top_split",
        "texture": "dot_press",
        "hud_style": "minimal_exhibit",
        "caption_style": "floating_clean",
        "transition": "crossfade",
        "card_tilt": 0.0,
        "x_shift": 0,
    },
    {
        "vslug": "intel",
        "placement": "tilted_collage",
        "texture": "scanlines",
        "hud_style": "timecode_rec",
        "caption_style": "ink_box",
        "transition": "hard_cut",
        "card_tilt": -2.4,
        "x_shift": -8,
    },
]

DOC_THEMES: dict[str, dict[str, Any]] = {}
FAMILY_THEMES: dict[str, list[str]] = {}

def _build_registry() -> None:
    for fam, palettes in _BASE_FAMILIES.items():
        FAMILY_THEMES[fam] = []
        for pal in palettes:
            for var in _STRUCTURAL_VARIANTS:
                tid = f"{fam}__{pal['slug']}_{var['vslug']}"
                t = dict(pal)
                t.update(var)
                t["id"] = tid
                t["family"] = fam
                DOC_THEMES[tid] = t
                FAMILY_THEMES[fam].append(tid)

_build_registry()
FAMILIES = list(FAMILY_THEMES.keys())

def infer_doc_family(text: str, category: str = "") -> str:
    blob = f"{category} {text}".lower()
    if any(k in blob for k in ("scam", "fraud", "exposed", "fake", "ponzi", "cheat", "trap", "alert")):
        return "scam_exposed"
    if any(k in blob for k in ("crime", "murder", "blast", "police", "arrest", "fir", "jail", "attack", "case")):
        return "crime_noir"
    if any(k in blob for k in ("crore", "lakh", "money", "bank", "tax", "stock", "sebi", "audit", "finance", "rupee", "billion")):
        return "finance_audit"
    if any(k in blob for k in ("ai", "hack", "leak", "data", "cyber", "app", "google", "meta", "apple", "privacy", "tech")):
        return "tech_leak"
    if any(k in blob for k in ("history", "19", "200", "war", "empire", "secret", "archive", "ancient", "origin")):
        return "history_archive"
    return "newsroom_press"

def pick_doc_theme(
    family: str = "",
    explicit: str | None = None,
    recent: list[str] | None = None,
    seed: str = "",
) -> dict[str, Any]:
    if explicit and explicit in DOC_THEMES:
        return DOC_THEMES[explicit]
    # Support legacy v1 theme names gracefully
    legacy_map = {
        "kraft_paper": "scam_exposed__kraft_red_pinned",
        "dark_warroom": "crime_noir__warroom_slate_collage",
        "archive_sepia": "history_archive__archive_sepia_ledger",
        "newsroom_ivory": "newsroom_press__newsroom_ivory_editorial",
        "cyber_dossier": "tech_leak__cyber_dossier_intel",
        "noir_crime": "crime_noir__midnight_evidence_collage",
    }
    if explicit and explicit in legacy_map:
        return DOC_THEMES[legacy_map[explicit]]
    fam = family if family in FAMILY_THEMES else infer_doc_family(seed)
    used = set((recent or [])[-36:])
    pool = FAMILY_THEMES[fam]
    fresh = [tid for tid in pool if tid not in used]
    if not fresh:
        fresh = [tid for tid in DOC_THEMES if tid not in used] or pool
    h = int(hashlib.sha256(f"{seed}|{len(used)}".encode("utf-8", "ignore")).hexdigest(), 16)
    return DOC_THEMES[fresh[h % len(fresh)]]

if __name__ == "__main__":
    print(f"Total documentary styles: {len(DOC_THEMES)} across {len(FAMILIES)} families")
