# 4.7 update
See PATCH_4.7.md. Stop old script, extract new project, run the new installer (or copy render.py and image_frame.py from its termux folder to ~/.newsreel/ if 4.6 is already correctly installed), then run the new main.js. Do not remove existing jobs or assets.

# Installation & Upgrade — InfoReel 4.6 — Corrected Build

## Fresh install
1. Extract so that `InfoReel/main.js` is at `/sdcard/Scripts/InfoReel/InfoReel/main.js` (or your preferred Scripts path).
2. Termux:
   ```bash
   bash /sdcard/Scripts/InfoReel/InfoReel/termux/install.sh
   ```
3. AutoJs6: enable Accessibility + Overlay permission, run `InfoReel/main.js`.
4. Tap floating REEL pill to create; long-press for Studio menu.

## Upgrade from 4.x / CardFix
1. **Backup** `/sdcard/Scripts/InfoReel/` and `/sdcard/Movies/NewsReel/` (settings, keys, completed reels, pending jobs).
2. Extract the new ZIP over the project folder (overwrite sources + main.js).
3. Re-run `termux/install.sh` so helpers under `~/.newsreel/` are updated.
4. Run `main.js`. Voice keys, branding, image mode, and finished reels are preserved.
5. Pending jobs: Resume from Studio. Reference recovery uses saved crop/panel/blur (no silent `panel_scale:1`).

## Rollback
1. Restore the previous project folder from your backup.
2. Re-run that version’s `termux/install.sh`.
3. Restart AutoJs6 script.

## Verify
- Studio → Diagnostics: Accessibility, overlay, Termux, `.ready`, `render.py`.
- Desktop tests (optional):
  ```bash
  python3 tests/test_metadata_contract.py
  python3 tests/test_auto_timing.py
  python3 tests/test_ref_layout.py
  python3 tests/test_ffmpeg_ref.py
  python3 tests/test_integration_render.py
  ```

## 4.6 upgrade notes
- Stop the old AutoJs6 script before copying. Do not delete /sdcard/Movies/NewsReel.
- You must run **this ZIP's** termux/install.sh; studio.py is new and all updated helpers must match generated main.js.
- Grant AutoJs6 photos/videos or storage access if Android requests it. If gallery is empty/unavailable use Manual file path. External player and file manager support vary by device.
- From Studio → Pending jobs, choose the job before resuming. Legacy jobs without snapshots migrate on first resume; old un-fingerprinted images/audio may be regenerated.
- Verify with Studio → Diagnostics and run python tests/run_all.py on a desktop with Node.js and FFmpeg. Read device checklist.
