# Opening rework — CI and launch report

**Commit under test:** `b98ca01df0bf721f54bbe66ebaf35d55b51a7509` (`b98ca01`)
**Branch:** `arena/37edd8f6-doraemon`
**GitHub Actions run:** [51812302592](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51812302592)
**Result:** **success — Android URP and PC HDRP builds and both launch checks passed in one run.**

This is the real Unity/GameCI result, not the offline stand-in result. The final docs-only report/state update does not change the game code or replace this run as the code proof.

## Verified result

| Platform | Unity result | Build | Launch result |
|---|---|---|---|
| Android (URP) | **success**; 109 EditMode tests passed | **85.2 MB**, built in 367 s | **success**; OpenGLES3, Medium; opening completed and tour finished, 66 stops |
| PC Windows (HDRP) | **success**; 109 EditMode tests passed | **310.2 MB**, built in 19 s | **success**; Direct3D11, High; opening completed and tour finished, 64 stops |

The workflow's Build report records:

- Android: `NIGHTPOST READY after 23 s on OpenGLES3, Medium`; `NIGHTPOST CUTSCENE cs01 END after 151 s`; first viewing remembered as watched; tour finished.
- PC: `NIGHTPOST READY after 11 s on Direct3D11, High`; `NIGHTPOST CUTSCENE cs01 END after 98 s`; first viewing remembered as watched; tour finished.
- `Judge what was recorded` passed for both `Launch the APK` and `Launch the PC version`.
- Agent skills load, Unity secrets, Report, and all picture/player-log check jobs completed successfully. GitHub Release was skipped by the workflow.

Run artifacts: `android-apk`, `pc-windows`, `launch-android`, and `launch-pc`.

## Offline checks (supporting evidence only)

- `bash Tools/OfflineCheck/run.sh`: **103 passed, 0 failed**, exit 0.
- `bash Tools/OfflineCheck/compile.sh`: all reported assembly groups **0 errors**, `COMPILE OK`, exit 0.
- `bash Tools/check-skills.sh`: **180 skills, 0 cannot be loaded**, exit 0.

The offline harness has a different test selection from Unity's 109-test EditMode run. It is not a substitute for the real Unity result above.

## Picture sheet

`PICTURE_SHEET_OPENING_b98ca01.jpg` contains real launch-captured frames from both platforms: title, CS-00 shots, CS-01 shots, and new-game/street views. Frames came from the workflow's own `Picture:` check runs and were resized/labeled only.

The PC launch script captures the primary Windows screen, so its frames include the game window and desktop. These frames prove that the captured scenes rendered; they are not a complete visual-quality or locked-script audit.

## Bug board — opening-rework series

Scope: the bugs and tooling failures investigated for this opening rework. Full investigation notes are in `Docs/bugs/2026-12-23-offline-opening-rules.log`. This is not a project-wide “zero bugs” certification.

| ID | Severity | Root cause | Fix commit | Regression evidence |
|---|---|---|---|---|
| OR-01 | High | Real HDRP `skyType.Override` expects an `int`; the offline stub had allowed an enum and hid CS1503. | `431573b` | Real Unity builds in run `51812302592`; previous run `51805755224` failed with CS1503. |
| OR-02 | High | Unity EditMode tests saw null `GameData.SourceFolder`; only `Source` was initialized in `ProjectSetup.FirstOpen`. | `88d197d` | `OpeningRulesTests` source-asset tests; run `51810329044` failure followed by the green run above. |
| OR-03 | High | `Assert.AreEqual(0, board.Arrive(...))` compared integer zero with Boolean false. | `b98ca01` | `OpeningTests.ThePlayerMayBeginAgainOnlyBeforeAnythingHasHappened`; real Unity EditMode run passed. |
| OR-04 | Medium | The offline NUnit stand-in coerced Boolean actual values to numbers, masking OR-03. | `b98ca01` | Offline Boolean comparison no longer coerces; real NUnit assertion corrected. |
| OR-05 | Medium | `CutPlan` JSON parsing stopped at the first nested `]` in shot arrays. | `aa9347f` | Offline opening-rules suite, including scene/shot parsing tests. |
| OR-06 | Medium | Restore/start-again state conflated a fresh game with a loaded empty save. | `aa9347f` | `ThePlayerMayBeginAgainOnlyBeforeAnythingHasHappened`, `ASaveFromBeforeTheOpeningWasWrittenStillLoads`, and related opening tests. |
| OR-07 | Low | The UI-only `{pause}` token was treated as a missing table entry. | `aa9347f` | `TheWordsOfACutsceneAreInTheTablesAndSayWhatTheyAreFor` and table tests. |
| OR-08 | Medium | First CS-00/CS-01 shot start times did not match the timeline's zero start. | `aa9347f` | Offline opening-rules timing/shot tests. |
| OR-09 | Medium | Autosave source lacked the marker used by the static end-of-cutscene check. | `aa9347f` | `TheGameSavesOnlyAtTheEndOfACutscene` and `TheAutosaveOfTheGameIsWhereTheStoryTableSaysACutsceneEndsAndNowhereElse`. |
| OR-10 | Medium | Offline compilation omitted stand-in sources / used incompatible assembly stubs, producing missing-type errors. | `15f641d`, `aa9347f` | `compile.sh` shared-`Stubs` compilation and `run.py` selection now pass. |

## What remains untested or open

These are proof gaps, not claims that the corresponding features work:

- Drive 17 requires **two consecutive runs** with both platforms green. This is the first green run for `b98ca01`; the earlier runs in this series failed.
- Real phone playback, real-device audio, and a human listen pass are not done. PC logged `FMOD failed to initialize any audio devices`; emulator dB logs are not human auditioning.
- Vulkan, real-phone FPS/heat, and the Medium 4 GB memory/thermal profile are not tested.
- Full Part 1 `playthrough-bot`, per-feature `feature-qa`, save→quit→load, and a 60-minute crash-free bot session are not completed by this run.
- Drive 18 requires a CS-00/CS-01 compliance audit against the locked Bible v1.0 script and publication/rebuild of deviations. The existing funicular/tunnel version is explicitly flagged by Drive 18; this report does **not** claim beat-for-beat compliance.
- Bot verification of player-control locking for every cutscene/scripted moment, natural voices/captions for every line, all endings, and the Part 1 completeness checklist remain open.
- Town Plan v2, owner map approval, greyboxing, and the 64 sector screenshots have not been produced. No Phase 1/town work is authorized by this report.

## Next-step plan (awaiting owner confirmation)

1. Close P0 with one additional both-platform CI run for the consecutive-green gate; investigate any failure through Drive 15 rather than blind rerunning.
2. After confirmation, draft and upload the top-down **Town Plan v2** (1400 m plan, 8×8 sectors, 17 landmark groups, no character names/likenesses/logos) to Drive, then wait for owner approval before greyboxing.
3. After that, audit built CS-00/CS-01 against the locked script, publish deviations, and rebuild what deviates before CS-02/CS-03.

Drive is the delivery workspace. No new Phase 1 work starts until the owner confirms this plan.
