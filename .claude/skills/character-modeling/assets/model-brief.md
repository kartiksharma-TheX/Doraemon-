# Model brief: ASSET NAME

## Reference (required before modeling)

- Concept or reference images (paths):
- Orthographic views available: front / side / back
- Scale reference (height in metres):

## Budgets (from game.yaml)

- Budget key and triangle limit:
- LODs and their share of LOD0 (if the scope uses LODs):
- Texture set and resolution:
- Texel density target (px/m) and the value used by neighbouring assets:
- Materials allowed (draw calls):

## Deformation plan

| Area | Deforms? | Edge loops needed | Notes |
|---|---|---|---|
| Shoulders | yes | 3 or more around the joint | |
| Elbows / knees | yes | 3 around the bend | |
| Face (mouth, eyes) | if animated | concentric loops | |
| Fingers | if animated | 3 per knuckle | |
| Rigid props, armour plates | no | none | triangles fine |

## Checks

- [ ] `forjia review mesh FILE --budget KEY` passes
- [ ] `forjia asset check EXPORT.glb --budget KEY` passes
- [ ] Silhouette compared with the concept at gameplay camera distance
