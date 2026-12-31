# InfoReel 5.1.3 — Viral Reels / 18+ bold party engine

Target: adult entertainment dance/party/performance Shorts with cold-open energy,
layout variety, impact moments, kinetic punchlines. Still forbids sexualizing
real people in the footage.

## Implemented

### Script / director
- Cold-open rule: first scene ≤1.4–1.6s, reaction only, camera push/track/pull/pan
- Ban on weak intros (देखिए / this video / welcome…)
- 18+ bold voice: savage-cheeky, mild non-targeted profanity OK; no body ratings or sexual jokes about people on screen
- HOOK → ESCALATION → MIC-DROP structure with callback ending
- music_mood defaults to upbeat for party when local audio is enabled

### Visual
- New `layout` enum: auto | full_bleed | punch_inset | top_strip | side_react | split_react
- full_bleed / punch_inset use stronger zoom motion (crop path if authorized, boosted inset otherwise)
- top_strip / side_react / split_react give real composition alternatives to blurred inset
- Kinetic punch: larger type, snappier scale pop (80→108→100), shorter on-screen time

### Quality gates (validate)
- Reject robotic movement descriptions
- Reject weak first lines
- Reject party cold-open that is too long or static
- Reject 100% static party plans
- Require layout/camera variety when party has multiple scenes
- Hybrid honesty note when no AI cutaway planned

### Tests
- tests/test_party_banter.py covers cold-open, layouts, robotic/weak/static rejection, kinetic ASS

## Not claimed
- No automatic face/body segmentation
- No guarantee provider models always obey (gates force retry)
- No music download; local authorized assets only
- No virality guarantee
