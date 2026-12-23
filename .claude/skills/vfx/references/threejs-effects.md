# Effects in three.js

Contents: the kit · which recipe for which verb · fitting the style · limits.

`assets/threejs/fx-kit.js` draws solid shapes (puff, shard, ring, leaf, streak) that swell and
shrink instead of fading. They take the game's own material, so they get its light bands, facets,
fog and outline. One draw call per shape, no texture, no shader code: it runs on
`WebGPURenderer` and on `WebGLRenderer`.

```js
import { Effects } from '../lib/fx-kit.js';

const fx = new Effects(scene, { material: () => air(toonMaterial()),
  onPlay: (id) => log({ event: 'vfx', id }) });           // the bot reads it
fx.play('collect', gem.position, { colours: ['#ffd861', '#fff6ea'] });
fx.play('sparks', hit, { colours: ['#fff0b8'], along: normal.multiplyScalar(3) });
// in update(dt)
fx.stream('chimney', 'smoke', chimneyTop, dt, 1.4, { colours: ['#fff4ea'] });
fx.stream('drift', 'dust', wheel, dt, sliding ? 26 : 0, { colours: ['#efe6ff'] });
fx.update(dt);
```

A flat-shaded low-poly game passes `facets: true` for coarse puffs. A pixel-art game uses the same
timings with square dots of 1 to 4 whole pixels at whole positions, in colours of its palette.

`play` calls `onPlay` with the recipe's name; `stream` calls it once per key. When the sheet has
several effects on one recipe, copy the recipe under each name of the sheet:
`recipes: { ...RECIPES, chimney_smoke: RECIPES.smoke }`.

## Which recipe for which verb

| Verb or thing | Recipe | Detail |
|---|---|---|
| Run, turn, brake | `dust` stream at the feet or wheels | rate from speed or slip, 0 when standing |
| Jump, land | `dust` once, plus `ring` on a hard landing | scale from the fall speed |
| Hit, scrape | `sparks` with `along` the surface normal | 2 or 3 near-white colours |
| Collect | `collect` plus `ring` | in the colour of the thing taken |
| Speed | `streaks` around the camera, `along` against the motion | only above about 80 % of top speed |
| Win, lap, goal | `confetti` from both sides of the goal | the palette's accents |
| A place that lives | `smoke` from a chimney or fire, `leaves` around the player | slow; low contrast |

Flags, boats, windmills, birds and balloons are not particles: move their meshes with a sine or a
path in `update`, a different phase for each.

## Fitting the style

- Toon: `toonMaterial()`, two close colours per puff, outline on; low poly: `flatShading: true`.
- Pixel art does not use this kit: draw frames with `pixel_fx.py` (`art-2d`).
- Realistic smoke and fire need transparent flipbooks or volumes, not solid puffs.
- A material that reads `vertexColors` works: the kit gives its shapes a white colour attribute.

## Limits

- `max` instances per shape (220) is the worst case; put it in the sheet.
- The effect does not collide with anything.
- Last verified: 2026-12-22, three.js 0.187, WebGL, software renderer.
