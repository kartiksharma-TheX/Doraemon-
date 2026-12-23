# States and milestone targets

## States

| State | Meaning | Moved by | Evidence |
|---|---|---|---|
| `brief` | Purpose, references, budget and style written; nothing made | Designer or agent writing the row | Row complete; `references` filled |
| `blockout` | Placeholder at the right size and timing (grey mesh, temp sound) in the game | Maker | Visible in a capture or audible in a run |
| `final` | Final-quality source exists in `art-source/` | Maker | Source file; craft review gate passed in the tool |
| `integrated` | Exported, imported and used in the engine | Bridge skill | `forjia asset check --strict` passes; asset path in the engine |
| `verified` | Seen or heard in the running game, within budget, no import warnings | `verify` | Capture or log, `forjia budget` within limits |
| `cut` | Removed on purpose | Person or coordinator via `scope-and-milestones` | Reason in `docs/milestones.md` |

States only move forward, except back to `blockout` when a design change invalidates the asset.

## Milestone targets (common practice)

| Milestone | Target |
|---|---|
| Prototype | Only what the question needs, all `blockout` |
| Vertical slice | Everything in the slice `verified`; every asset type has gone through the full pipeline once |
| Alpha | Every asset in the game at least `blockout`; core characters and first areas `final` |
| Beta | Everything `verified`; no placeholders |
| Release | Everything `verified`; credits and licences complete |

Set each row's `milestone` to the milestone by which it must be `verified`, and run
`check_asset_list.py --milestone CURRENT` at each review.

## Budget field

Free-form `key=value` pairs separated by `;`, using the same names as `game.yaml` budgets where
they exist: `triangles=30000;texture=2048;materials=2`, `duration_s=3;loudness_lufs=-16`.
