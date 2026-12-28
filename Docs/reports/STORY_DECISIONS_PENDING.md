# Story decisions pending owner approval

Updated: 2026-12-28 UTC  
Scope: one consolidated register for the story decisions that are still pending.  
Precedence: Drive 24, then Drive 21, Drive 18, Drive 17, and Drive 23 where they do not conflict.

**Owner approval pending.** This document records recommended defaults only. It does not approve or implement a code or data change. The 03:33 behavior in particular must not be implemented until the owner approves it. This turn is documentation-only.

## Decision register

| ID | Pending item | Recommended default | Status and boundary |
|---|---|---|---|
| D-01 | 03:33 deadline, post-deadline A/B/D UI, and ending fallback | If the finale is complete and a choice is stored, play that choice. Otherwise play the CS-08 C variant: Nowhere keeps Ren. Do not offer a post-deadline A/B/D choice when the finale is incomplete. | **Owner approval pending; no code implemented.** This is the proposed reconciliation of rule 7 with T4's knock/siege framing. |
| D-02 | CS-04 fixed 00:45 trigger and exact gating | **Wait at the gate (Option 2).** Keep the location-gated trigger. If the player arrives after 00:45, CS-04 may play on arrival; do not auto-stage the player or pause the story clock without approval. | **Owner approval pending; no code implemented.** The authored minute remains 00:45. |
| D-03 | Ending A availability and Heart Events | Ending A requires main-story progress and any four Heart Events. B and C remain Core choices; D remains NG+-only through TOGETHER. An unavailable A choice should not be presented as selectable. | **Owner approval pending; UI implementation pending.** |
| D-04 | `promise_` flags versus Heart Events | Count the `promise_` flags granted by the actual side events as the Heart Events total. Do not introduce a second, unrelated count. | **Owner approval pending; rule implementation pending.** |
| D-05 | CS-03B and CS-05B script reconciliation | Use the Drive 21 drop-in scripts with Drive 24 names and fan-safety precedence. Preserve the 60-second and 45-second plans. CS-00 must speak the broken-window setup aloud; CS-05B must leave the T6 question unanswered. CS-03B leaves the save room mechanically safe. | **Owner approval pending; data implementation not included in this docs-only turn.** |
| D-06 | Legacy `GameRoot.End(bool, bool)` compatibility | A legacy call must not bypass CS-08 or invent an automatic ending. Route through the stored choice or the final-choice UI, and require the finale gate before presenting the ending. | **Owner approval pending; no code implemented in this turn.** |
| D-07 | CS-00B part-boundary draft | Keep CS-00B as a draft, not canon-approved content, until the owner approves the boundary presentation. | **Owner approval pending.** |
| D-08 | Drive 06 autosave intervals versus cutscene-end-only autosaves | Preserve the cutscene-end-only autosave law unless the owner explicitly approves interval, side-event, sky-change, or quit saves. | **Owner approval pending; conflict remains unresolved.** |
| D-09 | Town Plan V2 | Keep Town Plan V2 as a separate owner-review draft. Do not perform further greybox work without owner approval. | **Owner approval pending; separate from the playable town.** |
| D-10 | Old-save, caption, and CS-08 regression coverage; caption/audio/model audit; fresh verification and both-platform CI | After the story behavior is approved, add the regression coverage, run the offline compiler/tests and name/offline-policy checks, then obtain green Android and PC CI plus launch and visual review. | **Owner approval pending for related story changes; verification and CI remain pending.** No fresh acceptance is claimed here. |

## Approval boundary

The recommended defaults above are a single batch for owner review, not a sequence of questions. No Unity playback, visual approval, launch acceptance, or both-platform CI result is claimed by this document. Documentation-only pushes are excluded from the build workflow by its configured paths.
