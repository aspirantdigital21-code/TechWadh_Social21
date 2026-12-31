# InfoReel 6.2.0 — Adaptive Visual Studio
## Upgrade
Stop AutoJs6 and let ongoing renders finish. Back up the old project and extract
the new full ZIP containing the InfoReel/ folder. Keep /sdcard/Movies/NewsReel
and ~/.newsreel (jobs, assets, settings, credentials).
    cd /sdcard/Scripts/InfoReel/InfoReel
    bash termux/update.sh
The update copies helpers and probes the existing SVG renderer. If Adaptive is
not ready, run:
    bash termux/adaptive_setup.sh --benchmark
This verifies advanced SVG rasterization and optionally runs a 2-second Hindi
1080x1920 benchmark. It does not require Chromium, Node or a compulsory API.
Run the updated main.js in AutoJs6 and select Create new reel > Adaptive Visual
Studio 6.2 (separate ninth option). Topic, article, web link and photo/OCR inputs
are supported. Older Cinema, Motion Studio, Creator and Dynamic modes remain
available. Pending 6.0.x jobs stay on the old compiler.

## Real workflow
The default "Selected AI app" route uses existing Gemini or ChatGPT Android
accessibility automation. API is optional. Existing TTS settings are separate.
First script only, then speech timings, then a separate creative-director
response proposes two art treatments with specific beats. A small novelty
heuristic ranks the alternatives; it is not a professional art judge. The
selected concept and accepted raw scene JSONs are cached. Subsequent requests
are scene-specific and include the director treatment, word timing, current
beat and previous root anchor state. Editing a narration line preserves
compatible art direction and unaffected shot hashes.

The new data-only compositor accepts independent materials and gradients,
solid vector device/window/envelope/lock/shield/coin artwork, custom normalized
quadratic/cubic paths, nested groups, rounded clips, shadows, simple particle
fields, explicit parallax depth, caption lanes selected by foreground/label
occupancy, multi-line label fitting, and matching named root anchor transitions.
It renders real SVG frames (librsvg), then uses cached FFmpeg parts. Matching
anchor interpolation is not arbitrary vector morphing or a 3D camera.

Optional AI illustrations are OFF by default. Enable them in the Media row
to let the director/shot spec request a single local image layer. The existing
selected AI app's image automation generates the illustration and the renderer
clips, layers and animates it; illustration disclosure is visible. No external
URLs or paths are accepted from the model. Image mode can add generation time
or pause on failure. Existing real media workflows remain separate. Use only
authorized audio assets. Video sources and older workflows are not transformed
into copyright-free material by the renderer.

Automatic checks reject unsupported executable/remote fields, unsourced
numerical text, tiny sparse compositions, missing motion, overlapping labels,
unsafe text bounds, recent repeated geometry, and blank/nearly-static sampled
renders. These are approximate technical/visual heuristics. They cannot assess
taste, meaning, factual truth or guarantee creative uniqueness. Manual storyboard/
preview review remains available. Automatic mode skips user approvals, not
validation. Both API and app routes may fail due to provider response quality
or changing app UI. Optional manual JSON import and pending-job recovery remain.
If the new engine cannot validate a scene, it pauses rather than substituting
a generic template.

## Verification and limits
- Four distinct original fixture treatments (two phishing, science, finance),
  including three consecutive shared-anchor shots: actual 1080x1920 25 FPS MP4.
- Tests include actual SVG raster, embedded local image with AI-illustration
  disclosure, Hindi text and ASS caption generation, unsafe/external field
  rejection, sparse composition check, app-retrieval routing mock, cache reuse.
- Demo inputs are developer-authored scene graphs with local English flite
  fixture narration, not live Gemini/ChatGPT-generated responses or real Hindi
  TTS. The demo is a test of the production renderer, not a promise of identical
  output on arbitrary prompts.
- Existing 6.0.1 repair tests and regression tests are recorded in verification/.
- Android live app/API flows and native phone performance were NOT tested in the
  build environment. The existing user's phone previously rendered 6.0.1; the
  new advanced probe must pass on that device. Full motion graphics, real 3D,
  true motion blur, path-to-path morphing, automatic vision-model judging and
  flawless unique quality per video are NOT claimed.
