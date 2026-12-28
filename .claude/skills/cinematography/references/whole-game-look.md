# One film from the title to the ending

Contents: the idea · moments and lenses · rules while playing · joins · by style · 2D games ·
what the player can turn off.

Everything here is common practice unless a source is named; test each lens in the game.

## The idea

A game looks filmed when its camera behaves the same way everywhere: the title, the walk to the
door, the first talk and the last shot belong to one lens kit and one personality. A game
with cinematic cutscenes and a default 75-degree camera in play looks like two products.

Choose three to five focal lengths for the whole game and give each a job. Write them in
`docs/lens-plan.csv` with a `moment` per row.

## Moments and lenses

Full-frame focal lengths; `lens_calc.py fov --focal N` gives the angle.

| `moment` | Focal | Aperture | Camera |
|---|---|---|---|
| `title` | 28 to 50 mm | f/2 to f/4 | Still or barely moving; the game's own place, not a separate picture |
| `explore` | 20 to 28 mm third person; 16 to 20 mm first person | f/8 or more: all sharp | Lower than eye height behind the character, subject off-centre, landmark in view |
| `action` | 18 to 24 mm | all sharp | Wider than explore, no handheld, further back |
| `aim` | 35 to 50 mm | all sharp from the player to the targets | Tightens over 0.15 to 0.25 s |
| `dialogue` | 50 to 85 mm | f/2 to f/4 | Same lens on both speakers |
| `reveal` | 24 to 35 mm, or 85 mm and more to make a far thing huge | f/5.6 or more | One slow move that ends on the landmark, then control returns |
| `menu` | the lens of the moment it covers | background soft | The world stays visible and quiet |
| `intro`, `ending` | the kit, repeated on purpose | by beat | The last shot answers the first: same place and lens, something changed |

A small detail costs nothing and helps in each: a warm lamp or a bright gap behind the subject, a
near object at the edge of the frame, a lower camera, one thing moving in the background.

## Rules while playing

The player reads before admiring. In `explore`, `action` and `aim`:

- No depth of field on anything the player may need. Blur belongs to moments without a threat, to
  the edge nearest the camera and to menus. `lens_calc.py plan` refuses a play moment whose sharp
  zone is thinner than 5 m.
- No handheld in action, and never on top of aim or screen shake (`game-feel` owns shake).
- No forced camera moves while the player steers. Reveal by placing the path, not by taking control.
- Change the lens slowly (0.6 to 1.2 s) when a place opens or closes, never at each step.
- A long lens in play hides threats at the sides: under about 45 degrees of horizontal view only for
  aiming, side views and fixed cameras.
- First person on a PC needs a field of view option; the plan's lens is its default.

## Joins

- Play to scene: start the scene's first shot from the play camera's position and blend the lens.
- Scene to play: the last shot lands on the play lens and position (`cinematics-and-camera`).
- Between scenes, cut. Blend only when the camera stays in the same space.
- A skipped scene stops every move and cuts to the play look.

## By style

The style decides how much lens the player sees. Do not add film effects a style does not have.

| Style family | Lens | Depth of field, motion blur, grain |
|---|---|---|
| `realistic`, `stylized-realism` | The full kit | All, gently |
| `cartoon`, `toon`, `anime-3d`, `hand-painted` | 24 and 50 mm, bold low and high angles | Soft background in close-ups; smear shapes instead of motion blur; no grain |
| `low-poly`, `voxel`, `papercraft` | 50 to 85 mm from further away: reads as a model on a table | Tilt-shift blur at top and bottom fits; no grain |
| `hd-2d` | 60 to 100 mm, high camera | Strong blur in front of and behind the play plane is part of the style |
| `retro-3d` | 28 to 35 mm, fixed or stepped cameras | None: use fog for depth |
| `painterly-3d` | 35 to 50 mm | Lose detail with bigger strokes, not with blur |
| `noir`, `silhouette` | 24 and 85 mm, low and tilted | Little blur; fog and black carry depth; grain fits noir |
| `pixel-art`, `retro-console`, `vector-flat`, `illustrated-2d` | See 2D games | None on the art |

## 2D games

There is no lens, but the same decisions exist. Write them in `docs/art-direction.md`:

- **Zoom** plays the part of focal length: near for calm and talk, far for danger and landmarks.
  Whole-number steps in pixel art.
- **Layers** play the part of depth: a dark layer in front, the play layer, two or more behind, each
  moving slower and with less contrast.
- **Framing**: the character off-centre with room ahead; the camera settles on a composed view at
  each landmark.
- **Moments**: title in the game's own place, a slow pan for a reveal, black bars or a zoom for a
  talk, the first view again at the end.

## What the player can turn off

Motion blur, depth of field, grain and camera movement (`settings-and-options`, `accessibility`).
With reduced motion: no handheld, no lens change in play, scene moves become cuts.
