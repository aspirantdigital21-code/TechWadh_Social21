# InfoReel 5.2.0 — Motion Graphics Studio

This adds an independent procedural explainer mode to the complete 5.1.8
project. It is not a replacement for the image-based Premium Studio, Classic
or the existing video-commentary/remix pipeline.

## Existing Android installation

1. Stop the current AutoJs6 script. Let any running Termux export finish.
2. Back up the previous project folder. Extract this ZIP and replace the project
   files (including src, main.js and termux), **not** /sdcard/Movies/NewsReel.
3. In Termux:

```sh
cd /sdcard/Scripts/InfoReel/InfoReel
bash termux/update.sh
```

4. Run the updated main.js from AutoJs6. Tap REEL > Motion Graphics Studio.

The updater installs the new optional Pillow dependency only if missing. If
Termux cannot install Pillow, it reports that Motion Studio is not ready and
does not disable the existing 5.1.8 renderer. For a clean device use
termux/install.sh. Do not manually create the .motion_version marker: it
is written only after Pillow can be imported. The .studio_version marker stays
5.1.8 intentionally because that renderer is unchanged.

## Workflow

- Choose article URL, currently open article, OCR photo, or topic.
- Pick Gemini/ChatGPT app, duration, voice, window and review settings.
- The existing app automation reads a compact motion plan JSON; no image
  generation requests are made in this mode. Existing JSON recovery remains.
- Existing script approval, TTS fallback and per-job settings are reused.
- Local Python/Pillow builds original graphic layers; FFmpeg drives a frame
  clock from the actual cleaned narration and overlays readable libass captions.
- Manual approval: review the full animated preview, approve or edit a scene's
  narration or motion JSON, and Resume. Optional: insert a local owned/authorized
  video via the gallery into one scene; its audio is muted, full aspect ratio
  is fitted, and it does not loop. If shorter than the narration, the panel
  clearly says Clip ended. Remove the clip via the same review menu.
- Fully automatic: use Hold REEL > Approvals, smart captions & intro > Fully
  automatic; all reviews turn OFF for future jobs. With automatic review,
  this mode skips preview and runs directly to final export.
- Existing studio opening duration settings apply. Intro sound effect and
  existing BGM settings are not used by this new motion mode; voice only.
- Output: final.mp4, cover.jpg, caption.txt, youtube.txt, instagram.txt,
  facebook.txt and motion_layout.json. Existing completed-reel menu works.

## Scene schema

Each scene retains the existing line, caption_en and visual keys. Add:
```json
{
  "motion": {
    "type": "flow",
    "title": "From capture to schedule",
    "subtitle": "A simple workflow",
    "items": [
      {"label": "Capture", "value": "", "detail": "Collect tasks"},
      {"label": "Prioritize", "value": "", "detail": "Choose what matters"},
      {"label": "Schedule", "value": "", "detail": "Allocate time"}
    ],
    "unit": ""
  }
}
```
Ten types: hero, flow, metrics, comparison, checklist, form, timeline,
message, calendar, spotlight. A local gallery clip overrides the chosen scene
layout. Theme is selected from category; card content and sequence depend on
the topic. The renderer never executes AI-returned code. Simulated interfaces
are explicitly labelled. Numeric values must occur literally in the source to
be eligible; comparison additionally requires a valid common unit. Metrics
may visually count up to a supported integer with a unit, never claim live
data. Invalid optional fields fall back safely; article/source verification
remains the user's responsibility.

## Technical scope

- 25 FPS. Final H.264/AAC 1080x1920 from a 720x1280 procedural canvas;
  caption compositor runs at output resolution. Preview 540x960.
- Render caches per scene are keyed by motion data, cleaned audio, word timing,
  selected clip bytes, settings and frame position. A resumed job can reuse
  valid cached segments. Caches live below each job folder.
- Word highlighting uses provider timestamps if available and matching;
  otherwise estimated from actual narration duration. It is not semantic
  word alignment. Cleaned voice duration is used for the exact scene duration.
- No AI video model, HTML/browser runtime, After Effects, additional AI image
  costs, real account actions, proprietary UI replicas, automated real-world
  footage discovery, or automatic real UI screen recording. The demo is an
  original fictional workflow, not an imitation of the supplied clip.
- This is the first integrated Motion Graphics release. The renderer and
  Node-level mock/controller tests were exercised in the workspace. Android
  AutoJs6/Termux live provider UI, installation of optional Pillow on the
  user's device, and phone render speed require device acceptance.

## Tests
```sh
python tests/test_motion.py --render
node tests/test_motion.js
```
