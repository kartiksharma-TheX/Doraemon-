---
name: character-modeling
description: >
  Builds game-ready character and creature meshes from reference: quads and edge loops where the
  mesh deforms, edge flow along anatomy, density where silhouette and deformation need it,
  triangles on rigid parts, triangle and texture budgets from game.yaml, and consistent texel
  density. Checks meshes with forjia's mesh gate. Use for modeling a character, retopology,
  "the elbow collapses when it bends", polycount or LODs for a character. Not for Blender
  operations in general (use blender-modeling) or exporting to the engine (use blender-to-engine).
---

# Character modeling

Delivers a character mesh that matches its reference, deforms cleanly, fits the budget in
`game.yaml` and passes `forjia review mesh`. The rule is reference first: no modeling starts
without approved concept or reference images, because a model built from a vague idea is
remodelled later at full cost.

## When to use

- A character, creature or humanoid NPC needs a game mesh (from scratch, sculpt retopology or a
  generated base).
- A rigged character deforms badly (collapsing elbows, pinching shoulders, stretched textures).
- A character is over budget or needs LODs.

**Not this skill:** the design and silhouette (`character-design`), general Blender operations and
scripts (`blender-modeling`), export and import presets (`blender-to-engine`), UVs and bakes
(`blender-uv-bake`), texturing (`texture-painting`, `materials-procedural`), props and
environments (`blender-modeling`), rigging (`blender-rigging-anim`), motion (`animation`).

## Inputs

1. The character sheet from `character-design` and its approved silhouette.
2. Reference images: front, side and back views at minimum. If none exist, stop and get them:
   ask the user for images, or produce concept art through `create-game-assets`, and confirm with
   the user before modeling.
3. `game.yaml`: `budgets` (for example `triangles_hero_character`, `texture_memory_mb`),
   `targets`, `scope`, `conventions` (units, up axis).
4. Animation needs: which parts deform (body, face, fingers, cloth) and which stay rigid.
5. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
   still open; decide topology and budgets with the defaults below.
6. The style family's profile for this stage: `docs/art-direction.md`, or `python
   <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before
   it exists (`art-style-profiles`). Follow its rules and budgets; record any change with its
   reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. With no person to give references, take the generated-base
option: start from `human_model.py` or `creature_model.py` (`model-sourcing`) shaped by the
character sheet, or the character sheet's own turnaround; never stop at the primitive blockout of
step 2.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Where do the reference images come from? | You give me front, side and back images (matches your idea exactly) / I make concept art for you to approve (`create-game-assets`) / Start from a generated or kitbashed base mesh you approve | *Always*, before step 1, when no approved reference exists |
| How detailed should the character look? | Low-poly with clean shapes (cheap, reads well at a distance) / Medium detail with normal-mapped surface detail (indie third person) / High detail from a sculpt (close cameras, much more work) | Before step 2, when `budgets` does not settle it; show the blockout next to the concept |
| How much of the character will animate? | Body only, rigid face (fastest) / Body plus fingers / Body, fingers and talking face (extra face loops, more work) | Before step 3 |
| Should the outfit be one piece or swappable? | One fixed outfit (simplest) / Swappable parts such as helmets and armour (more modeling and testing) | Before step 4, at aa and aaa or when the design asks for gear |

## Workflow

1. **Set up reference**: ask the reference card if no approved images exist. Orthographic images
   aligned in the modeling tool at the real height in metres (`conventions.units`).
2. **Block out** primitive volumes for proportions (a blockout is never delivered; with no
   Blender, `human_model.py` or `creature_model.py` from `model-sourcing` is the base instead); ask the detail card; compare the silhouette with
   the concept at gameplay camera distance before adding detail.
3. **Plan deformation** with `assets/model-brief.md`: ask the animate card, list deforming areas and
   the loops each needs. Default: three edge loops around elbows, knees and finger joints;
   concentric loops around eyes and mouth when the face animates (common practice).
4. **Model or retopologise** in quads where the mesh deforms, with edge flow along muscles and
   folds. Rigid parts (armour plates, buckles, weapons) can use triangles and separate pieces.
5. **Spend density where it shows**: on the silhouette edge and at joints. Flat interior areas
   take few polygons; fine surface detail goes into normal maps.
6. **Check the budget**: `forjia review mesh FILE.blend --budget triangles_hero_character`. Reduce
   by removing loops that change neither silhouette nor deformation.
7. **UVs**: seams in hidden places, straightened shells for clothing, consistent texel density
   across the character (one value per project, larger only for the face when the camera gets
   close). No overlapping UVs unless mirroring is planned.
8. **Clean up**: apply scale, freeze transforms, name objects per `asset-conventions`, origin at
   the feet, facing the engine's forward axis.
9. **Deformation test**: bind to a test rig (or the final rig) and pose the extremes (arms up,
   deep crouch, fist). Fix collapsing volumes with loops or corrective shapes.
10. **LODs, always** (`blender-modeling` step 8; Godot makes them on import); check each LOD
    keeps the silhouette and the joints that still animate. `forjia review mesh` fails a
    character of 500 triangles or more without LOD1 and LOD2.
11. **Export and check**: export through `blender-to-engine`, then
    `forjia asset check EXPORT.glb --budget triangles_hero_character`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Start condition | Approved reference images (front, side, back) | Reference-first principle, as in the Codixel project |
| Topology on deforming areas | Quads, edge flow following anatomy | Common practice |
| Loops at major joints | 3 around elbows, knees, knuckles | Common practice |
| Rigid parts | Triangles and separate pieces allowed | Common practice; engines render triangles anyway |
| Triangle budget | The `budgets` key in `game.yaml`; never invent one | ForjIA convention |
| Texel density | One value per project; common industry starting points are 512 px/m for third-person and 1024 px/m for first-person views | Common practice (industry forums); set it once in the brief |
| UV overlap | ≤ 2 % unless mirrored on purpose | `forjia review mesh` threshold |
| N-gons, non-manifold edges, unapplied scale | Zero | `forjia review mesh` checks |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Low-poly or kitbashed character reworked to the bible's shapes, clean scale, budget check, LOD1 and LOD2. Simple rig or none. |
| indie | Reference sheet, model brief, deformation test poses, mesh gate and asset check. |
| aa | Sculpt → retopology → bake pipeline; LODs; texel density audit across the cast; art review of deformation. |
| aaa | Modular outfits, facial topology for blendshapes, LOD chain with screen-size targets per platform, automated mesh gate in CI on every asset change. |

## Review gate

- **Mesh gate** (always): `forjia review mesh FILE.blend --budget KEY [--collection NAME]`.
  Pass: `"ok": true`; no n-gons, no non-manifold edges, scale applied, UVs present with
  overlap ≤ 2 %, triangles within the budget.
- **Exported asset** (always): `forjia asset check EXPORT.glb --budget KEY`. Pass: no problems;
  with `--strict` at aa and aaa.
- **Deformation render** (indie and up): renders of the extreme poses saved next to the asset and
  shown to the user. Pass: no collapsed joints or intersecting volumes visible.
- **Reference match** (always): side-by-side render of the model and the concept at the same
  angle, shown to the user before texturing.

## Gotchas

- Modeling without reference → endless revisions → stop and get images first.
- Uniform density everywhere → budget spent on flat areas → move polygons to the silhouette and
  joints.
- Two loops at the elbow → volume collapses when bent → three loops, or corrective shape keys.
- Triangles or poles in the middle of a deforming area → pinching → move poles to flat areas.
- Mirrored UVs with a unique texture (text, logos) → reversed detail on one side → offset the
  mirrored shells out of 0–1 or unmirror those parts.
- Texel density varies between head and hands → mismatch is obvious up close → measure and
  unify.
- Open question "how should it look?" → a non-expert stalls → ask the detail card with concrete
  levels and example renders, plus "Other".
- Scale not applied → rig and physics break in the engine → the gate reports it; apply scale.

## Resources

- `assets/model-brief.md`: fill before modeling; records reference, budgets and the loop plan.
- `references/topology.md`: read when planning joints, faces, hands or clothing topology, or when
  making LODs.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `scope-and-milestones` and `asset-production-plan`: where budgets in `game.yaml` come from.
