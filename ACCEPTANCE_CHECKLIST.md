# New 5.1.8 phone checks
- [ ] Run matching updater and updated main.js, check Premium Studio 3.0.
- [ ] Render a new article with 1, 2, 3 and 4 data cards, including a value
  longer than 14 characters; no incomplete words.
- [ ] Review comparison units and timeline dates before export.
- [ ] Verify source host, sensitive-news illustration labels, intro and final
  takeaway. Check clear-art motion and protection for text-bearing source images.
- [ ] Check existing Classic, manual/auto approvals, reference, floating and
  pending-job restore on your actual phone.

# New 5.1.7 phone checks
- [ ] Update existing Termux helpers; confirm version 5.1.7 and start the new main.js.
- [ ] Verify Premium default, Classic explicit opt-out, independent review/intro choices.
- [ ] Render a fresh article job, inspect studio_layout.json and all actual frames.
- [ ] Inspect 1–4 data items, long Hindi captions, source image text, and provenance.
- [ ] Check intro-to-body timing, cover, no unnecessary duplicate captions/brand.
- [ ] Resume the previous pending job, reapprove video timeline if requested.
- [ ] Check classic, app/API/manual video and compact floating on the real device.

# New 5.1.6 phone checks
- [ ] Stop previous AutoJs6 engine, extract full project, run termux/update.sh successfully.
- [ ] Hold REEL > Approvals, smart captions & intro, toggle approvals, save; reopen to verify persistence.
- [ ] Run one new basic job with all reviews ON, then one with all OFF.
- [ ] Confirm manual script/scene review remains available and automatic mode pauses on invalid inputs.
- [ ] Run a source-only or Creator job with timeline approval ON and OFF.
- [ ] Verify intro matches selected style and cover; no clipped title, narration begins after intro, no duplicated audio.
- [ ] Verify image text, captions, data, attribution and branding occupy separate regions.
- [ ] Resume older job unchanged; test pending-job settings deliberately; verify source/assets remain intact.

## 5.1 real-device Creator acceptance (not yet verified)

- [ ] Select personality, language, source-only/hybrid, app/API/manual analysis.
- [ ] Generate or import an illustration; decline or pause on failure without losing job.
- [ ] Review source/AI panels, matte, captions, effects, actual preview and final render.
- [ ] Change image, source interval, audio or plan; require reapproval.
- [ ] Local licensed audio credit in caption; test on-device filters and optional tracking.
- [ ] Old NewsReel jobs and existing app/floating provider workflow unchanged.

# InfoReel 4.8 — real-device acceptance checklist (NOT yet run)

Check actual target AutoJs6 + Termux installation, not just desktop tests.
- [ ] Back up scripts and data. Install new helpers; Diagnostics reports actual command round trip, Python, FFmpeg, FFprobe, yt-dlp, free storage, Hindi/English fonts.
- [ ] New job settings: set each duration, ChatGPT/Gemini, image mode, each voice and Auto/Manual/Off; pending settings remain fixed after changing global defaults.
- [ ] Auto candidates list title, source, duration and thumbnails when present; exercise Show More and Retry. Manual mode only offers manual/gallery/path. Off never prompts for references.
- [ ] Cancel selection and try bad URL/path; stays pending; explicit Skip makes normal reel only.
- [ ] Select video in Android MediaStore gallery; if permissions prevent it use file path. Play external preview, return using floating return button.
- [ ] Trim/crop sliders, panel scale, Fit/Fill, blur strength, reset, replace. Approve only after reviewing preview.
- [ ] Narration anchor review after actual TTS; overflow requires explicit correction or skip. Try trim, alternate scene and adjusted placement, then approve.
- [ ] Remove processed clip, resume exact source/config; modify source dimensions and remove processed clip, verify new preview and affected image cache invalidation.
- [ ] Preview scene thumbnails, play per-scene voice, regenerate selected image, replace with gallery, edit prompt and Hindi line; resume invalidated assets.
- [ ] Long-press pill or double-volume-down during stage; stop at safe checkpoint. Keep pending or explicitly cancel while preserving files. Test multiple pending jobs.
- [ ] Export landscape/portrait/square reference source and normal reel. Inspect captions, CardFix visuals, watermark, sound and transitions.
- [ ] Completed reel: Play, Share, Cover, Copy Caption, Open Folder (file manager fallback copies folder). Check publisher/source and panel photo credits.
- [ ] Private backup ZIP contains assets and pending files; verify restore into separate location. Sanitized logs contain no API keys.

## Floating/compact and photo-specific device checks
- [ ] With Gemini and ChatGPT separately, test open/closed apps and native floating launch.
- [ ] Start a job with a visible compact window around one-quarter screen width.
      Confirm no unintended expansion, image detection, image overflow/download,
      and the pill does not block the window.
- [ ] Resize/move the window mid-generation; confirm the next action uses current bounds.
- [ ] Test accessibility download, overflow popup and local OCR menu fallback;
      confirm the saved file is the actual full-resolution provider download.
- [ ] Try a fully collapsed thumbnail; verify safe restore or documented fallback.
- [ ] Check generated-original framing and technical/refusal fallback, scene review,
      fresh and resumed photo input, gallery and provider/OCR/manual source approval.


## New 4.9 on-phone acceptance (not run in desktop environment)
- [ ] Create Video Commentary from a gallery video; reject invalid URL/path and cancel safely.
- [ ] Configure your Gemini video API key/model; authorize upload; analyze a clip with speech and text; inspect timestamp coverage. Test quota/model failure and manual attachment fallback.
- [ ] Select all 12 content modes; verify script reflects selected mode and avoids invented details.
- [ ] Test ChatGPT and Gemini script provider and floating window controls.
- [ ] Review script, generate existing TTS, verify source-only scene thumbnails and playback.
- [ ] Edit trim, crop focus, Fit/Fill/blur, speed, optional permitted privacy blur; verify preview, freeze/replay labels and no missing narration.
- [ ] Edit one narration line, verify only affected voice is regenerated and previous approval is invalidated.
- [ ] Hold badge to pause; resume pending job without losing imported source, analysis, script or unaffected voice.
- [ ] Approve preview, export final MP4, test completed Play/Share/Cover/Copy Caption/Open Folder.
- [ ] Verify complete credits, no generated/web images; legacy article/photo/reference modes unaffected.


## 5.0 direct app mode — physical handset checks (unverified here)
- [ ] New Video Commentary defaults to Automatic Gemini app even with no API key; switch to ChatGPT only if app supports actual video uploads.
- [ ] Start with selected app closed and open; native floating verified when supported.
- [ ] Provider file menu, exact unique Downloads video selection, attachment chip and upload readiness; prompt is sent ONLY after verification.
- [ ] Android Share retry on picker failures, never select unrelated file; reject unsupported video and choose an explicit fallback.
- [ ] Pause during/after send, resume matching request without duplicate send, complete remaining chunks; staged temp copy removed after success.
- [ ] Automatically read valid analysis JSON / script JSON; verify actual video output, not text-only guessed analysis.
- [ ] Optional API mode still works with configured key; manual attachment remains usable.
