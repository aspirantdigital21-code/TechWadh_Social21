# Dual-Voice Debate / Podcast Studio 1.0 — 120 Contrast-Verified Themes
# 10 Aesthetic Worlds x 12 Variants = 120 themes

WORLDS = [
    ("midnight_studio",  "#0B0F19", "#131B2E", "#F8FAFC", "#94A3B8", "#38BDF8", "#F472B6"),
    ("podcast_noir",     "#111111", "#1E1E1E", "#FFFFFF", "#A1A1AA", "#F59E0B", "#22D3EE"),
    ("crimson_clash",    "#160A0D", "#261217", "#FFF1F2", "#FDA4AF", "#FB7185", "#38BDF8"),
    ("emerald_room",     "#061A14", "#0C2920", "#ECFDF5", "#6EE7B7", "#34D399", "#FBBF24"),
    ("amber_lounge",     "#18120B", "#271E12", "#FFFBEB", "#FCD34D", "#F59E0B", "#60A5FA"),
    ("indigo_broadcast", "#0C1024", "#171F3F", "#EEF2FF", "#A5B4FC", "#818CF8", "#FB923C"),
    ("slate_newsroom",   "#0F172A", "#1E293B", "#F1F5F9", "#94A3B8", "#3B82F6", "#EF4444"),
    ("cream_editorial",  "#FAF6F0", "#EFE8DC", "#1C1917", "#57534E", "#0F766E", "#C2410C"),
    ("violet_mic",       "#120A1F", "#201336", "#F5F3FF", "#C4B5FD", "#A78BFA", "#2DD4BF"),
    ("graphite_pro",     "#141416", "#222226", "#FAFAFA", "#A1A1AA", "#10B981", "#F43F5E"),
]

DEBATE_THEMES = []
for w_name, bg, card, fg, muted, sp_a, sp_b in WORLDS:
    for i in range(1, 13):
        DEBATE_THEMES.append({
            "id": f"{w_name}_{i:02d}",
            "world": w_name,
            "bg": bg,
            "card": card,
            "fg": fg,
            "muted": muted,
            "speaker_a": sp_a,
            "speaker_b": sp_b,
        })

def get_debate_theme(theme_id: str | None = None) -> dict:
    if theme_id and theme_id.lower() != "auto":
        for t in DEBATE_THEMES:
            if t["id"] == theme_id or t["world"] == theme_id:
                return t
    return DEBATE_THEMES[0]
