# Importing the InfoReel 6.2.0 source archive

The supplied archive contains 192 files (about 1.78 MB uncompressed) under one top-level `InfoReel/` directory. The Git repository itself is the project root, so copy the *contents* of that inner directory into the repository root. Do not create an unnecessary `InfoReel/InfoReel/` nesting level.

## Expected top-level groups

| Path | Purpose |
|---|---|
| `main.js` | Generated AutoJs6 entry point |
| `src/` | Editable JavaScript modules |
| `termux/` | Python backend, renderers, installers and update scripts |
| `tests/` | JavaScript/Python regression and render tests |
| `verification/` | Current and historical verification records |
| `docs/history/` | Historical documentation |
| `build.py` | Rebuilds `main.js` from `src/` |
| `project.json` | AutoJs6 project metadata |
| `SHA256SUMS.txt` | Archive integrity manifest |

The archive also includes current user/install guides, feature documentation, changelogs, limitations, acceptance checklist and testing report.

## Recommended import using Termux

1. Put the supplied ZIP in a location accessible to Termux, for example `~/storage/downloads/`. If needed, run `termux-setup-storage`.
2. Clone the repository:
   ```bash
   cd ~
   git clone https://github.com/aspirantdigital21-code/TechWadh_Social21.git
   cd TechWadh_Social21
   ```
3. Extract the archive to a temporary directory, then copy the contents of its inner `InfoReel/` folder into the repository root:
   ```bash
   mkdir -p ~/inforeel-import
   unzip ~/storage/downloads/InfoReel_6.2.0_Adaptive_Visual_Studio_Full.zip -d ~/inforeel-import
   cp -a ~/inforeel-import/InfoReel/. .
   ```
4. Review the staged files before committing:
   ```bash
   git status --short
   git diff --stat
   ```
5. Build and test on a suitable desktop/Termux environment with the required dependencies:
   ```bash
   python build.py
   python tests/run_all.py
   ```
6. Commit and push:
   ```bash
   git add .
   git commit -m "feat: import InfoReel 6.2.0 automation project"
   git push origin main
   ```

## Keep private data out of Git

Do not add API keys, provider credentials, Android app data, personal photos/videos, generated reels, pending jobs, or runtime backups. The supplied documentation identifies runtime data as separate from the source project. Review the archive and generated files before pushing.

## Source of truth

Use the supplied 6.2.0 archive as the source payload. This document describes the import layout; it is not a substitute for the application source files. The repository README explicitly distinguishes this bootstrap documentation from the full source import.
