---
name: cinematography
description: >
  Works as the director of photography for the whole game, from the title and gameplay camera to
  the ending: picks focal lengths for emotion and space, aperture and focus, shutter angle, and
  camera moves (dolly, crane, handheld, push-in), writes a lens plan per moment and shot, and maps
  it to Unreal, Unity, Godot and three.js with a lens calculator. Use for "make it cinematic", "it
  should look like a film", lens choice, depth of field, camera moves or a photo mode. Not for shot
  sizes and coverage (use cinematics-and-camera) or framing rules (use composition-and-framing).
---

# Cinematography

Delivers a lens plan (`docs/lens-plan.csv`, from `assets/lens-plan.csv`) for every moment of the
game (title, play, talk, reveal, ending) and every shot of its scenes, checked by
`scripts/lens_calc.py plan`, and camera rigs in the engine that match it: each shot has a focal
length chosen for a reason, a focus distance and aperture that keep the subject sharp, a shutter
angle, and a camera move that serves the beat.

## When to use

- Giving the whole game one film look, also while the player plays.
- Making cutscenes, reveals, intros or trailers look filmed rather than placed.
- Choosing a lens for a hero view or third-person camera, or converting FOV to focal length.
- Depth of field and focus pulls, motion blur and exposure in physical camera units.
- Designing camera moves (dolly, crane, handheld, orbit) or a photo mode.

**Not this skill:** shot sizes, coverage, the 180-degree rule and cutscene hand-off
(`cinematics-and-camera`), framing and focal hierarchy (`composition-and-framing`), follow and
orbit camera code (`camera-systems`), storyboards and animatics (`storyboard-and-previs`),
screen-wide grade and post effects (`color-grading-and-post`).

## Inputs

1. `game.yaml`: engine and version, `dims`, `targets` (frame rate, weakest device), `scope`.
2. The shot list from `cinematics-and-camera` and, when it exists, the animatic from
   `storyboard-and-previs`.
3. The lighting brief (`lighting-and-mood`) and the colour script (`color-theory`): exposure and
   depth of field depend on both.
4. `.forjia/decisions.json`. Ask only the open cards below; choose sensor size, exact focal
   lengths, f-stops and rig parameters yourself.

## Decision points

Decision cards (`decision-cards`). Show a still per option when cheap.

One-shot or phased run: ask none; take the option the brief, the style bible or the shot list
implies, else the recommended one, and record it with `"auto": true`. Any look at stills that waits
on the person goes to a fresh reviewer agent instead (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What camera personality should the scenes have? | Classic film: steady moves, natural lenses / Documentary: handheld, reactive, longer lenses / Stylised: wide lenses close to the action, bold moves | *Always*, before step 2 |
| How much background blur? | Gentle: subject sharp, background soft / Strong cinematic blur in close-ups / Everything sharp (clarity, stylised or low-end devices) | Before step 4 |
| How much motion blur? | Film-like, with an option to turn it off / None | Before step 5 |
| Should players get a photo mode? | No / Yes, with lens, focus and grade controls | At aa and up, before step 9 |

## Workflow

1. **Plan the whole game first** (`references/whole-game-look.md`): three to five focal lengths for
   the game and one row per `moment` it has: `title`, `explore`, `action` or `aim`, `dialogue`,
   `reveal`, `ending`. Follow the style family's row: a pixel-art game gets no lens blur. In a 2D
   game write zoom, layers and moments in `docs/art-direction.md` instead and stop here. The
   gameplay camera (`camera-systems`) takes its field of view from the `explore` row. Then **read
   the beat** of each scene shot from the shot list or animatic: what the viewer must feel and
   see. Write it in the lens plan's notes.
2. **Choose the camera personality** with the first card and keep it for the whole game or act;
   change it only at a story turn (`references/lens-language.md`).
3. **Pick focal length for each shot** by emotion and space, not by shot size alone: wide lenses
   (under about 24 mm full-frame) exaggerate depth and speed and distort faces up close; normal
   (about 35 to 50 mm) feel natural; long (85 mm and up) compress space, isolate the subject and
   flatter faces. Same shot size at different focal lengths means different camera distances.
   Convert with `python scripts/lens_calc.py fov --focal 35` or `focal --vfov 60`.
4. **Set focus and aperture** with the blur card: focus on the eyes in close-ups; check the
   depth of field with `python scripts/lens_calc.py dof --focal 85 --fstop 2 --focus-m 1.5`. When
   characters move, keep the depth of field deeper than their motion or plan a focus pull.
5. **Set shutter and exposure** with the motion-blur card: 180-degree shutter is the film norm
   (exposure 1/(2 × fps)); exposure follows the lighting brief, in the engine's physical units
   when the project uses them. Motion blur always has a player toggle (`accessibility`).
6. **Design the move**: each move has a motivation (follow action, reveal, approach for
   intimacy, pull back for isolation) and starts and ends on a composed frame
   (`composition-and-framing`). Ease in and out; avoid moving and zooming at once unless it is a
   deliberate dolly zoom.
7. **Write the lens plan** from `assets/lens-plan.csv` (moment, scene, shot, focal_mm, fstop,
   focus_m, shutter_angle, notes) and check it: `python scripts/lens_calc.py plan
   docs/lens-plan.csv --preset ff --min-dof-m 0.1 --moments title,explore,ending` (name the
   moments this game has). Use the engine's sensor (`--sensor WxH`) when it is not full
   frame.
8. **Build it in the engine** (`references/engine-cameras.md`): Unreal CineCameraActor in
   Sequencer, Unity Cinemachine with a physical camera on Timeline, Godot Camera3D with
   CameraAttributesPhysical and an AnimationPlayer, three.js `assets/threejs-cine-camera.js`. Capture key frames with `forjia engine
   capture` and compare against the storyboard.
9. **Photo mode** (if chosen): free camera limited to the play area, focal length, focus
   distance, aperture, roll, grade presets from `color-grading-and-post`, and HUD hidden.
10. **Profile** the heaviest shot on the weakest target; depth of field and motion blur cost GPU
    time, so lower their quality per platform (`performance-budgets`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Lenses in the whole game | 3 to 5 focal lengths, each with one job | Common practice (prime lens sets) |
| Sharp zone while playing | At least 5 m deep, or no depth of field | `lens_calc.py` plan default, common practice |
| Reference sensor | 36 × 24 mm (full frame); Godot's physical camera assumes it | Godot `CameraAttributesPhysical` source; common practice |
| Circle of confusion | Sensor diagonal / 1500 (≈ 0.029 mm full frame) | Godot `CameraAttributesPhysical` uses this rule; common practice |
| Lens kit | 18, 24, 35, 50, 85, 135 mm full-frame equivalents | Common practice (prime lens sets) |
| Close-ups | 50 to 100 mm, focus on the nearest eye | Common practice (portrait) |
| Shutter angle | 180 degrees (exposure 1/(2 × fps)) | Common practice (film "180-degree rule") |
| Cinematic frame rate | Match gameplay frame rate in real-time scenes; 24 fps only for pre-rendered video | Common practice |
| Minimum depth of field when subjects move | ≥ 0.1 m | `lens_calc.py` plan default, common practice |
| Godot default vertical FOV 75° | ≈ 15.6 mm on a full-frame sensor: very wide for cinematics | Godot `Camera3D.fov` docs; `lens_calc.py focal --vfov 75` |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One row each for title, play and ending; one lens per scene chosen by emotion; no depth of field or a gentle one; motion blur off. |
| indie | Lens plan per cutscene checked by the script, physical camera settings, motion blur toggle. |
| aa | Lens plan for every scene and hero view, focus pulls, designed camera moves, photo mode if chosen, per-platform quality. |
| aaa | Cinematography guide per act, previs lens data carried to final, virtual camera or mocap camera sessions, review of every shot against the animatic. |

## Review gate

- **Lens plan check** (always): `python scripts/lens_calc.py --json plan
  docs/lens-plan.csv --min-dof-m 0.1 --moments <the game's moments>`. Pass: exit 0.
- **The plan is in the game** (always): the field of view logged by the play camera equals the
  `explore` row's vertical angle within 1 degree.
- **Captures against the plan** (indie and up): key frames from the engine; the subject's eyes
  are sharp, framing matches the storyboard, and `focal_check.py` from `composition-and-framing`
  passes on each.
- **Frame time** (aa and up): the heaviest shot within the budget on the weakest target.

## Gotchas

- Cinematic cutscenes and a default camera in play → looks like two games → give play its own rows
  in the same plan.
- Background blur while playing → the player cannot read threats or the way → all sharp in play;
  blur in talk, menus and scenes.
- Film grain, blur and bars on a style that has none → looks like a filter → follow the style row.

- Using FOV numbers as "zoom" → shots feel random and faces distort → think in focal lengths and
  camera distance; convert with the calculator.
- Godot's default 75° vertical FOV used for close-ups → a wide-angle look with stretched faces →
  lengthen the lens and move the camera back.
- Shallow depth of field on moving characters → they drift out of focus → stop down, focus
  track, or check the plan with `--min-dof-m`.
- Mixing horizontal and vertical FOV between engines → wrong framing after porting → Godot keeps
  height by default, Unreal's FieldOfView is horizontal; convert explicitly.
- Motion blur forced on → motion sickness and smeared readability → always a toggle; lower it in
  gameplay.
- Camera moves with no motivation → "floaty" scenes → each move starts and ends on a composed
  frame and has a reason in the plan.
- Zooming the lens during a dolly by accident → unsettling warp → keep focal length fixed while
  moving unless the dolly zoom is the point.

## Resources

- `assets/lens-plan.csv`: one row per shot; checked by the calculator.
- `scripts/lens_calc.py`: fov, focal, dof, shutter and plan subcommands.
- `references/lens-language.md`: read when choosing focal lengths, camera personality or camera
  moves for a beat.
- `references/whole-game-look.md`: read at step 1: lenses per moment, rules while playing, joins,
  styles and 2D.
- `references/engine-cameras.md`: read when building the camera in Unreal, Unity, Godot or three.js,
  or converting FOV between engines.
- `assets/threejs-cine-camera.js`: lenses, focus, moves, depth of field and motion blur for
  three.js.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `set-dressing`: what the lens finds in the place.
