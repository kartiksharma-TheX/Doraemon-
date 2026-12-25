# Project state

Updated: 2026-12-23 UTC
Branch: `arena/37edd8f6-doraemon`
Base: `fe1e9acf89f1e1199775482d7ef7b5cfde5429f8`
Latest real Unity CI proof: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509` (`b98ca01`)

## Owner direction

Autonomous approval received for the requested 6–7 hour work block. Do not wait for the earlier plan confirmation. The listed work is authorized; Town Plan V2 owner review remains **pending**, but greyboxing may start as directed. Preserve ₹0/free-only, offline single-player, no multiplayer, unity-builder v6, PC=HDRP, Android=URP, Android Medium 4 GB first and Drive-only delivery.

## Concept audit — complete

Drive 17, 18, 21 and 23 were read in full. The decided concept is Nightpost: Anywhere Door to Nowhere, the Kasukabe-style town layout, Tallyman, the call-box network and the four cursed items under original Nightpost data-table names. Drive 17 allows town layout/architecture but forbids character names, likenesses and logos. Drive 18 keeps Bible v1.0; Drive 21 expands it; Drive 23 adds NOWHERE difficulty and fear systems.

There is no decided letter-posting core concept. Drive 17 has only minor post-box/letter lore examples. The repository's old night letter-carrier, Hollowmere, four-letters, 1961 reservoir/dam and ledger text was a discrepancy, not canon. `Docs/reports/CONCEPT_AUDIT.md`, `Docs/DESIGN.md`, `Docs/DECISIONS.md` and `README.md` now record the canonical concept. Legacy data, cutscene, model and asset-plan references are tracked for alignment in the WIP below.

## Done since last update

- Real Unity CI run `51812302592` for `b98ca01` was successful on both platforms: 109 EditMode tests per platform, Android 85.2 MB APK, PC 310.2 MB, and both launch checks passed.
- Offline supporting checks for that code were 103 passed, 0 failed and COMPILE OK; skills check was 180 skills, 0 cannot be loaded.
- Opening CI report and picture sheet were uploaded to Drive and verified.
- Concept audit is complete; canonical design documentation is aligned. No new concept has been invented.

## In progress — authorized big task list

1. Start a second consecutive-green CI run after the first game-code/data alignment commit. Do not call Phase 0 complete until that run is green on both platforms with launch evidence.
2. Draft Town Plan V2 (1400 m, 8×8 sectors, 17 landmark groups, Kasukabe-style layout, no character IP), upload it to Drive, mark owner review pending, and start greyboxing.
3. Audit built CS-00/CS-01 against Drive 18/Bible v1.0, publish deviations and rebuild the deviating data/content.
4. Implement Drive 21 expansion in order: LORE_BIBLE, twist placement/foreshadowing, CS-03B and CS-05B, furniture drift/title decay, EXTREME and Oppression Zones, Ending D/NG+ flags and ratings evidence.
5. Implement Drive 23 in data-driven Core rules: NOWHERE default, death clock, scarcity, dorayaki cost, Tallyman escalation, twist delivery report, Hallucination Layer v2, fairness checks and ₹0/no-multiplayer CI guards.

Legacy letter-carrier/Hollowmere/funicular references in `Names.asset`, `Story.asset`, `Town.asset`, `Docs/assets.csv`, `cinematics/*`, `Tools/models/*` and `Tools/OfflineCheck/plan.py` must be aligned; do not treat the audit document as proof that content is rebuilt.

## Known bugs / red tests

- No red test is known in run `51812302592`; earlier opening failures were fixed in `431573b`, `88d197d` and `b98ca01`.
- The previous green run is only one of the two required consecutive runs.
- Real phone/audio human audition, Vulkan, FPS/heat, Medium 4 GB memory/thermal testing, full Part 1 bot/QA, save-quit-load and 60-minute crash-free session remain unproven.
- CS-00/CS-01 currently contain the funicular/tunnel version flagged by Drive 18; script compliance is not claimed.

## Next 3 actions (in order)

1. Commit/push the concept audit and first canonical game-data alignment, then start/monitor the second CI run.
2. Produce and upload Town Plan V2 draft and begin the data-driven greybox alignment; record owner review pending.
3. Publish the CS-00/CS-01 deviation audit, then implement Drive 21/23 Core systems with tests and CI proof.

## CI status

- Proven commit: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509`.
- Run: `51812302592` — success.
- URL: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51812302592
- Android URP: 109 tests passed, 85.2 MB, APK launch success.
- PC HDRP: 109 tests passed, 310.2 MB, PC launch success.
- Docs-only commits do not trigger a new Build. A new game-code/data commit is required for the second run.

## Delivery

Drive handoff folder: `1Db4j8IZfmMKK0hLusVfcpHbzAhFeWsH8`.

Existing verified files: `REPORT_OPENING_b98ca01.md`, `PICTURE_SHEET_OPENING_b98ca01.jpg`, `PROJECT_STATE.md`.

New audit/Town Plan/story/hardcore reports must be uploaded to Drive as they are produced. Drive remains the only delivery workspace.

## Do not touch

- Do not invent a letter-posting or other new premise; follow Drive 17/18/21/23.
- Do not use character names, likenesses or logos; keep Nightpost names in data tables.
- Preserve cutscene locks: pause-only control, no first-playthrough skip, subtitles on, multi-shot presentation, 2.39:1 letterbox and autosave only at cutscene end.
- Preserve fairness: no RNG deaths, no invisible walls, no unavoidable damage, no lost autosaves, 10-minute scare gaps and bot-verified escape routes.
- No paid assets/services, ads, IAP, analytics, networking, accounts, servers or multiplayer. Keep the Android manifest offline and use free tooling only.
