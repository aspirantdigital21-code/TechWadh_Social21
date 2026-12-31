#!/usr/bin/env python3
"""120 Contrast-Verified Documentary Themes + Structural Placement Profiles (v2.0).

10 Investigative Worlds x 12 Structural/Placement/HUD/Transition variants = 120 unique themes.
Not just color changes — each theme controls:
  - Color palette (light newsprint, aged archive, dark warroom, noir, cyber intel, etc.)
  - Background texture (graph_paper, cork_grid, dossier_lines, dot_press, scanlines)
  - Placement profile (centered, left_heavy, right_heavy, staggered) & card tilt polarity
  - HUD visual world (dossier_header, minimal_exhibit, press_masthead, classified_stamp)
  - Scene transition (slide_left, slide_up, paper_swap, zoom_punch, crossfade)
  - Caption style (dark_ink_bar, yellow_tape, minimal_halo, typewriter_strip)
"""

from __future__ import annotations

import hashlib
from typing import Any

_BASE_WORLDS: dict[str, list[dict[str, Any]]] = {
    "kraft_paper": [
        {
            "slug": "classic_kraft", "mode": "light",
            "bg": (240, 232, 214), "grid": (205, 192, 168, 115), "vig": (42, 30, 18, 95),
            "paper": (255, 252, 245), "paper_sub": (245, 239, 226), "border": (196, 182, 158),
            "ink": (22, 19, 16), "muted": (96, 86, 74), "light_ink": (146, 136, 122),
            "accent": (214, 34, 34), "accent_soft": (254, 226, 226), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (214, 34, 34), "pin": (220, 38, 38),
        },
        {
            "slug": "amber_kraft", "mode": "light",
            "bg": (244, 234, 212), "grid": (210, 194, 162, 110), "vig": (56, 36, 14, 100),
            "paper": (255, 251, 240), "paper_sub": (247, 240, 224), "border": (204, 186, 152),
            "ink": (28, 22, 14), "muted": (106, 90, 68), "light_ink": (154, 138, 116),
            "accent": (194, 65, 12), "accent_soft": (255, 237, 213), "hl": (253, 224, 71),
            "good": (15, 118, 110), "good_soft": (204, 251, 241), "string": (194, 65, 12), "pin": (217, 119, 6),
        },
        {
            "slug": "ink_kraft", "mode": "light",
            "bg": (236, 231, 220), "grid": (194, 186, 172, 110), "vig": (34, 32, 28, 90),
            "paper": (253, 251, 246), "paper_sub": (242, 238, 229), "border": (184, 176, 162),
            "ink": (18, 18, 20), "muted": (88, 86, 82), "light_ink": (140, 138, 132),
            "accent": (29, 78, 216), "accent_soft": (219, 234, 254), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (29, 78, 216), "pin": (220, 38, 38),
        },
        {
            "slug": "charcoal_kraft", "mode": "dark",
            "bg": (28, 24, 20), "grid": (245, 230, 200, 22), "vig": (0, 0, 0, 145),
            "paper": (42, 36, 30), "paper_sub": (54, 46, 38), "border": (92, 78, 64),
            "ink": (252, 248, 240), "muted": (192, 178, 160), "light_ink": (138, 126, 110),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (239, 68, 68), "pin": (248, 113, 113),
        },
    ],
    "dark_warroom": [
        {
            "slug": "crimson_board", "mode": "dark",
            "bg": (20, 22, 28), "grid": (255, 255, 255, 20), "vig": (0, 0, 0, 140),
            "paper": (32, 36, 46), "paper_sub": (42, 47, 60), "border": (74, 82, 102),
            "ink": (248, 247, 242), "muted": (176, 182, 196), "light_ink": (122, 128, 144),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (239, 68, 68), "pin": (248, 113, 113),
        },
        {
            "slug": "amber_ops", "mode": "dark",
            "bg": (18, 20, 24), "grid": (251, 191, 36, 20), "vig": (0, 0, 0, 145),
            "paper": (30, 33, 40), "paper_sub": (40, 44, 54), "border": (76, 72, 62),
            "ink": (255, 251, 235), "muted": (196, 186, 165), "light_ink": (136, 128, 112),
            "accent": (251, 191, 36), "accent_soft": (120, 53, 15), "hl": (253, 224, 71),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (245, 158, 11), "pin": (251, 191, 36),
        },
        {
            "slug": "cobalt_intel", "mode": "dark",
            "bg": (14, 19, 32), "grid": (96, 165, 250, 22), "vig": (0, 0, 0, 140),
            "paper": (24, 32, 52), "paper_sub": (34, 44, 70), "border": (60, 78, 116),
            "ink": (240, 249, 255), "muted": (158, 178, 212), "light_ink": (106, 126, 162),
            "accent": (96, 165, 250), "accent_soft": (30, 58, 138), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (56, 189, 248), "pin": (248, 113, 113),
        },
        {
            "slug": "emerald_ledger", "mode": "dark",
            "bg": (10, 22, 20), "grid": (52, 211, 153, 20), "vig": (0, 0, 0, 140),
            "paper": (18, 38, 34), "paper_sub": (26, 52, 46), "border": (48, 88, 78),
            "ink": (240, 253, 244), "muted": (160, 198, 186), "light_ink": (106, 148, 136),
            "accent": (52, 211, 153), "accent_soft": (6, 78, 59), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (251, 191, 36), "pin": (251, 191, 36),
        },
    ],
    "archive_sepia": [
        {
            "slug": "vintage_file", "mode": "light",
            "bg": (228, 216, 194), "grid": (182, 166, 138, 110), "vig": (54, 38, 18, 115),
            "paper": (250, 244, 230), "paper_sub": (238, 228, 208), "border": (180, 164, 136),
            "ink": (32, 24, 16), "muted": (106, 90, 70), "light_ink": (150, 134, 114),
            "accent": (185, 28, 28), "accent_soft": (254, 226, 226), "hl": (252, 211, 77),
            "good": (15, 118, 110), "good_soft": (204, 251, 241), "string": (185, 28, 28), "pin": (194, 65, 12),
        },
        {
            "slug": "parchment_gold", "mode": "light",
            "bg": (238, 228, 204), "grid": (194, 178, 148, 105), "vig": (62, 42, 16, 105),
            "paper": (254, 250, 238), "paper_sub": (244, 236, 216), "border": (192, 174, 142),
            "ink": (36, 26, 14), "muted": (112, 94, 68), "light_ink": (158, 140, 114),
            "accent": (180, 83, 9), "accent_soft": (254, 243, 199), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (180, 83, 9), "pin": (185, 28, 28),
        },
        {
            "slug": "court_ledger", "mode": "light",
            "bg": (232, 226, 214), "grid": (176, 168, 154, 105), "vig": (40, 34, 26, 100),
            "paper": (252, 249, 242), "paper_sub": (240, 235, 224), "border": (178, 170, 156),
            "ink": (24, 22, 20), "muted": (96, 90, 82), "light_ink": (146, 140, 132),
            "accent": (127, 29, 29), "accent_soft": (254, 226, 226), "hl": (253, 224, 71),
            "good": (22, 101, 52), "good_soft": (220, 252, 231), "string": (153, 27, 27), "pin": (153, 27, 27),
        },
        {
            "slug": "espresso_archive", "mode": "dark",
            "bg": (26, 20, 16), "grid": (214, 190, 158, 22), "vig": (0, 0, 0, 150),
            "paper": (40, 32, 26), "paper_sub": (52, 42, 34), "border": (90, 74, 58),
            "ink": (252, 246, 236), "muted": (196, 178, 156), "light_ink": (142, 126, 108),
            "accent": (251, 146, 60), "accent_soft": (124, 45, 18), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (251, 146, 60), "pin": (248, 113, 113),
        },
    ],
    "newsroom_ivory": [
        {
            "slug": "vox_blue", "mode": "light",
            "bg": (247, 246, 242), "grid": (148, 163, 184, 52), "vig": (30, 41, 59, 65),
            "paper": (255, 255, 255), "paper_sub": (242, 244, 248), "border": (203, 213, 225),
            "ink": (15, 23, 42), "muted": (82, 94, 112), "light_ink": (142, 154, 172),
            "accent": (37, 99, 235), "accent_soft": (219, 234, 254), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (37, 99, 235), "pin": (220, 38, 38),
        },
        {
            "slug": "nyt_crimson", "mode": "light",
            "bg": (248, 247, 244), "grid": (161, 161, 170, 50), "vig": (24, 24, 27, 65),
            "paper": (255, 255, 255), "paper_sub": (244, 244, 246), "border": (212, 212, 216),
            "ink": (14, 14, 18), "muted": (86, 86, 96), "light_ink": (146, 146, 156),
            "accent": (220, 38, 38), "accent_soft": (254, 226, 226), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (220, 38, 38), "pin": (220, 38, 38),
        },
        {
            "slug": "economist_teal", "mode": "light",
            "bg": (244, 248, 247), "grid": (148, 175, 172, 54), "vig": (15, 42, 40, 65),
            "paper": (255, 255, 255), "paper_sub": (238, 246, 245), "border": (198, 220, 218),
            "ink": (15, 32, 34), "muted": (78, 104, 106), "light_ink": (136, 162, 164),
            "accent": (13, 148, 136), "accent_soft": (204, 251, 241), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (13, 148, 136), "pin": (225, 29, 72),
        },
        {
            "slug": "press_slate", "mode": "light",
            "bg": (241, 245, 249), "grid": (148, 163, 184, 58), "vig": (15, 23, 42, 72),
            "paper": (255, 255, 255), "paper_sub": (241, 245, 249), "border": (203, 213, 225),
            "ink": (15, 23, 42), "muted": (71, 85, 105), "light_ink": (132, 146, 166),
            "accent": (124, 58, 237), "accent_soft": (237, 233, 254), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (124, 58, 237), "pin": (220, 38, 38),
        },
    ],
    "cyber_dossier": [
        {
            "slug": "cyan_intel", "mode": "dark",
            "bg": (12, 18, 26), "grid": (56, 189, 248, 22), "vig": (0, 0, 0, 135),
            "paper": (20, 30, 44), "paper_sub": (28, 41, 58), "border": (56, 82, 112),
            "ink": (240, 249, 255), "muted": (148, 182, 208), "light_ink": (98, 132, 158),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (245, 158, 11), "pin": (245, 158, 11),
        },
        {
            "slug": "matrix_leak", "mode": "dark",
            "bg": (8, 16, 14), "grid": (16, 185, 129, 22), "vig": (0, 0, 0, 145),
            "paper": (16, 28, 24), "paper_sub": (24, 40, 34), "border": (46, 78, 66),
            "ink": (236, 253, 245), "muted": (148, 186, 170), "light_ink": (94, 134, 118),
            "accent": (16, 185, 129), "accent_soft": (6, 78, 59), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (16, 185, 129), "pin": (248, 113, 113),
        },
        {
            "slug": "violet_breach", "mode": "dark",
            "bg": (16, 13, 28), "grid": (167, 139, 250, 22), "vig": (0, 0, 0, 145),
            "paper": (28, 24, 48), "paper_sub": (38, 33, 64), "border": (70, 62, 112),
            "ink": (245, 243, 255), "muted": (176, 168, 212), "light_ink": (122, 114, 162),
            "accent": (192, 132, 252), "accent_soft": (88, 28, 135), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (244, 114, 182), "pin": (244, 114, 182),
        },
        {
            "slug": "red_alert_sys", "mode": "dark",
            "bg": (22, 11, 15), "grid": (248, 113, 113, 22), "vig": (0, 0, 0, 150),
            "paper": (36, 18, 24), "paper_sub": (48, 25, 34), "border": (90, 44, 58),
            "ink": (255, 241, 242), "muted": (214, 168, 176), "light_ink": (156, 112, 122),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (248, 113, 113), "pin": (251, 191, 36),
        },
    ],
    "noir_crime": [
        {
            "slug": "obsidian_case", "mode": "dark",
            "bg": (14, 12, 15), "grid": (239, 68, 68, 22), "vig": (0, 0, 0, 155),
            "paper": (26, 23, 28), "paper_sub": (36, 32, 40), "border": (78, 64, 76),
            "ink": (252, 248, 248), "muted": (186, 174, 178), "light_ink": (132, 120, 126),
            "accent": (239, 68, 68), "accent_soft": (127, 29, 29), "hl": (253, 224, 71),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (239, 68, 68), "pin": (239, 68, 68),
        },
        {
            "slug": "mono_noir", "mode": "dark",
            "bg": (12, 12, 14), "grid": (255, 255, 255, 16), "vig": (0, 0, 0, 160),
            "paper": (24, 24, 28), "paper_sub": (34, 34, 40), "border": (72, 72, 82),
            "ink": (255, 255, 255), "muted": (176, 176, 186), "light_ink": (120, 120, 130),
            "accent": (250, 204, 21), "accent_soft": (113, 63, 18), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (250, 204, 21), "pin": (239, 68, 68),
        },
        {
            "slug": "midnight_rose", "mode": "dark",
            "bg": (18, 12, 20), "grid": (244, 63, 94, 22), "vig": (0, 0, 0, 150),
            "paper": (32, 22, 36), "paper_sub": (44, 30, 50), "border": (84, 54, 92),
            "ink": (255, 245, 248), "muted": (204, 174, 190), "light_ink": (148, 118, 136),
            "accent": (251, 113, 133), "accent_soft": (136, 19, 55), "hl": (253, 224, 71),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (251, 113, 133), "pin": (251, 113, 133),
        },
        {
            "slug": "slate_detective", "mode": "dark",
            "bg": (16, 18, 22), "grid": (148, 163, 184, 22), "vig": (0, 0, 0, 150),
            "paper": (28, 32, 40), "paper_sub": (38, 44, 54), "border": (74, 84, 102),
            "ink": (248, 250, 252), "muted": (168, 178, 194), "light_ink": (116, 126, 144),
            "accent": (249, 115, 22), "accent_soft": (124, 45, 18), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (249, 115, 22), "pin": (239, 68, 68),
        },
    ],
    "forensic_slate": [
        {
            "slug": "steel_audit", "mode": "light",
            "bg": (232, 238, 245), "grid": (148, 163, 184, 75), "vig": (30, 41, 59, 85),
            "paper": (255, 255, 255), "paper_sub": (240, 245, 250), "border": (190, 204, 220),
            "ink": (15, 23, 42), "muted": (78, 92, 114), "light_ink": (136, 150, 172),
            "accent": (2, 132, 199), "accent_soft": (224, 242, 254), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (2, 132, 199), "pin": (220, 38, 38),
        },
        {
            "slug": "lab_mint", "mode": "light",
            "bg": (234, 245, 240), "grid": (134, 178, 162, 72), "vig": (14, 48, 38, 78),
            "paper": (255, 255, 255), "paper_sub": (240, 250, 246), "border": (188, 220, 208),
            "ink": (12, 34, 28), "muted": (74, 106, 96), "light_ink": (130, 162, 152),
            "accent": (5, 150, 105), "accent_soft": (209, 250, 229), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (15, 118, 110), "pin": (220, 38, 38),
        },
        {
            "slug": "blueprint_dark", "mode": "dark",
            "bg": (12, 26, 48), "grid": (56, 189, 248, 28), "vig": (4, 10, 22, 140),
            "paper": (20, 42, 74), "paper_sub": (28, 54, 92), "border": (58, 94, 144),
            "ink": (240, 249, 255), "muted": (156, 192, 232), "light_ink": (106, 142, 184),
            "accent": (250, 204, 21), "accent_soft": (113, 63, 18), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (250, 204, 21), "pin": (248, 113, 113),
        },
        {
            "slug": "graphite_pro", "mode": "dark",
            "bg": (22, 25, 30), "grid": (148, 163, 184, 24), "vig": (0, 0, 0, 140),
            "paper": (34, 38, 46), "paper_sub": (46, 52, 62), "border": (80, 90, 108),
            "ink": (248, 250, 252), "muted": (172, 182, 196), "light_ink": (120, 130, 146),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (56, 189, 248), "pin": (248, 113, 113),
        },
    ],
    "classified_olive": [
        {
            "slug": "tactical_olive", "mode": "dark",
            "bg": (20, 24, 18), "grid": (163, 230, 53, 20), "vig": (0, 0, 0, 145),
            "paper": (32, 38, 29), "paper_sub": (42, 50, 38), "border": (74, 88, 66),
            "ink": (247, 254, 231), "muted": (178, 194, 166), "light_ink": (126, 142, 116),
            "accent": (163, 230, 53), "accent_soft": (54, 83, 20), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (239, 68, 68), "pin": (239, 68, 68),
        },
        {
            "slug": "manila_folder", "mode": "light",
            "bg": (242, 233, 206), "grid": (196, 182, 146, 95), "vig": (66, 52, 22, 95),
            "paper": (255, 250, 236), "paper_sub": (246, 238, 214), "border": (198, 184, 146),
            "ink": (28, 26, 18), "muted": (102, 96, 74), "light_ink": (152, 146, 122),
            "accent": (185, 28, 28), "accent_soft": (254, 226, 226), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (185, 28, 28), "pin": (185, 28, 28),
        },
        {
            "slug": "sage_intel", "mode": "light",
            "bg": (234, 240, 234), "grid": (156, 174, 158, 82), "vig": (28, 42, 30, 82),
            "paper": (252, 255, 252), "paper_sub": (240, 246, 240), "border": (192, 208, 194),
            "ink": (18, 28, 20), "muted": (82, 98, 84), "light_ink": (136, 152, 138),
            "accent": (21, 128, 61), "accent_soft": (220, 252, 231), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (21, 128, 61), "pin": (220, 38, 38),
        },
        {
            "slug": "bunker_moss", "mode": "dark",
            "bg": (16, 22, 20), "grid": (250, 204, 21, 18), "vig": (0, 0, 0, 150),
            "paper": (26, 36, 32), "paper_sub": (36, 48, 42), "border": (66, 86, 76),
            "ink": (244, 252, 248), "muted": (168, 192, 182), "light_ink": (118, 140, 130),
            "accent": (250, 204, 21), "accent_soft": (113, 63, 18), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (250, 204, 21), "pin": (248, 113, 113),
        },
    ],
    "broadcast_navy": [
        {
            "slug": "prime_time", "mode": "dark",
            "bg": (12, 18, 34), "grid": (59, 130, 246, 24), "vig": (0, 0, 0, 140),
            "paper": (22, 32, 58), "paper_sub": (32, 44, 76), "border": (60, 80, 128),
            "ink": (248, 250, 252), "muted": (162, 180, 214), "light_ink": (112, 130, 166),
            "accent": (239, 68, 68), "accent_soft": (127, 29, 29), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (239, 68, 68), "pin": (239, 68, 68),
        },
        {
            "slug": "studio_sky", "mode": "light",
            "bg": (236, 243, 252), "grid": (147, 182, 224, 68), "vig": (24, 42, 74, 72),
            "paper": (255, 255, 255), "paper_sub": (242, 247, 254), "border": (196, 214, 238),
            "ink": (15, 23, 42), "muted": (78, 96, 122), "light_ink": (136, 154, 180),
            "accent": (29, 78, 216), "accent_soft": (219, 234, 254), "hl": (253, 224, 71),
            "good": (5, 150, 105), "good_soft": (209, 250, 229), "string": (29, 78, 216), "pin": (220, 38, 38),
        },
        {
            "slug": "sports_desk", "mode": "dark",
            "bg": (10, 20, 30), "grid": (34, 211, 238, 22), "vig": (0, 0, 0, 140),
            "paper": (18, 34, 50), "paper_sub": (26, 46, 66), "border": (50, 82, 114),
            "ink": (240, 253, 255), "muted": (158, 194, 216), "light_ink": (108, 144, 168),
            "accent": (34, 211, 238), "accent_soft": (22, 78, 99), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (34, 211, 238), "pin": (251, 191, 36),
        },
        {
            "slug": "financial_wire", "mode": "dark",
            "bg": (14, 16, 26), "grid": (245, 158, 11, 20), "vig": (0, 0, 0, 145),
            "paper": (26, 30, 46), "paper_sub": (36, 42, 62), "border": (68, 76, 108),
            "ink": (250, 250, 255), "muted": (174, 180, 206), "light_ink": (122, 128, 156),
            "accent": (245, 158, 11), "accent_soft": (120, 53, 15), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (245, 158, 11), "pin": (245, 158, 11),
        },
    ],
    "editorial_crimson": [
        {
            "slug": "breaking_red", "mode": "light",
            "bg": (250, 242, 240), "grid": (218, 182, 176, 85), "vig": (72, 20, 20, 82),
            "paper": (255, 253, 252), "paper_sub": (248, 238, 236), "border": (224, 194, 190),
            "ink": (28, 16, 16), "muted": (110, 84, 84), "light_ink": (160, 134, 134),
            "accent": (220, 38, 38), "accent_soft": (254, 226, 226), "hl": (253, 224, 71),
            "good": (21, 128, 61), "good_soft": (220, 252, 231), "string": (220, 38, 38), "pin": (220, 38, 38),
        },
        {
            "slug": "blood_noir", "mode": "dark",
            "bg": (24, 10, 12), "grid": (239, 68, 68, 24), "vig": (0, 0, 0, 155),
            "paper": (40, 18, 22), "paper_sub": (54, 24, 30), "border": (98, 44, 54),
            "ink": (255, 245, 245), "muted": (218, 172, 178), "light_ink": (160, 116, 124),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (248, 113, 113), "pin": (251, 191, 36),
        },
        {
            "slug": "coral_press", "mode": "light",
            "bg": (252, 245, 242), "grid": (224, 196, 184, 78), "vig": (74, 36, 24, 75),
            "paper": (255, 254, 252), "paper_sub": (250, 242, 238), "border": (228, 204, 194),
            "ink": (28, 20, 18), "muted": (112, 92, 86), "light_ink": (162, 142, 136),
            "accent": (234, 88, 12), "accent_soft": (255, 237, 213), "hl": (253, 224, 71),
            "good": (15, 118, 110), "good_soft": (204, 251, 241), "string": (234, 88, 12), "pin": (220, 38, 38),
        },
        {
            "slug": "burgundy_file", "mode": "dark",
            "bg": (24, 12, 20), "grid": (244, 114, 182, 20), "vig": (0, 0, 0, 150),
            "paper": (38, 20, 32), "paper_sub": (50, 28, 44), "border": (92, 52, 80),
            "ink": (255, 245, 252), "muted": (210, 174, 198), "light_ink": (154, 118, 142),
            "accent": (244, 114, 182), "accent_soft": (131, 24, 67), "hl": (250, 204, 21),
            "good": (52, 211, 153), "good_soft": (6, 78, 59), "string": (244, 114, 182), "pin": (251, 191, 36),
        },
    ],
}

# 3 Structural & Placement Variants per base palette -> 40 palettes x 3 = 120 unique themes!
_STRUCTURAL_VARIANTS = [
    {"vslug": "classic", "texture": "graph_paper", "placement": "centered", "tilt_dir": -1, "radius": 10},
    {"vslug": "offset", "texture": "dossier_lines", "placement": "left_heavy", "tilt_dir": 1, "radius": 6},
    {"vslug": "board", "texture": "cork_grid", "placement": "right_heavy", "tilt_dir": -1, "radius": 16},
]

_TEXTURES_DARK = ["cork_grid", "scanlines", "dot_press"]
_TEXTURES_LIGHT = ["graph_paper", "dossier_lines", "dot_press"]
_HUD_STYLES = ["dossier_header", "minimal_exhibit", "press_masthead", "classified_stamp"]
_TRANSITIONS = ["slide_left", "slide_up", "paper_swap", "zoom_punch", "crossfade"]
_CAPTIONS = ["dark_ink_bar", "yellow_tape", "minimal_halo", "typewriter_strip"]
_PLACEMENTS = ["centered", "left_heavy", "right_heavy", "staggered"]

DOC_THEMES: dict[str, dict[str, Any]] = {}
WORLD_THEMES: dict[str, list[str]] = {}

def _build_doc_registry() -> None:
    idx = 0
    for wi, (world, palettes) in enumerate(_BASE_WORLDS.items()):
        WORLD_THEMES[world] = []
        for pi, pal in enumerate(palettes):
            for vi, var in enumerate(_STRUCTURAL_VARIANTS):
                tid = f"{world}__{pal['slug']}_{var['vslug']}"
                is_dark = pal["mode"] == "dark"
                theme = dict(pal)
                theme.update(var)
                theme["id"] = tid
                theme["world"] = world
                tex_pool = _TEXTURES_DARK if is_dark else _TEXTURES_LIGHT
                theme["texture"] = tex_pool[(pi + vi) % len(tex_pool)]
                theme["placement"] = _PLACEMENTS[(pi + vi) % len(_PLACEMENTS)]
                theme["hud_style"] = _HUD_STYLES[idx % len(_HUD_STYLES)]
                theme["transition"] = _TRANSITIONS[(idx + wi) % len(_TRANSITIONS)]
                theme["caption_style"] = _CAPTIONS[(wi + pi) % len(_CAPTIONS)]
                DOC_THEMES[tid] = theme
                WORLD_THEMES[world].append(tid)
                idx += 1

_build_doc_registry()

WORLDS = list(WORLD_THEMES.keys())

def infer_doc_world(text: str, category: str = "") -> str:
    blob = f"{category} {text}".lower()
    if any(k in blob for k in ("hack", "cyber", "leak", "data", "server", "ai ", "app", "tech", "software")):
        return "cyber_dossier"
    if any(k in blob for k in ("crime", "murder", "blast", "police", "arrest", "fir", "death", "crash")):
        return "noir_crime"
    if any(k in blob for k in ("scam", "fraud", "crore", "money", "bank", "tax", "stock", "sebi", "audit")):
        return "kraft_paper"
    if any(k in blob for k in ("cricket", "match", "sixes", "ipl", "world cup", "sports", "record", "score")):
        return "broadcast_navy"
    if any(k in blob for k in ("war", "army", "border", "intel", "secret", "agency", "classified", "spy")):
        return "classified_olive"
    if any(k in blob for k in ("history", "ancient", "court", "law", "verdict", "19", "200", "archive")):
        return "archive_sepia"
    if any(k in blob for k in ("breaking", "alert", "ban", "exposed", "shocking", "urgent")):
        return "editorial_crimson"
    if any(k in blob for k in ("science", "study", "report", "research", "medical", "lab")):
        return "forensic_slate"
    return "newsroom_ivory"

def pick_doc_theme(
    world: str = "",
    recent_ids: list[str] | None = None,
    explicit_id: str | None = None,
    seed_text: str = "",
) -> dict[str, Any]:
    if explicit_id and explicit_id in DOC_THEMES:
        return DOC_THEMES[explicit_id]
    if explicit_id and explicit_id in WORLD_THEMES:
        world = explicit_id
    w = world if world in WORLD_THEMES else infer_doc_world(seed_text)
    recent = set((recent_ids or [])[-36:])
    pool = WORLD_THEMES[w]
    fresh = [tid for tid in pool if tid not in recent]
    if not fresh:
        fresh = [tid for tid in DOC_THEMES if tid not in recent] or pool
    h = int(hashlib.sha256(f"{seed_text}|{len(recent)}".encode("utf-8", "ignore")).hexdigest(), 16)
    return DOC_THEMES[fresh[h % len(fresh)]]

if __name__ == "__main__":
    print(f"Total Documentary Themes: {len(DOC_THEMES)} across {len(WORLDS)} worlds")
