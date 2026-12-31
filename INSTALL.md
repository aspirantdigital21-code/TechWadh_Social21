# InfoReel 6.0 — Installation & upgrade

For the new Dynamic Creative mode follow DYNAMIC_CREATIVE_STUDIO_6.0.md. After updating helpers, run `bash termux/creative_setup.sh --benchmark`. Older modes do not need this optional renderer.

## Before upgrading
Stop the existing AutoJs6 engine. Back up your old InfoReel script folder and
`/sdcard/Movies/NewsReel/` (pending jobs, settings, keys, reel assets and outputs).
Do not remove this data folder. Backups may contain private credentials.

## Install this ZIP on Android
1. Download `InfoReel_6.0_Dynamic_Creative_Studio_Full.zip`, then extract it. It contains a
   single `InfoReel/` project folder. For the path below, extract into
   `/sdcard/Scripts/InfoReel/`, resulting in
   `/sdcard/Scripts/InfoReel/InfoReel/main.js`. You can choose a different
   location, but use that exact location when installing and running.
2. If Termux lacks shared-storage access, run `termux-setup-storage` and allow
   permission.
3. Run the included installer:
   ```bash
   bash /sdcard/Scripts/InfoReel/InfoReel/termux/install.sh
   ```
   This installs dependencies and updates helpers under `~/.newsreel/`.
   Existing user settings, audio assets, photos and completed jobs are retained.
   Internet access may be needed for packages, fonts and OCR models.
4. Enable the AutoJs6 Accessibility service and overlay permission. Grant
   media/storage and screen capture permissions when prompted. Open the
   extracted `InfoReel/main.js` in AutoJs6, and Run.
5. Hold the REEL badge > Diagnostics and logs to verify the Termux command
   round trip, storage, fonts and binaries.

## Already using InfoReel with working Termux?
Stop AutoJs6 and let any helper finish. Back up the old project folder, then
extract this complete ZIP into the parent of the existing `InfoReel/` project.
Overwrite the old project files (or use a fresh project folder). Do not delete
`/sdcard/Movies/NewsReel/`. If dependencies are already present and working,
update the installed Python helpers without reinstalling packages:
```bash
cd /sdcard/Scripts/InfoReel/InfoReel
bash termux/update.sh
```
For a first installation or missing dependencies, use the included install.sh.
Run the updated main.js in AutoJs6, and choose Resume for the previous job.
Use STUDIO_5.1.8.md for profile migration and settings. A pending video timeline
may need fresh approval for the new renderer. The updater writes a version
marker; if main.js reports a mismatch, run the matching updater again.
If the failed Creator script candidate still exists, confirm "Resume saved
Creator script?" to retry its validation without another AI request. Invalid
optional cue times are repaired. Other required fields still must validate.

## Already using 4.7, 4.8, 4.9 / either floating patch?
Install this complete project over (or beside) your backed-up project. No
standalone patch is required. All previous floating changes are in main.js.
Re-run the included installer so the matching helpers are installed. Do not
run two InfoReel AutoJs6 engines at the same time. Use Studio > Resume / manage
pending to continue an existing saved job.

## Rollback
Stop the script, restore your backup project folder, re-run that version's
Termux installer, then Run its main.js. Do not delete NewsReel job data.

## Desktop development and validation
Source modules live in src/. Run `python build.py` to regenerate main.js.
On Linux/desktop with Python 3, Node.js, FFmpeg/FFprobe, H.264 and libass:
`python tests/run_all.py`. No Android account or online provider is needed
for those tests. Real-device acceptance is separate (ACCEPTANCE_CHECKLIST.md).

## New Video Commentary mode
Tap REEL > Video Commentary / Remix. The default Automatic selected app mode opens Gemini (recommended) or ChatGPT, chooses the staged video from the Android file picker, verifies attachment, sends an analysis prompt and accepts the matching JSON. No API key is needed for app mode. A compatible provider app/account, video upload support, and Accessibility/storage permission are required; actual app/OEM behavior is device-dependent. Gemini API is optional; manual attachment is fallback. See VIDEO_COMMENTARY.md. No additional packages beyond the existing installer are needed.

## Upgrading from 5.1.4 or 5.1.5
This release changes Python renderers and adds the bundled intro sound. Stop
the old AutoJs6 engine, back up and replace the project, then run the included
termux/update.sh. No package reinstall is needed if dependencies work.
Resume the same pending job. When possible, InfoReel reads the existing provider
response or matching clipboard automatically. If needed, use Script JSON
recovery > Read current response, Copy manually, or Import clipboard/file.
Generate a new script only if you explicitly choose it.
