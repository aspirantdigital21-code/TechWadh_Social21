# InfoReel 5.1.7 — Premium Studio 2.0

## Upgrade (existing working Termux)
Stop AutoJs6 and any ongoing FFmpeg job. Back up the project, extract the full
ZIP, and replace the project files with the included InfoReel folder.
Do not remove /sdcard/Movies/NewsReel. Run:
```bash
cd /sdcard/Scripts/InfoReel/InfoReel
bash termux/update.sh
```
Then open the updated main.js in AutoJs6. The updater backs up the installed
helpers; no package reinstall is required for an already working installation.
For a new installation, follow INSTALL.md. A version marker prevents the
new JS from accidentally running an older set of renderer helpers.

## Studio controls
Hold REEL > Approvals, smart captions & intro.
- **Premium Studio 2.0**: new job default. Intro, caption lane, artwork, cards,
  branding, motion and colour form a consistent visual system.
- **Classic**: explicit opt-out, retains the old body renderer.
- Intro presets and sound are independent (Off, Quick, Premium, Documentary).
- Manual/automatic script, scene and video timeline reviews are still
  independent. Validation, permissions and safe checkpoints remain mandatory.

Ambiguous 5.1.6 Studio snapshots without a profile now select Premium rather
than accidentally combining classic body and premium intro. Very old pending
jobs without Studio settings still use the legacy defaults. Completed outputs
are never rewritten automatically. Existing pending video timelines may need
a fresh review because the renderer signature includes the Studio profile and
version. Downloaded media, plan, narration, credentials and settings are kept. If an
existing pending MP4 has the wrong profile/version, Resume offers to back up
that MP4 before rebuilding with the saved assets. Cancel preserves it.

## Rendering design
- Image-first opening, animated title, category accent, short factual context
  and visual attribution; matching cover. Intro uses an existing scene asset
  and original bundled optional whoosh; no extra AI generation.
- Separate artwork, header, data cards, word-highlight caption and credit lanes.
  With 1–4 data items, the information region adapts to leave more room for
  the image. No oversized red outlined captions, decorative icons or competing
  lower thirds in the Premium body.
- Clean AI editorial illustration prompts; local cards provide source-checked
  (not independently fact-verified) details. Natural signage/source marks
  are retained. Provenance labels for recorded AI or fallback illustrations.
- Foreground image is fit in its visual region with ambient side fill. Optional
  OCR detects existing text; text-bearing or uncertain images hold their framing.
  Text-clear stills use restrained push, pull or drift, not arbitrary large
  zooms. Source panels retain their configured fit/crop and authorization.
- Consistent category palette, minimal branding, short contextual ending,
  simpler transitions and quieter optional bed for basic Premium jobs. Automatic
  legacy boom/icon cues are omitted in the Premium body; Classic preserves them.
  Existing Creator audio choices and approved timeline effects remain available.
- `studio_layout.json` is a structural geometry/provenance/OCR and motion
  report, not AI semantic object detection or an automated guarantee of accuracy.

All exports remain 1080×1920 / 25 FPS. Intro is frame-exact (0, 20, 38 or
63 frames), with narration/audio shifted by exactly its duration. Video
preview and final use the same profile. An extra intro encoding pass may
increase export time. OCR is best effort; images with embedded lettering are
not erased, and imagery may be narrower to keep the original frame intact.
Real-device AutoJs6/provider behaviour and performance require phone acceptance.
