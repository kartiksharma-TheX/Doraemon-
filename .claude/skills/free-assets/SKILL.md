---
name: free-assets
description: >
  Finds, downloads and records free game assets with clear licences, CC0 first, before anything
  is made from scratch: textures, materials and HDRIs from Poly Haven and ambientCG, GLB models
  from the Open Source 3D Assets registry, CC0 sounds from Freesound, CC0 packs (Kenney,
  Quaternius) by direct download, each logged in the asset ledger with author and URL. Use when the user or a run asks
  for "free assets", textures, a skybox, models, sounds, "placeholder art" or CC0 packs. Not
  for making original art (use art-2d, blender-modeling or audio-sfx) or the licence policy
  itself (use asset-production-plan).
---

# Free assets

Fill the asset list with free assets an agent can fetch alone, in the style the art direction
asks for, before anyone models, draws or records an asset from scratch. Reuse is the default:
an asset is made original only when the person asks for it, or when no free source has one that
fits the bible after rework. Each asset is saved with its licence, author and source URL in
`docs/assets.csv` so the release checks can credit it. CC0 comes first because it needs no credit and allows selling the
game; anything else is recorded with what its licence demands.

## When to use

- The asset list has textures, HDRIs, models, sound effects or UI packs that need not be unique.
- A prototype or a jam game needs placeholder or final assets fast.
- A one-shot run needs assets without accounts, paid stores or a person choosing files.

**Not this skill:** original sprites, models or sounds (`art-2d`, `blender-modeling`,
`audio-sfx`, `music-production`); licence rules, credits and the notices file
(`asset-production-plan`); importing into the engine (`textures-to-engine`, `audio-to-engine`,
`blender-to-engine`).

## Inputs

- `docs/assets.csv` (`asset-production-plan`): what is needed.
- `docs/art-direction.md`, `docs/audio-direction.md` and `docs/style-bible.md`: the style every
  asset must match.
- `.forjia/decisions.json`. Decide yourself: resolution, file format, folder layout.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. The style match is
judged by the soul guardian and a fresh reviewer from captures, not by the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which licences may the game use? | CC0 only (no credits, safe to sell) / CC0 and CC-BY (more choice, credits in the game) | Before step 2 |
| How much of the game may be free assets? | Everything free where it fits, reworked to the bible, original only for what you name (fastest, least risk) / Textures, HDRIs, props and sounds free, characters and key art original (more of the game's own face, much more work) / Placeholders only, replaced later | *Always*, before step 1 |

## Workflow

1. **Split the list.** Mark each asset `free` or `original` by the card. By default every asset
   is `free`, characters included, and is reworked to the bible in step 5; mark it `original`
   only when the person asked for it to be made, the card says so, or step 3 finds nothing that
   fits. Building from scratch what a CC0 source already has costs hours and adds no value the
   player sees. Code counts too: start a shader, an effect or a system from MIT or CC0 code in
   [sources](references/sources.md) (Reusable code) when one fits, and record it like an asset.
   Original never means an engine primitive: in 3D an original model comes from a Blender
   script, `human_model.py`, `creature_model.py` or `model_kit.py` (`model-sourcing`).
2. **Search.** `python scripts/fetch_free_assets.py search polyhaven "wood planks" --type
   textures`, `... search ambientcg "rock" --type material`, `... search freesound "door
   creak"` (needs `FREESOUND_API_KEY`, a free key), `... search registry "bench"` (CC0 GLB
   models, no key). Packs with no API (Kenney, Quaternius, Mesh2Motion animations,
   game-icons.net) are listed in [sources](references/sources.md) with their direct downloads.
3. **Pick by style.** Prefer assets whose palette and detail match the art direction; reject
   photo-real textures in a stylised game. Take each asset family (props, textures, UI, effects)
   from one pack or author, so mixed sources never look like a collage, and a sound only when
   it fits the bible's sound world. Note the pick and the reason in the task report.
4. **Download.** `python scripts/fetch_free_assets.py get polyhaven wood_planks --res 2k
   --format png --out art-source/free --ledger docs/assets.csv`. It saves the files and appends
   the ledger row (source `external`, licence, author, URL).
5. **Adapt.** Resize, recolour toward the palette and pack channels with `forjia texture` or
   ImageMagick (`magick in.png -resize 1024x1024 out.png`); convert sounds with ffmpeg and
   `sfx_batch.py` (`audio-sfx`) through the same processing as the game's own effects. Every
   asset ends following the bible's cohesion rules; the guardian rejects one that does not.
   A colour map is tinted to its bible colour (`magick in.png -fill "#rrggbb" -tint 70 out.png`)
   and a model gets the palette atlas (`blender-modeling` step 7), then both pass
   `forjia review palette`: a stock CC0 look is the first thing players recognise.
   Keep the original download in `art-source/free/`.
6. **Check.** `python <skills>/asset-production-plan/scripts/check_asset_list.py
   docs/assets.csv --commercial`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Licence | CC0-1.0 | Creative Commons |
| Texture resolution | 2k for hero surfaces, 1k for the rest | common practice |
| Texture format | PNG source, compressed at import | common practice |
| Sound effects | Freesound CC0 filter, HQ preview (OGG or MP3) | Freesound API docs |
| Folder | `art-source/free/<source>-<id>/` | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Free assets for the whole list, reworked to the palette. |
| indie | Free assets wherever one fits, characters included; original only what the person names or no source has. |
| aa | Free assets as bases, recoloured, recombined and retextured; hero assets original when the person asks. |
| aaa | Free assets for greybox and as bases; each one stays when it passes the style review, else it is replaced. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Ledger complete | `python <skills>/asset-production-plan/scripts/check_asset_list.py docs/assets.csv --commercial` | exit 0 |
| Files present | `fetch_free_assets.py get ...` output `data.files` | every file exists |
| Files readable | `forjia asset check art/ --strict` (glTF, PNG, WAV and HDR skies natively; other formats through ffprobe) | exit 0 |
| On the bible palette | `forjia review palette art/textures` and on a capture | exit 0 |
| Style match | captures in the game, judged by the reviewer and the soul guardian | `accept` |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| A store or page wants a login | Not every free site has an API | Use the sources in the reference; skip a site that needs an account |
| An asset is "free" but `-NC` | Non-commercial licence | Refused for a sold game; pick a CC0 one |
| The game looks like a stock demo | Free assets used as downloaded, from many packs | Rework every one to the palette (step 5), one pack per family; make the hero original only when the reviewer still rejects it |
| An agent spends hours modelling a barrel or a bench | The free sources were not searched first | Step 2 before any `blender-modeling` or `make_model.py` task; record what was searched in `tried` |
| Freesound returns 401 | No or wrong `FREESOUND_API_KEY` | Exit 3 says so; use another source or ask at kickoff for the key |
| A 3D game keeps capsules where characters should be | Characters were kept "original" and nothing made them | `model-sourcing`: Blender script or `make_model.py`, checked by `check_model_map.py` |
| Textures look too sharp or too real | Photo-scanned CC0 textures in a stylised game | Lower resolution, posterise to the palette, or make them procedurally (`materials-procedural`) |

## Resources

- `scripts/fetch_free_assets.py`: `search` and `get` for Poly Haven, ambientCG, Freesound and
  the Open Source 3D Assets registry, with the ledger row. `--dry-run` writes nothing.
- [sources](references/sources.md): every free source, its licence, API and limits. Read at step 2.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `game-soul`: what must stay original.
