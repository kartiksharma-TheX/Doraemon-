# Project state

Updated: 2026-12-23 UTC
Branch: `arena/37edd8f6-doraemon`
Base: `fe1e9acf89f1e1199775482d7ef7b5cfde5429f8`
Latest game-code commit under test: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509` (`b98ca01`)

## Done since last update

- Finished the in-flight Editor stand-in/opening-rules investigation and kept the bug log in `Docs/bugs/2026-12-23-offline-opening-rules.log`.
- Offline supporting checks: `Tools/OfflineCheck/run.sh` = **103 passed, 0 failed**; `Tools/OfflineCheck/compile.sh` = **COMPILE OK**, all reported groups 0 errors; `Tools/check-skills.sh` = **180 skills, 0 cannot be loaded**.
- Real Unity CI run [51812302592](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51812302592) for `b98ca01` completed **success**: Android URP and PC Windows HDRP each passed **109 EditMode tests**, built, and passed their launch checks.
- Build sizes: Android APK **85.2 MB**; PC Windows **310.2 MB**. Android tour: **66 stops**; PC tour: **64 stops**. Both `Judge what was recorded` steps passed.
- Read the latest Drive coordinator status, Drive 17, Drive 18, and Drive 19. Drive 17/18 full text was retrieved through the Drive download copies after inline reads truncated; no complete-compliance claim is made from screenshots alone.
- Prepared `Docs/reports/REPORT_OPENING_b98ca01.md` and `Docs/reports/PICTURE_SHEET_OPENING_b98ca01.jpg` from the real CI evidence.

## Delivery

Drive remains the only delivery workspace. The handoff folder is `1Db4j8IZfmMKK0hLusVfcpHbzAhFeWsH8`:

- `REPORT_OPENING_b98ca01.md`
- `PICTURE_SHEET_OPENING_b98ca01.jpg`
- `PROJECT_STATE.md` (this state copy)

The report contains run links, build sizes, the opening-rework bug board, picture-sheet provenance, and the honest still-untested list.

## In progress

Waiting for owner confirmation of the short next-step plan. No new Phase 1, Town Plan v2, greyboxing, or story-rebuild work has been started.

## Known bugs / red tests

- Run `51812302592` has no red test or failed launch job. Earlier failures were diagnosed and fixed in `431573b`, `88d197d`, and `b98ca01`; details are in the bug log.
- This is one both-platform green run, not Drive 17's two-consecutive-green-run gate.
- Open proof gaps: real phone/audio human audition, Vulkan, FPS/heat and Medium 4 GB memory/thermal testing, full Part 1 bot/QA, save-quit-load, 60-minute crash-free session, and Drive 18 CS-00/CS-01 locked-script compliance audit/rebuild.

## Next 3 actions (in order)

1. Owner confirms the plan posted with the Drive report.
2. Run one additional both-platform CI run for the consecutive-green gate; use Drive 15 for any new failure, with no blind reruns.
3. After confirmation, draft/upload Town Plan v2 to Drive and wait for owner approval before greyboxing; then audit CS-00/CS-01 against the locked Bible and publish/rebuild deviations.

## CI status

- Commit: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509`.
- Run: `51812302592` — **success**.
- URL: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51812302592
- Android URP: 109 tests passed, 85.2 MB, APK launch success.
- PC HDRP: 109 tests passed, 310.2 MB, PC launch success.
- Docs-only report/state commits do not trigger a new Build because the workflow ignores `**.md` and `Docs/**`; `b98ca01` remains the game-code proof.

## Do not touch

- Do not start Phase 1, greybox the town, or change the locked story/cutscene content before owner confirmation.
- Town Plan v2 requires owner approval before greyboxing; preserve the 1400 m plan and 8×8 sector requirement.
- Preserve PC=HDRP, Android=URP, Android Medium 4 GB first, one Unity build at a time, Drive-only delivery, and every-claim-needs-CI-proof.
- Preserve the owner locks: no character names/likenesses/logos; pause-only control during cutscenes; no first-playthrough skip; subtitles on; multi-shot presentation; autosave only at cutscene end.
