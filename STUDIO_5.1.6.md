# InfoReel 5.1.6 — Premium Studio

## Update
Stop AutoJs6, back up the previous project and extract this ZIP into the
parent of your existing InfoReel folder. For an already functioning Termux:
```bash
cd /sdcard/Scripts/InfoReel/InfoReel
bash termux/update.sh
```
Run main.js in AutoJs6. The updater copies the matching renderer modules
and original intro sound and backs up installed helpers. For a first install
use termux/install.sh. Do not delete /sdcard/Movies/NewsReel/.

## Hold REEL > Approvals, smart captions & intro
| Setting | New job default | OFF behavior |
|---|---|---|
| Script approval | ON | Continue after validated script |
| Scene-wise approval | ON | Continue after complete valid media |
| Timeline approval | ON | Video modes only: export valid timeline automatically |
| Smart visual / separated captions | ON | Classic full-bleed layout and overlays |
| Intro | Premium | Disabled: start immediately with narration |
| Intro sound effect | ON | Silent intro |

Fully automatic sets all three review toggles OFF; Manual reviews restores
them to ON. Save settings. New jobs snapshot the settings. Pending job
management can change the same settings for a specific job; existing jobs
without these settings retain the classic layout, no intro, and manual
approvals. Updating a pending job invalidates old video preview/timeline
approval but preserves downloaded clips, narration and generated images.

Manual approval is never bypassed for authorization of third-party reference
media. Invalid script JSON, missing assets, incomplete analysis, unsafe
timeline/source mismatch, or device failures still pause the workflow.
The video timeline review is separate from the basic/news reference consent
and source timing controls.

## Premium openings
- Off: 0 frames.
- Quick: 20 frames / 0.80 seconds.
- Premium: 38 frames / 1.52 seconds.
- Documentary: 63 frames / 2.52 seconds.

The opening uses the job title, category accent, short contextual detail
when available, branding and one existing scene image or permitted source
frame. It does not request a new AI image. Layout is composed by the local
renderer; intro footage is fit rather than cropped. The built-in whoosh is
original, optional, and does not repeat during the body. The narration and
source timeline remain unchanged, shifted by the exact opening duration.
Cover image matches the opening when enabled. The additional encode may
increase export time.

## Smart visual design
Images and source clips have their own visual region. Captions are rendered
in a dedicated lower lane, with contrast and word-level timing. Branding and
source credit have separate spaces; data and quote panels do not compete
with the caption lane. Images requested from AI avoid embedded editorial
headlines. Existing real-image text and original attribution remain visible.
Optional local OCR detects text and restricts zoom; even without OCR, the
layout reserves room. The classic layout remains an option.
