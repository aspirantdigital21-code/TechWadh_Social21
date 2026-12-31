# 5.2.0 additions
- src/motion.js: prompt, input, preview, manual/automatic approval, local clip, render/Resume controller.
- termux/motion.py: standalone renderer.
- tests/test_motion.py and tests/test_motion.js: new regression tests.

# InfoReel 5.1.8 — Premium Studio 3.0
The 5.1.7 complete archive is the base. Motion, data fitting and graphic
composition are in termux/premium.py, integrated in termux/render.py. AI prompt
controls live in src/plan.js and src/capture.js. New tests cover the original
text-truncation defect and actual animated output. See STUDIO_5.1.8.md.

# InfoReel 5.1.7 — Premium Studio 2.0
The complete 5.1.6 project remains the base. New shared profile resolution,
layout-contract report, adaptive data regions, and explicit renderer version
guard live in src/settings.js, src/pipeline.js and termux/premium.py. See
STUDIO_5.1.7.md. The older map below is retained for reference.

# InfoReel 5.1.6 — full Premium Studio project

This is the supplied 5.1.3 ViralBold code plus the focused Creator SFX
timing and saved-script recovery correction, plus 5.1.5 basic workflow JSON capture and recovery. 5.1.6 adds opt-in/opt-out review gates and a shared premium rendering module.
Legacy layout and renderer paths remain available.

## Project layout

- main.js — generated, directly runnable AutoJs6 entrypoint.
- project.json — Android project metadata.
- src/ — editable JavaScript modules. Run python build.py after editing these.
  - creator.js: Creator settings, illustration workflow and per-scene editor.
  - commentary.js / video_app.js: video import-analysis-script-review flow.
  - capture.js / floating.js: provider interaction and image capture.
  - voice.js / settings.js / pipeline.js: voices, persistent settings, original workflow.
- termux/ — install.sh and Python backend helpers. creator.py extends commentary.py;
  render.py retains the legacy path and calls premium.py for the new intro and
smart caption layout. update.sh copies matching helpers and intro_whoosh.wav.
Helpers install to ~/.newsreel/.
- tests/ — offline JS/Python regression and actual FFmpeg render tests.
- verification/ — current release regression and historical logs.
- docs/history/ — historical release documentation.
- README.txt, INSTALL.md, USER_GUIDE.md, CREATOR_MODE.md,
  VIDEO_COMMENTARY.md, KNOWN_LIMITATIONS.md, CHANGELOG.md, TESTING_REPORT.md,
  ACCEPTANCE_CHECKLIST.md — current workflow, limitations and verification.
- SHA256SUMS.txt — archive file integrity manifest (excluding itself).

## Runtime data (not part of source ZIP)

Existing settings, keys, generated reels, assets, pending jobs, and downloads
are held on the phone under /sdcard/Movies/NewsReel/ and related Android app
storage. This archive does not include them or any private credentials. Keep
a separate private backup if you need the actual device data.

## Current quality status

See TESTING_REPORT.md for the current local regression results and explicitly
unverified Android/provider behavior. The new studio choices do not guarantee provider reliability or resolve every
historical error.

## Dynamic Creative Studio 6.0
- src/creative.js: isolated mode, creative prompts, scene parsing, state and integration.
- termux/creative.py: timed compilation, validation, novelty, resumable export.
- termux/creative_svg.py: deterministic SVG primitives and raster backend.
- termux/creative_setup.sh: device probe and benchmark.
- tests/test_creative.js, tests/test_creative.py: routing, validation and real render tests.

## 6.2.0
New src/adaptive.js and termux/adaptive.py, optional advanced SVG media. Existing creative.py render_part accepts optional renderer callbacks (old defaults unchanged). See ADAPTIVE_VISUAL_STUDIO_6.2.md.
