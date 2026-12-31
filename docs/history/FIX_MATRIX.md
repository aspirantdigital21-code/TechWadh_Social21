# Requested 20-item correction matrix

"Implemented" means code is present and connected. Android UI rows still require actual-device acceptance; see KNOWN_LIMITATIONS.md.

| # | Implementation | Verification |
|---:|---|---|
| 1 | getReferenceMode reads per-job and global config, auto/manual/off workflow | Actual JS regression |
| 2 | Explicit Skip only; cancel pauses; invalid URL/path returns chooser | Actual JS regression |
| 3 | Publisher append survives source body initialization; fetch scratch file preserves original content; canonical metadata | JS source test + mocked HTTP entrypoint |
| 4 | Actual VO timeline; trim, alternate line, adjusted placement with approval, manual start, explicit skip | Actual JS overflow/alternate/adjusted/timeline-failure tests; device trim UI unverified |
| 5 | Shared 25-FPS integer frame scene clock/windows, one-frame overlaps, strict renderer placement | Frame planner and actual full exports |
| 6 | Fit pads the entire crop; Fill scales/crops; preview choice persisted and applied by FFmpeg | Actual pixel comparison |
| 7 | approved_config, source and processed hashes, source/layout reapproval, panel invalidation, job snapshots | JS changed/same-source recovery tests; actual interrupted Android job unverified |
| 8 | Candidate rows show available title, thumbnail, source/duration; pages and fresh publisher re-fetch | Metadata tests; device thumbnails/list actions unverified |
| 9 | MediaStore gallery with content URI stream copy; optional file path | Android unverified |
| 10 | Native trim/crop/panel/blur sliders, fit/fill, reset/replace, processed external preview + return button | FFmpeg processing verified; Android UI unverified |
| 11 | Unified duration/provider/images/voice/reference review, persisted snapshots | Actual JS settings load test; Android menu unverified |
| 12 | Stage badge map and checkpoint pause; stop menu retain pending or cancel safely; no mid-render kill | Android events/service unverified |
| 13 | Scene thumbnails, individual playback, targeted regeneration, gallery copy, script/prompt changes and cache invalidation | Android UI/provider workflows unverified |
| 14 | Per-job settings snapshots and list multiple pending jobs, editable provider/ref mode | JS snapshot test; device pending list unverified |
| 15 | Completed MP4 play/share, cover viewer, clipboard caption, folder intent/path fallback | Android intents unverified |
| 16 | Termux round-trip health, real version/font/storage checks, sanitized logs, private ZIP backup | Actual desktop health/backup test; Termux service and Android log UI unverified |
| 17 | Original/publisher URL, InShorts, reference source, normal/reference-panel image credits in caption and platform text | Actual full render test |
| 18 | Previous test scenarios preserve/strengthen actual assertions, placeholder checks replaced | All suites executed |
| 19 | Node VM runs production settings/source/reference functions with mock Android/files | 17 passing JS assertions |
| 20 | Actual final MP4 render integration for landscape, portrait, square, normal | Four final 1080x1920 25-FPS exports passed |

The existing FFmpeg sequence, visual effects and provider/voice implementations remain. Device-specific UI claims are not presented as verified.
