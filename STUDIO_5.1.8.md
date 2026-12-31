# InfoReel 5.1.8 — Premium Studio 3.0 / Motion Graphics

## Install
Stop the AutoJs6 engine and allow any running FFmpeg helper to finish. Back up
the previous project. Extract the new complete ZIP to the project parent; replace
project files, not the data folder. On an existing working Termux setup:

```bash
cd /sdcard/Scripts/InfoReel/InfoReel
bash termux/update.sh
```

Then run the updated main.js. No package reinstall or extra provider/API
request is required. For a new Termux installation see INSTALL.md. The updater
backs up the old installed helpers. Keep /sdcard/Movies/NewsReel/ intact.

## Profile and transition
Hold REEL > Approvals, smart captions & intro > Visual profile.
Premium Studio 3.0 uses the new renderer; Classic remains explicitly selectable.
New jobs and existing Premium snapshots use Premium 3.0. Legacy jobs with no
Studio settings remain Classic. All prior review toggles, manual recovery,
provider/window presets and input modes remain unchanged. An incompatible
pending output can be backed up and rebuilt from saved media after confirmation.
Previous completed exports are not automatically rewritten. Pending video
timelines may need fresh review because the renderer version is part of the
timeline signature.

## Visible improvements
- Expanded hero visual in the opening, large dynamic title, compact context
  directly after the title, category accent, optional existing whoosh and
  matching cover. Intro durations remain Off/0, Quick/20, Premium/38,
  Documentary/63 frames at 25 FPS. No additional AI generation.
- Exact data values: the old 14-character value and 32-character label slices
  are no longer used in Premium. Values are fitted and wrapped as complete
  words. 1–2 information items use wide rows, 3–4 use a compact grid. If an
  extraordinarily long optional card cannot fit, the whole card is excluded
  rather than outputting a falsely truncated value. Narration is preserved.
  The audit identifies accepted and proposed stat counts.
- Staggered graphic reveals and proportional comparison tracks. A comparison
  requires an explicit style, a common literal unit suffix and all values
  to be nonnegative point values, not ranges. Sensitive categories use cards.
  Timeline cards require 2–4 exact sourced YYYY or YYYY-MM-DD values in
  chronological order. Invalid style suggestions fall back to ordinary cards.
  No invented maps, geographic routes, or fake number counting.
- Prompt asks for 4:5 body, square single/two-item data art and landscape
  four-item/three-item data art where supported. Text-free identified AI
  illustrations detected clear by local OCR may use bounded near-ratio cover,
  at most about 9% crop in one dimension, plus restrained camera moves.
  Moving source panels and uncertain/text-bearing artwork retain protection.
  Wide/portrait or other mismatched artwork is fit with ambient side fill.
- Long (>=90-frame) clear AI scenes use a continuous push/drift/release.
  Short scenes vary editorial push/pull/drift. Source-only and Creator
  preserve their timeline and effects. No AI video or extra image calls.
- Premium word-highlight captions, category accents and provenance stay
  separate from artwork. Article host is displayed only from recorded source
  metadata; full source URLs and visual credits stay in the caption files.
- Closing takeaway keeps final narration and adds a short animated sign-off
  line in basic Premium; no separate length-changing outro. Source-only and
  Creator use the upgraded common caption and header styling.
- Sensitive-news prompts insist on conceptual objects, anonymous people,
  no synthetic official evidence, fabricated case/medical details or real
  logos. This is a prompt control, not a guarantee of provider compliance.

## Scope
No watermark/attribution removal, fake evidence or auto fact authentication.
The numeric sanity check compares source text and saved facts; it does not
independently verify article claims. OCR is approximate; no semantic tracking,
video generation or automatic real map generation. The preview/final continue
to use the same renderer; 1080x1920 at 25 FPS for final. Fresh preview may be
needed after update. Device-specific AutoJs6 UI, provider behavior and exact
phone runtime still require acceptance on the actual Android device.
