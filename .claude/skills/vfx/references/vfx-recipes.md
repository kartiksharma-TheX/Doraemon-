# VFX recipes

Contents: telegraph · hit · projectile · explosion · pickup · status effect · flipbooks ·
optimisation checklist

All recipes are common practice; adapt shapes and colours to the art style.

## Telegraph (enemy area attack)

1. Anticipation: an outline of the danger area appears at the start of the animation's startup;
   it fills or tightens until impact.
2. Impact: the fill flashes once at the active frame.
3. Dissipation: dust or ring fades over a short time.
- Edge of the danger area must be crisp; the player dodges by the edge.
- Pair with a sound cue (see `audio-mix`).

## Hit

- A burst at the contact point, oriented along the hit direction.
- Bright core for one or two frames, then sparks or debris that slow down and fade.
- Scale with damage: small hits small, critical hits bigger and a different shape.

## Projectile

- Head: bright, readable shape; trail: lower value, tapering.
- Muzzle (anticipation) and impact effects match the projectile's colour key.
- Enemy projectiles slower and bigger than the player's when the player must dodge them.

## Explosion

- Anticipation: flash or suction for a few frames.
- Impact: bright core, shockwave ring, debris.
- Dissipation: smoke that rises and fades slowly; keep it low in value so it does not hide the
  next threat.

## Pickup

- Idle pulse or glow in the reserved pickup colour.
- Collection burst towards the player or the UI counter.

## Status effect (burning, poisoned, frozen)

- Attached to the character, low particle count, readable silhouette change (flames on edges,
  frost on surface).
- One colour per status, distinct from team colours.

## Flipbooks

- Frames in a power-of-two square atlas, left to right, top to bottom.
- Frame count per effect matches the needed smoothness; interpolate between frames if the engine
  supports it.
- Use alpha erosion (a gradient texture thresholded over time) to dissolve smoke cheaply.
- Check atlases with `forjia asset check ATLAS.png`.

## Optimisation checklist

- [ ] Worst-case particle count within budget (`check_vfx_sheet.py`).
- [ ] Particles culled or reduced at distance (LOD).
- [ ] Large transparent sprites minimised; overdraw view checked in the engine.
- [ ] GPU particles for large counts where the engine and target support them.
- [ ] Effects pooled, not created and destroyed every time.
