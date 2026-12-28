# Provenance and licences

Not legal advice: when a licence is unclear, the asset is not used until the person has asked
someone qualified.

## Before an external file enters the project

1. Find the licence on the page where the asset is offered, not on a re-upload or aggregator.
2. Record in `docs/assets.csv`: `source=external`, `licence` (SPDX id: `CC0-1.0`, `CC-BY-4.0`,
   `CC-BY-SA-4.0`, `OFL-1.1`, `MIT`...; `store-licence` for marketplaces; `commissioned` for paid
   work with a contract), `author`, `url`.
3. Save proof in `docs/licences/A-NNN.*`: the licence text or a capture of the page showing it,
   the receipt for purchases, the contract for commissions.
4. Credit attribution licences in `THIRD_PARTY_NOTICES.md` as the licence asks (Creative Commons:
   title, author, source, licence, and whether it was changed).

## Licence quick reference

| Licence | Commercial use | Credit | Changes | Notes |
|---|---|---|---|---|
| CC0-1.0 | yes | not required (nice to give) | yes | Preferred |
| CC-BY-4.0 | yes | required | yes, say so | Most common for free assets |
| CC-BY-SA-4.0 | yes | required | yes, changed asset under CC-BY-SA | Applies to the asset, not the whole game; keep the changed asset's source available as the licence asks |
| Any `-NC` | no | — | — | Never in a sold game |
| Any `-ND` | depends | required | no changes at all | Even resizing or recolouring may count as a change |
| OFL-1.1 (fonts) | yes | keep the licence with the font | yes, renamed if a Reserved Font Name exists | Do not sell the font on its own |
| Store licence | per EULA | per EULA | per EULA | Usually no redistribution of source files |

## AI-generated assets

- Record `source=ai-generated`, `ai_tool` (tool, model and version), and save the tool's terms of
  use at the time of generation.
- Copyright protection for purely AI-generated material is limited in some jurisdictions (see the
  US Copyright Office's reports); human editing and arrangement are protected more clearly.
  Record how much was edited by hand in `notes`.
- Some stores ask developers to disclose AI-generated content (Steam's content survey does);
  `release-checklist` collects these rows for the store pages.
- Never generate assets that imitate a living artist's distinctive style or a trademarked
  character; ask the person when a reference is a specific existing work.

## Commissions

Written agreement stating who owns the result or what licence the game gets, delivered source
files, and credit wishes. Save it under `docs/licences/`.
