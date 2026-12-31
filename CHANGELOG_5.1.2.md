# InfoReel 5.1.2 — Creative quality hard constraints

## Problem restated
Previous releases exposed many FFmpeg effects and long party-style prompt text, yet real jobs still produced:
- Robotic movement narration ("Direct stare, quick chin drop.")
- Near-identical reference look (static + blurred inset)
- Random technical/object punchlines

Root cause: soft guidance only. Analysis returned pure action descriptions; plan inherited them; validation did not reject the failure mode; defaults stayed on the safest composition path.

## What 5.1.2 actually changes

### 1. Analysis (`termux/commentary.py`)
- New optional fields: `content_type`, `energy_arc`, `best_opening`, `best_payoff`, `highlights[]`, per-shot `energy` / `expression` / `joke_potential`.
- Entertainment clips are asked to surface the strongest open, payoff and 2–4 concrete highlights.
- Validation still accepts older analyses that lack the new fields (no breakage of pending jobs).

### 2. Plan prompt (`termux/creator.py`)
- Explicit **ABSOLUTE BAN** on the exact descriptive patterns the user reported.
- Mandatory HOOK → ESCALATION → PAYOFF structure for party/witty/auto on lighthearted content.
- Visual instruction: prefer push/pull/pan/track for at least half the party scenes; select intervals from highlights, not consecutive shot ranges.
- Hybrid honesty: if no useful AI cutaway is planned, creative_angle must say so.

### 3. Quality gate in `validate()`
- Rejects lines containing known robotic phrases.
- Rejects party/witty plans that are 100 % static camera.
- Auto-annotates hybrid plans that produced zero AI visuals.

### 4. Tests
- `tests/test_party_banter.py` now asserts the ban text, the robotic-line rejection, and the all-static rejection.

## What is NOT claimed
- No automatic subject segmentation model.
- No guarantee the Gemini/ChatGPT app will obey the stronger prompt every time (the gate will force a retry when it fails).
- No real dance-footage before/after demo (none was supplied in the package). A synthetic composition demo is included only to show the renderer can already do push/pull/pan/zoom and split layouts.
- No deletion of news, reference, floating-window, API, manual, voice or recovery paths.

## Upgrade path on Android
1. Back up `/sdcard/Scripts/InfoReel/InfoReel/` and `/sdcard/Movies/NewsReel/`.
2. Replace the termux Python files and tests from this package (or run the updater script if present).
3. Start a **new** Creator job; old approved plans are not silently regenerated.
4. Prefer personality **Dance / Party — Bold Gen-Z Banter** or Auto on dance clips.
