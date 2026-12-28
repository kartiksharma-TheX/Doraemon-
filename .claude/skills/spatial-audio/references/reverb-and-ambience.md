# Reverb zones, room acoustics and layered ambience

Contents: choosing a reverb model; zones per area; transitions; the default zone; sends and
buses; engine notes; ambience layers; 2D vs 3D ambience; placing emitters; random one-shots;
tests.

## Choosing a reverb model

| Model | What the player hears | Cost | Fits |
|---|---|---|---|
| Per area (zones) | each room sounds like itself: cave echoes, tent is dry | a zone per space, a few buses | most 3D games |
| One global | one space for the whole game | one bus | single-setting games, 2D games |
| None | dry; only sounds' own baked tails | zero | jam, arcade, UI-heavy games |
| Simulated (geometry) | reflections from the actual walls | high, baking or runtime rays | AA/AAA, VR |

Simulated reverb comes from Steam Audio (reflections, baked or real-time), Wwise Reflect and
Spatial Audio rooms, or similar; treat it as middleware work.

## Zones per area

- One zone per acoustic space, not per level section: "outdoors", "wooden interior", "stone
  hall", "cave", "small room", "corridor", "water".
- Name zones by the space, so artists know which to drop in.
- Keep the zone list short (common practice: 4–8 presets cover most games); more zones mean
  more buses and more transitions to tune.
- Store zones in the spec with unique ids and one `default: true`.

## Transitions

- Crossfade between zones over 0.5–1.5 s (common practice): a hard switch at a doorway is
  audible as a click in the tail.
- Overlap zones at doorways rather than leaving a gap; a gap drops to the default zone for a
  moment.
- Nested zones (a closet inside a hall) need a priority rule: Unreal Audio Volume `Priority`
  (higher wins), Unity Reverb Zones blend by distance, Godot areas by `priority` on the area
  node; check how the installed engine resolves overlaps.
- Sources and listener can be in different rooms. Simple model: the listener's zone colours
  everything. Better: each source sends to its own room's reverb (Wwise rooms, Godot area per
  player via `area_mask`).

## The default zone

- Outside every zone, sounds must still go somewhere predictable: the default (often
  "outdoors" or the game's most common space).
- Without a default, engines fall back to no reverb, which makes indoor-to-outdoor transitions
  sound like walking into a vacuum.
- The checker fails a spec with no default or with two defaults.

## Sends and buses

- Use reverb as a send (parallel), not an insert on each category; dry level stays under the
  mix's control (`audio-mix` owns bus levels).
- Exclude UI, music and 2D beds from reverb sends.
- Dialogue gets less reverb than effects for intelligibility (common practice).
- Long reverb tails on many sources at once smear the mix; cap reverb send on the loudest
  categories (gunfire indoors) and rely on a dedicated tail layer.

## Engine notes

- **Godot:** an `Area3D` with `reverb_bus_enabled`, `reverb_bus_name` (a bus with a Reverb
  effect), `reverb_bus_amount` and `reverb_bus_uniformity` (0–1). Since 4.7 the player's
  `area_mask` defaults to 0: tick the area's layer on each player. Godot 2D uses `Area2D` with
  `audio_bus_override` for whole re-routes.
- **Unity:** `Audio Reverb Zone` sphere with `Min Distance` (full effect inside) and
  `Max Distance` (no effect outside, blends between) and a `Reverb Preset`. Per-source
  `Reverb Zone Mix` sets the send. Mixer reverb effects on groups are an alternative with
  snapshots for transitions.
- **Unreal:** Audio Volume with `Reverb Effect`, reverb `Volume` (default 0.5), `Fade Time`,
  `Priority`; submix effects for more control; Audio Gameplay Volumes for newer projects.
- **O3DE:** Audio Environment and Audio Area Environment components map to middleware
  environments (Wwise auxiliary buses).
- **CRYENGINE:** area-based reverb and ambience blending through audio entities and the ATL;
  check names in the installed version.

## Ambience layers

Build ambience from three layers, each in its own category:

| Layer | Space | Content | Voices |
|---|---|---|---|
| Bed | 2D (or 3D with wide spread / quad) | constant loop: wind, room tone, distant city | 1–3, crossfaded per area |
| Spot emitters | 3D | placed loops: a fire, a fridge, a waterfall, a radio | 4–12 near the listener |
| Random one-shots | 3D, random position around the listener | birds, creaks, distant dogs, drips | 2–4, with min and max interval |

- Beds set the place, spots set the geometry, one-shots stop the loop from being noticed.
- Crossfade beds when the reverb zone changes; tie the bed to the same zone ids.
- Beds loop seamlessly (`audio-sfx` prepares loops; `audio-to-engine` sets loop points).
- Start loops at a random offset so two identical emitters do not phase.

## 2D vs 3D ambience

- 2D bed: stable, cheap, never pans when the camera turns. Use for wide, sourceless sound
  (wind, room tone).
- 3D bed (quad or ambisonic, or several mono emitters around the area): turns with the camera,
  more immersive, more voices. Use for VR and first-person exploration games.
- Mixed approach (common practice): 2D bed at low level plus 3D spots for anything with a
  visible source.
- A visible source (a fire) is always 3D; the player looks for it.

## Placing emitters

- Place spot emitters on the visible source, not in the middle of the room.
- Use shapes for long sources (a river, a road): several emitters along a spline, or the
  engine's shape attenuation (Unreal Box/Capsule, O3DE Multi-Position Audio), so the sound
  does not jump from one point.
- Stop or virtualise emitters beyond max distance; a forest of looping emitters costs voices
  even when silent; give ambience spots a low priority and a tight voice limit.

## Random one-shots

- Spawn around the listener at 10–40 m in a random direction (common practice), above the
  ground for birds.
- Use a min and max interval, not a fixed timer, and never repeat the same file twice in a row.
- Tie the pool to the zone: cave drips only in caves.
- Keep them quiet; one-shots that draw attention distract from gameplay cues.

## Tests

- Walk from the default zone through every zone and back: no click, no gap, fade within the
  spec's `fade_seconds`.
- Stand in a doorway between two zones: no flicker.
- Listen for 2 minutes in one place: no noticeable loop, no identical one-shot twice in a row.
- Check the voice count while standing in the densest area (see the skill's voice check).
