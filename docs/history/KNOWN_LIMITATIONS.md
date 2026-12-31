# 4.7 notes
Visible Gemini corner placement varies; only adjustable edge framing is provided, not universal erase. Original and provenance retained. Live Gemini refusal/attachment UI, Android Canvas and media permissions require phone testing. Technical errors may still require a safe pause for permissions/storage/session issues.

# Known limitations — InfoReel 4.6
- Android/AutoJs6 runtime is **unverified** in this environment. Device permissions, app version, UI scaling, MediaStore gallery, share intent, external player/return control, volume keys and actual Termux service integration need device checks.
- Gallery is an in-overlay MediaStore picker, not the system Photo Picker. Requires accessible media permissions. Manual path remains available. Thumbnails use Android API 29+ for content URIs; availability depends on permissions and publisher metadata.
- External player is intentional. After viewing, tap the floating Return button to continue; close player if necessary. Crop sliders regenerate a preview rather than offering live drag handles or live video scrub.
- Reference detection only uses accessible publisher metadata. No DRM/login bypass. Use authorized media. Some candidates have no title, duration or thumbnail; the UI uses available URL/source rather than inventing metadata.
- Duration targets guide scene count/word count; actual TTS determines final reel duration. Timing is planned at 25 FPS. No mid-render kill or mid-provider interruption: pause/cancel takes effect at safe checkpoints. A running FFmpeg export can finish before pause.
- Voice/provider/image settings snapshots and private backup files may contain the user's credentials. Keep phone files and private backups secure; don't share them.
- AI provider exact requested image aspect ratio and UI accessibility are not guaranteed; existing safe fallback retained.
- External file-manager directory intent is device dependent; if rejected, folder path is copied. Share and gallery require permissions.
- No automatic face tracking; blur covers selected crop. User-approved source footage has audio muted.
- Desktop tests use synthetic tones and imagery, not live provider/OCR and not all original BGM/SFX assets.
