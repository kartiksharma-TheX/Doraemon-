---
name: vfx
description: >
  Designs visual effects that serve gameplay first: readability, timing in three phases
  (anticipation, impact, dissipation), colour and value hierarchy that keeps gameplay effects
  above decoration, particle budgets and flipbooks, recorded in a VFX sheet a script checks.
  Engine particle systems (Niagara, GPUParticles, VFX Graph) are handed to the engine skills. Use
  for spell effects, hits, explosions, telegraphs, pickups, "effects are too noisy" or particle
  budgets. Not for weather and renderer looks (use game-visuals) or shader code (use
  shader-programming).
---

# VFX

Delivers a VFX sheet (`vfx-sheet.csv`) listing every effect with its role, owner, three timing
phases, colour key and worst-case particle count, plus the design rules each effect follows.
Gameplay effects (telegraphs, hits, projectiles, pickups) must be read instantly; decoration must
never look like danger. Building the effect in Niagara, Godot particles or Unity VFX Graph is done
by the engine skills.

## When to use

- Designing effects for abilities, attacks, hits, explosions, pickups, status effects, UI feedback.
- Effects hide gameplay, look alike, or tank the frame rate.
- Planning particle budgets or flipbook textures.

**Not this skill:** weather, atmosphere and renderer looks (`game-visuals`), shader code
(`shader-programming`), Niagara specifics (`unreal-niagara`), Godot or Unity particle node setup
(engine skills), screen shake and hit-stop (`game-feel`), scene lighting (`lighting-and-mood`).

## Inputs

1. `game.yaml`: `art_style`, `dims`, `targets`, `scope`, `budgets` (a particle budget key if the
   project has one).
2. Frame data from `animation` (telegraph and impact timings effects must match).
3. The colour language from `character-design` and `lighting-and-mood` (team colours, reserved
   accents).
4. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
   still open, plus one reference game.
5. The style family's profile for this stage: `docs/art-direction.md`, or `python
   <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before
   it exists (`art-style-profiles`). Follow its rules and budgets; record any change with its
   reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What style should the effects have? | Match the game's art style (consistent) / Stylised, bold shapes and colours / Realistic smoke, sparks and fire / Pixel-art flipbooks | *Always*, before step 1; ask for one reference game and show one sample effect when cheap |
| How big and flashy should effects be? | Clear: gameplay effects stand out, decoration stays quiet (easiest to read) / Big spectacle (more exciting, harder to read, costs performance) / Minimal (calm, cheapest) | Before step 5 |
| Which colours mark player and enemy effects? | Use the colours from the character and lighting design / One cool colour for the player, one warm for enemies | Before step 5, when no colour language exists |
| Offer a reduce-flashes option? | Yes, in settings (safer for photosensitive players) / No, keep only the three-flashes-per-second cap | Before step 10 |

## Workflow

1. **List effects** (style from its card) in `assets/vfx-sheet.csv` with role (telegraph, hit,
   projectile, pickup, ambient, ui, environment) and owner (player, enemy, ally, world). Go
   through the game's own verbs, one row or more for each: moving fast, jumping, landing, the
   main action, touching something, a reward, being hurt, winning. Then one or more things that
   move by themselves in every place (smoke, leaves, birds, flags, water).
2. **Readability first.** For each gameplay effect write what the player must learn from it in
   one line (danger zone, damage dealt, item available). If the effect does not answer it, change
   the shape before the detail.
3. **Time in three phases**: anticipation (build-up that warns), impact (the peak, short and
   bright), dissipation (fade and settle). Sync anticipation with the animation's startup and
   impact with its active frames.
4. **Shape and silhouette**: effects read by shape first (rings for areas, lines for projectiles,
   bursts for hits); make the danger area's edge visible.
5. **Colour and value hierarchy**: ask the flashiness and colours cards; gameplay effects own the
   highest value and saturation in the scene; enemy and player effects use distinct colour keys;
   ambient and environment effects stay lower in value and never reuse a gameplay colour key. Back
   colour with shape and value for colour-blind players.
6. **Budget**: set the worst-case count (`max_particles × max_instances`) against the budget for
   the weakest target; prefer fewer, larger particles and flipbooks over many tiny ones; watch
   overdraw from large transparent quads.
7. **Flipbooks**: render or paint frames into a grid atlas, power-of-two size, frames in reading
   order; check them with `forjia asset check ATLAS.png`.
8. **Check the sheet**: `python scripts/check_vfx_sheet.py vfx-sheet.csv --budget N`.
9. **Build** in the engine: in three.js copy `assets/threejs/fx-kit.js`
   ([three.js effects](references/threejs-effects.md)); elsewhere through the engine skill
   (`unreal-niagara`, Godot particle nodes via `engine-godot`, Unity VFX Graph or Shuriken via
   `engine-unity`). Log `{"event": "vfx", "id": "<effect>"}` when one starts. Then capture in context with
   `forjia engine capture` and review readability with the user.
10. **Flash safety**: no effect flashes more than three times in any one second; ask the
    reduce-flashes card.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Timing phases | Anticipation → impact → dissipation for every gameplay effect | Common practice in game VFX |
| Enemy telegraph | Starts with the animation's startup and lasts until impact | Common practice; timings from `animation` |
| Hierarchy | Gameplay effects brightest and most saturated; decoration lower | Common practice |
| Colour keys | One per owner (player, enemy, ally) reserved for gameplay | Common practice; enforced by the script |
| Particle budget | From `game.yaml` or the weakest target's profile; worst case on screen | ForjIA convention; set with `performance-budgets` |
| Flipbook atlas | Power-of-two square atlas, frames left to right, top to bottom | Common practice |
| Flashing | At most three flashes in any one-second period | WCAG 2.x success criterion 2.3.1 |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | The sheet with one effect per verb of the player, hits, pickups and one ambient; readability over polish. |
| indie | VFX sheet checked by the script, captures in context, flash check. |
| aa | VFX style guide (shapes, colour keys, timing ranges), per-platform budgets, LOD and culling per effect. |
| aaa | Effect library with reusable modules, automated budget profiling per scene, photosensitivity testing with a dedicated tool, accessibility options (reduce effects). |

## Review gate

- **VFX sheet** (indie and up): `python scripts/check_vfx_sheet.py vfx-sheet.csv --budget N
  [--json]`. Pass: exit 0; enemy telegraphs have anticipation, hits have impact and dissipation,
  no decorative effect uses a gameplay colour key, worst-case particles within the budget, the
  player has an effect and the place moves.
- **Played** (always): the same command with `--played .forjia/bot-runs/`. Pass: exit 0, every
  effect of the sheet started in a bot run. A sheet alone proves nothing on screen.
- **In-context capture** (always for gameplay effects): `forjia engine capture` at the moment of
  impact, shown to the user next to the same frame without the effect. Pass: the user can say what
  happened and where the danger is.
- **Frame time** (aa and up): worst-case scene profiled on the weakest target within budget.

## Gotchas

- Effects bigger and brighter than the action → screen noise, players miss telegraphs → scale
  down decoration; keep the top of the hierarchy for gameplay.
- Ambient sparks in enemy red → false danger signals → the script reports reused colour keys.
- Hit effects that pop out instantly → feel cheap → add dissipation.
- Telegraph out of sync with animation → unfair hits → drive both from the same frame data.
- The game works and nothing answers the player: no dust, no burst, no smoke → effects were left
  for "later" → build the player's verbs first; three plain effects beat one spectacular one.
- Soft round sprites in a drawn, low-poly or voxel world → the default particle of every engine →
  solid shapes that swell and shrink, shaded and outlined by the game's own material.
- Thousands of tiny particles → fill-rate and CPU cost with little visual gain → fewer, larger
  particles and flipbooks.
- Large transparent quads stacked on screen → overdraw spikes → reduce size and layers, use
  opaque or masked where possible.
- "What style of effects?" asked openly → a non-expert stalls → ask the style card with concrete
  options and a sample, plus "Other".
- Rapid white flashes on big hits → photosensitivity risk → cap flashes at three per second, offer
  a reduce-flashes option.

## Resources

- `assets/vfx-sheet.csv`: VFX sheet template with example effects.
- `scripts/check_vfx_sheet.py`: run after every sheet change; `--budget` from the platform profile.
- `references/vfx-recipes.md`: read when designing a specific effect type (telegraph, projectile,
  explosion, pickup, status) or making flipbooks.
- `assets/threejs/fx-kit.js` and `references/threejs-effects.md`: the ready effects for three.js;
  read at step 9.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `color-theory`: the value band and accent colours gameplay effects must keep.
- `color-grading-and-post`: bloom and post effects that change how effects read.
- `water-shaders`, `raymarching-sdf`, `compute-shaders`: water, volumes and GPU particles.
- `accessibility`: reduce-flashes and reduce-effects options.
