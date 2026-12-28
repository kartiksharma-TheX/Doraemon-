# Step 1 — Drive 24 premise migration

## Scope

This checkpoint migrates public story text, opening caption presentation, and CS-00/CS-01 source notes to the Drive 24 Wish Door premise. It preserves all committed compatibility keys, aliases, manifest rows, generators, and binary assets. Story gates, rewards, scene links, timing, choices, autosave fields, side-event mechanics, and Town Plan V2 are not changed.

The committed CS-00/CS-01 JSON remains the playback source. The Fountain and CSV files are generated source notes, not a second script. Existing panel images are historical review material, not approved scene-specific artwork.

## References and retirement boundary

No legacy model, generator, audio clip, or manifest entry is deleted in this checkpoint. In particular, non-opening cutscenes that still name `CS00_Room`, `CS01_Car`, or another legacy set remain pending scene-specific review; they are not silently reassigned to unrelated greybox scenes. `letter.ogg` remains live through the existing story-card UI cue. `amb_room.ogg` and `phone_ring.ogg` remain in use. Any later retirement requires a separate reference audit and migration.

No FBX, panel, audio binary, visual design, or escape route was regenerated. Town Plan V2 remains a separate owner-review draft. Visual and route work remains paused until the new script passes 3/3 escapes. D-01 through D-09 behavior and D-10 regression coverage are not included here.

## Verification boundary

The exact exported index is checked with the offline compiler, offline tests, structural reference checks, and name/offline-policy checks. These are structural checks only. Unity import, playback, visual review, real-phone performance, launch acceptance, and Android/PC CI remain separate requirements.

## Exported-index result

- Offline compiler: `COMPILE OK`, with zero errors in every section.
- Offline tests: **138 passed, 0 failed**.
- Structural checks: 169 name/line keys, 81 story events, and 102 asset rows retained; 15 opening captions and 17 opening shots checked; all referenced models and audio clips resolve.
- Name migration and exact-identifier grep: passed across 1,761 files or paths.
- Offline policy and Python compilation checks: passed.
- Staged diff whitespace check: passed.
