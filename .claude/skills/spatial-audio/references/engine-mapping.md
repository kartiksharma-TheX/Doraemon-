# Engine mapping for spatial audio

Contents: how to read this file; Godot 4; Unity 6; Unreal Engine 5; O3DE; CRYENGINE; spec key to
engine setting table; what is not verified.

## How to read this file

Each section maps the keys of `docs/spatial-audio.json` to the engine's own names. Names were
checked against the official class reference or manual on the date in the skill's `## Sources`.
Defaults are given only where the official page states them. Anything marked "check" was not
confirmed and must be read in the installed engine's documentation before use.

## Godot 4

Nodes: `AudioStreamPlayer` (no position: UI, music, 2D beds), `AudioStreamPlayer2D`,
`AudioStreamPlayer3D`, `AudioListener2D`, `AudioListener3D`, `Area2D`/`Area3D` for reverb.

`AudioStreamPlayer3D` properties and defaults (class reference, Godot master/4.8):

| Spec key | Property | Default |
|---|---|---|
| `curve` | `attenuation_model`: `ATTENUATION_INVERSE_DISTANCE`, `ATTENUATION_INVERSE_SQUARE_DISTANCE`, `ATTENUATION_LOGARITHMIC`, `ATTENUATION_DISABLED` | inverse distance |
| `min_distance` | no direct property; `unit_size` scales how fast the curve falls | `10.0` |
| `max_distance` | `max_distance`: silent beyond it; `0.0` means no limit; always linear | `0.0` |
| peak level | `max_db` | `3.0` |
| panning | `panning_strength` (per player), project `audio/general/3d_panning_strength` | `1.0`, `0.5` |
| distance muffling | `attenuation_filter_cutoff_hz`, `attenuation_filter_db` | `5000.0`, `-24.0` |
| directional source | `emission_angle_enabled`, `emission_angle_degrees`, `emission_angle_filter_attenuation_db` | `false`, `45.0`, `-12.0` |
| category voices | `max_polyphony` (per player, not per category) | `1` |
| Doppler | `doppler_tracking`: disabled, idle step, physics step | disabled |
| reverb areas | `area_mask` | `0` |

- **Listener.** Without an `AudioListener3D` made current, the current `Camera3D` hears.
  For a third-person game, add an `AudioListener3D` as a child of the character (or a node
  that follows the character and copies the camera's rotation) and call `make_current()`.
- **Doppler** needs both sides: `doppler_tracking` on the player and on the `Camera3D` or
  `AudioListener3D` that hears. Use idle step for things moved in `_process`, physics step
  for things moved in `_physics_process`.
- **Min distance.** Godot has no "full volume inside" radius; tune `unit_size` until the sound
  is at the wanted level at the spec's `min_distance`, then set `max_distance`. Record the
  chosen `unit_size` in the spec's `notes`.
- **Reverb.** On an `Area3D`: `reverb_bus_enabled`, `reverb_bus_name`, `reverb_bus_amount`,
  `reverb_bus_uniformity` (0–1). Since 4.7 the player's `area_mask` defaults to 0, so tick the
  area's layer on every player that should be affected. `audio_bus_override` with
  `audio_bus_name` re-routes the whole sound instead.
- **Occlusion.** Not built in. Cast a ray each update (`PhysicsDirectSpaceState3D.intersect_ray`
  or a `RayCast3D`) from the listener to the source; when blocked, tween a low-pass effect on a
  per-category bus or the player's `attenuation_filter_cutoff_hz` and `volume_db`.
- **HRTF.** No built-in HRTF in the class reference. Steam Audio has community GDExtension
  bindings (one well-known repository is archived as of late 2026); check maintenance before
  adopting. FMOD has a community GDExtension (MIT).
- **2D.** `AudioStreamPlayer2D`: `max_distance` default `2000.0`, `attenuation` default `1.0`,
  `panning_strength` `1.0`; project `audio/general/2d_panning_strength` default `0.5`. Pan
  follows screen position relative to the `AudioListener2D` or current `Camera2D`.
- **Web export.** Since 4.3 the web export plays through the browser's Web Audio ("Sample")
  path that skips bus effects, reverb and Doppler; see `godot-audio`.

## Unity 6

Components: `AudioSource`, `AudioListener`, `Audio Reverb Zone`, `Audio Low Pass Filter`,
Audio Mixer groups. Project Settings > Audio holds the global values.

| Spec key | Setting |
|---|---|
| `space` | `Spatial Blend`: 0 = 2D, 1 = 3D |
| `curve` | `Volume Rolloff`: Logarithmic, Linear, Custom |
| `min_distance` | `Min Distance`: full volume inside |
| `max_distance` | `Max Distance`: Linear reaches zero here; Custom stops changing here; Logarithmic ignores it |
| `priority` | `Priority`: 0 most important, 256 least, default 128 |
| Doppler | `Doppler Level` per source; `Doppler Factor` in Project Settings > Audio (0 disables) |
| spread | `Spread`: 0–360 degrees for stereo or multichannel sources |
| reverb send | `Reverb Zone Mix`: 0–1 linear, 1–1.1 adds up to 10 dB |
| 2D pan | `Stereo Pan` |
| HRTF | `Spatialize` on the source, after a `Spatializer Plugin` is chosen in Project Settings > Audio |
| voices | `Max Real Voices`, `Max Virtual Voices` in Project Settings > Audio |

- **Logarithmic ignores Max Distance.** For a sound that must go silent at a range, use
  Linear or a Custom curve that reaches zero at `Max Distance`.
- `Volume Rolloff Scale` (Project Settings) changes how fast every Logarithmic source fades.
- **Occlusion.** Not built in: raycast from the listener and drive an `Audio Low Pass Filter`
  cutoff and the source volume, or use Steam Audio's Unity plugin.
- **Reverb Zone.** `Min Distance` is the full-effect radius, `Max Distance` the edge where the
  effect starts; between them it blends. Mixer reverb on a group is the alternative.
- **Max Real Voices:** "the loudest voice is picked" each frame; the rest go virtual. Keep
  `Max Virtual Voices` larger than the voices the game starts, or Unity warns.

## Unreal Engine 5

Assets: Sound Attenuation, Sound Concurrency, Sound Class, Sound Submix, Reverb Effect.
Actors: Audio Volume (and Audio Gameplay Volumes). World units are centimetres.

| Spec key | Setting (Sound Attenuation unless noted) |
|---|---|
| `curve` | `Attenuation Function`: Linear (default), Logarithmic, Inverse, Log Reverse, Natural Sound, Custom |
| shape | `Attenuation Shape`: Sphere (default), Capsule, Box, Cone |
| `min_distance` | `Inner Radius` |
| `max_distance` | `Inner Radius` + `Falloff Distance` (falloff is measured from the inner edge) |
| HRTF | `Spatialization Method`: Panning (default) or Binaural (needs a spatialization plugin) |
| spread | `3D Stereo Spread`; `Non-Spatialized Radius` |
| occlusion | `Enable Occlusion`, `Occlusion Trace Channel` (default Visibility), `Occlusion Low Pass Filter Frequency`, `Occlusion Volume Attenuation`, `Occlusion Interpolation Time`, `Use Complex Collision for Occlusion` |
| air absorption | `Enable Air Absorption`, Linear or Custom |
| reverb send | `Enable Reverb Send`: Linear, Custom Curve, Manual |
| priority by distance | `Enable Priority Attenuation` |
| voices | Sound Concurrency: `Max Count`, `Limit to Owner`, `Resolution Rule` |

- `Spatialization Method: Binaural` does nothing audible until a spatialization plugin is
  selected in the platform's audio settings; check the plugin list for the installed version.
- Occlusion traces against simple collision unless complex collision is enabled; walls with no
  collision on the trace channel never occlude.
- **Audio Volume:** `Priority` (higher wins when volumes overlap), `Reverb Effect`, reverb
  `Volume` (default 0.5), `Fade Time`. Interior and submix settings exist on the same actor;
  check the names in the installed version.

## O3DE

- The **Audio System** gem provides the Audio Translation Layer (ATL); the **Wwise Audio
  Engine** gem (`AudioEngineWwise`) is the audio engine implementation O3DE provides. It
  needs the Wwise SDK installed separately through the Wwise Launcher and `LY_WWISE_INSTALL_PATH`
  or `WWISEROOT`. The docs say it "can be configured to use Wwise LTX or the full version".
- Components: Audio Trigger (with **Obstruction Type**: Ignore, SingleRay, MultiRay), Audio
  Listener, Audio Proxy, Audio Environment, Audio Area Environment, Audio RTPC, Audio Switch,
  Audio Preload, Multi-Position Audio.
- Attenuation curves, HRTF, reverb buses and voice limits live in the Wwise project, not in
  O3DE; map the spec in the Wwise project.
- **MiniAudio** gem: MiniAudio Playback (Spatialization, Attenuation `Inverse`, `Exponential`
  or `Linear`, Min Distance and Max Distance, both default 3.0 m on the docs page) and MiniAudio
  Listener. No occlusion or reverb zones are documented for it.

## CRYENGINE

- Audio goes through the **Audio Translation Layer (ATL)** and the Audio Controls Editor; the
  game calls ATL triggers and parameters, the chosen implementation plays them.
- The CRYENGINE features page names CRI ADX2, FMOD Studio, Miles Sound System and Wwise as
  supported middleware, and SDL_mixer as the free built-in option. The ATL docs have pages for
  SDL Mixer and Wwise implementations. Check which implementations ship with the installed
  release (PortAudio was not confirmed).
- The engine "calculates its own direct sound occlusion" and passes it to the middleware, and
  offers area-based reverb and ambience blending; check the occlusion settings on the audio
  entities in the installed version's docs.
- SDL_mixer is the simplest; attenuation and reverb depth come from the middleware chosen.

## Spec key to engine setting

| Spec | Godot | Unity | Unreal | Wwise (O3DE, CRYENGINE) |
|---|---|---|---|---|
| `space` | player type | Spatial Blend | attenuation on or off | 3D Spatialization |
| `curve` | attenuation_model | Volume Rolloff | Attenuation Function | Attenuation curve |
| `min_distance` | via unit_size | Min Distance | Inner Radius | curve start |
| `max_distance` | max_distance | Max Distance | Inner + Falloff | Max distance |
| `occlusion` | own raycast | own raycast / plugin | Enable Occlusion | game-side rays, project curves |
| reverb zone | Area3D reverb bus | Audio Reverb Zone | Audio Volume | Auxiliary bus per room |
| `max_voices` | polyphony + own counter | Max Real Voices | Concurrency | Playback limit |
| `priority` | own code | Priority | Concurrency rule / priority | Playback priority |

## What is not verified

- Unreal's default values for occlusion filter frequency, volume and interpolation time.
- Unity's default Max Real Voices and Max Virtual Voices numbers (the manual page read did not
  state them).
- CRYENGINE's current list of shipped ATL implementations and its occlusion setting names.
- Whether any HRTF plugin is maintained for the Godot version in use.
- The Wwise column names (3D Spatialization, Playback Limit, Playback Priority, auxiliary
  sends): Audiokinetic's documentation could not be read when this was written.

Read the installed version's docs for these before writing numbers into the spec.
