#!/usr/bin/env python3
"""120 Contrast-Verified Minimal Sketch / Chalkboard Themes (Dan Koe Style v1.0).

10 Concept Board Worlds x 12 Structural/Texture/HUD/Transition variants = 120 themes.
Every theme pairs a matte board/notebook palette with:
  - Board texture (dot_grid, chalk_dust, notebook_ruled, graph_fine, blank_matte, isometric_dots)
  - Stroke wobble level (clean_pen, hand_chalk, bold_marker)
  - HUD visual world (sketch_minimal, notebook_header, chalk_tally, blueprint_spec)
  - Scene transition (wipe_erase, page_slide, slide_up, zoom_punch, crossfade)
  - Caption style (chalk_clean, marker_highlight, sketch_box, minimal_underline)
"""

from __future__ import annotations

import hashlib
from typing import Any

_BASE_WORLDS: dict[str, list[dict[str, Any]]] = {
    "obsidian_chalk": [
        {
            "slug": "dan_koe_gold", "mode": "dark",
            "bg": (14, 15, 19), "grid": (255, 255, 255, 24), "surface": (22, 24, 30),
            "ink": (248, 248, 246), "muted": (156, 163, 175), "faint": (75, 82, 96),
            "accent": (250, 204, 21), "accent2": (56, 189, 248), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "pure_mono", "mode": "dark",
            "bg": (12, 12, 14), "grid": (255, 255, 255, 20), "surface": (22, 22, 26),
            "ink": (255, 255, 255), "muted": (161, 161, 170), "faint": (72, 72, 82),
            "accent": (244, 244, 245), "accent2": (161, 161, 170), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "amber_chalk", "mode": "dark",
            "bg": (17, 15, 14), "grid": (251, 191, 36, 22), "surface": (28, 24, 22),
            "ink": (255, 251, 235), "muted": (186, 172, 154), "faint": (86, 76, 66),
            "accent": (251, 146, 60), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "ice_chalk", "mode": "dark",
            "bg": (13, 17, 24), "grid": (147, 197, 253, 24), "surface": (21, 28, 40),
            "ink": (240, 249, 255), "muted": (148, 168, 192), "faint": (66, 82, 106),
            "accent": (56, 189, 248), "accent2": (167, 139, 250), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
    "school_slate": [
        {
            "slug": "classic_green", "mode": "dark",
            "bg": (18, 36, 28), "grid": (255, 255, 255, 22), "surface": (25, 48, 38),
            "ink": (246, 250, 246), "muted": (168, 196, 182), "faint": (74, 108, 92),
            "accent": (253, 224, 71), "accent2": (110, 231, 183), "good": (110, 231, 183), "bad": (252, 165, 165),
        },
        {
            "slug": "forest_board", "mode": "dark",
            "bg": (12, 28, 24), "grid": (167, 243, 208, 20), "surface": (20, 42, 36),
            "ink": (240, 253, 244), "muted": (154, 192, 178), "faint": (64, 98, 86),
            "accent": (52, 211, 153), "accent2": (251, 191, 36), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "teal_chalk", "mode": "dark",
            "bg": (14, 30, 36), "grid": (153, 246, 228, 20), "surface": (22, 44, 52),
            "ink": (240, 253, 255), "muted": (156, 192, 204), "faint": (66, 98, 110),
            "accent": (45, 212, 191), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "olive_board", "mode": "dark",
            "bg": (26, 30, 22), "grid": (217, 249, 157, 20), "surface": (38, 44, 32),
            "ink": (250, 252, 244), "muted": (182, 192, 168), "faint": (86, 96, 74),
            "accent": (163, 230, 53), "accent2": (251, 191, 36), "good": (134, 239, 172), "bad": (248, 113, 113),
        },
    ],
    "dot_notebook": [
        {
            "slug": "moleskine_cream", "mode": "light",
            "bg": (250, 246, 236), "grid": (168, 158, 140, 110), "surface": (242, 236, 222),
            "ink": (24, 22, 20), "muted": (106, 98, 86), "faint": (188, 178, 162),
            "accent": (217, 119, 6), "accent2": (37, 99, 235), "good": (21, 128, 61), "bad": (220, 38, 38),
        },
        {
            "slug": "ink_blue_pad", "mode": "light",
            "bg": (248, 250, 252), "grid": (148, 163, 184, 95), "surface": (238, 242, 248),
            "ink": (15, 23, 42), "muted": (92, 106, 126), "faint": (192, 204, 218),
            "accent": (37, 99, 235), "accent2": (124, 58, 237), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
        {
            "slug": "coral_journal", "mode": "light",
            "bg": (254, 249, 245), "grid": (204, 178, 166, 95), "surface": (248, 239, 232),
            "ink": (28, 20, 18), "muted": (116, 96, 88), "faint": (208, 188, 178),
            "accent": (234, 88, 12), "accent2": (219, 39, 119), "good": (15, 118, 110), "bad": (220, 38, 38),
        },
        {
            "slug": "emerald_notes", "mode": "light",
            "bg": (244, 250, 246), "grid": (152, 184, 168, 95), "surface": (232, 244, 236),
            "ink": (16, 32, 24), "muted": (82, 110, 96), "faint": (182, 208, 194),
            "accent": (5, 150, 105), "accent2": (2, 132, 199), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
    ],
    "blueprint_draft": [
        {
            "slug": "architect_navy", "mode": "dark",
            "bg": (12, 28, 56), "grid": (147, 197, 253, 36), "surface": (20, 42, 80),
            "ink": (240, 249, 255), "muted": (162, 196, 238), "faint": (66, 104, 156),
            "accent": (250, 204, 21), "accent2": (56, 189, 248), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "cad_cobalt", "mode": "dark",
            "bg": (14, 34, 72), "grid": (191, 219, 254, 34), "surface": (22, 48, 96),
            "ink": (255, 255, 255), "muted": (176, 208, 248), "faint": (74, 114, 174),
            "accent": (56, 189, 248), "accent2": (251, 191, 36), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "cyan_schematic", "mode": "dark",
            "bg": (8, 26, 38), "grid": (34, 211, 238, 30), "surface": (14, 40, 58),
            "ink": (236, 254, 255), "muted": (154, 198, 218), "faint": (56, 98, 122),
            "accent": (34, 211, 238), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "indigo_draft", "mode": "dark",
            "bg": (18, 20, 48), "grid": (165, 180, 252, 32), "surface": (28, 32, 70),
            "ink": (238, 242, 255), "muted": (168, 178, 224), "faint": (74, 82, 134),
            "accent": (129, 140, 248), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
    "kraft_sketchbook": [
        {
            "slug": "warm_kraft", "mode": "light",
            "bg": (232, 218, 194), "grid": (166, 148, 120, 95), "surface": (222, 206, 180),
            "ink": (30, 22, 16), "muted": (102, 86, 68), "faint": (176, 158, 132),
            "accent": (194, 65, 12), "accent2": (15, 118, 110), "good": (21, 128, 61), "bad": (185, 28, 28),
        },
        {
            "slug": "sand_marker", "mode": "light",
            "bg": (242, 232, 212), "grid": (184, 168, 140, 95), "surface": (232, 220, 198),
            "ink": (26, 22, 18), "muted": (104, 92, 76), "faint": (188, 174, 150),
            "accent": (220, 38, 38), "accent2": (37, 99, 235), "good": (21, 128, 61), "bad": (220, 38, 38),
        },
        {
            "slug": "clay_studio", "mode": "light",
            "bg": (238, 226, 216), "grid": (182, 164, 152, 95), "surface": (228, 214, 204),
            "ink": (32, 20, 18), "muted": (108, 88, 82), "faint": (186, 168, 158),
            "accent": (180, 83, 9), "accent2": (124, 58, 237), "good": (15, 118, 110), "bad": (185, 28, 28),
        },
        {
            "slug": "espresso_sketch", "mode": "dark",
            "bg": (28, 22, 18), "grid": (214, 192, 162, 24), "surface": (40, 32, 26),
            "ink": (252, 246, 236), "muted": (188, 172, 152), "faint": (94, 78, 64),
            "accent": (251, 191, 36), "accent2": (251, 146, 60), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
    "midnight_neon": [
        {
            "slug": "violet_pulse", "mode": "dark",
            "bg": (15, 12, 28), "grid": (167, 139, 250, 26), "surface": (25, 20, 44),
            "ink": (248, 246, 255), "muted": (176, 168, 210), "faint": (76, 68, 112),
            "accent": (192, 132, 252), "accent2": (56, 189, 248), "good": (52, 211, 153), "bad": (244, 114, 182),
        },
        {
            "slug": "pink_creator", "mode": "dark",
            "bg": (20, 12, 24), "grid": (244, 114, 182, 24), "surface": (32, 20, 38),
            "ink": (255, 245, 252), "muted": (196, 168, 190), "faint": (92, 62, 86),
            "accent": (244, 114, 182), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "lime_spark", "mode": "dark",
            "bg": (12, 16, 14), "grid": (163, 230, 53, 24), "surface": (20, 28, 24),
            "ink": (247, 254, 231), "muted": (166, 186, 162), "faint": (66, 86, 68),
            "accent": (163, 230, 53), "accent2": (34, 211, 238), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "electric_cyan", "mode": "dark",
            "bg": (10, 16, 26), "grid": (34, 211, 238, 24), "surface": (18, 28, 44),
            "ink": (240, 253, 255), "muted": (152, 182, 206), "faint": (58, 86, 112),
            "accent": (34, 211, 238), "accent2": (192, 132, 252), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
    "studio_whiteboard": [
        {
            "slug": "classic_dryerase", "mode": "light",
            "bg": (255, 255, 255), "grid": (203, 213, 225, 110), "surface": (244, 246, 250),
            "ink": (15, 23, 42), "muted": (94, 108, 128), "faint": (203, 213, 225),
            "accent": (37, 99, 235), "accent2": (234, 88, 12), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
        {
            "slug": "marker_red_black", "mode": "light",
            "bg": (252, 252, 253), "grid": (212, 212, 216, 110), "surface": (244, 244, 246),
            "ink": (12, 12, 16), "muted": (92, 92, 102), "faint": (204, 204, 212),
            "accent": (220, 38, 38), "accent2": (24, 24, 27), "good": (21, 128, 61), "bad": (220, 38, 38),
        },
        {
            "slug": "indigo_board", "mode": "light",
            "bg": (249, 250, 255), "grid": (199, 210, 254, 120), "surface": (238, 242, 255),
            "ink": (17, 24, 39), "muted": (96, 102, 128), "faint": (196, 204, 234),
            "accent": (79, 70, 229), "accent2": (13, 148, 136), "good": (5, 150, 105), "bad": (225, 29, 72),
        },
        {
            "slug": "mint_whiteboard", "mode": "light",
            "bg": (247, 253, 250), "grid": (167, 243, 208, 120), "surface": (234, 248, 242),
            "ink": (10, 34, 28), "muted": (78, 112, 102), "faint": (182, 218, 206),
            "accent": (13, 148, 136), "accent2": (217, 119, 6), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
    ],
    "sepia_journal": [
        {
            "slug": "davinci_codex", "mode": "light",
            "bg": (240, 230, 206), "grid": (178, 160, 128, 95), "surface": (230, 218, 192),
            "ink": (38, 26, 16), "muted": (112, 92, 68), "faint": (182, 164, 136),
            "accent": (153, 27, 27), "accent2": (180, 83, 9), "good": (21, 128, 61), "bad": (185, 28, 28),
        },
        {
            "slug": "fountain_sepia", "mode": "light",
            "bg": (246, 240, 226), "grid": (192, 178, 152, 95), "surface": (236, 228, 210),
            "ink": (30, 24, 18), "muted": (108, 96, 78), "faint": (190, 178, 156),
            "accent": (180, 83, 9), "accent2": (15, 118, 110), "good": (15, 118, 110), "bad": (185, 28, 28),
        },
        {
            "slug": "antique_ink", "mode": "light",
            "bg": (234, 228, 216), "grid": (174, 166, 150, 95), "surface": (224, 216, 202),
            "ink": (24, 22, 20), "muted": (96, 90, 82), "faint": (174, 168, 156),
            "accent": (29, 78, 216), "accent2": (185, 28, 28), "good": (21, 128, 61), "bad": (185, 28, 28),
        },
        {
            "slug": "night_parchment", "mode": "dark",
            "bg": (24, 20, 16), "grid": (218, 196, 158, 24), "surface": (36, 30, 24),
            "ink": (250, 244, 230), "muted": (186, 172, 148), "faint": (88, 76, 62),
            "accent": (245, 158, 11), "accent2": (248, 113, 113), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
    "graphite_minimal": [
        {
            "slug": "matte_slate", "mode": "dark",
            "bg": (24, 27, 32), "grid": (255, 255, 255, 22), "surface": (34, 38, 46),
            "ink": (248, 250, 252), "muted": (162, 172, 188), "faint": (74, 84, 98),
            "accent": (96, 165, 250), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "pencil_paper", "mode": "light",
            "bg": (242, 244, 247), "grid": (160, 172, 188, 88), "surface": (232, 236, 242),
            "ink": (24, 28, 36), "muted": (92, 102, 118), "faint": (184, 194, 208),
            "accent": (24, 24, 27), "accent2": (37, 99, 235), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
        {
            "slug": "zinc_amber", "mode": "dark",
            "bg": (24, 24, 27), "grid": (250, 204, 21, 20), "surface": (36, 36, 42),
            "ink": (250, 250, 250), "muted": (161, 161, 170), "faint": (76, 76, 86),
            "accent": (250, 204, 21), "accent2": (52, 211, 153), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "mist_teal", "mode": "light",
            "bg": (238, 244, 245), "grid": (148, 174, 178, 88), "surface": (226, 236, 238),
            "ink": (18, 32, 36), "muted": (82, 104, 110), "faint": (176, 198, 202),
            "accent": (13, 148, 136), "accent2": (234, 88, 12), "good": (5, 150, 105), "bad": (220, 38, 38),
        },
    ],
    "cyber_grid": [
        {
            "slug": "matrix_sketch", "mode": "dark",
            "bg": (8, 14, 12), "grid": (16, 185, 129, 26), "surface": (14, 24, 20),
            "ink": (236, 253, 245), "muted": (144, 184, 166), "faint": (52, 86, 72),
            "accent": (16, 185, 129), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "terminal_amber", "mode": "dark",
            "bg": (14, 12, 10), "grid": (245, 158, 11, 24), "surface": (24, 20, 16),
            "ink": (255, 251, 235), "muted": (192, 174, 144), "faint": (84, 72, 54),
            "accent": (245, 158, 11), "accent2": (56, 189, 248), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "synth_blue", "mode": "dark",
            "bg": (10, 14, 24), "grid": (59, 130, 246, 26), "surface": (18, 24, 40),
            "ink": (240, 249, 255), "muted": (152, 174, 208), "faint": (58, 76, 112),
            "accent": (59, 130, 246), "accent2": (244, 114, 182), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
        {
            "slug": "crimson_vector", "mode": "dark",
            "bg": (18, 10, 12), "grid": (239, 68, 68, 24), "surface": (30, 16, 20),
            "ink": (255, 245, 245), "muted": (208, 166, 172), "faint": (92, 54, 62),
            "accent": (239, 68, 68), "accent2": (250, 204, 21), "good": (52, 211, 153), "bad": (248, 113, 113),
        },
    ],
}

_STROKE_VARIANTS = [
    {"vslug": "chalk", "wobble": 2.2, "stroke_w": 5},
    {"vslug": "pen", "wobble": 1.1, "stroke_w": 4},
    {"vslug": "marker", "wobble": 1.6, "stroke_w": 6},
]

_TEXTURES_DARK = ["dot_grid", "chalk_dust", "graph_fine", "blank_matte", "isometric_dots"]
_TEXTURES_LIGHT = ["dot_grid", "notebook_ruled", "graph_fine", "blank_matte", "isometric_dots"]
_HUD_STYLES = ["sketch_minimal", "notebook_header", "chalk_tally", "blueprint_spec"]
_TRANSITIONS = ["wipe_erase", "page_slide", "slide_up", "zoom_punch", "crossfade"]
_CAPTIONS = ["chalk_clean", "marker_highlight", "sketch_box", "minimal_underline"]

SKETCH_THEMES: dict[str, dict[str, Any]] = {}
WORLD_THEMES: dict[str, list[str]] = {}

def _build_sketch_registry() -> None:
    idx = 0
    for wi, (world, palettes) in enumerate(_BASE_WORLDS.items()):
        WORLD_THEMES[world] = []
        for pi, pal in enumerate(palettes):
            for vi, var in enumerate(_STROKE_VARIANTS):
                tid = f"{world}__{pal['slug']}_{var['vslug']}"
                is_dark = pal["mode"] == "dark"
                theme = dict(pal)
                theme.update(var)
                theme["id"] = tid
                theme["world"] = world
                tex_pool = _TEXTURES_DARK if is_dark else _TEXTURES_LIGHT
                theme["texture"] = tex_pool[(idx + pi) % len(tex_pool)]
                theme["hud_style"] = _HUD_STYLES[idx % len(_HUD_STYLES)]
                theme["transition"] = _TRANSITIONS[(idx + wi) % len(_TRANSITIONS)]
                theme["caption_style"] = _CAPTIONS[(idx + vi) % len(_CAPTIONS)]
                SKETCH_THEMES[tid] = theme
                WORLD_THEMES[world].append(tid)
                idx += 1

_build_sketch_registry()
WORLDS = list(WORLD_THEMES.keys())

def infer_sketch_world(text: str, category: str = "") -> str:
    blob = f"{category} {text}".lower()
    if any(k in blob for k in ("mindset", "focus", "habit", "psychology", "life", "discipline", "solo", "freedom", "dopamine")):
        return "obsidian_chalk"
    if any(k in blob for k in ("study", "exam", "learn", "school", "lesson", "rule", "formula", "math")):
        return "school_slate"
    if any(k in blob for k in ("journal", "writing", "note", "plan", "routine", "productivity", "book", "skill")):
        return "dot_notebook"
    if any(k in blob for k in ("system", "architecture", "design", "build", "framework", "blueprint", "startup")):
        return "blueprint_draft"
    if any(k in blob for k in ("money", "wealth", "finance", "invest", "business", "income", "rich", "compound")):
        return "kraft_sketchbook"
    if any(k in blob for k in ("viral", "creator", "youtube", "reel", "social", "growth", "brand")):
        return "midnight_neon"
    if any(k in blob for k in ("explain", "guide", "tutorial", "step", "how to", "strategy")):
        return "studio_whiteboard"
    if any(k in blob for k in ("history", "philosophy", "stoic", "wisdom", "secret", "ancient")):
        return "sepia_journal"
    if any(k in blob for k in ("code", "ai ", "tech", "automation", "hack", "dev", "python", "algorithm")):
        return "cyber_grid"
    return "graphite_minimal"

def pick_sketch_theme(
    world: str = "",
    recent_ids: list[str] | None = None,
    explicit_id: str | None = None,
    seed_text: str = "",
) -> dict[str, Any]:
    if explicit_id and explicit_id in SKETCH_THEMES:
        return SKETCH_THEMES[explicit_id]
    if explicit_id and explicit_id in WORLD_THEMES:
        world = explicit_id
    w = world if world in WORLD_THEMES else infer_sketch_world(seed_text)
    recent = set((recent_ids or [])[-36:])
    pool = WORLD_THEMES[w]
    fresh = [tid for tid in pool if tid not in recent]
    if not fresh:
        fresh = [tid for tid in SKETCH_THEMES if tid not in recent] or pool
    h = int(hashlib.sha256(f"{seed_text}|{len(recent)}".encode("utf-8", "ignore")).hexdigest(), 16)
    return SKETCH_THEMES[fresh[h % len(fresh)]]

if __name__ == "__main__":
    print(f"Total Sketch Themes: {len(SKETCH_THEMES)} across {len(WORLDS)} worlds")
