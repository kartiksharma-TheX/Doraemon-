---
name: asset-conventions
description: >
  Sets the asset rules every tool and engine in a game project follows: units in meters, up
  and forward axis per engine, glTF or FBX, naming prefixes (SM_, SK_, T_, M_, AS_), texture
  suffixes (_BaseColor, _Normal, _ORM), power-of-two sizes, texel density, folder layout, source
  versus exported files and Git LFS. Use before the first asset, when imports arrive at the wrong
  size or rotation, or for "how should I name files". Not for exporting a specific asset (use
  blender-to-engine or textures-to-engine) or the asset to-do list (use asset-production-plan).
---

# Asset conventions

Fix the rules once so that every model, texture and sound moves from its tool into the engine
at the right size, facing the right way, with a name anyone can find. The outcome is a
`conventions` block in `game.yaml`, a folder layout on disk and a naming check that passes.

## When to use

- Right after `gamedev-start`, before any asset is made.
- An imported model is 100 times too big or small, lies on its back or faces away.
- Files have inconsistent names, or textures are named `final_v2_new.png`.
- A second tool or engine joins the pipeline.

**Not this skill:** the export itself (`blender-to-engine`, `textures-to-engine`, `audio-to-engine`),
which assets to make and their status (`asset-production-plan`), mesh and texture budgets per
scope (`scope-and-milestones`), Git LFS installation (`tool-setup`).

## Inputs

- `game.yaml`: `engine.name`, `conventions`, `game.dims`, `game.art_style`, `game.scope`.
- Existing asset folders, if any: run the naming check before changing anything.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open; everything else is technical: decide it and report what you set.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How sharp should 3D textures be across the game? | 512 px per metre (third-person PC, balanced size) / 1024 px per metre (first person or close-ups, sharper, more memory and download) / 128–256 px per metre (mobile or stylised, smallest download) | *Always*, before step 1, for 3D games |
| How detailed should the pixel art be? | 16 px per tile (chunky, quicker to draw) / 32 px per tile (more detail, more drawing work) | Before step 1, for pixel-art games, when `art-2d` has not recorded it |

## Workflow

1. **Set `conventions` in `game.yaml`** from the axis table below and the cards in Decision points
   (texel density or pixels per tile): `units`, `up_axis`,
   `exchange_3d`, `exchange_audio`. Validate with `forjia project validate`.
2. **Create the folder layout** from [folder layout](references/folder-layout.md) for the engine.
   Source files (`.blend`, `.kra`, `.psd`, `.spp`) live in `art-source/`, outside the engine
   project, so the engine never imports them by accident.
3. **Configure the tools** once: Blender scene units Metric, Unit Scale 1.0 (see `tool-setup`,
   `forjia setup plan` prints it). Painting tools export PNG, 8 bits per channel (16 for height).
4. **Name every file** with [naming](references/naming.md): `PREFIX_Name_Descriptor_Variant`
   (Godot: the same words in lowercase snake_case).
5. **Check names:** `python scripts/check_names.py PATH --engine ENGINE`. Fix every problem.
6. **Check content:** `forjia asset check PATH --strict` (sizes, power of two, UVs, scale hints,
   audio format). Mesh budgets: add `--budget KEY` from `game.yaml`.
7. **Commit with LFS.** `.gitattributes` from `forjia setup apply` stores binaries in Git LFS;
   confirm with `git lfs ls-files` after committing.
8. **Verify** an imported test asset with `verify` (capture next to a 1 m reference cube).

## Units and axes

| Space | Units | Up | Forward | Handedness | Source |
|---|---|---|---|---|---|
| Blender | meters (Metric, scale 1.0) | +Z | −Y (front view looks along +Y) | right | Blender manual |
| glTF 2.0 | meters | +Y | +Z (asset front faces +Z) | right | Khronos glTF 2.0 spec |
| Godot | meters | +Y | −Z | right | Godot docs |
| Unity | meters | +Y | +Z | left | Unity manual |
| Unreal | centimeters | +Z | +X | left | Unreal docs |
| O3DE | meters | +Z | +Y | right | O3DE docs |
| CryEngine | meters | +Z | +Y | right | CryEngine docs |

Model in Blender at real size in meters with Unit Scale 1.0, apply all transforms before export,
and let the exporter and importer convert axes. Never scale by 100 by hand for Unreal: the
importers convert meters to centimeters.

## Defaults

| Item | Default | Source |
|---|---|---|
| 3D exchange | glTF binary (`.glb`) for Godot, Unity (glTFast package) and Unreal (built-in importer); FBX when an Unreal or O3DE pipeline needs it for skeletal animation | Khronos glTF; engine docs |
| Audio exchange | WAV 48 kHz 24-bit masters in `art-source/`; OGG Vorbis in the engine for music and long ambiences, WAV for short SFX | common practice |
| Texture files | PNG, sRGB for colour maps, linear for normal, ORM, masks and height | glTF 2.0 spec (colour spaces) |
| Texture sizes | Power of two (256, 512, 1024, 2048, 4096); 4096 only for hero assets | common practice: mipmaps and block compression |
| Block compression | Sizes multiple of 4 at every mip used | BCn and ASTC work on 4×4 blocks |
| Channel packing | `_ORM`: R occlusion, G roughness, B metallic (glTF order); Unity HDRP `_MaskMap`: R metallic, G occlusion, B detail mask, A smoothness | glTF 2.0 spec; Unity HDRP Lit docs |
| Pack command | `forjia texture pack --r AO --g ROUGH --b METAL --out T_Name_ORM.png` | this repo |
| Texel density | One value per project, kept within ±25% across assets in the same view: 512 px/m (5.12 px/cm) third-person PC, 1024 px/m first-person close-ups, 128–256 px/m mobile or stylised | common practice |
| Pixel art | One pixels-per-unit value for the whole game (16 or 32 px per tile), nearest filtering, no mipmaps | common practice |
| Pivot | At the base centre for props and characters, at the hinge for doors | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Units, axes and prefixes only; one folder per type is fine. Run the name check once before submitting. |
| indie | Full layout, naming check before every commit that adds assets, texel density chosen. |
| aa | Naming check in CI; per-category budgets; LFS locking for binary engine files; a written art bible references these rules. |
| aaa | As aa, plus per-platform texture sizes and compression formats, automated import validation in the build, outsourcing packs that include this skill's references. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Conventions recorded | `forjia project validate` | exit 0 and `conventions` present |
| Names | `python scripts/check_names.py art-source export ENGINE_ASSET_DIR --engine ENGINE` | exit 0 |
| Content | `forjia asset check PATH --strict` | exit 0 |
| Scale and facing | `forjia engine capture` of the asset beside a 1 m cube, camera from the front | asset at expected height, facing the camera |
| Binaries in LFS | `git lfs ls-files` | every `.blend`, `.png`, `.glb`, `.wav` listed |

## Gotchas

- **Model 100× too big or small in Unreal** → manual ×100 or Blender Unit Scale 0.01 → keep meters and
  scale 1.0; the importer converts.
- **Model lies on its back** → rotation not applied before export → apply rotation and scale in Blender
  (`forjia export` checks this).
- **Normal map looks inverted (dents instead of bumps)** → OpenGL (+Y) versus DirectX (−Y) green channel →
  Godot, Unity and Blender use OpenGL; Unreal uses DirectX: flip green on import or export for Unreal.
- **Washed-out roughness or ORM** → imported as sRGB → mark as linear / non-colour in the engine.
- **Source files imported by the engine** → `.blend` inside the Godot or Unity project triggers import →
  keep sources in `art-source/` outside the engine project.
- **Case-only renames break on Linux or exported packs** → mixed case in Godot paths → Godot names are
  lowercase snake_case.
- **Asking "what texel density?"** → a non-expert cannot judge → ask the sharpness card in plain
  words (sharp up close vs small download), plus "Other".
- **"final_v3.png"** → versions in names → Git keeps history; names never contain versions or dates.
- **Non-power-of-two UI art blurs or wastes memory** → mipmaps or compression on odd sizes → use powers of two
  or atlases; disable mipmaps for UI.

## Resources

- [naming](references/naming.md): prefixes, suffixes, name grammar per engine. Read at step 4 or when the check fails.
- [folder layout](references/folder-layout.md): folders per engine, source vs exported. Read at step 2.
- `scripts/check_names.py`: naming check. `--help`, `--json`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
