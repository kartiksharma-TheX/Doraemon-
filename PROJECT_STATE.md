# Project state

Updated: 2026-12-23 UTC
Branch: `arena/37edd8f6-doraemon`
Base: `fe1e9acf89f1e1199775482d7ef7b5cfde5429f8`
Latest real Unity CI proof: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509` (`b98ca01`)

## Owner decision — locked horror concept (confirmed)

The owner has confirmed the **locked horror concept under Drive 17's IP compromise**:

- **Mandatory:** Hanamori's classic town layout, Hanamori geography, landmarks, streets, house types and Japanese architecture must match corner-to-corner in Town Plan V2.
- **Not allowed:** direct existing-franchise character names, character likenesses, character art/dialogue or logos. Characters and display names remain original data-table entries, not existing-franchise names.
- The core premise is the Drive 18 locked horror script: the Wish Door to Nowhere, a dead copy of the familiar town, Tallyman, the call-box network and the four cursed items. Drive 21 extends that script; Drive 23 adds NOWHERE difficulty and fear systems.
- **Nightpost/letter-carrier/Hollowmere/four-letters is not the core premise.** The earlier Nightpost alignment in commit `a666504` was incorrect and is superseded by this owner decision. Internal identifiers may remain for save/code compatibility, but they must not define the game's story or public premise.
- Drive 17's post-box/letter entries are minor lore/interaction events only. They do not make letter posting the game.
- The owner may later issue a direct-existing-franchise override; until then this locked concept is authoritative.

## Autonomous work authorization

The owner authorized the 6–7 hour work block. Do not wait for the earlier plan confirmation. Town Plan V2 owner review is **pending**, but the owner explicitly authorized starting greyboxing; do not stop for that review. Preserve ₹0/free-only tools, offline single-player, no multiplayer, unity-builder@v6, PC=HDRP, Android=URP, Android Medium 4 GB first and Drive-only delivery.

## Done since the last verified opening CI

- Real Unity CI run `51812302592` for `b98ca01` was successful on both platforms: 109 EditMode tests per platform, Android 85.2 MB APK, PC 310.2 MB, and both launch checks passed.
- Offline supporting checks for that code were 103 passed, 0 failed and COMPILE OK; skills check was 180 skills, 0 cannot be loaded.
- Opening CI report and picture sheet were uploaded to Drive and verified.
- The concept audit was performed against Drive 17/18/21/23. The owner then confirmed the locked horror/IP compromise above; the documentation correction is being committed now.

## In progress — authorized big task list

1. **Second consecutive-green CI run:** after the first game-code/data correction commit, obtain a new both-platform Build + launch run. The `b98ca01` run is only the first green run; Phase 0 is not complete until the second consecutive run is green.
2. **Town Plan V2 draft and greyboxing:** draft a 1400 m, 8×8 sector (64-sector), 17-landmark-group Kasukabe-style plan, upload the draft to Drive, mark owner review pending, and start the data-driven greybox alignment.
3. **CS-00/CS-01 audit and rebuild:** audit the built scenes against Drive 18/Bible v1.0, publish every deviation, and rebuild deviating content. The existing funicular/tunnel version is known to deviate; no compliance claim yet.
4. **Drive 21 story expansion:** implement data-driven chapters/episodes, seven twists and foreshadowing, CS-03B/CS-05B, furniture drift/title decay, EXTREME and Oppression Zones, Ending D/NG+ flags and rating evidence. Create `LORE_BIBLE.md` with Bible v1.0 as its base.
5. **Drive 23 hardcore systems:** implement NOWHERE default difficulty, death clock, scarcity/Yume-mochi cost, Tallyman escalation, twist protection/delivery report, Hallucination Layer v2, fairness checks and ₹0/offline/no-multiplayer CI guards.

Legacy letter-carrier/Hollowmere/funicular references in `Assets/_Project/Resources/Data`, `cinematics/*`, `Docs/assets.csv`, `Tools/models/*` and `Tools/OfflineCheck/plan.py` are tracked for alignment. Documentation alone is not proof that game content was rebuilt.

## Known bugs / unproven gates

- No red test is known in run `51812302592`; earlier opening failures were fixed in `431573b`, `88d197d` and `b98ca01`.
- A second consecutive both-platform green run has not yet been completed.
- Real phone/audio human audition, Vulkan, FPS/heat, Medium 4 GB memory/thermal testing, full Part 1 bot/QA, save-quit-load and a 60-minute crash-free session remain unproven.
- CS-00/CS-01 still require the locked-script compliance audit and rebuild; do not claim script compliance from the old opening report.

## Next actions (in order)

1. Commit/push the owner-confirmed concept correction, then make a game-code/data commit and start/monitor the second CI run.
2. Produce and upload Town Plan V2 draft with owner review pending; begin greybox alignment.
3. Publish the CS-00/CS-01 deviation audit and rebuild deviations; then implement Drive 21/23 Core systems with regression tests and CI proof.

## CI status

- Proven commit: `b98ca01df0bf721f54bbe66ebaf35d55b51a7509`.
- Run: `51812302592` — **success**.
- URL: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51812302592
- Android URP: 109 tests passed, 85.2 MB, APK launch success.
- PC HDRP: 109 tests passed, 310.2 MB, PC launch success.
- Docs-only commits do not trigger a new Build. A new game-code/data commit is required for the second run; no new run is claimed yet.

## Delivery

Drive handoff folder: `1Db4j8IZfmMKK0hLusVfcpHbzAhFeWsH8`.

Existing verified files: `REPORT_OPENING_b98ca01.md`, `PICTURE_SHEET_OPENING_b98ca01.jpg`, `PROJECT_STATE.md`.

New correction, Town Plan, story and hardcore reports must be uploaded to Drive as they are produced. Drive remains the only delivery workspace.

## Do not touch

- Do not invent a letter-posting, Nightpost-core or other replacement premise; follow Drive 17/18/21/23 and the owner's confirmed locked horror decision.
- Do not use existing-franchise character names, likenesses, character art/dialogue or logos. Keep original names in data tables.
- Preserve cutscene locks: pause-only player control, no first-playthrough skip, subtitles on, multi-shot presentation, 2.39:1 letterbox and autosave only at cutscene end.
- Preserve fairness: no RNG deaths, no invisible walls, no unavoidable damage, no lost autosaves, 10-minute scare gaps and bot-verified escape routes.
- No paid assets/services, ads, IAP, analytics, networking, accounts, servers or multiplayer. Keep the Android manifest offline and use free tooling only.
