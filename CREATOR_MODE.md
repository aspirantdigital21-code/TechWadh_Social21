> 5.1.1: **Dance / Party — Bold Gen-Z Banter** is a dedicated Creator personality.
> Auto and Witty also choose context-aware party banter when the footage is clearly
> lighthearted. Fresh short hooks, natural Hinglish/English slang, visual callbacks
> and punchlines (not body-based or sexual commentary); no guaranteed viral result.
> Old approved plans are not silently regenerated. Start a new Creator job.
> Hindi punchlines now use Noto Sans Devanagari with zero letter spacing.

# InfoReel 5.1 — Creator Director

REEL → Video Commentary / Remix → Content mode → Creator Director.

1. Choose Auto creative direction or Witty / Western Gen-Z, Story, Cinematic,
   Serious, Explainer or Highlights. Choose Hindi/Hinglish (Devanagari) or English.
   English sets the job-local voice language; non-English Edge voices use an
   English fallback and native TTS requests English (US). Global settings stay unchanged.
2. Pick **Source-only Creator** or **Motion Hybrid** (source + relevant original
   AI illustrations; the stills are animated locally, not AI-generated video).
3. Select Gemini/ChatGPT app, Gemini API, or manual analysis. Existing app upload
   automation, floating-window control, manual JSON and provider settings remain.
4. Select authorized source video; the actual video is analyzed before scripting.
   The director writes a new hook, angle, compact narration and per-scene edit plan.
   Serious events are not treated as comedy. Exact source timestamps and uncertainty
   are retained. The original source soundtrack is muted in Creator.
5. Review narration and the scene timeline. If an illustration is required, the
   selected provider generates it or you can import an authorized image. Failure
   offers retry, gallery, source-only or a checkpointed pause. Source and AI
   images are distinguished in output; attribution is preserved.
6. Open any scene to edit trim, framing, visual source, camera, grade, effect,
   transition, short punchline, sound cue, narration, image or order. Generate a
   540×960 preview, watch it, then approve to export 1080×1920 H.264/AAC at 25 FPS.
   New commentary jobs do not display the distracting speed/freeze headings.
   Contextual earlier-footage and illustration disclosures remain.

## Actual FFmpeg feature mapping
- Source-only, animated still, top/bottom split, AI background with source panel,
  or alpha-composited subject with aligned local matte.
- Push, pull, pan, parallax-like layered inset motion and subject focus;
  preserve full source by default. Authorize Fill if a crop is appropriate.
- Neutral, cinematic, warm, cool, vivid or monochrome grading.
- Motion blur (tmix), glow (gblur/blend), short chromatic glitch, deshake,
  perspective, speed ramp, optional motion interpolation (minterpolate; heavy).
- Hard cut, fade, short white flash, wipe and whip/slide entry. Transitions
  use the previous scene end frame; if unsupported, use a safe fade.
- Subtitles and brief animated narrative punchlines instead of technical badges.
- Optional **authorized** local music bed and timed local SFX. Looks for
  bgm_upbeat.mp3 / bgm_cinematic.mp3 / bgm_calm.mp3 / bgm_tense.mp3 /
  bgm_tech.mp3, then bgm.mp3, in NewsReel/assets. Existing whoosh.mp3,
  boom.mp3, sfx_alert.mp3, sfx_cash.mp3 are supported. No music is fetched.
  Narration drives audio ducking when sidechaincompress exists. Auto beat
  alignment estimates a small bed-start offset from detected onsets; it does not
  move spoken narration or force every cut to a beat. Disable in Creator settings.
- Actual metadata and media hashes invalidate approval after edits or replacement.
  Narration overflow requires editing or selecting a genuine cutaway, rather
  than holding an unrelated frozen frame for long stretches.

## Limits
Creator has no automatic semantic segmentation model bundled. For a cutout,
select an authorized aligned black-background/white-subject PNG/JPG or MP4 matte;
a video matte must cover the source duration. No attribution removal. Layered
parallax is not 3D depth reconstruction. Optical flow tracking uses OpenCV when
installed; absent/unreliable tracking uses AI focus keyframes. Check the Creator
review capability menu for actual available filters. Heavy interpolation is off
by default. No promise that each provider will accept video or generate every
image. App upload, downloads, real-device floating behavior and provider voices
require Android testing. In synthetic integration tests the final output uses
generated test patterns and tones, not provider media. No conversion can make
unlicensed footage copyright-free. Use content you own or may lawfully reuse.

## Existing workflow
All news/article/photo, reference-panel, CardFix, voice engines, and legacy
render.py are retained. This is an isolated extension of commentary.py and the
AutoJs6 controller, not a renderer replacement. Pending old jobs retain their
saved settings; start a new Creator job for Creator-specific options. The long
JSON clipboard/file importer and escaped HTML/quote fixes are included.

### Sound cue timing (5.1.4)
The optional `sfx_at` field denotes a fraction of each actual rendered scene,
not source-video seconds. For example, 0.5 is halfway. Numeric fractions are
retained, numeric strings and explicit percent strings are normalized, and
invalid/ambiguous values safely default to 0.15. The timeline notes explain
repairs. The scene's Sound cue menu lets you change the percentage. Required
script fields and allowed cue names remain strictly checked.
