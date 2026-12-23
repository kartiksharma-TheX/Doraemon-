---
name: asset-production-plan
description: >
  Plans and tracks every asset the game needs as data: an asset list (CSV) with id, type, owner
  tool, state (brief, blockout, final, integrated, verified), target milestone, budget and
  references, plus provenance and licence records for every external or AI-generated asset
  (CC0, CC-BY, store licences) and the credits they require. Use for "what art do we need",
  "track assets", "can I use this free model", "where did this sound come from" or a milestone
  asset review. Not for making an asset (use the craft or tool skill) or naming rules (use
  asset-conventions).
---

# Asset production plan

Know at any moment which assets the game needs, which exist, where each came from, whether it
may legally ship, and what is left for the milestone. The outcome is `docs/assets.csv`, valid
under `scripts/check_asset_list.py`, and a third-party notices file that credits every author
whose licence asks for it.

## When to use

- After the concept milestone, once pillars and scope are known (indie and above).
- Before each milestone: set targets; at its end: check them.
- Any asset arrives from outside the project: a download, a store purchase, a commission, a
  generative AI tool.
- Before release: licences and credits must be complete.

**Not this skill:** making the asset (craft and tool skills such as `blender-modeling`,
`texture-painting`, `audio-sfx`, `music-production`), naming and units (`asset-conventions`),
exporting into the engine (`blender-to-engine`, `textures-to-engine`, `audio-to-engine`),
milestone criteria (`scope-and-milestones`).

## Inputs

- `game.yaml` (`scope`, `milestone`, `budgets`, `art_style`) and the game sheet's pillars.
- The GDD or feature list (upstream `game-docs`), level plans, the art and audio direction.
- For external assets: the page or receipt where the asset came from and its licence text.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Will the game be sold? | Yes, or maybe later (only assets that allow commercial use) / No, it stays free (non-commercial assets allowed) | *Always*, before step 4 |
| May AI-generated assets ship in the game? | Only as placeholders, replaced before release (no extra terms or disclosure to track) / Yes, with tool, model and terms recorded and disclosed where a store requires it / No AI-generated assets at all | *Always*, before step 4 |
| Where should assets come from? | Free CC0 libraries first, make the rest (cheapest, no conditions) / Make everything in the team (most unique, slowest) / Buy store packs (fast, costs money, not for public repositories) | Before step 2 |
| Accept assets that need a credit line? | Yes, CC-BY and similar with the author in the credits (more choice) / CC0 only (no credits, fewer assets to pick from) | Before step 4 |

## Workflow

1. **Create the list.** Copy [asset list template](assets/assets.csv) to `docs/assets.csv`.
   One row per shippable asset, named per `asset-conventions`. Keep the example rows out.
2. **Fill rows from the design**, sourced per the where-from card. For each level, character, system and screen, list its meshes,
   textures, animations, sounds, music, UI and VFX. Set `type`, `owner_tool` (the tool that holds
   the source), `milestone` (when it must be `verified`) and `budget` (`triangles=30000;texture=2048`,
   `duration_s=3`, `loudness_lufs=-16`; values from `game.yaml` budgets and `performance-budgets`).
3. **States.** Move each asset through `brief → blockout → final → integrated → verified`
   (definitions in [states and targets](references/states-and-targets.md)); `cut` for removed ones.
   Only `verify` and the craft review gates move an asset to `verified`.
4. **External and AI assets.** Ask the sold, AI and credit cards first. Before any file enters the
   project, record `source`, `licence` (SPDX id where one exists), `author`, `url`, and for AI tools
   `ai_tool`; save the licence text or receipt under `docs/licences/`. Rules in
   [provenance and licences](references/provenance.md).
5. **Credits.** Keep `THIRD_PARTY_NOTICES.md` (template: [notices](assets/third-party-notices.md))
   with every attribution the licences require; the build ships it.
6. **Check** after every change to the list:
   `python scripts/check_asset_list.py docs/assets.csv --commercial --notices THIRD_PARTY_NOTICES.md`
   (drop `--commercial` only for a free game the person confirmed; in a one-shot run, only when
   the brief says the game is free).
7. **Milestone review.** `python scripts/check_asset_list.py docs/assets.csv --milestone CURRENT --files ENGINE_ASSET_DIR`:
   every asset due by the milestone is `verified` and present, or cut on record.
8. **Report** counts by state and what blocks the milestone, in plain words.

## Defaults

| Item | Default | Source |
|---|---|---|
| Format | CSV (`docs/assets.csv`), one row per shippable asset, diffable in Git | common practice |
| Ids | `A-001` sequential, never reused | common practice |
| Preferred external licence | CC0-1.0 (no conditions) | Creative Commons |
| Attribution licences | CC-BY-4.0, CC-BY-SA-4.0, OFL-1.1: author credited in the notices file | licence texts |
| Refused for a sold game | Any `-NC` (non-commercial) licence | Creative Commons licence texts |
| Careful | `-ND` (no derivatives): no edits at all; `-SA`: derived assets share alike | Creative Commons licence texts |
| Store assets | `store-licence`, with the store's EULA and the receipt saved | store terms |
| AI-generated | `ai_tool` names tool and model; the tool's terms saved; disclosure where a store requires it | store and tool terms |
| Licence proof | `docs/licences/A-NNN.*` (licence text, screenshot of the page, receipt) | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No list; a credits text file with every external asset's licence and author (jams often require it). |
| indie | Full list; licences checked at every addition; milestone review from vertical slice on. |
| aa | As indie, plus owners per asset, per-discipline sub-lists, cost per asset type tracked for estimates, outsourcing briefs generated from rows. |
| aaa | As aa, plus a production tracker fed from the CSV (or replacing it with the same fields), legal review of every licence class, approval states per discipline lead. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| List valid, licences complete | `python scripts/check_asset_list.py docs/assets.csv --commercial` | exit 0 |
| Credits complete | same with `--notices THIRD_PARTY_NOTICES.md` | exit 0 |
| Milestone targets met | same with `--milestone CURRENT --files ASSET_DIR` | exit 0 |
| Verified assets really pass | `forjia asset check ASSET_DIR --strict` | exit 0 |

## Gotchas

- **"It was free on the internet"** → free to download is not free to ship → record the licence
  and URL before the file enters the project; no licence, no use.
- **CC-BY asset without credit** → licence breach → author in the notices file; the check enforces it.
- **Non-commercial asset in a sold game** → cannot ship → replace before alpha.
- **Store asset shared in a public repository** → most store EULAs forbid redistribution →
  keep it out of public repos or use a private one; read the EULA.
- **AI-generated asset with unknown terms** → may be unusable commercially or need disclosure →
  record tool, model and terms; ask the person before shipping it.
- **State moved to verified by opinion** → only after `verify` and the craft gate pass.
- **Asking "which licences are OK?"** → a non-expert cannot judge → ask the sold and credit cards in
  plain words, plus "Other".
- **The list drifts from the project** → run the `--files` check at every milestone.

## Resources

- [states and targets](references/states-and-targets.md): state definitions, who moves them, milestone targets. Read at step 3.
- [provenance and licences](references/provenance.md): licence rules, AI assets, proof to keep. Read at step 4.
- [asset list template](assets/assets.csv), [notices template](assets/third-party-notices.md).
- `scripts/check_asset_list.py`: validates the list. `--help`, `--json`, `--milestone`, `--files`,
  `--notices`, `--commercial`; exit 0 valid, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `release-checklist`: credits and licences in the shipped build.
- Craft and tool skills that make each asset type; bridge skills that bring them into the engine.
