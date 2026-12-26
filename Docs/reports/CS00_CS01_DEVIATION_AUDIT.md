# CS-00 / CS-01 locked-script deviation audit

Source: Drive 18 §3, Bible v1.0 §5, and the Drive 21 additions to those scenes. Audit date: 2026-12-23. This is a deviation report, not a compliance claim.

## Rebuild status — implemented, verification still open

The canonical scene files now point to new original greybox sets rather than the old letter-carrier room and funicular car:

- `Resources/Cutscenes/cs00.json` → `CS00_Prologue.fbx`: 40 seconds, 7 shots.
- `Resources/Cutscenes/cs01.json` → `CS01_Step.fbx`: 90 seconds, 10 shots.
- Diagnostic storyboard images are in `cinematics/panels/`; they are greybox evidence, not finished production frames.
- `Tools/make_cutscene_audio.py` generated the new bell and development speech WAVs. The eSpeak speech is explicitly a placeholder and must be replaced by natural-voice recordings before release.

### CS-00 — Prologue

The rebuilt scene includes the domestic bedroom, sleeping companion and dim bell, broken-pencil/window beats, the worn keyboard insert, and the Anywhere Door ending. Captions have speaker names and data-table lines. The Door keyboard camera target was checked in the refreshed panel.

### CS-01 — The Step

The rebuilt scene includes the handheld Door and keyboard/pixel insert, the white step transition, sky → ground/house → companion loading, the empty-house/petal staging, cracked bell, backwards hallway bell, and the blue Shadow with black bell, white eyes, wrong smile and head tilt. The final line is `NOW! Run!` followed by `RUN TO THE ANYWHERE DOOR`.

## Verification completed

- Offline Unity-stub compile: `COMPILE OK`.
- Offline rule suite: `112 passed, 0 failed`.
- Caption speaker/line keys and sound resources: checked successfully.
- FBX animated-node check: every JSON move names an exported object.
- Latest FBX exports: `CS00_Prologue.fbx` — 6 objects, 9,004 triangles, 247 KB; `CS01_Step.fbx` — 16 objects, 12,972 triangles, 370 KB.
- Targeted Blender storyboard renders were reviewed for the bell insert, wrong-order staging, hallway bell and Shadow shots.

## Remaining deviations / required proof

- No new real Unity build or launch run has been completed for these edits. Offline green is not Unity or launch proof.
- Bot-verified player-input locking and the required frame strips/control-bot log are still pending in Unity CI.
- Speech is synthesized eSpeak development audio, not natural voice; human audio audition is still required.
- The models are low-poly greyboxes. Final character art, animation, lighting and visual-quality review remain open.
- Legacy room/car models, old caption rows and older cinematics documentation remain in the workspace as historical material; they are not the canonical CS-00/CS-01 scene files.

No first-playthrough skip, mid-cutscene autosave, or claim of beat-for-beat compliance is made by this report.
