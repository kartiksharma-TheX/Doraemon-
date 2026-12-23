# Pacing, gating and blockout

Contents: measuring metrics; metrics by genre; derived sizes; the tension curve; critical path, golden path and
branches; gating tools; the greybox workflow; 2D vs 3D; blockout review.

## Measuring metrics

Measure the real controller in the engine, because the ideal arc (`h = v² / 2g`,
`d = run_speed × 2v / g`) differs from what a fixed-step controller does: fall gravity, air
acceleration, collider width and tick rounding all move the numbers.

Measurement scene, engine-neutral:

1. A flat floor and the game's player scene.
2. Wait about half a second for the player to settle, hold run until top speed, press and hold
   jump, record the highest point and the horizontal distance when the player lands at the same
   height.
3. Print one line, for example `JUMP apex=1.31 reach=4.22 airtime=0.73`.
4. Repeat with a tap instead of a hold if the jump height is variable (short hop).

Run it with `forjia engine script.add` (the measuring script), `forjia engine run --scene
res://tools/measure_jump.tscn --seconds 10` and read the line from `forjia engine logs`. The engine
skill shows the exact script for its engine. Re-measure after every movement change.

## Metrics by genre

Measure the limits the genre's traversal depends on and write the ones that are not jumps in
the spec's `metrics.limits` (`{"dash": 6.0}`); a traversal of that `kind` is then checked with
the same ratios as gaps (common practice).

| Genre | Measure | Spec kind |
|---|---|---|
| Platformer | jump reach, jump height, dash or glide distance | `gap`, `ledge`, `dash` |
| Top-down action, twin-stick | dash distance, dodge invulnerability length, sight range | `dash`, `sightline` |
| Shooter | weapon effective range, sprint speed, cover height | `range`, `cover` |
| Racing | tightest turn radius at speed | `turn` |
| Tower defense | tower range against path length; the genre script checks the wave curve | `range` |
| Board puzzle (Sokoban, grids) | no space metric: the solver from the `puzzle` skill proves each level solvable and gives its minimum moves, which become its difficulty | none |

## Derived sizes (common practice, from the measured controller)

| Item | Start from |
|---|---|
| Required gap | ≤ 0.7 × jump reach |
| Optional or challenge gap | ≤ 0.95 × jump reach |
| Required ledge | ≤ 0.7 × jump height |
| Corridor, traversal only | ≥ 2 × capsule width |
| Corridor or room with combat | ≥ 3–4 × capsule width so the player can dodge |
| Door height | capsule height plus visible headroom |
| Cover height (shooters) | between crouched and standing eye height |

Write the chosen values into the level spec's `metrics` and use them for every level so players
learn them once.

## The tension curve

Plot intended intensity (0–1) against progress.

- An overall rise with local dips: spikes (combat, gauntlets, bosses) separated by rests
  (exploration, story, safe rooms).
- A rest right before the climax (save point, vista, supplies) makes the spike land harder.
- Each peak a little higher than the last; each rest a little above the previous baseline.
- Drive spawn density and music intensity from the same beat table so the built level matches it.

## Critical path, golden path and branches

- **Critical path**: the shortest route from start to goal, solvable with keys and abilities
  obtained in order. The checker proves it.
- **Golden path**: the route most players actually take. Pace along this one.
- **Branches**: optional loops for exploration and reward. Short enough to rejoin without losing
  momentum; the reward worth the detour.
- **Shortcuts**: unlock back to a hub or checkpoint to cut backtracking; add them to the room graph
  as exits that need the unlock.

## Gating tools

- **Locks and keys**: explicit order control. The key must never be behind its own door.
- **Ability gates**: an obstacle that needs an ability found later. Check acquisition order, not
  just connectivity.
- **One-way drops and collapsing paths**: enforce direction. Telegraph them and make sure the
  landing can still reach the goal.
- **Soft gates**: enemies, hazards or difficulty that say "not yet" without a wall.
- **Teaching gates**: a door that opens only by using the newly taught mechanic once.

## The greybox workflow

1. Build at true scale with primitives (boxes, ramps, cylinders) through `forjia engine scene.add`
   or the engine's blockout tools (Godot CSG nodes, Unity ProBuilder, Unreal modelling mode). Engine
   blockout geometry is for prototyping; replace or bake it before shipping.
2. Colour by meaning (walkable, climbable, hazard, interactive, goal), not by art.
3. Place the player start, the goal, checkpoints, and a placeholder light on each exit.
4. Capture the key views and play it. Fix, re-check, capture again.
5. Freeze the layout, then hand to art. Any later geometry change re-runs the checker.

## 2D vs 3D

- **2D**: think in the tile grid and the camera window. The player sees a fixed slice, so telegraph
  off-screen threats with sound or approach time. Platform spacing and sightlines dominate.
- **3D**: think in sightlines, verticality and navigation. Players lose orientation in three
  dimensions, so landmarks and framed vistas matter more; the camera's view cone changes what feels
  reachable.

## Blockout review

Run the checker first, then review the captures and playtest notes:

- Critical path solvable with keys in order; no one-way drop into a dead end.
- Every required traversal within the measured metrics.
- Pacing is a rising sawtooth with a rest before each major spike.
- Each mechanic is introduced, developed, twisted and tested.
- In every fork capture, the eye goes to the intended way.
- Optional content rewards the detour and rejoins smoothly.
- It is enjoyable as grey boxes.
