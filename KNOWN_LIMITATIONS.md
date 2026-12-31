## 6.0 Dynamic Creative Studio
See DYNAMIC_CREATIVE_STUDIO_6.0.md for supported features, untested phone compatibility, heuristic QA, and current vector-only scope.

# 5.2.0 Motion Graphics limitations
- Optional Pillow required; new mode preview/final are CPU-generated, 720p canvas scaled to full output.
- No live app interactions shown in render, no actual account data, no new AI image/video assets. Word-highlight timing approximate if provider word timings unavailable. Motion mode voice only; local clip soundtrack discarded.
- Android device/provider acceptance remains pending.

# 5.1.8 Premium Studio 3.0
- Complete optional card values are shown when they fit; pathological entries
  are omitted as whole cards and count differences recorded. No mid-word slicing.
- Chart bars require explicitly comparable same-unit quantities; timeline dates
  must be ordered. Does not generate real maps, verify news, or fabricate
  evidence; provider compliance with prompt safety rules cannot be guaranteed.
- Motion uses existing generated stills, not AI-generated footage. OCR may miss
  text; only identified clear AI artwork can be gently covered/zoomed. Otherwise
  protect framing. The newer renderer does not alter reference source timing.
- Review device behavior and rendering on your actual Android before publishing.

# 5.1.7 Premium Studio 2.0
- The new profile reserves fixed, nonoverlapping design regions with adaptive
  info cards. OCR is optional and imperfect; it cannot guarantee text detection
  or semantic subject tracking. Existing lettering and attribution are not erased.
- Premium can show a narrower image if it is a different aspect ratio.
- Version marker checks matching installed helpers; actual bundle and app/provider
  UI still need the on-phone acceptance checks.
- Pending video timelines may require reapproval after upgrading; jobs and assets
  are not deleted. Intro may increase encoding cost. No exact speed guarantee.
- The basic renderer's source-number sanity check does not verify news claims.

# 5.1.6 Premium Studio
- Smart layout deliberately gives the image a contained region instead of edge-to-edge crop; this can make landscape/square images smaller. OCR is best effort, not a promise to recognize all image text; original attribution is preserved.
- Intro modes add 0, 0.80, 1.52 or 2.52 seconds at 25 FPS. An additional FFmpeg encoding pass may take time on Android. Intro uses existing assets, no extra AI request. No exact phone runtime guarantee.
- Automatic review skips only optional human approvals, not missing media, incomplete JSON, source permissions, invalid required timeline fields or safe pause checks.
- Live AutoJs6, Android UI, provider apps and voice service remain unverified on the target phone.
- Smart layout replaces prior already-captioned frame transition with a simple fade where necessary to avoid duplicate captions. Old layout remains selectable.

# 5.1 Creator-specific limits

See CREATOR_MODE.md: manual aligned matte, optional OpenCV, approximate beat alignment, no AI video generation, no automatic segmentation, Android/provider behavior unverified.

# InfoReel 5.0 — Video Commentary limitations
- Automatic selected app is the default and does not require a Gemini API key. Actual video upload support depends on provider app/build/account; ChatGPT may reject video. Accessibility labels, Android Files/Picker and floating restore are NOT verified on physical Android. The picker may temporarily be full screen. Missing/unsupported attachment stops safely; explicit Files / Share retry, alternate app, optional API or manual fallback. API mode still requires user key/model and may incur quota/billing. No API is called automatically when app mode fails.
- Input bounded to 0.4–300 seconds and 500 MB local source (URL download target 150 MB). Unsupported platforms, protected/private links, and video-only stream absence may require an authorized local file. URL-mode original audio is not included in output.
- Full timeline is represented by contiguous 40-second proxies at 4 FPS with audio when authorized; AI may miss rapid details, OCR can miss text, and transcript output is speech summaries, not guaranteed verbatim ASR.
- Subject focus is per-shot AI suggestion plus manual crop sliders; no continuous object tracking. Freeze/replay/speed labels are visible. Final duration follows measured narration, not a forced hard target.
- Fact Check is observation/evidence-limited: does not independently authenticate footage, identity or real-world claims. Manual verify facts before publication.
- Privacy blur is opt-in for authorized non-attribution material only; no creator-watermark or logo erasure. Editing does not make third-party footage copyright-free.
- Device UI, media permission, JSON extraction, real TTS and cloud analysis need on-phone verification. Full preview is low-resolution before 1080x1920 render; renderer tests use synthetic inputs.
- A source SHA-256 mismatch blocks reuse; create a new commentary job for a replacement source. Do not replace an active source file. Long-running helpers complete at safe checkpoints; never edit over a running export.
- Pending private backups include video analysis media and keys; never publish your data folder or backups.

# InfoReel 4.8 — Known limitations
- Target-device HyperOS/AutoJs6 behavior is not independently verified here.
  Accessibility, window bounds, mini-window input, Download/Save menu labels and
  native launch behavior vary by OS and provider build. The compact logic keeps
  visible usable windows small; a fully collapsed thumbnail may need restoring.
- Local OCR is a best-effort fallback when accessible menu actions are missing.
  It relies on installed English Tesseract data and the menu remaining visible.
  It does not replace the downloaded image with a screenshot.
- Native floating launch uses verified window state; if unsupported, normal
  window fallback is intentional. Simultaneous foreground app interactions
  may interrupt or compete with controls. No guaranteed fully hidden automation.

# Retained 4.7 limitations
Visible Gemini corner placement varies; only adjustable edge framing is provided, not universal erase. Original and provenance retained. Live Gemini refusal/attachment UI, Android Canvas and media permissions require phone testing. Technical errors may still require a safe pause for permissions/storage/session issues.

# Retained limitations from 4.6
- Android/AutoJs6 runtime is **unverified** in this environment. Device permissions, app version, UI scaling, MediaStore gallery, share intent, external player/return control, volume keys and actual Termux service integration need device checks.
- Gallery is an in-overlay MediaStore picker, not the system Photo Picker. Requires accessible media permissions. Manual path remains available. Thumbnails use Android API 29+ for content URIs; availability depends on permissions and publisher metadata.
- External player is intentional. After viewing, tap the floating Return button to continue; close player if necessary. Crop sliders regenerate a preview rather than offering live drag handles or live video scrub.
- Reference detection only uses accessible publisher metadata. No DRM/login bypass. Use authorized media. Some candidates have no title, duration or thumbnail; the UI uses available URL/source rather than inventing metadata.
- Duration targets guide scene count/word count; actual TTS determines final reel duration. Timing is planned at 25 FPS. No mid-render kill or mid-provider interruption: pause/cancel takes effect at safe checkpoints. A running FFmpeg export can finish before pause.
- Voice/provider/image settings snapshots and private backup files may contain the user's credentials. Keep phone files and private backups secure; don't share them.
- AI provider exact requested image aspect ratio and UI accessibility are not guaranteed; existing safe fallback retained.
- External file-manager directory intent is device dependent; if rejected, folder path is copied. Share and gallery require permissions.
- No automatic face tracking; blur covers selected crop. User-approved source footage has audio muted.
- Desktop tests use synthetic tones and imagery, not live provider/OCR and not all original BGM/SFX assets.

## 6.2.0 known limits
The Adaptive renderer is an expanded 2D SVG compositor, not a desktop effects engine. The phone/app/API live path needs device verification; quality heuristics and history ranking cannot guarantee professional art or novelty. Optional AI illustration generation adds time and may fail. Fixtures demonstrate production rendering, not live provider response quality.
