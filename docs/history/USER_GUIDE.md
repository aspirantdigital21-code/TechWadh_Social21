# 4.7 image and photo workflow
In Scene review, select a generated image and Adjust generated image framing / original. Local/symbolic fallback scenes are labelled; edit, regenerate or replace before approval. Photo input now includes Gallery/Screen/Path and analysis options: provider, OCR, manual. Explicitly approve the source before script generation.

# User workflow — InfoReel 4.6

## Create a reel
1. Open an article (InShorts, browser, etc.), photo, or prepare a topic/link.
2. Tap the floating **REEL** capsule.
3. Choose input: full article / photo / topic / web link / resume.
4. Review the new-job configuration (~15–60s, provider, image mode, voice, reference mode).
5. **Reference** (if mode ≠ off): review auto candidates → preview/edit trim/crop/blur/panel → **Approve** or Skip.
6. Script is generated with approved reference context → review/edit Hindi lines → Approve.
7. All voiceovers generate → timing/anchor review.
8. Layout-aware images → scene review → approve.
9. FFmpeg render → play/share final.mp4 + cover + caption.

## Studio (long-press capsule)
Create, Resume, Reference settings, AI provider, Images, Voice, Branding, Edit script, Regenerate, Completed reels, Diagnostics, Cleanup, Discard pending, Close.

## Notes
- Double volume-down or long press while busy requests a safe checkpoint pause.
- Termux processes generally cannot pause mid-flight; cancel at checkpoints. Avoid force-stopping mid-render.
- Do not publish automatically; share only when you choose.

## 4.6 controls
New reel: review duration, provider, image source, voice and reference together before Start.
Reference selection: Auto (candidates + retry/show more), Manual (URL/gallery/path), Off (normal reel). Cancel keeps job pending; only Explicit Skip or Off discards reference.
Preview: play processed preview in external app, tap floating Return to editor. Trim and crop sliders, panel size, Fit/Fill, blur and reset/replace all update the next generated preview. Approve exact preview. After narration, approve placement; on overflow choose another line, trim, explicitly end-align, manual time, or explicit skip.
Scene review: tap thumbnail row, play audio, regenerate only that image, gallery replacement, edit narration/visual. Changing narration/visual invalidates dependent caches; narration change pauses for safe resume.
Pause: long-press badge or double-tap Volume Down while busy, then keep pending or cancel (files retained). During an external player use Return first. Pending jobs menu lists all active jobs. Completed reels menu has Play, Share, Cover, Copy Caption and Open Folder. Folder action may copy path as fallback.
Backup: actual private ZIP of settings and pending jobs. Contains keys; don't share it.
