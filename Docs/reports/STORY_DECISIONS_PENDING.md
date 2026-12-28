# Story decisions approved

Updated: 2026-12-23 UTC
Scope: the consolidated register of owner-approved story decisions.
Precedence: Drive 24, then Drive 21, Drive 18, Drive 17, and Drive 23 where they do not conflict.

**Approved by the owner.** D-01 through D-10 are approved with their recommended defaults. Implementation must follow this register. Approval of a decision is not evidence of Unity playback, visual approval, launch acceptance, or CI success; those still require separate proof.

## Decision register

| ID | Decision item | Approved default | Approval and implementation boundary |
|---|---|---|---|
| D-01 | 03:33 deadline, post-deadline A/B/D UI, and ending fallback | If the finale is complete and a choice is stored, play that choice. Otherwise play the CS-08 C variant: Nowhere keeps Ren. Do not offer a post-deadline A/B/D choice when the finale is incomplete. | **Approved.** Reconciles rule 7 with T4's knock/siege framing; implementation follows in the story/ending step. |
| D-02 | CS-04 fixed 00:45 trigger and exact gating | **Wait at the gate (Option 2).** Keep the location-gated trigger. If the player arrives after 00:45, CS-04 may play on arrival; do not auto-stage the player or pause the story clock. | **Approved.** The authored minute remains 00:45; no auto-stage or clock-pause behavior is authorized. |
| D-03 | Ending A availability and Heart Events | Ending A requires main-story progress and any four Heart Events. B and C remain Core choices; D remains NG+-only through TOGETHER. An unavailable A choice must not be presented as selectable. | **Approved.** UI availability follows in the story/ending step. |
| D-04 | `promise_` flags versus Heart Events | Count the `promise_` flags granted by the actual side events as the Heart Events total. Do not introduce a second, unrelated count. | **Approved.** The existing side-event flag source is canonical. |
| D-05 | CS-03B and CS-05B script reconciliation | Use the Drive 21 drop-in scripts with Drive 24 names and fan-safety precedence. Preserve the 60-second and 45-second plans. CS-00 must speak the broken-window setup aloud; CS-05B must leave the T6 question unanswered. CS-03B leaves the save room mechanically safe. | **Approved.** Data implementation follows in the story/ending step. |
| D-06 | Legacy `GameRoot.End(bool, bool)` compatibility | A legacy call must not bypass CS-08 or invent an automatic ending. Route through the stored choice or the final-choice UI, and require the finale gate before presenting the ending. | **Approved.** Compatibility implementation follows in the story/ending step. |
| D-07 | CS-00B part-boundary draft | Keep CS-00B as a draft, not canon-approved content, until the owner approves the boundary presentation. | **Approved.** CS-00B remains a draft under this decision. |
| D-08 | Drive 06 autosave intervals versus cutscene-end-only autosaves | Preserve the cutscene-end-only autosave law unless the owner explicitly approves interval, side-event, sky-change, or quit saves. | **Approved.** The cutscene-end-only law is canonical; no interval autosaves are authorized. |
| D-09 | Town Plan V2 | Keep Town Plan V2 as a separate owner-review draft. Do not perform further greybox work without owner approval. | **Approved.** It remains separate from the playable town; visual and route work stays paused. |
| D-10 | Old-save, caption, and CS-08 regression coverage; caption/audio/model audit; fresh verification and both-platform CI | After the story behavior is implemented, add the regression coverage, run the offline compiler/tests and name/offline-policy checks, then obtain green Android and PC CI plus launch and visual review. | **Approved.** Regression tests and checks follow in the final implementation step; CI and visual evidence remain required. |

## Implementation boundary

The approved defaults are implemented in separate steps. No Unity playback, visual approval, launch acceptance, or both-platform CI result is claimed by this register. Documentation-only pushes are excluded from the build workflow by its configured paths.
