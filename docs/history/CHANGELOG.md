# InfoReel 4.7 — targeted image/photo reliability fixes
- Gemini originals preserved; non-destructive configurable edge framing and attribution.
- Bounded image retry, safe scene-specific symbolic alternative, local editorial card on failure.
- Fresh/resumed photo analysis, gallery, share verification, offline OCR/manual fallback.
- New JavaScript and FFmpeg tests. Device-specific UI unverified.

# InfoReel 4.6 — corrections to 4.5
- Auto/Manual/Off connected to per-job reference selection; explicit skip only. Cancel pauses, invalid media returns to selection.
- Publisher article text and metadata retained; candidate metadata, thumbnails, pagination and live retry.
- MediaStore gallery picker and external-player return control, slider trim/crop/panel/blur controls, real Fit and Fill, reset/replace.
- Shared 25-FPS integer frame timeline used by planning and rendering; no silent overflow shift or 30-second fallback. Timing choices after actual narration.
- Approved reference settings, source/processed hashes, recovery reapproval, and scene-specific cache invalidation.
- Unified job settings, snapshots, multiple pending jobs, script/visual and per-image/audio review, safe pause/cancel, completed reel actions.
- Real diagnostics and private backup. Article and reference photo credits preserved.
- Original rendering system and CardFix visuals, AI providers and all voice engines retained. Actual final MP4 and JS regressions added.
- Android/AutoJs6 UI and live services require device acceptance testing; desktop FFmpeg evidence in TESTING_REPORT.md.

## Previous changelog (4.5)
# InfoReel 4.5 Final Stable

## Critical fixes
- **Canonical metadata contract**: `fetch.py` writes `article.meta.json` (sibling of `article.txt`), not `link.txt.meta.json` / `article.txt.meta.json`. `linkText()` writes to `article.txt`. `reference.js` reads canonical path first and still accepts legacy names for upgrades.
- **Recovery no longer hardcodes `panel_scale: 1`**: restores exact approved crop, blur, trim, panel_scale, fit_mode, start/end from `reference.json` / `ref_cfg.json`.
- **Frame-aware dual-slot boundaries**: replaced arbitrary 0.15s floor with 1-frame (~1/30 s) so every reference-active frame gets the correct layout.
- **Approval persists full geometry**: `panel_scale`, `crop`, `blur`, `start_time`, `end_time`, `fit_mode` stored on approve.

## InShorts / reference discovery
- On InShorts, scans visible nodes for publisher/share URLs, saves `publisher_links.json`, optionally fetches publisher HTML for video candidates (soft-fail if blocked).
- `detectReferenceCandidates()` merges canonical meta, legacy meta, publisher_links, article body URLs, and on-screen links.
- Manual URL / local file / skip remain available; invalid pick returns to selection.

## Floating toolbar states
Color-coded phases: REEL, READING, FIND REF, DOWNLOAD, PREVIEW, SCRIPT/PLAN, VOICE, TIMING, IMAGES, RENDER, DONE, PAUSED, ERROR/RETRY. Unknown phases no longer show as idle REEL.

## Studio menu
Scrollable menu with stable action IDs: Create new reel, Resume/manage pending, Reference settings, AI provider, Image source, Voice, Branding, Edit script, Regenerate assets, Completed reels, Diagnostics, Cleanup, Discard pending (with confirmation), Close.

## Preserved (from 4.4 / CardFix)
Floating draggable capsule + saved position; tap / long-press; premium bottom sheets; article / photo / topic / web link inputs; ChatGPT + Gemini; CardFix effects; real web / AI / hybrid images; voice engines; Hindi VO + captions; branding/logo/tags; camera effects; cover + social caption; resume/regen/cleanup; output folders; continuous multi-scene reference; Option B layout; VO-first pipeline; audio-only timeline AUTO placement.

## Tests
- New: `tests/test_metadata_contract.py`
- Existing suites still pass (auto_timing, ref_layout, ffmpeg_ref, integration_render).

## Removed
- None of the legitimate 4.4 features.
