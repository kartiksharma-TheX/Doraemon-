# Topology for game characters

Contents: joints · shoulders and hips · face · hands · clothing and hair · LODs · texel density
measurement

All loop counts here are common practice starting points; the deformation test decides.

## Joints (elbow, knee, knuckle)

- Three loops across the bend: one at the joint line, one just above and one just below.
- For a sharper crease on the inside, place loops closer together on the inner side (wedge).
- Keep poles (vertices with other than four edges) off the bend.

## Shoulders and hips

- The shoulder is the hardest joint: route loops from the chest and back into the arm so raising
  the arm does not tear the deltoid.
- Test with the arm straight up and straight forward; add a loop or a corrective shape key where
  volume collapses.
- Hips: loops around the leg root that flow into the buttocks and groin; test with a deep crouch
  and a high kick.

## Face (when it animates)

- Concentric loops around the eyes and the mouth.
- A loop from the nose wing around the mouth corner (the nasolabial fold) carries smiles.
- Enough loops in the lips for the phonemes the game needs; fewer for games without lip-sync.
- Without facial animation, the face can be optimised like any rigid area.

## Hands

- Fingers as cylinders with 6 to 8 sides depending on budget (common practice); three loops per
  knuckle when fingers animate.
- Mitten hands (fingers merged) for distant or low-budget characters.

## Clothing and hair

- Tight clothing: part of the body mesh.
- Loose clothing (coats, skirts, capes): separate mesh with loops that suit cloth simulation or
  extra bones; plan with `animation`.
- Hair: cards (alpha planes) or solid shapes depending on style; keep cards off the silhouette edge
  only if the style allows.

## LODs

- Each LOD keeps the silhouette and the joints that still animate at that distance.
- Remove interior loops first, then finger detail, then facial loops.
- Check each LOD with `forjia review mesh` and compare silhouettes at the distance it shows.

## Texel density measurement

- Density = texture pixels across a surface ÷ the surface's size in metres.
- Pick one value for the project, record it in the model brief, and measure every new asset with
  the modeling tool's texel density tool or an add-on.
- Allow the face more density only when the camera gets close (dialogue, first-person hands).
