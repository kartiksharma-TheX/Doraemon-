---
name: audio-to-engine
description: >
  Imports sounds and music into Godot, Unity, Unreal or O3DE with the right settings per sound:
  WAV for short effects and OGG for music where it matters, decompressed, compressed-in-memory
  or streamed loading, mono for 3D sources, loop flags and loop points, sample rate and bit
  depth checks, all planned by a script from the files themselves, plus an audio map that bot
  logs prove: music in every game state, a sound for every event. Use when the user asks to
  "add the sounds to the game", "music loops with a gap", "3D sound doesn't pan", or audio
  memory and loading hitches. Not for creating sounds (use audio-sfx) or the mix (use
  audio-mix).
---

# Audio to engine

Deliver every audio file imported with settings that match how it plays: short effects ready
instantly, music streamed, 3D sounds in mono, loops seamless, and a plan file that records
the setting chosen for each file. The audio map (`docs/audio-map.json`) says which music plays
in each game state and which sound each event makes, and bot logs prove the player hears them.

## When to use

- Bringing processed sounds (`audio-sfx`) and music (`music-production`) into the engine.
- 3D sounds that do not pan or fade, music with gaps at the loop, hitches when a sound first
  plays, audio memory too high.
- Choosing formats and load settings for a new platform.

**Not this skill:** making or editing sounds (`audio-sfx`), composing (`music-production`),
adaptive music logic (`adaptive-music`), bus layout, ducking and loudness (`audio-mix`), engine
audio scripting (engine skills).

## Inputs

- `game.yaml`: `engine.name`, `targets` (mobile and web are memory- and CPU-sensitive).
- The audio folders and naming from `audio-sfx` (`sfx_`, `amb_`, `ui_`, `vo_`, `mus_` prefixes)
  and the cue sheet (loop points, BPM) from `music-production` / `adaptive-music`.
- Decide formats and settings from Defaults; never ask about them.
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Will you listen to the 3D sounds in the game yourself? | Yes, now (recommended: only ears can judge direction and distance) / later: the report marks panning unchecked | *Always*, at step 5 |
| On phones and web, less memory or cleanest sound for effects? | The defaults per class (recommended: balanced) / compress more: less memory, slight noise on short sounds / compress less: cleanest sound, more memory | At step 3 when `targets` includes mobile or web |
| Should repeated sounds like footsteps and hits vary each time? | Yes, a random pick with a slight pitch change (recommended: less repetitive) / no, the same sound every time (a retro feel) | At step 6 |

## Workflow

1. **Plan.** `python skills/audio-to-engine/scripts/audio_import_plan.py audio/ --engine godot --json > .forjia/audio-plan.json`.
   Fix every problem first (stereo 3D files → mono, wrong rate, 24-bit for Unreal, MP3 loops),
   usually by rerunning `sfx_batch.py` or `ffmpeg -ac 1`, then plan again until exit 0.
2. **Import.** `forjia engine asset.import --file audio/sfx/... --dest <engine audio folder>`
   per folder or file.
3. **Apply settings** from the plan per class (short, medium, long); for mobile or web targets ask
   the sound-memory card. Engine specifics:
   [engine settings](references/engine-settings.md). Prefer engine-side defaults/presets
   (Unity Presets, Unreal Sound Classes, Godot `.import` defaults) over per-file clicks.
4. **Loops.** Music and ambience loops: loop flag on; set the loop start when an intro precedes
   the loop (Godot `loop_offset` seconds; Unity: loop in code with `AudioSource.time`/scheduled
   playback; Unreal: Looping on the Sound Wave or Sound Cue). Use the sample counts from
   `loop_check.py`.
5. **3D sources.** Mono files on 3D players/emitters with an attenuation (distance) curve; 2D
   for UI and music. Check the panning by running the game (`forjia engine run`); ask the
   listen card.
   In three.js copy [sound-scene.js](assets/threejs/sound-scene.js) (Web Audio only) into the
   game: it places each sound for headphones, never repeats a take twice running, crossfades beds,
   ducks them, pauses, and gives everything the echo of one place. It wants the dry sounds
   and the room of `audio-sfx` (`sfx_kit.py --dry`, `sfx_room.py make`): the manifest is in the file's
   header. Call `listen` every frame.
6. **Variation containers.** Ask the variation card. Footsteps, impacts: engine random containers (Godot
   AudioStreamRandomizer, Unity a script picking clips with random pitch, Unreal Sound Cue with
   Random and Modulator nodes or MetaSounds).
7. **Check.** `forjia engine logs --since 10m` (no import warnings), `forjia engine run` with a
   test scene that plays each category; hand loudness to `audio-mix` (`forjia review loudness`).
8. **Prove it is heard.** Keep `docs/audio-map.json` ([example](assets/audio-map.json)): every
   game state (title, each level, ending) with its music or a reasoned silence, every event with
   its sound. `python skills/audio-to-engine/scripts/check_audio_map.py plan docs/audio-map.json
   --bible docs/style-bible.md --levels docs/levels/progression.json`, then `files`, then `play`
   on bot logs whose harness writes `state` and `audio` events (format in the script's help):
   every state visited starts its cue within 3 s and never goes quiet for long, and every
   event's sound plays. The game's `audio` events say what it meant to play; `forjia play run`
   also measures what really came out (`audio_out` in `result.json`, from the bridge, never
   from the game), and release-checklist's `delivery_gate.py` needs 8 s of sound in a row there:
   a running AudioContext or one beep per event is not music. Music belongs to every screen,
   not only to play: the map has a state with music for each title, main menu, game over and
   results screen of `docs/menu-flow.json` (a pause may keep a reasoned silence; one that leaves the level's music playing has
   `"music": "keep"`; one state may
   cover several screens with `"screens": [...]`), and the gate needs each music state to sound
   for at least half of the time the bot spent on it, over at least 3 s. When the person asked for
   no music or no sound effects (`content.music` or `content.sfx` `false` in the brief, or in
   guided mode `music: false` and `left_out_asked` in `game.yaml`), every state gives its
   `silence`, or `events` is empty, and the checks accept it.

## Defaults

| Class | Godot | Unity | Unreal | Source |
|---|---|---|---|---|
| Short one-shots (< 2 s) | WAV, Quite OK Audio (default) or IMA ADPCM | Decompress On Load; ADPCM (noisy, frequent) or PCM | 16-bit WAV; Retain On Load for frequent sounds | engine docs |
| Medium (2–10 s) | Ogg Vorbis | Compressed In Memory, Vorbis | Prime On Load or inherited | engine docs; class limits are common practice |
| Long (music, beds, dialogue > 10 s) | Ogg Vorbis, Loop + Loop Offset | Streaming, Vorbis, Load In Background | Load On Demand | engine docs |
| 3D sources | Mono (Force > Mono on import, or mono file) | Force To Mono | Mono file + attenuation asset | engine docs |
| Sample rate | 48 kHz (44.1 kHz accepted) | Preserve | Any; 48 kHz project standard | common practice |
| Bit depth | 16-bit | 16-bit | 16-bit (24-bit not dithered on import) | Unreal import docs |
| Music format | Ogg Vorbis (WAV for short effects) | WAV source, Vorbis on import | WAV source | Godot import docs |

Godot's own size comparison for one second of audio: WAV 16-bit 44 kHz mono 88 KB, IMA ADPCM
mono 22 KB, Ogg Vorbis 128 kbit/s stereo 16 KB. Unity: decompressing Vorbis on load uses about
ten times the memory of keeping it compressed (ADPCM about 3.5 times); streaming clips cost
about 200 KB each even when idle.

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine defaults; mono for 3D; music as OGG with loop on. |
| indie | Plan script clean; load type per class; random containers for repeated sounds; loops checked in game. |
| aa | Import presets per category; per-platform overrides (mobile); audio memory budget tracked; middleware (FMOD/Wwise) if adaptive music needs it. |
| aaa | Middleware banks and streaming budgets per platform, localisation of dialogue assets, automated import validation in CI, audio profiling on target hardware. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Files ready for import | `audio_import_plan.py audio/ --engine ENGINE` | exit 0 |
| Imported cleanly | `forjia engine logs --since 10m` | no audio import errors or warnings |
| Map complete | `check_audio_map.py plan docs/audio-map.json --bible docs/style-bible.md` | exit 0: title, play and ending states; music on each; instruments from the bible |
| Files present | `check_audio_map.py files docs/audio-map.json` | exit 0: every file exists, is audio, music lasts and is not silent |
| Plays in game | `check_audio_map.py play docs/audio-map.json <bot logs>` | exit 0: every state's music and every event's sound heard |
| Loops seamless in engine | play past two repetitions | no gap or click |
| Mix | `forjia review loudness CAPTURE.wav` (from `audio-mix`) | within the platform target |

## Gotchas

- **3D sound does not pan or fade** → stereo file → mono (the plan flags it).
- **Gap at the music loop** → MP3 encoder padding, or a render tail → OGG/WAV, `loop_check.py`.
- **First play hitches** → long file decompressed on load, or not preloaded → stream long
  files, preload short frequent ones.
- **Audio memory huge on mobile** → everything Decompress On Load → Compressed In Memory for
  medium sounds, Streaming for music.
- **Dozens of compressed sounds at once stutter on mobile/web** → Vorbis decoding cost → ADPCM
  or QOA (Godot) for frequent short effects.
- **Loop point off in Godot** → `loop_offset` is in seconds, WAV loop points in samples →
  convert with the rate from the plan.
- **Unreal 24-bit import sounds harsh** → not dithered → 16-bit WAV.
- **`finished` signal never fires** (Godot) → the stream loops → do not wait for it on loops.
- **The game ships silent in a state** (no music on the title, a level with only effects) → a
  cue was never assigned or never started → every state in the audio map; `check_audio_map.py
  play` on a full run from title to ending.
- **A web game that beeps** → sounds written with oscillators in the code → play files;
  `check_sound_sources.py` (`audio-sourcing`) refuses it in a realistic game.
- **No sound at all in the browser** → the `AudioContext` stays suspended until a user gesture →
  resume it on the first input; the bot's first action is a real input event.

## Resources

- [engine settings](references/engine-settings.md): read at steps 3–6; per-engine import fields,
  loop points, random containers.
- `assets/audio-import-settings.json`: settings per engine and class (read by the script).
- `scripts/audio_import_plan.py`: probe, classify, recommend and flag; `--engine`, `--spatial-prefixes`.
- `scripts/check_audio_map.py`: `plan`, `files`, `play`; the audio map and the bot proof (step 8).
- `assets/threejs/sound-scene.js`: placed sound, beds and one shared echo for a web game (step 5).
- [audio map example](assets/audio-map.json): the format of step 8.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `loading-and-streaming`: load times and hitches that audio load types affect.
- `spatial-audio`: 3D emitter settings after import.
- `voice-and-dialogue-audio`: voice files, subtitle cues and lip sync data.
- Engine skills: audio nodes/components and scripting.
