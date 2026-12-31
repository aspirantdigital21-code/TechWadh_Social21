# Feature preservation — 4.6 vs 4.5 / CardFix

The original renderer, provider engines, voice engines, input choices, CardFix effects, branding and outputs are retained. See FIX_MATRIX.md for the 20 corrections, TESTING_REPORT.md for desktop verification, and ACCEPTANCE_CHECKLIST.md for unverified Android steps.

## Historical 4.5 comparison
# Feature preservation — 4.5 vs 4.4 / CardFix

| Area | Status |
|------|--------|
| Floating REEL capsule + drag + saved position | Preserved + richer states |
| Tap / long-press gestures | Preserved |
| Premium bottom sheets | Preserved |
| Article / photo / topic / web link | Preserved; link uses canonical article.txt |
| ChatGPT + Gemini automation | Preserved |
| CardFix effects / no-ref path | Preserved |
| Web / AI / hybrid images | Preserved |
| Voice engines + Hindi VO/captions | Preserved |
| Branding, logo, tags, overlays | Preserved |
| Cover + social caption | Preserved |
| Resume / regen / cleanup | Preserved; recovery fixed |
| Option B ref layout + continuous playback | Preserved |
| Audio-only timeline AUTO | Preserved |
| Metadata filename | **Fixed** (canonical contract) |
| panel_scale recovery | **Fixed** (exact restore) |
| 0.15s dual-slot floor | **Fixed** (frame-aware) |
| InShorts publisher → ref flow | **Integrated** |
| Studio menu breadth | **Expanded** |

Nothing legitimate from 4.4 was removed.
