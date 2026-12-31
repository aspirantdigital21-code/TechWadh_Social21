# InfoReel 4.9 — Video Commentary / Remix

This is a separate job type, NOT the existing reference-panel function. Its visuals come entirely from the authorized source video. It does not call image generation, web image search, reference-panel image slots, or editorial image fallback. Original source credit is preserved. It does not make copyrighted footage copyright-free.

## First use

1. Update Termux helpers with the included installer. Run the included main.js in AutoJs6.
2. Tap REEL → Video Commentary / Remix.
3. Choose content mode (Auto, Commentary, Explainer, Neutral News, Storytelling, Voice-only Reaction, Educational, Detailed Breakdown, Documentary, Fact Check, Comedy, Highlights), approximate duration, script provider, video analysis method, existing voice, window mode, and captions.
4. **Automatic analysis:** choose Gemini API, configure your own API key and video-capable model in Studio → Video analysis API settings. The model field is editable; initial default is gemini-2.5-flash. If that model is unavailable, use a currently supported video-capable Gemini model from your API account. API key, access and quota are separate from the Gemini app. No API key is shipped. Gemini API receives compressed clips and the analysis prompt; API analysis and Gemini API scripting may incur charges.
5. **No key:** choose Manual Gemini video attachment. Each actual video chunk is exported to the job's video_analysis directory. Open Gemini using the handoff button, attach that MP4 in the provider file picker, paste the copied prompt, copy the returned complete JSON, tap Return to InfoReel, and paste into the analysis dialog. Invalid/incomplete chunks are rejected; do not paste guesses. This method is not fully automatic. If the provider app cannot attach videos, use an API or supported provider interface manually.
6. Choose a public authorized URL, the Android MediaStore picker, or enter an authorized local path. Confirm permission and enter source credit. For URL input, voice/audio analysis is opt-in only when the external source has no protected music and you are authorized to download/audio-analyze it. Otherwise the URL is imported visually only. For local video, audio can be analyzed, and source mix can be enabled only with explicit authorization. Original soundtrack is otherwise muted.
7. Supported sites depend on yt-dlp and on access/download permissions. No login/DRM bypass. If URL download fails, choose another URL or authorized local file. Limits: 0.4–300 seconds, 500 MB local; URL target 150 MB.

## Analysis and editing

- FFprobe checks video dimensions/duration/audio. FFmpeg normalizes the actual source and creates contiguous 40-second proxies at 4 FPS to analyze the full source, preserving audio when authorized. Local scene cuts and sampled OCR add evidence. Gemini analyzes actual video chunks, scene times, visible action, text, and speech/sound summaries. Each analysis must cover the entire chunk. Rapid events may be missed; this is not guaranteed frame-by-frame recognition.
- Analysis turns into a new Hindi/Hinglish script plus a source-time interval for every narration line. Existing Gemini or ChatGPT provider can create the script; selected Gemini uses API when automatic analysis is configured; selected ChatGPT uses the existing app automation. If response extraction fails, use the copied prompt / paste JSON fallback.
- Approve and edit narration. Existing Sarvam, ElevenLabs, Edge TTS and native TTS paths are used. Approximate target duration guides script generation; actual recorded narration controls the frame-accurate 25 FPS timeline.
- Scene editor supports trim start/end, automatic or manual speed, Fit (whole frame), blurred source background, authorized Fill/crop with subject positioning, privacy/owned-overlay blur, reset to AI mapping, source-only scene previews, voice playback, narration editing and move earlier/later. Source thumbnails accompany each scene. Required credits/marks must remain; do not obscure someone else's attribution. Subject position is a per-shot suggestion, not continuous tracking.
- If a clip is too short for narration, source footage slows within limits or freezes on an actual frame. If longer, the timeline shows the trimmed actual interval. Reordered or overlapping material and freeze frames are labeled; speed changes are labeled. Approve only non-misleading chronology. Target vs actual duration is shown.
- Original sound is muted by default. Authorized local sound can be mixed up to 20%; URL source sound is never mixed. Captions may be disabled. No BGM is added by this mode. Preview entire reel at 540x960, then approve timeline and render portrait 1080x1920 H.264/AAC. No outside visuals.
- Fact Check mode distinguishes observations from unverified claims. It does not perform independent web verification or authenticate a video. Verify real-world claims externally before publishing.

## Recovery and output

Job settings, source hash, analysis chunks, approved script, scene narration, edit decisions and actual timeline are persisted. A changed source hash stops the workflow rather than reusing incompatible analysis; create a new job with the new source. Changed script, voice, crop/speed, audio level or captions invalidate preview approval. Hold the capsule for safe pause; long-running Termux commands complete before the next safe checkpoint. Resume via Studio → Resume / manage pending, select the commentary job. The dedicated pending editor is reached via Resume, not ordinary image regeneration.

Final folder includes final.mp4, cover.jpg, caption.txt, platform-specific caption files, script.txt, analysis and timeline. Existing completed reel actions (Play, Share, Cover, Copy Caption, Open Folder) work through the shared menu. Source credit appears in each caption. Pending jobs may include private footage and API settings; backups must stay private.

## Tested versus unverified

Offline integration renders actual H.264/AAC test videos from landscape, portrait and square synthetic input at 25 FPS. Tests exercise API request construction using mocked transport, not live API. Android AutoJs6, Termux service, provider UI, actual cloud analysis, supported platform downloads and phone TTS remain unverified. Use ACCEPTANCE_CHECKLIST.md. The 4.8 legacy renderer and seven helper source files are unchanged.
