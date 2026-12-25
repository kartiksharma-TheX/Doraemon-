# Project state

Updated: 2026-12-23 UTC
Branch: `arena/37edd8f6-doraemon`
Base: `fe1e9acf89f1e1199775482d7ef7b5cfde5429f8`

## Current work

The in-flight opening-rules work is being finished before any new Phase 1 work. The last full offline stand-in verification after the local fixes is:

- `bash Tools/OfflineCheck/run.sh`: **103 passed, 0 failed**, exit 0.
- `bash Tools/OfflineCheck/compile.sh`: all reported assemblies **0 errors**, `COMPILE OK`, exit 0.
- `bash Tools/check-skills.sh`: **180 skills, 0 cannot be loaded**, exit 0.

These are offline stand-in results only, **not real Unity compatibility or build proof**.

## CI status

The required real test is the GameCI result for the pushed commit, not the local stand-in compile.

Current pushed commit before the pending EditMode source-path correction:

- Commit: `431573bc6e77106b98cfe0bc8f424f9c25dcecaf`
- Run: `51808347893`
- URL: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51808347893
- Result: **failure**, completed. Unity secrets and Agent skills load passed; Android (URP) and PC Windows (HDRP) both failed after `BuildFailedException: 12 tests failed`.
- The Report job's `Log: Android (URP)` and `Log: PC Windows (HDRP)` commit checks show `ArgumentNullException: path1` in `OpeningRulesTests`: Unity left `GameData.SourceFolder` null. The earlier HDRP `CS1503` is no longer the reported error.
- The Build report says nothing was built or launched.

A targeted local correction setting `SourceFolder` to the absolute Resources/Data path in `ProjectSetup.FirstOpen` is not committed yet. After it is pushed, a new CI run must be checked; the failed run is not evidence of success. Do not use an older green run as evidence for this checkout.

## Delivery and owner gate

Drive remains the only delivery workspace. Drive 17/18 reads were truncated in the previous retrieval, so no complete compliance audit is claimed. No Drive report/state upload has been completed.

After this offline opening-rules work is committed and pushed, the next short step is to inspect the real CI result and report it. New Phase 1 work must wait for the owner's confirmation under the existing owner-order/Drive-lock constraints.

## Open requirements

- Create and maintain the Drive report/state copy as required by the project workflow.
- Complete the required Drive 17/18 review with another retrieval method if possible; the truncated reads are not a full document review.
- Obtain real Unity/CI proof for the current pushed commit before calling the opening rework done.
- Keep PC=HDRP, Android=URP, Android Medium 4 GB first, and one Unity build at a time.
- Preserve the owner locks: no character names/likenesses/logos, pause-only player control during cutscenes, no first-playthrough skip, subtitles on, multi-shot presentation, and autosave only at cutscene end.
