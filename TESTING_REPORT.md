# 5.2.0 — Motion Graphics verification

- Actual full and preview renders including local synthetic clip and Hindi caption fixture passed.
- All ten graphic layout frame tests, sourced numeric guard, timeline and comparison checks passed.
- Existing Studio settings, basic plan JSON recovery, video app controller, premium render integration and studio motion suites passed.
- Android live-device verification is still required. No claim of device speed or exact provider layout compatibility.

# InfoReel 5.1.8 Premium Studio 3.0 — release validation

All 139 files from the previous complete archive are retained.
The original 5.1.7 full offline regression finished after that ZIP was
packaged: all suites passed, 304 PASS lines.
Its completed log is included separately from the historical partial log.

Current 5.1.8 targeted tests:
- 178 PASS lines from eight JS suites plus nine fast Python suites, including
  direct exact-value truncation reproduction and fix, 1–4 card fit, explicit
  comparison/timeline validation, source-domain extraction, protected motion,
  old provider/floating/JSON/approval flows, image framing and metadata.
- Actual 1080x1920 full render: generated near-ratio cover, long-scene
  push/drift/release in the captured pixels (not just metadata), 3-card
  data layout, explicit comparison, final exact duration.
- Actual Basic Premium news and Source-only preview/final: all four exact
  intro durations and audio boundaries, OCR protection, card and cover.
- Actual Creator Hybrid source/AI/split preview and final.
- Actual normal Classic export with source/AI photo provenance.
- Actual Premium portrait reference timeline, source audio muted and source
  attribution retained. Actual branded opening, logo and cover.
- Python compilation, install/update shell syntax and main.js syntax after
  substituting AutoJs6 XML literals. ZIP manifest verified.
- Inspected actual FFmpeg still frames for opening, body, full-word data card,
  and comparison track; sample data is illustrative.

The complete 5.1.8 regression runner was not rerun end-to-end; the prior
5.1.7 full regression completed and the changed/current paths above were
rerun. Synthetic fixtures and simulated provider UI are not real-device
acceptance; Android app, live provider behavior, phone performance and factual
claims require separate verification. See STUDIO_5.1.8.md for limitations.

# InfoReel 5.1.7 Premium Studio 2.0 — release validation

The complete prior project (all 130 archived files) is retained.

- All fast checks passed (126 PASS text entries):
  eight JavaScript suites plus app analysis, voice, Party and diagnostics.
  These include profile migration, review toggles, installed-renderer version,
  mismatch protection, confirmed backup/rebuild, JSON and floating controls.
- Actual FFmpeg integration: adaptive 0–4 card regions; all four opening frame
  counts with audio boundary; source-only preview and final; basic news full
  render with OCR, separated caption lane, one-item data card and cover.
- Actual Creator source + AI + split-panel preview and final.
- Actual Premium reference portrait render checked that moving reference is
  displayed at the planned shifted time, source audio muted, source credit.
  The reference test log was produced before the final caption/card tuning;
  those modifications do not alter reference timing.
- Actual branded opening and final body with logo; build syntax, Python
  compilation and installer/updater shell syntax passed.
- Realistic original AI illustration sample was visually checked for intro,
  body and adaptive card; example details are fictional demonstration values.

Full offline regression: 232 PASS lines logged so far at packaging time; the complete suite was not yet confirmed. See the exact partial log. Targeted tests above are complete.


All tests use offline simulated UI and synthetic media where needed. They do
not verify the user's actual Android/AutoJs6, OEM floating controls, cloud
providers, phone performance or real-world factual accuracy. OCR is best
effort; the geometry checks validate reserved layout regions, not semantic
collisions. The 5.1.6 historical test report below is retained for reference.

# InfoReel 5.1.6 Premium Studio — release validation

A fresh offline run of all 21 previous suites passed (283 PASS lines).
New release tests also passed separately:

- Persistent Studio settings, existing-job compatibility, automatic/manual
  approvals, required checkpoints and per-job timeline invalidation.
- Real FFmpeg exports for all four intro modes (0,20,38,63 frames), exact
  25 FPS and narration alignment; source-only preview and full output;
  basic news with data/OCR/caption lane and cover.
- Creator source + AI + split-screen premium preview and final, with exact
  duration and separated captions.
- Premium portrait reference layout: moving reference displayed at the
  correct shifted timestamp, original source audio muted, narration and
  credits retained; legacy landscape/portrait/square/normal all passed.
- Direct branded intro and full basic smart-layout logo render with bundled sound and cover; JS bundle syntax
  checked after substituting the AutoJs6 XML literals; Python compilation
  and shell syntax checked.

The fixtures use synthetic source footage, synthetic test signals, and
offline simulated provider UI. Inspecting sample frames confirmed the
separate image/caption lanes. Real Android UI, device performance, and
live provider/voice responses remain unverified. The regular old workflow
is retained, but this release includes new renderer paths, so follow the
phone acceptance checklist before replacing your working installation.

Exact logs: verification/final_5.1.6_*.txt.
Older reports below are historical.

# InfoReel 5.1.5 — targeted validation

- All 7 JavaScript suites passed (108 PASS lines),
  including 16 new production basic script controller tests using simulated
  provider accessibility, clipboard, scrolling, and virtual elapsed time.
- Direct JSON, offscreen Copy, scoped scroll, stable partial reply, long generation,
  unavailable provider, manual import, stale job rejection and Resume tested.
- Prior SFX regression passed (4 PASS lines). All Python renderer/helper files
  byte-identical to tested 5.1.4. Full render suite was NOT rerun for this JS-only
  update; historical 5.1.4 tests listed below.
- Android AutoJs6, actual Gemini/ChatGPT control labels, clipboard restrictions,
  and exact phone timings remain unverified. No universal speed guarantee.

See verification/final_5.1.5_script_recovery.txt for current test logs.

## Previous release validation
# InfoReel 5.1.4 ViralBold — current release validation

- All **20 suites passed** in a fresh offline desktop run (267 PASS lines).
  See verification/final_5.1.4_regression.txt for the exact complete log.
- New SFX tests exercise valid, missing, malformed, nonfinite, string,
  percentage and out-of-range positions; actual save_plan manual/API
  paths (API mocked), exact same-job/source Resume JS control and strict
  required-field validation. FFmpeg graph delay uses scene-frame position.
- The actual full Creator render test starts from a saved legacy plan with
  invalid SFX time (2.4), repairs it to 0.15, checks the timeline notice and
  renders eight effect scenes with a local fixture sound cue and synthetic
  test-signal bed. Verified 1080x1920 H.264/AAC, length, decode and credits.
- All legacy full renderer and reference orientations (landscape,
  portrait, square and normal), direct-app controller, JSON input,
  floating, image/voice, source-only commentary and Party tests passed.
- Existing test_creator assertion updated to match the supplied 5.1.3
  prompt's actual user-matte restriction; not removed.
- Original non-Creator Python helpers are byte-identical to 5.1.3.

Real-device AutoJs6, native floating/window control, live Gemini/ChatGPT
or TTS provider behavior, and performance on the user's Android phone
remain unverified. This is a focused optional SFX timing correction;
unrelated errors from old logs or creative quality are not claimed fixed.

## Historical verification (earlier release records)
# 5.1.1 targeted patch testing

- New Party personality selection and persistence tested using JS controller.
- Backend prompt routing, mode validation, source/hybrid and language options tested.
- Actual FFmpeg Hindi punchline frame with Noto Sans Devanagari visually inspected.
- JSON import and app-controller tests re-run.
- Live Gemini/ChatGPT writing, Android font availability and final creative quality remain unverified.
- Existing 5.1 full regression below is historical; not re-run for this prompt-only patch.

# InfoReel 5.1 — validation

## Executed locally
- Full desktop regression: 17 suites passed, 257 PASS lines (including legacy
  JS settings, media, reference and CardFix primitives, and full actual MP4
  renders in landscape, portrait, square and no-reference workflows).
- Creator integration: all eight actual 540x960 scene previews and a full
  1080x1920 H.264/AAC file with frame-count/duration verification and decode.
  Tests exercise source, illustration, split, background, aligned matte,
  camera movement, grade, motion blur, glow, glitch, stabilization,
  perspective, speed ramp, interpolation, fade, flash, wipe and slide.
  Local fixture music/SFX mix, audio credit, asset-hash invalidation,
  technical label rejection and onset alignment verified.
- After the full run, English voice snapshot and language request selection
  added. Actual controller regression tests re-run successfully; TTS
  transport mocked (Hindi default / English local job). No live TTS request.
- Long JSON repair and clipboard-path tests passed including malformed
  interior quotes, HTML bracket entities, escaped keys, truncated input,
  mismatched job/nonce, and 12,792-character clipboard payload.
- original termux/render.py, ref_video.py, fetch.py, studio.py, image_frame.py
  and imgsearch.py preserved byte-for-byte.
- Logs: verification/final_5.1_regression.txt and
  verification/final_5.1_voice_and_controller.txt. Earlier version logs
  are historical, not tests of this release.

## Explicitly unverified
- AutoJs6/Android UI, OS floating window, gallery/picker, live Gemini/ChatGPT
  upload, generation and image download, API account/model behavior, live
  Sarvam/ElevenLabs/Edge/Native speech.
- OpenCV is not installed in this desktop test environment, so optical
  flow code path is not exercised; AI-focus fallback is tested.
- Phone-specific performance, especially motion interpolation.
- Manual matte alpha compositing verified with synthetic fixture; no semantic
  automatic segmentation model is bundled. Beat alignment is approximate,
  not a claim of perfect beat-grid cuts.

## 6.0.0 validation
See verification/final_6.0.0_summary.txt and associated test logs. Android and live providers remain unverified.

## 6.0.1 recovery
Synthetic regression fixtures reproduce the reported errors; see verification/final_6.0.1_recovery.txt. Actual preview and cache reuse tested on Linux. Live phone retry untested.

## 6.2.0 testing
See verification/final_6.2.0_* for actual build tests. Advanced rendering tested on Linux; no live Android/API benchmark here.

Legacy regression: Partial suite snapshot (26 started suites) at packaging; final result not yet verified.
