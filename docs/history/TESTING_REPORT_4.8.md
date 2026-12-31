# InfoReel 4.8 Final — Verification report

Current release: native floating + compact download changes merged into 4.7. All seven installed Python helpers, including render.py, ref_video.py, tts.py and image_frame.py, are byte-for-byte identical to the 4.7 release (see verification/unchanged_helpers.txt). main.js exactly matches the prior compact patch and is rebuilt from its included source. Installer release label and project metadata updated; no renderer rewrite.

## Current desktop test results

| Test suite | Passing assertions | Status |
|---|---:|---|
| test_metadata_contract.py | 6 | PASS |
| test_auto_timing.py | 16 | PASS |
| test_ref_layout.py | 26 | PASS |
| test_ffmpeg_ref.py | 16 | PASS |
| test_integration_render.py | 16 | PASS |
| test_reference.js | 17 | PASS |
| test_studio.py | 2 | PASS |
| test_photo_image_fixes.js | 16 | PASS |
| test_floating.js | 18 | PASS |
| test_image_frame.py | 8 | PASS |
| test_full_render.py | 10 | Not completed at packaging |

**141 passing checks in completed suites.**

The new all-suite run passed all ten suites preceding the final-resolution rendering suite. A fresh 40-second + three shorter 1080x1920 final export rerun was started but had not completed when the release was packaged. We do not count it as a completed pass. Previous actual final-render test records are preserved in verification/history/full_render.txt (landscape, portrait, square, normal), portrait_render_47.txt and normal_render_47.txt (4.7 image/photo provenance). The renderer and installed Python helpers are unchanged.

## Scope

Desktop tests execute the JS controller with mocked Android primitives and exercise FFmpeg on synthetic inputs. In particular, compact-window tests cover small-window reuse, provider-owned popup, scoped clicks, direct/overflow download actions, and OCR menu-text parsing. They are not live-device tests. Actual Android/HyperOS launch/restore, accessibility and download UI, OCR on provider screenshots, cloud services and Termux external command permissions remain unverified. Use ACCEPTANCE_CHECKLIST.md on the phone.

Run all tests with `python tests/run_all.py`. Historical documentation and logs are separated under docs/history and verification/history.
