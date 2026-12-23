---
name: procedural-animation
description: >
  Animates in code instead of keyframes: damped springs and second-order dynamics for
  follow-through, secondary motion on tails, ears, hair and antennas (spring bones), lean
  into turns and acceleration, procedural walks for spiders, mechs and creatures with many
  legs (step when the foot drifts, arc, IK to ground), breathing and idle noise, and squash on
  landing. A script checks each spring's frequency and damping for stability at the lowest
  frame rate and reports overshoot and settle time. Use for "make the spider walk", "tail
  should sway", jiggle, procedural creatures. Not for IK setup (use inverse-kinematics) or
  hit-stop and screen shake (use game-feel).
---

# Procedural animation

Delivers motion computed every frame from the game state: a spring table in
`docs/procedural-animation.json` checked by `scripts/spring_check.py`, spring and
second-order dynamics code or engine spring bones, procedural leg stepping where creatures
need it, and captures that show the motion at the lowest supported frame rate.

## When to use

- Creatures with many legs or odd bodies where keyframed walk cycles do not fit terrain.
- Secondary motion: tails, ears, cloth strips, antennas, backpacks, hair, weapons that lag
  and settle.
- Lean, tilt and bob driven by speed and turns; idle breathing; procedural recoil.
- "Make the spider walk on any surface", "the tail is stiff", "add jiggle", "it looks robotic".

**Not this skill:** IK solver setup (`inverse-kinematics`, which this skill feeds with
targets); ragdolls (`ragdoll-physics`); camera shake, hit-stop and juice timing (`game-feel`);
cloth and hair simulation systems; keyframe principles (`animation`).

## Inputs

1. The character or creature rig and what moves procedurally.
2. `game.yaml` and `docs/platform.json`: lowest frame rate on the weakest device (springs
   must stay stable there).
3. `docs/style-bible.md` or the art style profile (`art-style-profiles`): snappy cartoon or
   heavy realistic motion sets frequency and damping.
4. `.forjia/decisions.json`. Choose spring values and stepping rules yourself and say what you
   chose; ask only the card below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the style
profile implies, else the recommended one, record it with `"auto": true`, and have a reviewer agent
judge the captures of step 7.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should secondary motion feel? | Snappy, slight overshoot (lively, cartoon) / Heavy and damped (realistic weight) / Loose and bouncy (comic, jelly) | At step 1, unless the style profile decides it |

## Workflow

1. **List every procedural motion** in `docs/procedural-animation.json` from
   `assets/procedural-animation.json`: name, frequency (Hz), damping ratio, response, and the
   lowest frame rate.
2. **Check**: `python scripts/spring_check.py docs/procedural-animation.json`. Unstable
   springs at the lowest frame rate are fixed before they ship.
3. **Springs**: use second-order dynamics (frequency f, damping z, response r) so artists tune
   three numbers with meaning; integrate with the stable form in
   `references/procedural-recipes.md`, clamped by the computed stable step.
4. **Spring bones** for tails, ears and hair: engine spring bones where they exist (Godot
   `SpringBoneSimulator3D`, Unreal AnimDynamics, Unity Animation Rigging Damped Transform) or a
   chain of springs; collision spheres keep them out of the body.
5. **Lean and bob**: lean = clamp(lateral acceleration x factor); bob from the gait phase; all
   through springs so they settle.
6. **Procedural legs**: each foot has a rest target attached to the body; when the foot is
   farther than a step threshold from its target (or behind by phase), plan a step to the
   predicted target, move along an arc over 0.1 to 0.3 s, then hold; never lift more than half
   the legs at once (alternate groups); IK each leg to its foot (`inverse-kinematics`); body
   height and tilt from the average foot heights.
7. **Capture** at the target frame rate and the lowest one (force it in a test build): a run,
   sharp turns, stop and a landing.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Spring model | Second-order dynamics with f, z, r | t3ssel8r, "Giving Personality to Procedural Animations using Math" |
| Snappy cartoon | f 3 to 5 Hz, z 0.5 to 0.7 | Common practice |
| Heavy realistic | f 1 to 2 Hz, z 0.9 to 1.0 | Common practice |
| Lowest frame rate tested | 20 fps (dt 0.05 s) | Common practice for frame spikes |
| Step duration | 0.1 to 0.3 s per foot, alternate leg groups | Common practice |
| Step threshold | 0.3 to 0.5 x leg reach | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Springs on the camera and the player's tilt and squash. |
| indie | Checked spring table, spring bones on tails and ears, lean, procedural legs for creatures that need them. |
| aa | Gait system with speed-dependent stride, terrain-aware body, collision on spring chains, LOD (springs off beyond a distance). |
| aaa | Full procedural locomotion layer for creatures, physics-based secondary motion, tools for artists to tune per character. |

## Review gate

- **Stability** (always): `python scripts/spring_check.py docs/procedural-animation.json
  --json` exits 0.
- **Low frame rate** (always): a capture at the lowest frame rate shows no spring flying off
  or vibrating; judged by a reviewer agent or the person.
- **Legs** (when used): a capture on stairs and a 30-degree slope shows no foot sliding while
  planted and never more than half the legs in the air.

## Gotchas

- Tail explodes on a frame spike → explicit integration with dt above the stable limit →
  clamp dt or sub-step to the computed stable step.
- Motion is frame-rate dependent → lerp(a, b, 0.1) per frame → springs in time units, or
  exponential decay `1 - exp(-k dt)`.
- Spider legs move together → no gait groups → alternate legs, allow a step only when the
  neighbour is planted.
- Feet slide → targets follow the body while planted → plant in world space until the next
  step.
- Spring bones clip into the body → no collision → collision spheres or capsules on the body.
- Everything wobbles → too many springs with low damping → damping 0.5 or more on all but one
  or two hero elements.

## Resources

- `assets/procedural-animation.json`: example spring table.
- `scripts/spring_check.py`: stability at the lowest frame rate, overshoot and settle time;
  run after changing any spring.
- `references/procedural-recipes.md`: read when writing second-order dynamics, spring bones or
  a procedural leg stepper.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
