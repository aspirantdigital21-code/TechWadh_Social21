# InfoReel 4.7 targeted patch verification
See PATCH_4.7.md and verification/*_47.txt for the new test results. The following 4.6 tests are historical baseline evidence, not a claim that every old test was executed again. All test sources are preserved and run_all.py includes the new suites.

# InfoReel 4.6 — verification report

Actual local executions (Linux, FFmpeg/FFprobe, Python 3, Node). No Android emulator/device was available. Tests use synthetic visuals and tones, mock Android/files for JS control-flow tests, and mock HTTP for metadata.

| Suite | Verified passes |
|---|---:|
| test_metadata_contract.py (actual fetch entry point, mocked HTTP) | 6 |
| test_auto_timing.py (actual FFmpeg audio clock and JS anchor) | 16 |
| test_ref_layout.py (real frame windows, JS card metrics) | 26 |
| test_ffmpeg_ref.py (actual processing, Fit vs Fill pixels) | 16 |
| test_integration_render.py (processed previews, mute, orientations, range errors) | 16 |
| test_reference.js (actual production JS with mock Android/files) | 17 |
| test_studio.py (real health commands and backup ZIP) | 2 |
| test_full_render.py (actual final 1080x1920 H.264/AAC MP4 files) | 32 |
| **Total passing assertions** | **131** |

Full render outputs (synthetic sources; tests create files in temporary directories, not bundled videos):

| Case | Video duration | Resolution/rate | Result |
|---|---:|---|---|
| landscape reference, 20s selected source | 40.120s | 1080×1920 / 25 FPS | PASS |
| portrait reference, fit mode | 9.120s | 1080×1920 / 25 FPS | PASS |
| square reference | 9.120s | 1080×1920 / 25 FPS | PASS |
| normal, no reference | 9.120s | 1080×1920 / 25 FPS | PASS |

Assertions cover timeline-matched duration, reference-window frame similarity, normal visual restoration before/after, narration frequency preserved and source audio muted, cover, source/panel credits, and required image slots (unused images removed from fixtures). Existing test scenarios retained or strengthened; more added. Not a claim of exhaustive real-world compatibility.

## Run
From InfoReel/, install Python 3, Node.js, FFmpeg/FFprobe (H.264, libass), fontconfig and fonts for Devanagari/English. Run:

    python tests/run_all.py

Full-resolution renders can take several minutes. Synthetic test output is temporary. node tests/test_reference.js is a pure-JS regression test. Android E4X XML literals are excluded only from desktop parser check; actual generated main.js includes them.

## Explicitly unverified
AutoJs6/Android accessibility overlay, media permissions, MediaStore query/content URI copy, slider UI, external playback/return button, share intents and folder opening, actual volume key and long press events, Termux external RunCommandService permissions, live news/OCR, logged-in ChatGPT/Gemini and real cloud voice/image API calls. Use ACCEPTANCE_CHECKLIST.md on target device. Final renderer tests used Linux FFmpeg with local font fixtures and no live BGM/SFX; original effects code preserved, not independently retested with every provider/asset.
