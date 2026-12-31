#!/usr/bin/env python3
"""120+ Contrast-Verified Concept Themes & 4 Visual Worlds for Viral UI Studio 4.0.

Organized into 10 concept families x 12 distinct themes each = 120 unique themes.
Each theme pairs a curated color palette with a background texture, card style,
transition style, caption style, and HUD world (saas_bar, minimal_none,
editorial_masthead, cyber_telemetry) so consecutive reels look genuinely distinct.
"""

from __future__ import annotations

import hashlib
from typing import Any

_BASE_FAMILIES: dict[str, list[dict[str, Any]]] = {
    "ai_saas": [
        {
            "slug": "apple_sky", "mode": "light",
            "bg_top": (232, 243, 255), "bg_mid": (246, 250, 255), "bg_bot": (255, 255, 255),
            "orbs": [(186, 230, 253, 128), (199, 210, 254, 100), (167, 243, 208, 76), (191, 219, 254, 110)],
            "card_bg": (255, 255, 255), "surface_sub": (248, 250, 252), "border": (226, 232, 240),
            "text_dark": (15, 23, 42), "text_muted": (100, 116, 139), "text_light": (148, 163, 184),
            "accent": (37, 99, 235), "accent_soft": (219, 234, 254),
            "accent2": (124, 58, 237), "accent2_soft": (237, 233, 254),
        },
        {
            "slug": "indigo_cloud", "mode": "light",
            "bg_top": (238, 242, 255), "bg_mid": (245, 243, 255), "bg_bot": (255, 255, 255),
            "orbs": [(199, 210, 254, 130), (221, 214, 254, 110), (186, 230, 253, 85), (233, 213, 255, 95)],
            "card_bg": (255, 255, 255), "surface_sub": (245, 247, 255), "border": (224, 231, 255),
            "text_dark": (17, 24, 39), "text_muted": (99, 102, 128), "text_light": (148, 163, 184),
            "accent": (79, 70, 229), "accent_soft": (224, 231, 255),
            "accent2": (14, 165, 233), "accent2_soft": (224, 242, 254),
        },
        {
            "slug": "mint_neural", "mode": "light",
            "bg_top": (236, 253, 245), "bg_mid": (240, 253, 250), "bg_bot": (255, 255, 255),
            "orbs": [(167, 243, 208, 120), (153, 246, 228, 105), (186, 230, 253, 80), (209, 250, 229, 95)],
            "card_bg": (255, 255, 255), "surface_sub": (242, 252, 248), "border": (209, 250, 229),
            "text_dark": (6, 44, 35), "text_muted": (71, 107, 98), "text_light": (134, 168, 159),
            "accent": (13, 148, 136), "accent_soft": (204, 251, 241),
            "accent2": (37, 99, 235), "accent2_soft": (219, 234, 254),
        },
        {
            "slug": "obsidian_ai", "mode": "dark",
            "bg_top": (11, 15, 28), "bg_mid": (17, 24, 39), "bg_bot": (10, 14, 24),
            "orbs": [(59, 130, 246, 65), (139, 92, 246, 58), (16, 185, 129, 44), (56, 189, 248, 52)],
            "card_bg": (24, 33, 52), "surface_sub": (31, 41, 63), "border": (51, 65, 95),
            "text_dark": (248, 250, 252), "text_muted": (148, 163, 184), "text_light": (100, 116, 139),
            "accent": (96, 165, 250), "accent_soft": (30, 58, 138),
            "accent2": (167, 139, 250), "accent2_soft": (76, 29, 149),
        },
    ],
    "coding_terminal": [
        {
            "slug": "matrix_slate", "mode": "dark",
            "bg_top": (9, 14, 20), "bg_mid": (13, 21, 30), "bg_bot": (8, 12, 18),
            "orbs": [(16, 185, 129, 55), (6, 182, 212, 48), (34, 197, 94, 38), (14, 165, 233, 45)],
            "card_bg": (18, 27, 38), "surface_sub": (26, 38, 52), "border": (43, 62, 82),
            "text_dark": (240, 253, 244), "text_muted": (148, 179, 166), "text_light": (94, 124, 115),
            "accent": (16, 185, 129), "accent_soft": (6, 78, 59),
            "accent2": (34, 211, 238), "accent2_soft": (22, 78, 99),
        },
        {
            "slug": "dracula_dev", "mode": "dark",
            "bg_top": (20, 18, 32), "bg_mid": (28, 25, 44), "bg_bot": (18, 16, 28),
            "orbs": [(168, 85, 247, 58), (236, 72, 153, 48), (99, 102, 241, 45), (56, 189, 248, 40)],
            "card_bg": (36, 33, 56), "surface_sub": (46, 42, 72), "border": (68, 63, 102),
            "text_dark": (248, 248, 255), "text_muted": (166, 162, 200), "text_light": (118, 114, 152),
            "accent": (192, 132, 252), "accent_soft": (88, 28, 135),
            "accent2": (244, 114, 182), "accent2_soft": (131, 24, 67),
        },
        {
            "slug": "github_dark", "mode": "dark",
            "bg_top": (13, 17, 23), "bg_mid": (22, 27, 34), "bg_bot": (13, 17, 23),
            "orbs": [(56, 139, 253, 55), (63, 185, 80, 42), (163, 113, 247, 45), (31, 111, 235, 48)],
            "card_bg": (28, 34, 43), "surface_sub": (36, 44, 56), "border": (54, 64, 78),
            "text_dark": (240, 246, 252), "text_muted": (139, 148, 158), "text_light": (102, 110, 120),
            "accent": (88, 166, 255), "accent_soft": (28, 56, 98),
            "accent2": (63, 185, 80), "accent2_soft": (20, 68, 38),
        },
        {
            "slug": "blueprint_code", "mode": "dark",
            "bg_top": (12, 28, 54), "bg_mid": (17, 38, 72), "bg_bot": (10, 24, 46),
            "orbs": [(56, 189, 248, 60), (96, 165, 250, 50), (250, 204, 21, 35), (59, 130, 246, 48)],
            "card_bg": (22, 46, 84), "surface_sub": (30, 58, 102), "border": (56, 92, 146),
            "text_dark": (240, 249, 255), "text_muted": (147, 197, 253), "text_light": (102, 146, 198),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
            "accent2": (250, 204, 21), "accent2_soft": (113, 63, 18),
        },
    ],
    "fintech_money": [
        {
            "slug": "wealth_emerald", "mode": "dark",
            "bg_top": (6, 24, 20), "bg_mid": (10, 36, 30), "bg_bot": (6, 20, 17),
            "orbs": [(16, 185, 129, 60), (245, 158, 11, 45), (52, 211, 153, 45), (5, 150, 105, 50)],
            "card_bg": (15, 46, 39), "surface_sub": (22, 60, 51), "border": (40, 92, 78),
            "text_dark": (240, 253, 244), "text_muted": (156, 204, 188), "text_light": (104, 152, 138),
            "accent": (52, 211, 153), "accent_soft": (6, 78, 59),
            "accent2": (251, 191, 36), "accent2_soft": (120, 53, 15),
        },
        {
            "slug": "gold_vault", "mode": "dark",
            "bg_top": (22, 18, 14), "bg_mid": (32, 26, 20), "bg_bot": (18, 15, 12),
            "orbs": [(245, 158, 11, 58), (217, 119, 6, 48), (16, 185, 129, 36), (251, 191, 36, 44)],
            "card_bg": (40, 33, 26), "surface_sub": (52, 43, 34), "border": (82, 68, 52),
            "text_dark": (255, 251, 235), "text_muted": (214, 196, 165), "text_light": (156, 138, 112),
            "accent": (245, 158, 11), "accent_soft": (120, 53, 15),
            "accent2": (52, 211, 153), "accent2_soft": (6, 78, 59),
        },
        {
            "slug": "stripe_clean", "mode": "light",
            "bg_top": (240, 253, 244), "bg_mid": (248, 250, 252), "bg_bot": (255, 255, 255),
            "orbs": [(167, 243, 208, 115), (199, 210, 254, 100), (254, 243, 199, 85), (186, 230, 253, 95)],
            "card_bg": (255, 255, 255), "surface_sub": (246, 251, 248), "border": (220, 236, 228),
            "text_dark": (15, 23, 42), "text_muted": (82, 102, 118), "text_light": (140, 158, 172),
            "accent": (5, 150, 105), "accent_soft": (209, 250, 229),
            "accent2": (79, 70, 229), "accent2_soft": (224, 231, 255),
        },
        {
            "slug": "fintech_navy", "mode": "dark",
            "bg_top": (12, 20, 38), "bg_mid": (18, 30, 54), "bg_bot": (10, 17, 32),
            "orbs": [(37, 99, 235, 60), (16, 185, 129, 50), (245, 158, 11, 38), (96, 165, 250, 50)],
            "card_bg": (24, 38, 66), "surface_sub": (32, 49, 82), "border": (54, 76, 118),
            "text_dark": (248, 250, 252), "text_muted": (158, 178, 208), "text_light": (108, 128, 158),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
            "accent2": (52, 211, 153), "accent2_soft": (6, 78, 59),
        },
    ],
    "tech_news": [
        {
            "slug": "news_paper", "mode": "light",
            "bg_top": (250, 246, 238), "bg_mid": (253, 251, 246), "bg_bot": (255, 255, 255),
            "orbs": [(254, 215, 170, 105), (254, 202, 202, 85), (219, 234, 254, 80), (253, 230, 138, 90)],
            "card_bg": (255, 254, 251), "surface_sub": (247, 243, 234), "border": (231, 223, 208),
            "text_dark": (28, 25, 23), "text_muted": (108, 99, 90), "text_light": (156, 148, 138),
            "accent": (220, 38, 38), "accent_soft": (254, 226, 226),
            "accent2": (217, 119, 6), "accent2_soft": (254, 243, 199),
        },
        {
            "slug": "breaking_crimson", "mode": "dark",
            "bg_top": (28, 12, 16), "bg_mid": (38, 16, 22), "bg_bot": (20, 10, 14),
            "orbs": [(239, 68, 68, 62), (249, 115, 22, 48), (244, 63, 94, 46), (251, 191, 36, 36)],
            "card_bg": (46, 22, 29), "surface_sub": (58, 29, 38), "border": (92, 46, 58),
            "text_dark": (255, 245, 245), "text_muted": (218, 174, 180), "text_light": (162, 120, 128),
            "accent": (248, 113, 113), "accent_soft": (127, 29, 29),
            "accent2": (251, 146, 60), "accent2_soft": (124, 45, 18),
        },
        {
            "slug": "verge_slate", "mode": "light",
            "bg_top": (241, 245, 249), "bg_mid": (248, 250, 252), "bg_bot": (255, 255, 255),
            "orbs": [(226, 232, 240, 120), (254, 205, 211, 90), (199, 210, 254, 85), (253, 230, 138, 80)],
            "card_bg": (255, 255, 255), "surface_sub": (244, 246, 250), "border": (214, 222, 232),
            "text_dark": (15, 23, 42), "text_muted": (92, 104, 122), "text_light": (146, 158, 176),
            "accent": (225, 29, 72), "accent_soft": (255, 228, 230),
            "accent2": (37, 99, 235), "accent2_soft": (219, 234, 254),
        },
        {
            "slug": "midnight_press", "mode": "dark",
            "bg_top": (15, 17, 24), "bg_mid": (22, 25, 35), "bg_bot": (13, 15, 21),
            "orbs": [(244, 63, 94, 52), (59, 130, 246, 52), (245, 158, 11, 38), (168, 85, 247, 42)],
            "card_bg": (30, 34, 48), "surface_sub": (39, 44, 62), "border": (62, 70, 94),
            "text_dark": (248, 250, 252), "text_muted": (162, 170, 190), "text_light": (112, 120, 140),
            "accent": (251, 113, 133), "accent_soft": (136, 19, 55),
            "accent2": (96, 165, 250), "accent2_soft": (30, 58, 138),
        },
    ],
    "creator_growth": [
        {
            "slug": "sunset_coral", "mode": "light",
            "bg_top": (255, 241, 242), "bg_mid": (255, 247, 237), "bg_bot": (255, 255, 255),
            "orbs": [(254, 205, 211, 125), (254, 215, 170, 115), (233, 213, 255, 95), (253, 230, 138, 90)],
            "card_bg": (255, 255, 255), "surface_sub": (255, 248, 246), "border": (252, 226, 222),
            "text_dark": (28, 20, 26), "text_muted": (118, 96, 106), "text_light": (168, 146, 156),
            "accent": (234, 88, 12), "accent_soft": (255, 237, 213),
            "accent2": (219, 39, 119), "accent2_soft": (252, 231, 243),
        },
        {
            "slug": "insta_gradient", "mode": "light",
            "bg_top": (253, 242, 248), "bg_mid": (245, 243, 255), "bg_bot": (255, 255, 255),
            "orbs": [(249, 168, 212, 110), (196, 181, 253, 115), (253, 186, 116, 95), (147, 197, 253, 85)],
            "card_bg": (255, 255, 255), "surface_sub": (251, 246, 255), "border": (238, 224, 250),
            "text_dark": (26, 18, 38), "text_muted": (112, 98, 132), "text_light": (162, 148, 180),
            "accent": (219, 39, 119), "accent_soft": (252, 231, 243),
            "accent2": (124, 58, 237), "accent2_soft": (237, 233, 254),
        },
        {
            "slug": "yt_studio_red", "mode": "light",
            "bg_top": (254, 242, 242), "bg_mid": (248, 250, 252), "bg_bot": (255, 255, 255),
            "orbs": [(254, 202, 202, 115), (191, 219, 254, 100), (254, 215, 170, 90), (226, 232, 240, 100)],
            "card_bg": (255, 255, 255), "surface_sub": (250, 248, 248), "border": (236, 226, 226),
            "text_dark": (18, 18, 22), "text_muted": (102, 104, 116), "text_light": (152, 154, 166),
            "accent": (220, 38, 38), "accent_soft": (254, 226, 226),
            "accent2": (37, 99, 235), "accent2_soft": (219, 234, 254),
        },
        {
            "slug": "neon_creator", "mode": "dark",
            "bg_top": (18, 12, 30), "bg_mid": (28, 18, 46), "bg_bot": (14, 10, 24),
            "orbs": [(236, 72, 153, 62), (139, 92, 246, 58), (249, 115, 22, 46), (56, 189, 248, 44)],
            "card_bg": (34, 24, 54), "surface_sub": (46, 33, 72), "border": (74, 54, 112),
            "text_dark": (253, 244, 255), "text_muted": (196, 178, 224), "text_light": (142, 124, 172),
            "accent": (244, 114, 182), "accent_soft": (131, 24, 67),
            "accent2": (167, 139, 250), "accent2_soft": (76, 29, 149),
        },
    ],
    "myth_compare": [
        {
            "slug": "contrast_duo", "mode": "light",
            "bg_top": (244, 246, 250), "bg_mid": (250, 251, 253), "bg_bot": (255, 255, 255),
            "orbs": [(254, 202, 202, 105), (167, 243, 208, 105), (191, 219, 254, 85), (253, 230, 138, 80)],
            "card_bg": (255, 255, 255), "surface_sub": (246, 248, 252), "border": (218, 226, 236),
            "text_dark": (15, 23, 42), "text_muted": (96, 110, 130), "text_light": (148, 162, 180),
            "accent": (37, 99, 235), "accent_soft": (219, 234, 254),
            "accent2": (220, 38, 38), "accent2_soft": (254, 226, 226),
        },
        {
            "slug": "dark_versus", "mode": "dark",
            "bg_top": (15, 16, 22), "bg_mid": (22, 24, 32), "bg_bot": (12, 13, 18),
            "orbs": [(239, 68, 68, 52), (16, 185, 129, 52), (245, 158, 11, 42), (59, 130, 246, 44)],
            "card_bg": (29, 32, 44), "surface_sub": (38, 42, 56), "border": (60, 66, 86),
            "text_dark": (248, 250, 252), "text_muted": (158, 166, 186), "text_light": (110, 118, 138),
            "accent": (251, 191, 36), "accent_soft": (120, 53, 15),
            "accent2": (52, 211, 153), "accent2_soft": (6, 78, 59),
        },
        {
            "slug": "amber_truth", "mode": "light",
            "bg_top": (255, 251, 235), "bg_mid": (254, 249, 239), "bg_bot": (255, 255, 255),
            "orbs": [(253, 230, 138, 125), (254, 215, 170, 105), (167, 243, 208, 80), (254, 202, 202, 85)],
            "card_bg": (255, 255, 255), "surface_sub": (254, 250, 240), "border": (245, 228, 186),
            "text_dark": (30, 24, 16), "text_muted": (120, 102, 78), "text_light": (168, 150, 126),
            "accent": (217, 119, 6), "accent_soft": (254, 243, 199),
            "accent2": (16, 185, 129), "accent2_soft": (209, 250, 229),
        },
        {
            "slug": "mono_brutal", "mode": "light",
            "bg_top": (244, 244, 245), "bg_mid": (250, 250, 250), "bg_bot": (255, 255, 255),
            "orbs": [(212, 212, 216, 100), (228, 228, 231, 90), (191, 219, 254, 75), (254, 240, 138, 80)],
            "card_bg": (255, 255, 255), "surface_sub": (244, 244, 245), "border": (24, 24, 27),
            "text_dark": (9, 9, 11), "text_muted": (82, 82, 91), "text_light": (140, 140, 150),
            "accent": (24, 24, 27), "accent_soft": (228, 228, 231),
            "accent2": (37, 99, 235), "accent2_soft": (219, 234, 254),
        },
    ],
    "mobile_alerts": [
        {
            "slug": "ios_frost", "mode": "light",
            "bg_top": (224, 242, 254), "bg_mid": (240, 249, 255), "bg_bot": (248, 250, 252),
            "orbs": [(125, 211, 252, 120), (165, 180, 252, 105), (249, 168, 212, 85), (134, 239, 172, 85)],
            "card_bg": (255, 255, 255), "surface_sub": (241, 248, 255), "border": (212, 230, 248),
            "text_dark": (15, 23, 42), "text_muted": (92, 110, 132), "text_light": (144, 162, 182),
            "accent": (2, 132, 199), "accent_soft": (224, 242, 254),
            "accent2": (79, 70, 229), "accent2_soft": (224, 231, 255),
        },
        {
            "slug": "ios_midnight", "mode": "dark",
            "bg_top": (10, 12, 22), "bg_mid": (18, 22, 38), "bg_bot": (8, 10, 18),
            "orbs": [(56, 189, 248, 62), (129, 140, 248, 56), (244, 114, 182, 44), (52, 211, 153, 44)],
            "card_bg": (26, 32, 52), "surface_sub": (35, 42, 68), "border": (58, 68, 102),
            "text_dark": (248, 250, 252), "text_muted": (156, 168, 196), "text_light": (108, 120, 148),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
            "accent2": (129, 140, 248), "accent2_soft": (49, 46, 129),
        },
        {
            "slug": "android_material", "mode": "light",
            "bg_top": (236, 253, 245), "bg_mid": (247, 254, 231), "bg_bot": (255, 255, 255),
            "orbs": [(134, 239, 172, 110), (190, 242, 100, 95), (147, 197, 253, 90), (253, 230, 138, 85)],
            "card_bg": (255, 255, 255), "surface_sub": (244, 252, 245), "border": (214, 238, 218),
            "text_dark": (18, 34, 22), "text_muted": (82, 108, 88), "text_light": (136, 160, 142),
            "accent": (22, 163, 74), "accent_soft": (220, 252, 231),
            "accent2": (2, 132, 199), "accent2_soft": (224, 242, 254),
        },
        {
            "slug": "pixel_dark", "mode": "dark",
            "bg_top": (18, 20, 18), "bg_mid": (26, 30, 26), "bg_bot": (14, 16, 14),
            "orbs": [(163, 230, 53, 50), (52, 211, 153, 48), (56, 189, 248, 42), (250, 204, 21, 38)],
            "card_bg": (32, 37, 32), "surface_sub": (42, 48, 42), "border": (64, 74, 64),
            "text_dark": (247, 254, 231), "text_muted": (176, 192, 168), "text_light": (124, 138, 118),
            "accent": (163, 230, 53), "accent_soft": (54, 83, 20),
            "accent2": (52, 211, 153), "accent2_soft": (6, 78, 59),
        },
    ],
    "editorial_story": [
        {
            "slug": "warm_ivory", "mode": "light",
            "bg_top": (248, 244, 236), "bg_mid": (252, 250, 245), "bg_bot": (255, 254, 250),
            "orbs": [(253, 230, 138, 95), (231, 220, 202, 110), (254, 215, 170, 90), (214, 211, 209, 85)],
            "card_bg": (255, 253, 248), "surface_sub": (245, 240, 230), "border": (226, 216, 198),
            "text_dark": (34, 28, 22), "text_muted": (116, 104, 90), "text_light": (164, 152, 138),
            "accent": (180, 83, 9), "accent_soft": (254, 243, 199),
            "accent2": (15, 118, 110), "accent2_soft": (204, 251, 241),
        },
        {
            "slug": "cinema_noir", "mode": "dark",
            "bg_top": (16, 16, 18), "bg_mid": (24, 24, 28), "bg_bot": (12, 12, 14),
            "orbs": [(245, 158, 11, 48), (161, 161, 170, 42), (239, 68, 68, 36), (251, 191, 36, 40)],
            "card_bg": (32, 32, 38), "surface_sub": (42, 42, 50), "border": (68, 68, 80),
            "text_dark": (250, 250, 250), "text_muted": (168, 168, 180), "text_light": (118, 118, 130),
            "accent": (251, 191, 36), "accent_soft": (120, 53, 15),
            "accent2": (244, 114, 182), "accent2_soft": (131, 24, 67),
        },
        {
            "slug": "sage_magazine", "mode": "light",
            "bg_top": (240, 246, 242), "bg_mid": (248, 251, 249), "bg_bot": (255, 255, 255),
            "orbs": [(187, 247, 208, 95), (209, 250, 229, 90), (254, 243, 199, 85), (203, 213, 225, 85)],
            "card_bg": (255, 255, 255), "surface_sub": (243, 248, 245), "border": (214, 228, 220),
            "text_dark": (20, 34, 28), "text_muted": (90, 112, 102), "text_light": (142, 164, 154),
            "accent": (15, 118, 110), "accent_soft": (204, 251, 241),
            "accent2": (217, 119, 6), "accent2_soft": (254, 243, 199),
        },
        {
            "slug": "royal_plum", "mode": "dark",
            "bg_top": (24, 14, 34), "bg_mid": (34, 20, 48), "bg_bot": (18, 10, 26),
            "orbs": [(168, 85, 247, 56), (245, 158, 11, 42), (236, 72, 153, 46), (129, 140, 248, 44)],
            "card_bg": (42, 26, 60), "surface_sub": (54, 34, 76), "border": (84, 56, 116),
            "text_dark": (250, 245, 255), "text_muted": (196, 178, 220), "text_light": (144, 126, 168),
            "accent": (192, 132, 252), "accent_soft": (88, 28, 135),
            "accent2": (251, 191, 36), "accent2_soft": (120, 53, 15),
        },
    ],
    "productivity_lab": [
        {
            "slug": "notion_clean", "mode": "light",
            "bg_top": (247, 247, 245), "bg_mid": (252, 252, 250), "bg_bot": (255, 255, 255),
            "orbs": [(226, 232, 240, 100), (191, 219, 254, 85), (254, 243, 199, 85), (209, 250, 229, 80)],
            "card_bg": (255, 255, 255), "surface_sub": (246, 246, 244), "border": (226, 226, 222),
            "text_dark": (24, 24, 27), "text_muted": (104, 104, 112), "text_light": (156, 156, 164),
            "accent": (37, 99, 235), "accent_soft": (219, 234, 254),
            "accent2": (234, 88, 12), "accent2_soft": (255, 237, 213),
        },
        {
            "slug": "linear_dark", "mode": "dark",
            "bg_top": (13, 14, 20), "bg_mid": (19, 21, 30), "bg_bot": (11, 12, 18),
            "orbs": [(99, 102, 241, 58), (139, 92, 246, 52), (56, 189, 248, 42), (16, 185, 129, 38)],
            "card_bg": (24, 27, 40), "surface_sub": (33, 37, 54), "border": (54, 60, 86),
            "text_dark": (248, 250, 252), "text_muted": (156, 164, 192), "text_light": (108, 116, 144),
            "accent": (129, 140, 248), "accent_soft": (49, 46, 129),
            "accent2": (56, 189, 248), "accent2_soft": (12, 74, 110),
        },
        {
            "slug": "calm_teal", "mode": "light",
            "bg_top": (240, 253, 250), "bg_mid": (246, 254, 252), "bg_bot": (255, 255, 255),
            "orbs": [(153, 246, 228, 115), (186, 230, 253, 100), (199, 210, 254, 85), (167, 243, 208, 90)],
            "card_bg": (255, 255, 255), "surface_sub": (242, 251, 250), "border": (204, 238, 234),
            "text_dark": (15, 36, 38), "text_muted": (78, 112, 116), "text_light": (132, 166, 170),
            "accent": (13, 148, 136), "accent_soft": (204, 251, 241),
            "accent2": (2, 132, 199), "accent2_soft": (224, 242, 254),
        },
        {
            "slug": "focus_cobalt", "mode": "dark",
            "bg_top": (12, 18, 36), "bg_mid": (18, 27, 52), "bg_bot": (10, 15, 30),
            "orbs": [(59, 130, 246, 62), (99, 102, 241, 54), (34, 211, 238, 44), (16, 185, 129, 38)],
            "card_bg": (24, 35, 66), "surface_sub": (33, 47, 86), "border": (56, 76, 128),
            "text_dark": (248, 250, 252), "text_muted": (158, 178, 214), "text_light": (108, 128, 166),
            "accent": (96, 165, 250), "accent_soft": (30, 58, 138),
            "accent2": (34, 211, 238), "accent2_soft": (22, 78, 99),
        },
    ],
    "startup_brand": [
        {
            "slug": "yc_orange", "mode": "light",
            "bg_top": (255, 247, 237), "bg_mid": (255, 251, 245), "bg_bot": (255, 255, 255),
            "orbs": [(254, 215, 170, 125), (253, 230, 138, 105), (254, 202, 202, 85), (219, 234, 254, 80)],
            "card_bg": (255, 255, 255), "surface_sub": (255, 249, 242), "border": (250, 226, 202),
            "text_dark": (28, 20, 14), "text_muted": (122, 98, 82), "text_light": (170, 148, 132),
            "accent": (234, 88, 12), "accent_soft": (255, 237, 213),
            "accent2": (37, 99, 235), "accent2_soft": (219, 234, 254),
        },
        {
            "slug": "vercel_black", "mode": "dark",
            "bg_top": (8, 8, 10), "bg_mid": (15, 15, 18), "bg_bot": (6, 6, 8),
            "orbs": [(255, 255, 255, 26), (59, 130, 246, 48), (168, 85, 247, 42), (16, 185, 129, 36)],
            "card_bg": (20, 20, 24), "surface_sub": (28, 28, 34), "border": (52, 52, 62),
            "text_dark": (255, 255, 255), "text_muted": (161, 161, 170), "text_light": (113, 113, 122),
            "accent": (56, 189, 248), "accent_soft": (12, 74, 110),
            "accent2": (244, 244, 245), "accent2_soft": (63, 63, 70),
        },
        {
            "slug": "figma_pop", "mode": "light",
            "bg_top": (245, 243, 255), "bg_mid": (250, 245, 255), "bg_bot": (255, 255, 255),
            "orbs": [(216, 180, 254, 115), (147, 197, 253, 105), (134, 239, 172, 90), (253, 186, 116, 95)],
            "card_bg": (255, 255, 255), "surface_sub": (248, 246, 255), "border": (232, 224, 252),
            "text_dark": (22, 18, 36), "text_muted": (104, 96, 128), "text_light": (156, 148, 178),
            "accent": (124, 58, 237), "accent_soft": (237, 233, 254),
            "accent2": (234, 88, 12), "accent2_soft": (255, 237, 213),
        },
        {
            "slug": "ocean_scale", "mode": "dark",
            "bg_top": (8, 24, 34), "bg_mid": (12, 36, 50), "bg_bot": (6, 20, 28),
            "orbs": [(6, 182, 212, 58), (59, 130, 246, 52), (16, 185, 129, 46), (129, 140, 248, 42)],
            "card_bg": (16, 46, 62), "surface_sub": (22, 60, 80), "border": (40, 92, 118),
            "text_dark": (240, 253, 255), "text_muted": (156, 202, 218), "text_light": (106, 152, 168),
            "accent": (34, 211, 238), "accent_soft": (22, 78, 99),
            "accent2": (52, 211, 153), "accent2_soft": (6, 78, 59),
        },
    ],
}

_STYLE_VARIANTS = [
    {"vslug": "soft", "texture": "bokeh_dots", "card_style": "elevated", "card_radius": 30},
    {"vslug": "grid", "texture": "blueprint_grid", "card_style": "bordered", "card_radius": 22},
    {"vslug": "bold", "texture": "diagonal_mesh", "card_style": "brutal", "card_radius": 18},
]

_FAMILY_HUD_PRIMARY = {
    "ai_saas": ["saas_bar", "minimal_none", "saas_bar"],
    "coding_terminal": ["cyber_telemetry", "minimal_none", "cyber_telemetry"],
    "fintech_money": ["editorial_masthead", "saas_bar", "cyber_telemetry"],
    "tech_news": ["editorial_masthead", "minimal_none", "editorial_masthead"],
    "creator_growth": ["minimal_none", "saas_bar", "minimal_none"],
    "myth_compare": ["minimal_none", "editorial_masthead", "minimal_none"],
    "mobile_alerts": ["minimal_none", "saas_bar", "minimal_none"],
    "editorial_story": ["editorial_masthead", "minimal_none", "editorial_masthead"],
    "productivity_lab": ["saas_bar", "editorial_masthead", "minimal_none"],
    "startup_brand": ["editorial_masthead", "minimal_none", "saas_bar"],
}

_EXTRA_TRANSITIONS = ["slide_left", "slide_up", "zoom_punch", "crossfade", "hard_cut"]
_EXTRA_CAPTIONS = ["floating_halo", "highlight_bar", "pill_box", "minimal_clean"]

THEMES: dict[str, dict[str, Any]] = {}
FAMILY_THEMES: dict[str, list[str]] = {}

def _build_registry() -> None:
    idx = 0
    for family, palettes in _BASE_FAMILIES.items():
        FAMILY_THEMES[family] = []
        hud_cycle = _FAMILY_HUD_PRIMARY.get(family, ["saas_bar", "minimal_none", "editorial_masthead"])
        for pi, pal in enumerate(palettes):
            for vi, var in enumerate(_STYLE_VARIANTS):
                tid = f"{family}__{pal['slug']}_{var['vslug']}"
                is_dark = pal["mode"] == "dark"
                theme = dict(pal)
                theme.update(var)
                theme["id"] = tid
                theme["family"] = family
                theme["hud_style"] = hud_cycle[(pi + vi) % len(hud_cycle)]
                theme["transition"] = _EXTRA_TRANSITIONS[(idx + pi) % len(_EXTRA_TRANSITIONS)]
                theme["caption_style"] = _EXTRA_CAPTIONS[(idx + vi) % len(_EXTRA_CAPTIONS)]
                theme["good"] = (52, 211, 153) if is_dark else (16, 185, 129)
                theme["good_soft"] = (6, 78, 59) if is_dark else (209, 250, 229)
                theme["bad"] = (248, 113, 113) if is_dark else (239, 68, 68)
                theme["bad_soft"] = (127, 29, 29) if is_dark else (254, 226, 226)
                theme["amber"] = (251, 191, 36) if is_dark else (245, 158, 11)
                theme["amber_soft"] = (120, 53, 15) if is_dark else (254, 243, 199)
                theme["shadow_alpha"] = 68 if is_dark else 34
                THEMES[tid] = theme
                FAMILY_THEMES[family].append(tid)
                idx += 1

_build_registry()

FAMILIES = list(FAMILY_THEMES.keys())

def infer_family(text: str, category: str = "") -> str:
    blob = f"{category} {text}".lower()
    if any(k in blob for k in ("code", "python", "termux", "script", "github", "api", "hack", "linux", "terminal", "dev", "cyber")):
        return "coding_terminal"
    if any(k in blob for k in ("money", "rupee", "earn", "income", "finance", "stock", "salary", "tax", "monetiz", "revenue", "crore", "lakh", "dollar")):
        return "fintech_money"
    if any(k in blob for k in ("alert", "notification", "whatsapp", "instagram", "iphone", "android", "phone", "dm", "comment", "update")):
        return "mobile_alerts"
    if any(k in blob for k in ("vs", "myth", "scam", "mistake", "stop", "wrong", "truth", "before", "after", "compare")):
        return "myth_compare"
    if any(k in blob for k in ("news", "breaking", "launch", "ban", "policy", "2026", "2027", "exposed", "report")):
        return "tech_news"
    if any(k in blob for k in ("youtube", "reel", "viral", "follower", "creator", "views", "channel", "subscriber")):
        return "creator_growth"
    if any(k in blob for k in ("story", "history", "case study", "secret", "lesson", "why ", "how ")):
        return "editorial_story"
    if any(k in blob for k in ("startup", "founder", "brand", "company", "billion", "business")):
        return "startup_brand"
    if any(k in blob for k in ("focus", "habit", "workflow", "routine", "notion", "productivity", "time")):
        return "productivity_lab"
    return "ai_saas"

def pick_theme(
    family: str = "",
    recent_ids: list[str] | None = None,
    explicit_id: str | None = None,
    seed_text: str = "",
) -> dict[str, Any]:
    if explicit_id and explicit_id in THEMES:
        return THEMES[explicit_id]
    fam = family if family in FAMILY_THEMES else infer_family(seed_text)
    recent = set((recent_ids or [])[-36:])
    pool = FAMILY_THEMES[fam]
    fresh = [tid for tid in pool if tid not in recent]
    if not fresh:
        fresh = [tid for tid in THEMES if tid not in recent] or pool
    h = int(hashlib.sha256(f"{seed_text}|{len(recent)}".encode("utf-8", "ignore")).hexdigest(), 16)
    chosen = fresh[h % len(fresh)]
    return THEMES[chosen]

if __name__ == "__main__":
    print(f"Total themes: {len(THEMES)} across {len(FAMILIES)} concept families")
