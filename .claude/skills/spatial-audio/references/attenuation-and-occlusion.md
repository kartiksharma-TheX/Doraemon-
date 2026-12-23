# Attenuation, listener, panning and occlusion

Contents: the listener; distance curves; min and max distance per category; panning and
spread; HRTF and speakers; Doppler; occlusion and obstruction; propagation for stealth; 2D
games; listening tests.

## The listener

The listener is the virtual pair of ears. Where it sits decides every pan and every fade.

| View | Placement | Why |
|---|---|---|
| First person | `camera` | the camera is the head |
| Third person | `between`: position at the character's head, rotation from the camera | the player identifies with the character; a camera 4–6 m behind makes the character's own footsteps quieter than an enemy beside the camera (common practice) |
| Top-down, isometric | `between` or `character` at a fixed height | a high camera makes everything equally far and quiet |
| Side view (2D) | `camera` centre | pan follows screen position |
| Vehicle chase camera | `between` | the engine should sit "under" the player |

Rules:

- Keep orientation from the camera in every view, so "on screen left" is "heard left".
- One listener at a time. Split-screen games need the engine's multi-listener support or a
  mix rule (nearest listener per source); check the engine before promising split-screen.
- Move the listener with the same update as the camera to avoid pan jitter.

## Distance curves

| Curve | Behaviour | Use for |
|---|---|---|
| Logarithmic / inverse | loud near, falls fast, then a long quiet tail; closest to real air | most world sounds |
| Inverse square | falls faster than inverse | small, close sounds |
| Linear | even fall to silence at max distance | ambience spots, gameplay cues that must end at a known range |
| Natural (Unreal) | modelled on real decay | realism-first games |
| Custom | drawn curve | signature sounds, anything that needs a plateau |

- Unity's Logarithmic rolloff ignores Max Distance and never reaches silence; use Linear or
  Custom when a range must be exact.
- Godot's `max_distance` cuts linearly on top of the model, so a sound can still be audible
  right up to the cut; lower `unit_size` instead of relying on the cut.
- Pair distance with a gentle low-pass (air absorption): far sounds lose highs before they lose
  level. Godot has `attenuation_filter_cutoff_hz`; Unreal has air absorption; elsewhere draw a
  low-pass curve over distance.

## Min and max distance per category

Starting ranges, common practice, in metres. Scale to the game's world size and test by ear.

| Category | Min | Max | Curve |
|---|---|---|---|
| Player footsteps, cloth | 1 | 10–15 | logarithmic |
| Enemy footsteps (stealth) | 2 | 25–40 | logarithmic, or linear for a readable edge |
| Small props, pickups | 1 | 10–20 | logarithmic |
| Voices, barks | 2 | 30–50 | inverse |
| Gunfire | 3–5 | 80–300 | logarithmic, plus a separate distant tail layer |
| Explosions | 5–10 | 150–500 | logarithmic, plus distant layer |
| Vehicles | 5 | 100–200 | inverse |
| Ambience spot emitters | 2 | 20–30 | linear |

- Units: Unreal is centimetres (multiply by 100).
- Very loud sources use two assets: a close version and a distant version crossfaded by
  distance, because one file cannot sound right at 5 m and 300 m (common practice).
- `min_distance` is a loudness control: raise it to make a sound "bigger" without raising its
  peak.

## Panning and spread

- 3D sources must be mono; a stereo file on a 3D source does not pan (`audio-to-engine` fixes
  the import).
- Wide sources (a waterfall, a crowd, rain on a roof) need spread: Unity `Spread`, Unreal
  `3D Stereo Spread` or `Non-Spatialized Radius`, Godot lower `panning_strength`.
- Close-range sounds that pan hard from ear to ear when the camera turns feel wrong; reduce
  panning near the listener (Unreal `Non-Spatialized Radius`; elsewhere lower panning under a
  distance).
- Godot's project panning strength default is 0.5 for both 2D and 3D; raise it for clearer
  direction, lower it for comfort on headphones.

## HRTF and speakers

- HRTF (binaural) filters each source as the ears would; it adds above/below and front/back
  cues on headphones. On speakers it can sound coloured; keep panning there.
- Offer it as an option labelled "Headphones 3D audio", default from the platform when known
  (console system settings, headset detection), otherwise speakers.
- Middleware and plugins provide HRTF: Steam Audio (Apache-2.0), FMOD and Wwise spatializers,
  Unreal's Binaural method with a plugin, Unity spatializer plugins. Resonance Audio's
  repositories are archived (read-only); do not start a new project on it.
- Xbox Accessibility Guideline 105 asks for an option to enable spatial audio for important
  sounds, and a mono option.

## Doppler

- Use for fast movers only: vehicles, projectiles, flybys. Off for footsteps, voices, music and
  UI, which warble.
- Factor 1 is physical; cartoon games use less. Unity: per-source `Doppler Level` and project
  `Doppler Factor` (0 disables). Godot: `doppler_tracking` on the player and the listener or
  camera. Unreal: Doppler is a Sound Cue or MetaSound node; check the installed version.
- A teleporting source or listener causes a pitch spike; reset velocity on teleport.

## Occlusion and obstruction

- **Occlusion:** the direct path and the reflections are blocked (sound behind a closed wall).
  Muffle with a low-pass and lower the volume.
- **Obstruction:** only the direct path is blocked (a pillar between you and the source); the
  room still carries it. Lighter low-pass, small volume change, reverb unchanged.

Starting values, common practice: occlusion cutoff 1000–2500 Hz and −6 to −12 dB; obstruction
cutoff 3000–6000 Hz and −2 to −4 dB; filter changes over 0.1–0.3 s.

Ray strategy:

| Mode | Cost | Use |
|---|---|---|
| `none` | 0 | jam games, open outdoor games |
| `simple`: one ray listener → source | low | most indie games |
| `raycast`: 3–5 rays (centre and offsets) give partial values | medium | stealth, shooters |
| `middleware`: Steam Audio, Wwise Spatial Audio, Unreal occlusion | depends | AA and up |

- Trace on a dedicated audio channel or layer so foliage, glass and triggers do not occlude.
- Update at 5–20 Hz per source, not every frame, and only for sources within max distance
  (common practice).
- Interpolate the result; a raw ray toggles every time an edge passes and the sound flickers.
- O3DE: Audio Trigger `Obstruction Type` (Ignore, SingleRay, MultiRay). Unreal: `Enable
  Occlusion` on the attenuation asset, trace channel default Visibility.

## Propagation for stealth and gameplay

When AI hears the player, or the player must locate enemies by ear, sound becomes a rule:

- Separate the audible mix from the gameplay "noise event". The AI hears a radius from the
  noise event, not the audio engine's output.
- Match them roughly: if enemies hear running at 15 m, the player should hear enemy running at a
  similar range.
- Doors and walls: decide whether they block AI hearing too; keep the rule the same for both
  sides.
- Propagation around corners (portals, path-based) is middleware territory: Steam Audio
  pathing, Wwise Spatial Audio rooms and portals, CRYENGINE's own system. For jam and indie,
  occlude only.
- Every gameplay-critical sound needs a visual or haptic twin (Game Accessibility Guidelines,
  basic: no essential information by sound alone).

## 2D games

- Pan by horizontal screen position relative to the camera centre. Keep the pan partial (a
  source at the screen edge is not 100 % in one ear), because full pans tire on headphones
  (common practice).
- Off-screen sources: fade with distance from the screen edge; Godot `AudioStreamPlayer2D`
  does this from the `AudioListener2D` or `Camera2D`, `max_distance` default 2000 px.
- No HRTF, no occlusion in most 2D games; a simple "behind a wall" low-pass is enough for
  platformers with rooms.

## Listening tests

- **Circle test:** a looping mono click on a source; walk a circle around it at 3 m and 10 m.
  It must pan smoothly and keep its level.
- **Walk-away test:** walk from 0 to beyond max distance; the fade has no jump and ends where
  the spec says.
- **Wall test:** step behind a wall and back; the muffle eases in and out, no flicker.
- **Turn test:** turn the camera 360 degrees with a source in front; left and right match the
  screen.
- Record each test with an OS screen recorder with sound or the engine's movie maker where it
  has one; the capture PNG tools record no audio.
