# TechWadh Social21 — InfoReel

An Android-first social video creation and automation studio. The supplied InfoReel 6.2.0 package is organized around an AutoJs6 front end, a Termux/Python media backend, modular JavaScript source, automated regression tests, and release documentation.

> **Project status:** Repository bootstrap. The source archive has been inspected and its structure documented. The full 192-file source payload still needs to be pushed from the extracted archive; this README does not claim that those source files are already present.

## Project at a glance

- **Product:** InfoReel
- **Release represented by the supplied archive:** 6.2.0
- **Android entry point:** `main.js` (AutoJs6)
- **Editable JavaScript:** `src/`
- **Python / Termux backend:** `termux/`
- **Tests:** `tests/`
- **Release evidence and historical records:** `verification/`, `docs/history/`
- **Build:** `python build.py`

## Planned repository layout

After importing the archive, the repository root should contain:

```text
.
├── main.js
├── project.json
├── build.py
├── src/                 # Modular AutoJs6 JavaScript source
├── termux/              # Python renderers, helpers and install/update scripts
├── tests/               # Offline regression and render integration tests
├── verification/        # Release verification logs and artifacts
├── docs/
│   └── history/         # Historical release documentation
├── INSTALL.md
├── USER_GUIDE.md
├── CREATOR_MODE.md
├── VIDEO_COMMENTARY.md
├── ADAPTIVE_VISUAL_STUDIO_6.2.md
├── CHANGELOG.md
├── TESTING_REPORT.md
└── SHA256SUMS.txt
```

## Main capabilities documented in the 6.2.0 package

- Social short-video / reel creation workflows
- Video commentary and remix workflow
- Creator Director and motion-graphics workflows
- Dynamic Creative Studio
- Adaptive Visual Studio 6.2
- Termux-backed media rendering and helper scripts
- Offline JavaScript/Python regression tests

See `ADAPTIVE_VISUAL_STUDIO_6.2.md`, `CREATOR_MODE.md`, `VIDEO_COMMENTARY.md`, and `USER_GUIDE.md` for feature details once the archive is imported.

## Build and test

Run from the repository root on a desktop environment with Python 3, Node.js, FFmpeg and FFprobe installed:

```bash
python build.py
python tests/run_all.py
```

Android device acceptance is separate; follow `INSTALL.md` and `ACCEPTANCE_CHECKLIST.md`.

## Android installation

The application is designed for AutoJs6 + Termux. Read `INSTALL.md` before installing. Back up existing user data under the NewsReel storage directory; runtime settings, credentials, generated assets and jobs are not part of the source archive.

## Important

- Do not commit API keys, provider credentials, personal media, generated user data, or private runtime backups.
- Keep `main.js` in sync with `src/` by running `python build.py` after source edits.
- Treat test reports as the evidence they are: desktop tests do not guarantee behavior on every Android/OEM/provider combination.
