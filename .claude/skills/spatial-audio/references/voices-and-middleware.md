# Voice management and middleware

Contents: what a voice is; global limits; per-category limits; priority; stealing rules;
virtualisation; engine settings; counting voices; choosing middleware; FMOD Studio; Wwise;
Steam Audio; Resonance Audio; licences.

## What a voice is

A voice is one sound playing (or tracked) at once. Real voices are mixed and cost CPU; virtual
voices are tracked (position, time) but silent and nearly free. When more sounds want to play
than the limit allows, the engine steals or virtualises by priority.

## Global limits

- Set one global real-voice limit for the target platform. Starting values, common practice:
  32 for mobile and web, 48–64 for PC and console indie games, 64–128 for AA/AAA with
  middleware. Measure; do not copy.
- Keep the virtual limit well above the number of sounds the game can start (Unity warns when
  it is exceeded).
- Leave headroom: the global limit is reached in the busiest fight, not on average.

## Per-category limits

| Category | Starting limit (common practice) | Why |
|---|---|---|
| Player footsteps | 2–4 | one foot at a time, overlap on landing |
| Enemy footsteps | 4–8 | the nearest few tell the story |
| Weapons | 8–16 | fights need density, but 30 guns sound like noise |
| Impacts, debris | 6–12 | many triggers per explosion |
| Voices, barks | 2–4 | more than a few is unintelligible |
| Ambience spots | 4–12 | only the nearest matter |
| UI | 2–4 | clicks never stack |
| Music | 2 | crossfade needs two |

- Per-category limits can add up to more than the global limit; they rarely peak together.
  The checker warns but passes.
- Limit per source too where the engine allows (Unreal concurrency `Limit to Owner`), so one
  machine gun does not take every weapon voice.

## Priority

- Every category gets a priority; dialogue, gameplay-critical cues and music highest, ambience
  and debris lowest.
- Unity: 0 is most important, 256 least, default 128. Unreal and Wwise: check the scale in
  the installed version and keep one direction in the spec.
- Distance should lower effective priority for most categories (Unreal priority attenuation,
  Wwise has a distance priority offset; check its name); never for dialogue or
  gameplay-critical cues.

## Stealing rules

| Rule | Behaviour | Use |
|---|---|---|
| `oldest` | stop the longest-playing | footsteps, UI |
| `farthest` | stop the most distant | weapons, enemies |
| `quietest` | stop the lowest volume | ambience, debris |
| `lowest_priority` | stop the least important | mixed categories |
| `prevent_new` | ignore the new one | dialogue, music, beds |

Unreal's concurrency `Resolution Rule` options: Prevent New, Stop Oldest, Stop Farthest Then
Prevent New, Stop Farthest Then Oldest, Stop Lowest Priority, Stop Quietest, Stop Lowest
Priority Then Prevent New. Unreal adds `Voice Steal Release Time` to fade a stolen voice
instead of cutting it.

- A stolen voice must fade (10–50 ms, common practice), not cut, or it clicks.
- Loops that get stolen must restart when they become audible again; that is virtualisation.

## Virtualisation

- Loops and long sounds beyond max distance or below a level go virtual, keep their position
  and time, and resume when they come back.
- One-shots shorter than about a second are simply not started when out of range (common
  practice).
- Godot has no voice virtualisation in the core class reference; `max_distance` > 0 lets the
  engine skip mixing far players ("saves CPU resources"), and `max_polyphony` (default 1) is
  per player. Count category voices in game code.
- Unity: `Max Real Voices` picks the loudest voices each frame; the rest are virtual.

## Counting voices

- Godot: count playing players per category in a script and print the peak to the log.
- Unity: the Profiler's Audio module shows playing and virtual voices.
- Unreal: audio debug console commands and Audio Insights; check the installed version.
- FMOD Studio and Wwise: the profilers show voices per bus and event.
- Run the busiest scene for 60 s and record the peak. Pass: peak real voices ≤ global limit
  and no category above its limit.

## Choosing middleware

| Option | Gives | Costs | Fits |
|---|---|---|---|
| Engine audio | attenuation, panning, basic reverb, in every engine | your code for occlusion, ambience, voices | jam, indie, most 2D |
| FMOD Studio | event-based tool, sound designer works in its app, spatializer, profiler | licence terms, integration | indie to AAA, Unity, Unreal, Godot (community) |
| Wwise | rooms and portals, reflections, deep voice management, profiler | licence terms, learning curve | AA/AAA; O3DE's provided audio engine |
| Steam Audio | HRTF, occlusion, transmission, reflections, pathing (propagation) | setup, baking for reflections | any scope needing physical sound, VR |

Steam Audio sits on top of the engine audio or on top of FMOD/Wwise; it is not a mixer.

## FMOD Studio

- Integrations exist for Unity and Unreal from Firelight; Godot has a community GDExtension
  (MIT licence, utopia-rise).
- Spatial features: event 3D panner, distance attenuation per event, built-in or plugin
  spatializers, snapshots for reverb zones.
- Licence: FMOD offers a free licence for small projects under conditions on budget or
  revenue. The licensing page could not be read when this was written; read
  https://www.fmod.com/licensing before choosing and quote no figure without it.

## Wwise

- Integrations for Unity and Unreal from Audiokinetic; O3DE provides the `AudioEngineWwise`
  gem (SDK installed separately; the docs mention Wwise LTX as an option); CRYENGINE supports
  it through the ATL.
- Spatial features: attenuation sharesets, rooms and portals, reflections, obstruction and
  occlusion curves fed by game rays, playback limits and priorities.
- Licence: Audiokinetic's blog describes a free Indie licence for games under a production
  budget threshold (250,000 USD on the page read in December 2026, page undated); project
  registration is required. Read https://www.audiokinetic.com/en/pricing/ before choosing.

## Steam Audio

- Open source under Apache-2.0 since February 2024; the repository README lists version 4.8.1.
- Integrations listed by Valve: Unity, Unreal Engine, FMOD Studio, Wwise, and a C API. Godot is
  not listed; community bindings exist (one well-known one is archived).
- Features: HRTF binaural rendering, occlusion and transmission through scene geometry,
  reflections (real-time or baked), real-time sound propagation (pathing).
- Some prebuilt binaries bundle proprietary libraries; a fully open build excludes them (noted
  by the Godot binding's README).

## Resonance Audio

- Google open-sourced it in 2018 under Apache-2.0. Every repository in the `resonance-audio`
  GitHub organisation is now a public archive (read-only); the last core update was 2022.
- Fine to study; do not start new projects on it. Prefer Steam Audio or the middleware's own
  spatializer.

## Licences

- Never quote a price or threshold without the vendor page and its date.
- Record the chosen middleware, its licence tier and the date checked in `docs/spatial-audio.json`
  `notes` and in the decision log, because terms change.
- Engine audio and Steam Audio have no per-title fee; FMOD and Wwise may.
