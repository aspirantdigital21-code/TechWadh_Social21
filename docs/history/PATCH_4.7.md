# InfoReel 4.7 — targeted image and photo input corrections

Based on the supplied 4.6 ZIP. Existing reference workflow, CardFix/FFmpeg architecture, voice engines, provider automation, branding, job settings, pending jobs and output controls retained.

## 1. Gemini visible corner mark and image framing
4.6 directly fed the downloaded image to the renderer. It did not run a Gemini image postprocessor. 4.7 keeps the downloaded original in the job's originals/ directory. New Gemini image copies are reframed at the bottom by 8% using image_frame.py (FFmpeg) before use in the reel. Prompt composition leaves an expendable lower margin.

This is edge framing, not AI erasure, inpainting, or guaranteed automatic logo recognition. The original is untouched; AI provenance is recorded in the final caption. It does not remove the user's configured channel branding or automatically crop licensed web/gallery media. On Scene-wise review, choose Adjust generated image framing / original to adjust bottom (0–20%) and right (0–15%) margins, view both original and current image, or restore the original. For 4.6 cached images, confirm that the selected image is a Gemini-generated asset before reframing. If the user needs the exact full frame or the mark is elsewhere, restore the original or replace the image. A screenshot is needed to tune a different mark position.

## 2. Failed image requests / third attempt
- One normal request, a second normal request only after a technical failure, then at most one distinct generic symbolic request. Explicit refusal skips repeating the refused prompt.
- The symbolic request is classified from the approved script/scene: cricket equipment, generic cinema studio, sports gear, banking, technology, education, health, etc. No refused names, real likeness, brands, logos, protected characters, graphic visuals or text are copied into the symbolic prompt.
- Approved factual narration and the label are independent renderer text, so a real name may remain in the caption without generating that person's likeness.
- If generation/download still fails, the real local Android Canvas editorial card uses the existing approved label and a generic symbol when supported. This scene is marked local fallback, processing continues, and the user can review or replace it before approving the reel.
- Download waiting is bounded; explicit pause, session timeout, permission and unrecoverable storage failures still stop safely instead of being hidden.

## 3. Photo input
4.6's fresh photo branch saved photo.png but skipped readPhoto(), then tried reading the absent article.txt. All fresh and resumed photo jobs now go through ensurePhotoArticle(): capture/select -> decode/save -> analyze -> approve -> article.txt -> reference/script.
- Android gallery, screen capture, recent photos and manual path selectable.
- Provider share includes URI grant and attachment check; when not verified, confirm manual attachment. A unique request_id prevents stale responses.
- If the provider cannot attach/read a photo, retry, run Termux Hindi/English OCR locally or write the description. A different photo can be selected before approval. Private image/document results are not used for reel creation.
- Analysis draft and edits are persisted for resume; the approved photo is included in source attribution.
- The exact Android error from the user's device was not supplied; code fixes the confirmed missing analysis step and improves share/OCR/error handling. Real provider UI and permissions remain device-dependent.

## Installation / update
Stop old AutoJs6 script, extract 4.7, run its termux/install.sh, and launch new main.js. Existing 4.6 data, keys and pending jobs must remain. If already installed correctly, only the updated render.py and new image_frame.py need copying to ~/.newsreel/ from the extracted termux directory (then launch the new main.js from the 4.7 project). Full installer remains supported.

## Verification
- tests/test_photo_image_fixes.js: 16 actual JS control-flow checks using mock Android/provider primitives.
- tests/test_image_frame.py: 8 real FFmpeg image/provenance checks.
- tests/test_full_render.py normal: real MP4 with framed image, symbolic image/local fallback markers and photo attribution.
- tests/test_full_render.py portrait: actual reference-panel image framing/provenance plus existing moving reference, muted source audio, narration, normal restoration checks.
- The original 4.6 regression suites and prior 131-assertion logs are included. Newly executed 4.7 evidence has the _47 suffix in verification/. Android and live Gemini remain unverified.
