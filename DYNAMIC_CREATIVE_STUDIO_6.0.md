# InfoReel 6.0.0 — Dynamic Creative Studio

A new, isolated creative mode beside the fully preserved 5.2.0 Motion Graphics
Studio and 5.1.8 Cinema/Creator/Commentary modes. This is a locally validated
build; the production Android phone and live Gemini/ChatGPT accessibility/API
routes have not been exercised in the Linux environment. No claim of guaranteed
studio quality or universal uniqueness is made.

## Upgrade on an already working phone

1. Let ongoing renders finish, stop the old AutoJs6 script, and back up the old
   project folder. Do not remove `/sdcard/Movies/NewsReel/` or `~/.newsreel/`.
2. Extract the complete ZIP so the new project contains `InfoReel/main.js`,
   `src/`, `termux/`, `tests/` and documentation. The user's previous path was
   `/sdcard/Scripts/InfoReel/InfoReel`.
3. Run:

   ```sh
   cd /sdcard/Scripts/InfoReel/InfoReel
   bash termux/update.sh
   bash termux/creative_setup.sh --benchmark
   ```

   `update.sh` backs up the installed Python helpers; it does not reinstall all
   packages or change user jobs/settings/API keys. `creative_setup.sh` probes
   real SVG rasterization, attempts the optional `librsvg` package only if the
   configured repository offers it, and optionally encodes a two-second Hindi
   visual benchmark to `/sdcard/Movies/NewsReel/creative_benchmark.mp4`. It
   reports actual elapsed time and the selected raster backend. The benchmark
   is not a guarantee against long-render Android process kills. If it fails,
   stop and share the output; all previous modes remain available.
4. Run the updated `main.js` in AutoJs6. Hold REEL > Create new reel > scroll to
   **Dynamic Creative Studio 6.0** (separate eighth entry). Choose Topic, Article
   link, Full article or Photo/OCR. Existing modes are still listed separately.

First-time installs use `bash termux/install.sh` before the creative setup.

## Workflow

- Select ChatGPT or Gemini app (default route, no API key for app mode), or the
  optional existing Gemini API key/model under Art direction. The API route
  uses the configured Gemini model for both script and shot generation; API
  quota/charges depend on your provider. No keys are bundled.
- Choose duration, narration voice, provider window, and approval/intro options.
  SFX can be disabled and BGM is opt-in from authorized existing local assets.
- First generates grounded narration and an art-direction concept. Existing TTS
  fallbacks generate narration. Audio preprocessing caches each scene, plus
  provider word cues if valid, otherwise labeled duration-weighted estimates.
- Each shot (including optional title intro) gets a separate fresh scene spec:
  freely positioned objects, paths, symbols, typography, gradients, colors,
  motion paths, timing, camera focus/pan/zoom, transition, and optional audio
  cues. No fixed layout selection or category palette in this renderer. A
  small reusable vector symbol library is a set of primitives, not a layout.
- Strict schema/identity/nonce checks, numeric grounding, text bounds, text
  collisions, caption zones, foreground obstructions, motion checks. The last
  20 completed Dynamic jobs' structural signatures and concepts are compared;
  changing colors or words alone does not pass. Similarity is heuristic, not a
  proof of originality or substantive transformation. Similar compositions
  cause up to two automatic repair requests, then a safe pause, not a generic
  template fallback. Archived JSON and prepared audio remain available.
- Per-scene cache keys include graph, audio, timing, backend, render quality
  and authorized SFX signatures. The renderer makes separate H.264/AAC parts,
  samples actual frame pixels for motion/blank checks, then assembles. Resume
  reuses validated matching parts; editing one narration/visual invalidates the
  corresponding shot. If a sampled quality check fails, only that shot is
  flagged for correction on Resume.
- Manual script and animated-preview approvals are inherited. Preview at
  540x960; final at 1080x1920, 25 fps. Manual review can regenerate one shot or
  edit narration; automatic mode skips review but not validation. Final MP4,
  cover, social caption files, creative layout/QA metadata and design history.

## Rendering and security

No arbitrary AI-generated executable code, markup, external URLs, network
assets, browser, Node installation, or cloud render node is required. The
compiler constructs its own SVG from validated data and bounds. On Linux we
verified FFmpeg's librsvg decoder and in-process native librsvg+cairo via ctypes.
The rsvg-convert CLI is a third probed fallback; it was not installed in the test
environment. Termux FFmpeg builds can differ: probe, don't assume. Each shot's
intermediate frames are cleaned; parts remain cached. Low phone RAM, storage,
font or Android worker termination can still interrupt long jobs.

The first release of this new mode is vector motion graphics only. It does not
integrate new AI images, 3D, character animation, licensed-video asset search,
vision-model review, or arbitrary code. All older image/reference/commentary
and Creator Hybrid capabilities remain available separately. Pixel QA is
limited to blank/static checks; it cannot assess factual truth or subjective
art quality. Use manual approvals until satisfied with real results.

## Engineering proof

`tests/test_creative.py` contains ChatGPT-authored scene graphs for two distinct
visual treatments of the SAME AI Agent topic, and a light-scattering explainer.
The same production renderer renders all three to MP4, with local English flite
fixture narration. The phone workflow uses the user's selected TTS provider.
The demo is not proof of a live AI app session or Hindi voice quality. Run
`python tests/test_creative.py /path/to/isolated/demo` on a compatible Linux host
with FFmpeg/flite; `node tests/test_creative.js` tests job routing and response
matching. Android setup provides an actual 2-second Hindi raster test.
