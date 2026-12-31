## 6.0.0 — Dynamic Creative Studio
- Independent data-only motion scene graph, word cues, animated vector primitives, camera and per-shot repair.
- Last-20 structural novelty ledger, text bounds/overlap/caption isolation, actual raster sample QA.
- App/optional Gemini API, existing TTS, manual/automatic reviews and cached render parts.
- Optional SVG backend probe and Hindi benchmark; production Android validation pending.
- Old renderer/helper bytes preserved.

# 5.2.0 — Motion Graphics Studio
- Separate procedural motion renderer, ten content-driven visual layouts, local video inset.
- Existing script/voice/review/Resume workflow; optional Pillow, no AI image calls.
- Separate compatibility version marker; classic renderer unchanged.
- See MOTION_STUDIO_5.2.0.md.

# 5.1.8 — Premium Studio 3.0 / Motion Graphics
- Fix real 5.1.7 truncation ("6 Girls / 3 Bo" instead of complete value):
  adaptive fitting and full-word wraps, 1–4 item row/grid layouts.
- Animated graphic reveals, validated same-unit comparison and dated timeline
  layouts; no fake counting or invented location routes.
- Larger artistic opening, joined context, context-aware image aspect prompts,
  safe AI cover, longer two-phase clear-art movement, ending sign-off.
- Recorded article host and sensitive-news conceptual visual prompts.
- Existing Classic, Creator, source-only, reference and provider flows retained;
  update matching helpers and review pending timelines when needed.

# 5.1.7 — Premium Studio 2.0
- Explicit Premium/Classic profile; fixes ambiguous 5.1.6 smart-body/intro selection.
- Image-first intro and matching cover, category palette, readable timed captions,
  adaptive 1–4 item information cards, separated provenance, restrained motion.
- No added editorial text in AI image prompts, local OCR protection and
  region/motion diagnostics; no extra AI requests or packages.
- Matching renderer version guard, pending video timeline signature update.
- Manual/automatic approval toggles and prior workflows retained. See STUDIO_5.1.7.md.

# 5.1.6 — Premium Studio
- Persistent independent script, scene and video timeline approvals; one-click fully automatic/manual presets; existing required validation remains active.
- Smart caption lane, full-image fit, restrained motion, OCR diagnostics, separate data/quote/source panels and reduced visual clutter.
- Four opening presets with dynamic title, category, basic detail, optional branding, original bundled SFX and matching cover. No additional AI generation.
- Exact 25 FPS intro boundary, preserved narration/clip timing, preview/export consistency in source-only and Creator workflows.
- Pending jobs retain their legacy defaults unless explicitly updated. Settings changes invalidate only stale video timeline/preview/approval metadata.
- Matching Termux helpers and sound included; no-package updater with backup. See STUDIO_5.1.6.md and the release test report.

# 5.1.5 — Basic script capture and fast recovery

- Basic article / topic / photo workflow no longer relies on the old six-minute
  accessibility-only polling parser. Both text and content description are read;
  the existing robust JSON parser validates matching job and all required scenes.
- Complete valid JSON is accepted immediately, including provider Copy fallback.
  For offscreen responses use verified scroll-to-latest controls or scoped
  accessibility scrolling; no blind global swipes or background app tapping.
- Completed but unreadable replies are offered a recovery menu after a bounded
  read attempt; still-generating replies retain the existing long timeout.
- Resume reads the existing response/saved raw JSON/clipboard before sending a
  new request. Explicit retry/import/pause controls; no implicit duplicate chat.
- Previous SFX fix and all Python backend helpers are unchanged.
- Tests: 16 new JS basic plan tests; all 7 JS suites re-run, plus SFX regressions.
  Actual Android/provider UI behavior remains unverified.

# 5.1.4 — permanent Creator SFX timing recovery

- Based on the user-supplied 5.1.3 ViralBold project; retain all its modes,
  prompts, layouts, creative quality gates, providers and original renderer.
- Require optional `sfx_at` to be a normalized scene fraction in provider prompts.
- Normalize valid numeric strings and explicit percent strings; use 0.15 for
  invalid or ambiguous timing (including seconds/out-of-range numbers).
- Missing timing defaults to 0.15. Never reject a script solely because this
  optional timing is invalid. Mandatory source IDs, timings and enums remain strict.
- Actual timeline and audio mixer consume the normalized cue. Timeline notes
  report a repair; manual cue editor uses the normalized value.
- Paused Creator job can reuse an existing same-job, same-source candidate with
  user confirmation. No new provider request if candidate validation succeeds.
- Added regression coverage and legacy invalid timing to actual full MP4 test.
  See TESTING_REPORT.md for current run. Android/online provider testing unverified.
- For the preserved 5.1.2/5.1.3 features see CHANGELOG_5.1.2.md and
  CHANGELOG_5.1.3.md.

# 5.1.1 Party Banter

- Dance-focused bold Gen-Z personality and contextual Auto/Witty writing direction.
- Fixed broken Devanagari punchline style in Creator overlays only.
- No changes to source processing, TTS, or original news renderer.

# 5.1 Creator Director

- Added adaptive original hook/script and scene directing, source-only / Motion Hybrid, animated illustrations and FFmpeg edit options.
- Added optional approved local music ducking, cue placement and onset alignment.
- Added Creator editor, preview/approval and media-hash invalidation.
- Integrated long JSON clipboard/file import and escaped markup repair.
- Removed unnecessary technical headings in new commentary jobs; preserve context labels.
- Retained original renderer and all prior modes. Android/provider tests remain unverified.

# InfoReel 5.0 Final — cumulative release

## 5.0: Automatic direct app video analysis is main mode
- Automatic selected app is the default for new commentary jobs, including migration from 4.9 last settings; no API key check in app mode.
- Reuses existing floating Gemini/ChatGPT provider windows, stages unique MP4 chunk in Downloads, chooses provider attachment + Files picker and exact file, verifies actual attachment and upload readiness before send.
- Explicit Android Share retry, scoped picker tapping and exact filename checks; never select unrelated media. Restore floating if supported, otherwise existing normal-window fallback.
- Request-correlated actual-video JSON and script JSON, accessible response copy fallback, saved request recovery and retained validated chunks. App rejection stops safely; API and manual attachment remain optional.
- Pending 4.9 jobs can switch analysis mode/provider without discarding completed analysis; no legacy render/voice/image workflow rewrite.
- Tests: new direct-app controller and backend contract, rerun actual source-only renders. Live Android/app testing remains unverified; ChatGPT video upload may not be supported in the installed build.

## 4.9: Source-only Video Commentary Engine
- Independent Video Commentary / Remix input with public supported URL, Android gallery or file path.
- Authorization, attribution, URL audio opt-in and default narration-only export.
- Full-source short audiovisual proxies, scene-change detection, sampled OCR, per-chunk Gemini API analysis or guided manual Gemini attachment; timestamped analysis cache.
- 12 editorial modes; existing ChatGPT/Gemini script selection and all existing TTS engines reused.
- Source-time scene mapping; 25 FPS timing from actual narration; Fit, Fill and blurred background, crop-focus sliders, speed, trim, scene reordering, authorized privacy/owned-overlay blur, narration editing/playback, thumbnails, replay/freeze/speed labels, preview and explicit approval.
- Source signature and settings/voice hash approval, pending job resume, all completed actions and credits.
- Original seven Python helpers, including render.py, and existing provider/floating/image/voice/reference modules retained byte-for-byte. New commentary.py uses existing rendering and TTS utilities without rewriting the old renderer.
- New JavaScript tests and actual three-orientation source-only final MP4 integration tests.
- Limitations: live provider/API/Android not verified; no guarantee of universal URL support or copyright-free conversion. See VIDEO_COMMENTARY.md.

## 4.8: Both floating patches integrated
- Automatic native floating launch/reuse for the selected Gemini or ChatGPT app.
- Per-job Provider window: Automatic native floating or Normal/full screen.
- Scoped accessibility to the selected provider, with window-relative image detection.
- Compact visible windows are no longer rejected at the old 30% size cutoff.
- Direct download action, image-specific overflow menu, viewer download and local
  OCR menu fallback; keep the original downloaded full-resolution file.
- Includes same-provider popup windows, validates window geometry before taps,
  and checks other app/keyboard occlusion.
- Moves the RENDER/processing badge away from the compact window on overlap;
  hides it during coordinate actions when necessary.
- Actual minimized-thumbnail behavior remains OS-dependent; bounded restore and
  normal-window fallback are retained.
- Compact/floating regression suite included in tests/run_all.py.

## 4.7: Image and photo reliability
- Preserve generated originals and record provenance; configurable non-destructive
  Gemini edge framing (not a universal watermark erase).
- Bounded technical retries, distinct generic scene illustration, local editorial
  fallback if the provider cannot generate an image.
- Photo capture/gallery/path and provider/Offline OCR/manual analysis options;
  source approval required before script generation.
- Scene-level review/regeneration and original-image controls.

## 4.6 and earlier: complete correction set retained
- Auto/Manual/Off reference modes with explicit skip and safe cancel.
- Publisher metadata/body preserved; candidate title/source/duration/thumbnail
  when available, Show More and Retry; manual local/gallery/URL selection.
- Reference trim/crop/panel sizing, Fit/Fill, blur, preview and reset/replace.
- Narration-based placement with explicit overflow decisions; shared 25-FPS
  frame planner, reference recovery and incompatible asset-cache invalidation.
- Unified job settings, multiple pending jobs, script/visual/individual image/audio
  review, safe checkpoint pause, completed reel menu.
- Termux diagnostics and actual backup action, source and panel image credits.
- Existing CardFix effects, voice engines, image modes, branding, reference
  renderer, captions, cover and output layout retained.

Historical details: docs/history/. No new renderer or unrelated redesign.

## 6.0.1 — Creative Recovery
Local normalization and targeted text fitting before AI retries. Existing pending-job identifiers and renderer compatibility retained. See CREATIVE_RECOVERY_6.0.1.md.

## 6.2.0 Adaptive Visual Studio
Separate mode with two-concept director pass, layered material/curve/group renderer, shared anchors, optional selected-app illustrations, dynamic caption lanes, geometric QA and cached export. See ADAPTIVE_VISUAL_STUDIO_6.2.md.
