# CS-00 / CS-01 deviation audit — Drive 24

Source: Google Drive `24_FINAL_STORY_LOCK_ORIGINAL_NAMES.md` (file ID `129CVfgYbmYH4x_HE6ELMcaAZ64wOuREV`, document date 2026-12-25). Drive 24 is the naming and story-precedence source for this audit. This is a deviation report, not a compliance claim.

Scope: visual and route work is paused at the owner's request. The content rebuild must be committed and CI-verified in small steps. This report does not approve a chase/route change.

## Drive 24 locked baseline

- Title and cast: `NOWHERE — The Wish Door`; Ren Hayashi (Ren), Tobi, The Tallyman, Mio, Dogo, Ritsu, Kairo, Yume-mochi and Wish Door. Tobi is a victim, never deliberately evil; the Tallyman is the shadow-Tobi antagonist with a black chime, white pupil-less eyes and a wrong smile.
- Premise and clock: at 22:47 Ren types `NOWHERE` into the Wish Door; at 22:48 he steps through and Tobi follows late. Ren must find four Yume-mochi and decide what the Door keeps before the 03:33 ending.
- Seven rules: (1) the Door remembers every wish; (2) nothing is alive but everything moves; (3) light is borrowed and drains faster when looking at the Tallyman; (4) Tobi's chime is the only true sound; (5) Yume-mochi are memories and feeding one gives the Tallyman Ren's past; (6) the Tallyman cannot enter a place where Ren is truly happy; (7) the Door closes at 03:33.
- Schedule: CS-00 40 s; CS-01 90 s; CS-02 60 s; CS-03 75 s; CS-04 80 s at 00:45; CS-05 90 s; CS-06 70 s; CS-07 120 s at 02:15; CS-08 60 s at 03:33. Part 1 ends at 00:30 with a Continue screen.
- Endings: A/Destroy, B/Give, C/Eat and D/`TOGETHER`; D is New Game+ only.

## Current draft versus Drive 24

The CS/story changes other than this audit are still uncommitted draft work at audit time. Their presence is not CI proof.

| Area | Current workspace | Deviation / required action |
|---|---|---|
| CS-00 | `cs00.json` draft has 40 seconds, 7 shots and `CS00_Prologue`; caption keys cover narration, the broken window, the wish and the Door. | Verify rain, pencil breaking, crying, the exact narration and Ren's window whisper beat-by-beat in CI. Remove remaining legacy room references rather than treating the draft as finished. |
| CS-01 | `cs01.json` draft has 90 seconds, 10 shots and `CS01_Step`; caption keys include `NOWHERE`, the step, chime crack, backwards chime, Tallyman sighting and `NOW! Run!`. | Verify handwriting/pixel bleed, white flash, wrong-order world loading, first Tallyman sighting and the final Wish Door instruction in the actual scene. |
| CS-02…CS-08 | Draft JSON files exist, but several are untracked and reuse `CS00_Room` or `CS01_Step` as their model. | Replace scene-specific legacy sets and prove every schedule, caption, sound and model reference in CI. |
| Names and story data | Display names in `Names.asset` include the Drive 24 cast. Legacy internal keys and flags remain, including `odile`, `corin`, `wenna`, `tobit`, `sister_hale`, `bas`, `letter_1`…`letter_4` and `odile_truth`. | Migrate content keys/flags to the Drive 24 cast while retaining deliberate save-migration compatibility. Do not leave old letter-carrier content as canonical data. |
| Seven rules | Gameplay hints and scene lines exist, but there is no CI-proven single seven-rule canon taught by cutscenes and death. | Add/explicitly verify the seven rules and their teaching points. |
| Yume-mochi and endings | Draft data contains four ordinary memories, a fifth NG+ memory and A/B/C/D ending rows/logic. | Prove base-game count, NG+ gating and all four ending deliveries in CI. |
| Tallyman design | `Tools/models/tallyman.py`, `Characters/Tallyman.fbx` and `Tallyman.cs` still describe a tall clerk with a slate. `Tools/models/step.py` separately describes a shadow with a black chime and white eyes. | Unify the gameplay and cutscene antagonist on Drive 24's shadow-Tobi design; do not retain the slate/clerk as the canonical face. |
| Verification | No Drive 24 content CI run has yet validated this draft. Earlier offline results belong to older drafts. | Run offline checks and both-platform CI for each content step; launch judge must be 3/3 before any route fix is retained. |

## Legacy files and references to replace or retire

- Legacy cinematic models: `Assets/_Project/Resources/Cutscenes/CS00_Room.fbx` and `.meta`; `CS01_Car.fbx` and `.meta`.
- Legacy audio: `Assets/_Project/Resources/Audio/amb_room.ogg` and `.meta`; `cs01_car.ogg` and `.meta`; `letter.ogg` and `.meta`.
- Legacy generators/references: `Tools/models/room.py`, `Tools/models/car.py`, `Tools/make-audio.py`, `Docs/SOUND.md`, `Docs/assets.csv`, and `Docs/img/last-car.jpg`.
- Scene files still naming a legacy model: `cs00b.json`, `cs03.json`, `cs03b.json`, `cs04.json` and `cs08.json` name `CS00_Room`; `cs02.json`, `cs05.json` and `cs06.json` name `CS01_Step` and still need scene-specific replacement review.
- Legacy data/code references: `Assets/_Project/Resources/Data/Names.asset`, `Story.asset`, `Assets/_Project/Scripts/Core/GameData.cs`, `NowhereStory.cs`, and the affected opening/rules/table/reconciliation tests. Save migration may intentionally read old flags; canonical new content must not use them.
- Legacy Nightpost presentation identifiers: `Assets/_Project/Resources/NightpostTheme.tss` and `.meta`, the `Nightpost.*.asmdef` files under `Assets/_Project/Scripts` and `Assets/_Project/Tests`, and namespace declarations throughout those script directories. These require a separate, CI-checked migration step.
- Antagonist design files requiring replacement/review: `Tools/models/tallyman.py`, `Assets/_Project/Resources/Characters/Tallyman.fbx` and `.meta`, and `Assets/_Project/Scripts/Game/Tallyman.cs`.
- Older canon documentation requiring Drive 24 reconciliation: `Docs/DESIGN.md`, `Docs/DECISIONS.md`, `Docs/reports/CONCEPT_AUDIT.md`, `Docs/reports/DRIVE_21_23_AUDIT.md`, `LORE_BIBLE.md`, `TWIST_PLACEMENT.md`, and `REPORT_NAME_MIGRATION.md`.

## Verification boundary

This audit-only update does not claim Unity rendering, player-input locking, natural voice, visual quality, or launch-judge success. The next content steps must have their own CI lines and evidence. Chase/route fixes remain paused unless the rebuilt Drive 24 script also passes the launch judge 3/3 on both platforms.
