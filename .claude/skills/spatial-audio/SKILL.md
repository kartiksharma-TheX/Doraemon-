---
name: spatial-audio
description: >
  Makes sound behave in the game's space: where the listener sits, distance curves and min and
  max distance per sound category, panning and spread, HRTF for headphones, Doppler, occlusion
  through walls, reverb zones per area, layered ambience, voice limits and stealing, sound that
  matters for stealth, 2D stereo pan, and mono and visual-cue hooks, written as a spec a script
  checks. Use for 3D sound, "can't tell where enemies are", echo in rooms, muffled walls or too
  many sounds. Not for making sounds (use audio-sfx), bus levels (use audio-mix) or voice lines
  (use voice-and-dialogue-audio).
---

# Spatial audio

Make every sound sit in the world: it comes from the right direction, fades with distance,
muffles behind walls, rings in the room it is in, and gives way to more important sounds when
too many play. Deliver a spatial audio spec (`docs/spatial-audio.json`) that a script checks,
the settings applied in the project's engine or middleware, an in-engine listening pass, and a
measured peak voice count.

## When to use

- A 3D game needs its emitters, listener, attenuation, reverb and occlusion set up.
- "I can't tell where enemies are", "sounds don't fade", "everything is equally loud", "the cave
  has no echo", "walls don't block sound", "sounds cut out in big fights".
- A stealth or horror game where hearing is a mechanic.
- A 2D game needs stereo pan by screen position.
- Choosing between engine audio, FMOD, Wwise and Steam Audio for spatial features.

**Not this skill:** creating or cleaning sound files (`audio-sfx`); importing them, mono
conversion and loop points (`audio-to-engine`); bus levels, ducking and loudness (`audio-mix`);
music systems (`adaptive-music`); dialogue recording, barks and lip sync
(`voice-and-dialogue-audio`); subtitles and the full accessibility checklist (`accessibility`).

## Inputs

- `game.yaml`: `engine`, `scope`, `genre`, `targets` (headphone-heavy platforms such as
  handhelds and VR), camera view.
- The sound list from the asset plan or `audio-sfx`: each sound's category and 2D or 3D.
- Level layout from `level-design`: rooms, outdoor areas, doors, where enemies patrol.
- `.forjia/decisions.json`: read first; ask only the cards below not recorded there.
- Decide yourself and say what you chose: curve type per category, ray count and update rate,
  bus names, priority numbers, steal rules, engine property values.

## Decision points

Decision cards (`decision-cards`). When it is cheap, attach a 10–20 s listening clip per option (an
in-engine recording of the same corridor with each setting) so the person hears the difference.

One-shot or phased run: ask none; take the option the brief or pillars imply, else the recommended
one, and record it with `"auto": true`. A reviewer agent or a bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Do players need to hear enemies to play well? | yes: key sounds are loud, clear and always shown on screen too (direction markers, captions) / partly: helpful but never required / no: sound is atmosphere only | *Always*, at step 2 |
| How should walls change sound? | simple muffling: sounds behind a wall get duller and quieter (cheap, clear) / full occlusion: partial blocking by pillars and doorways too (stealth, shooters; more tuning) / none: walls do nothing (jam, open outdoor games) | *Always* for 3D games, at step 4 |
| How should rooms sound? | reverb per area: caves echo, tents are dry, smooth change at doors / one reverb for the whole game / none: dry and punchy | at step 5 |
| Should 3D sound be tuned for headphones? | speakers first, with a "Headphones 3D audio" option (works everywhere) / headphones first, HRTF on by default (VR, horror, handhelds; can sound odd on speakers) / no HRTF, plain panning (smallest effort) | at step 3, for 3D games |
| Which tool should run the 3D sound? | the engine's own audio (free, enough for most games) / Steam Audio on top (free, open source; realistic walls and echoes, more setup) / FMOD (sound designer friendly; licence terms apply) / Wwise (deepest control; licence terms apply) | *Always* at `aa`/`aaa` scope, at step 4; otherwise at step 4 or 5 when the walls or rooms answer needs more than the engine offers |

## Workflow

1. **List categories.** From the sound list, group sounds into 6–12 categories (player
   footsteps, enemy footsteps, weapons, voices, ambience beds, ambience spots, UI, music...).
   Mark each `2d` or `3d`. UI, music and wide beds are 2D; anything with a visible source is 3D.
2. **Mark gameplay-critical sounds.** Ask the hearing card. Flag each critical category and
   name its visual indicator or fallback; hand the indicator's look to `ui-hud-design` and the
   mono toggle to `accessibility`, which owns both requirements (XAG 105, GAG intermediate).
3. **Place the listener.** First person: camera. Third person and top-down: `between`
   (position at the character's head, rotation from the camera). Ask the headphones card.
   Read [attenuation and occlusion](references/attenuation-and-occlusion.md).
4. **Set distances and occlusion.** Per 3D category: curve, `min_distance`, `max_distance`,
   mono source. Ask the walls card (and the tool card when it applies) and set low-pass and
   volume values. Add Doppler only for fast movers. Define stealth hearing ranges to match what
   the player hears.
5. **Plan rooms and ambience.** Ask the rooms card (and the tool card if still open). List reverb zones with one default and a
   fade time; build ambience as bed, spot emitters and random one-shots per zone with
   [reverb and ambience](references/reverb-and-ambience.md).
6. **Set voice limits.** Global real-voice limit for the weakest target; per-category limit,
   priority and steal rule from [voices and middleware](references/voices-and-middleware.md).
7. **Write the spec.** Copy [the example](assets/spatial-audio.json) to
   `docs/spatial-audio.json`; the format is in [the format guide](assets/spatial-audio-format.md).
8. **Run the checker**: `python scripts/check_spatial_audio.py docs/spatial-audio.json`. Fix
   every problem; read every warning.
9. **Apply in the engine** with [engine mapping](references/engine-mapping.md): players or
   sources per category, attenuation assets or properties, listener node, reverb areas, ray
   occlusion code, concurrency or polyphony limits. Imports and mono files come from
   `audio-to-engine`.
10. **Listen in the engine.** Build a test scene with one source per category, a wall and two
    reverb zones. `forjia engine run --scene <test scene> --seconds 60`, then play it yourself
    or ask the person to (in a one-shot run, the reviewer judges the recordings): circle,
    walk-away, wall and turn tests from the attenuation
    reference. `forjia engine capture` records images only, so record sound with the engine's
    movie or recording tool, or an OS recorder.
11. **Count voices.** Add a debug counter (or use the engine profiler) that logs peak real
    voices per category; run the busiest scene: `forjia engine run --scene <busiest>
    --seconds 60` and `forjia engine logs`. Compare with the spec.
12. **Hand off the mix.** Pass categories and buses to `audio-mix` for levels and ducking.

## Defaults

| Item | Default | Source |
|---|---|---|
| 3D source channels | mono | engines spatialise mono (`audio-to-engine`) |
| Listener | camera (first person); `between` (third person, top-down) | common practice |
| Curve | logarithmic or inverse for most; linear where a range must end exactly | common practice; Unity Logarithmic ignores Max Distance (Unity manual) |
| Footsteps min/max | 1 m / 10–15 m | common practice |
| Gunfire min/max | 3–5 m / 80–300 m plus a distant layer | common practice |
| Occlusion | cutoff 1000–2500 Hz, −6 to −12 dB, 0.1–0.3 s fade | common practice |
| Obstruction | cutoff 3000–6000 Hz, −2 to −4 dB | common practice |
| Ray updates | 5–20 per second per audible source | common practice |
| Reverb crossfade | 0.5–1.5 s | common practice |
| Doppler | factor 1, fast movers only | Unity manual (1 = audible for fast objects) |
| Global real voices | 32 mobile/web, 48–64 indie PC/console | common practice; measure |
| Godot `AudioStreamPlayer3D` | `unit_size` 10, `max_distance` 0 (no limit), `max_polyphony` 1 | Godot class reference |
| Unity source priority | 0 most important, 256 least, default 128 | Unity manual |
| Mono option | offered whenever sound carries direction | XAG 105; GAG intermediate |
| Critical sounds | never by sound alone | GAG basic |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine audio; listener on camera or character; 3–6 categories; one global reverb or none; occlusion none; a polyphony cap on spammy sounds; checker passes. |
| indie | Per-area reverb with a default zone; one-ray muffling; layered ambience; per-category voice limits; mono option and visual indicators for critical sounds; listening pass. |
| aa | Multi-ray occlusion and obstruction; HRTF option; stealth hearing tuned with AI; middleware or Steam Audio considered; voice counts profiled per level. |
| aaa | Middleware rooms and portals or Steam Audio propagation; per-platform voice budgets; automated voice-count runs in CI; spatial audio QA pass per level. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Spec is complete | `python scripts/check_spatial_audio.py docs/spatial-audio.json --json` | exit 0; every critical category has an indicator |
| Direction and distance | recording of the circle, walk-away and turn tests per 3D category | smooth pan, no level jump, silent where the spec says; the person confirms |
| Walls and rooms | recording of the wall test and a walk through every reverb zone | muffle eases in and out; no click or gap at doors |
| Voice budget | `forjia engine logs` from a 60 s run of the busiest scene with the voice counter | peak real voices ≤ global limit; no category above its limit |
| Accessibility hooks | `forjia engine capture` with each critical sound playing; mono option toggled in a recording | indicator visible in each PNG; mono plays both sides |

## Gotchas

- **A 3D sound does not pan** → stereo file → mono source (`audio-to-engine`).
- **Third-person footsteps quieter than enemies** → listener on a camera far behind →
  `between` placement.
- **3D sound silent in Godot** → no current camera or listener, or `unit_size` too small for
  the world scale → make a listener current; raise `unit_size`.
- **Reverb area does nothing in Godot 4.7+** → player `area_mask` is 0 → tick the area's layer.
- **Sound never fades out in Unity** → Logarithmic rolloff ignores Max Distance → Linear or
  Custom.
- **Binaural setting does nothing in Unreal** → no spatialization plugin selected → pick one in
  the platform audio settings.
- **Muffle flickers at wall edges** → raw ray result every frame → interpolate, update at
  5–20 Hz, add rays.
- **Glass or bushes block sound** → rays hit every collider → dedicated audio trace channel.
- **Footsteps warble** → Doppler on everything → fast movers only.
- **Pitch spike after a teleport** → velocity jump → reset Doppler velocity.
- **Silence in an unmarked corridor** → no default reverb zone → mark one default.
- **Dialogue cut by gunfire** → no priority or steal rule → dialogue highest, `prevent_new`.
- **Stolen sounds click** → hard stop → short release fade.
- **Enemies hear the player through walls the player cannot hear through** → AI and audio
  rules differ → one rule for both.
- **Deaf player cannot play the stealth level** → critical cue by sound alone → visual
  indicator and mono option.
- **Licence surprise late in production** → middleware terms not checked → record tier and date
  in the spec notes.

## Resources

- [Attenuation and occlusion](references/attenuation-and-occlusion.md): read at steps 3–4 and
  10 for listener placement, curves, ranges per category, HRTF, Doppler, occlusion, stealth
  propagation, 2D pan and the listening tests.
- [Reverb and ambience](references/reverb-and-ambience.md): read at step 5 for zone design,
  transitions, the default zone, ambience layers and 2D vs 3D beds.
- [Voices and middleware](references/voices-and-middleware.md): read at step 6, step 11 and
  for the tool card: limits, priority, stealing, virtualisation, counting voices, FMOD, Wwise,
  Steam Audio, Resonance Audio and licences.
- [Engine mapping](references/engine-mapping.md): read at step 9 for Godot, Unity, Unreal,
  O3DE and CRYENGINE names and defaults.
- [Example spec](assets/spatial-audio.json) and [format guide](assets/spatial-audio-format.md):
  copy and fill at step 7.
- `scripts/check_spatial_audio.py`: run at step 8 and after every change. `--help`, `--json`;
  exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `audio-design` (upstream): engine-neutral buses, sliders and FMOD/Wwise mixing patterns.
- `godot-audio` (upstream): Godot player nodes, buses and `AudioServer` code.
