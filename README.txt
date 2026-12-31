INFOREEL 6.0.0 — DYNAMIC CREATIVE STUDIO
New independent eighth mode. Start with DYNAMIC_CREATIVE_STUDIO_6.0.md.
Actual device SVG benchmark required; existing 5.2.0 and 5.1.8 modes stay separate.

INFOREEL 5.2.0 — MOTION GRAPHICS STUDIO
New: separate Motion Graphics Studio input mode. Read MOTION_STUDIO_5.2.0.md.
The complete previous 5.1.8 workflows are retained.

InfoReel 5.1.8 PREMIUM STUDIO 3.0 — Consolidated All-in-One
================================
AutoJs6 + Termux | Android | 1080x1920 reels, 25 FPS

Includes the complete 4.7 image/photo fixes, the native floating-window
controller, and the compact-window image download fix. No extra patch required.
NEW: Video Commentary / Remix — automatic Gemini/ChatGPT app video attachment and analysis (no API key required on supported app builds), optional Gemini API, actual video analysis, 13 modes, original
voiceover, source-only timeline editor and final export. See VIDEO_COMMENTARY.md.

NEW: Creator Director with adaptive Gen-Z/Western scripting, source-only or
Motion Hybrid, actual FFmpeg effects, editable scenes and authorized local
audio. See CREATOR_MODE.md. Includes JSON clipboard/file-import fixes.

Based on the supplied 5.1.3 ViralBold project, including its cold-open,
layout and Party quality gates. 5.1.4 fixes optional Creator SFX timing
through prompt, JSON validation, timeline and audio mix. Resume offers to
reuse the saved candidate for the same job/source. No extra patch required.
5.1.5 adds basic article/topic script rapid response detection, provider Copy,
scroll-to-latest, and saved response recovery without a duplicate prompt.
5.1.6 adds independent approval toggles, smart caption/visual separation,
optional premium intro and matching cover. See STUDIO_5.1.6.md.
5.1.7 unifies the Premium profile, art-first opening, adaptive information cards,
cleaner captions and restrained motion. See STUDIO_5.1.7.md.
5.1.8 fixes truncated data values and adds animated adaptive cards, comparison/timeline
styles, stronger opening, clear-art motion and recorded article attribution.
See STUDIO_5.1.8.md. Run termux/update.sh even when upgrading from 5.1.7.

START HERE
1. Stop your old AutoJs6 script and back up your existing project.
2. Extract the InfoReel folder to your Scripts location.
3. Follow INSTALL.md to install/update Termux helpers.
4. Open the included main.js in AutoJs6 and Run.
5. New reel > Provider window > Automatic native floating (default).

FILES
main.js             Ready-to-run AutoJs6 script
project.json        AutoJs6 project metadata (version 5.1.8)
src/ + build.py     Modular editable source; python build.py rebuilds main.js
termux/             Installer, no-package updater, renderers, intro engine/SFX
tests/              Desktop regression and real final-MP4 integration tests
verification/       Release test log and historical verification
docs/history/       Previous changelogs, fix matrices and documentation
INSTALL.md          Installation, upgrade, rollback
STUDIO_5.1.8.md     Premium 3.0 motion graphics, migration and controls
STUDIO_5.1.7.md     Previous Premium 2.0 documentation
STUDIO_5.1.6.md     Historical Studio settings
VIDEO_COMMENTARY.md  Legacy source-only mode and app/API/manual analysis
CREATOR_MODE.md      Advanced adaptive Creator and Motion Hybrid workflow
USER_GUIDE.md       Workflow and compact floating controls
CHANGELOG.md        Integrated fixes at a glance
KNOWN_LIMITATIONS.md  Device-dependent behavior
ACCEPTANCE_CHECKLIST.md  Real-phone acceptance checklist
TESTING_REPORT.md   Current validation status

IMPORTANT: Your actual HyperOS/AutoJs6 UI and cloud providers need phone testing.
A visible compact window is intended to work; a fully collapsed thumbnail with
no interactive content may need restoring. No root or Shizuku is required by
the implemented accessibility path. No jobs, credentials, or private assets are
included in this release.

6.0.1: see CREATIVE_RECOVERY_6.0.1.md for the local-repair update and pending job recovery.

Adaptive Visual Studio 6.2: see ADAPTIVE_VISUAL_STUDIO_6.2.md. Separate ninth mode, existing modes remain available. Upgrade using termux/update.sh.
