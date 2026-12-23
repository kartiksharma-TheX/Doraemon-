---
name: audio-sfx
description: >
  Produces game sound effects and ambience with no window and nothing installed: retro presets, a
  layered sound kit (chip, retro, designed and realistic finishes), its own library of real CC0
  recordings with the echo of each place, and supplied recordings cleaned with ffmpeg and sox, trimming, normalisation, variations and a naming scheme. Use when the user asks for
  sounds, "a jump sound", footsteps, explosions, rain, UI clicks, or "the sounds are too loud or
  repetitive". Not for mixing levels in the game (use audio-mix) or music (use
  music-production).
---

# Sound effects

Deliver every sound in the audio list as clean, trimmed, consistently loud files with enough
variations to avoid repetition, named so the engine and the team can find them, and measured
by script before import.

## When to use

- Creating or sourcing jump, hit, footstep, pickup, UI, weapon, ambience one-shots and loops.
- Cleaning and batch-processing recorded or downloaded sounds.
- Making variations so repeated sounds do not feel mechanical.
- Fixing sounds that are too loud, too quiet, clipped, delayed or repetitive.

**Not this skill:** in-game mixing, buses, ducking and loudness of the whole game (`audio-mix`),
music (`music-production`, `adaptive-music`), engine import settings (`audio-to-engine`), what
sound an action should make (`audio-design` upstream, `game-feel`).

## Inputs

- `game.yaml`: `game.art_style` and genre (retro, realistic, stylised), `targets`, `engine.name`.
- The audio list from the asset plan: event, description, one-shot or loop, 2D or 3D, count.
  If it is missing, derive it from the game's actions and say so.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that the
  style and the log do not answer.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should the game sound like? | Match the art style: retro synth for pixel and arcade, recorded sounds for realistic (consistent) / Retro arcade synth bleeps / Realistic recorded sounds / Soft, designed sounds | *Always*, before step 1; play two or three quick `sfx_synth.py` or library samples with the card |
| How should pickups and menus sound? | Chunky arcade coin / Soft chime / Very quiet clicks | Before step 1, when UI or pickup sounds are on the list; play a sample of each |
| Where do the sounds come from? | Free CC0 libraries and synthesis (no cost) / Recordings you give me at the start (unique, takes your time) / Paid sound libraries (wide choice, costs money) | Before step 1 |
| How much variety for repeated sounds? | 4–8 footsteps per surface, 3–5 hits (natural, no machine-gun repeats) / 1–2 each (fastest, fine for a jam) | Before step 3 |

## Workflow

1. **Pick the source per sound**: ask the sound-character, pickups and source cards. The sound
   world and the order of sources come from `audio_route.py` (`audio-sourcing`), recorded in
   `docs/audio-direction.md`; details in [sources and tools](references/sources-and-tools.md):
   - chip: `python skills/audio-sfx/scripts/sfx_synth.py PRESET --out audio/source/<category>`;
   - retro, designed, and anything a recording does not give: the sound kit. `python
     skills/audio-sfx/scripts/sfx_kit.py list`, copy the nearest recipe with `recipe NAME --out
     art-source/audio/sfx/<thing>.json`, change its layers to the game's own sound with [the kit
     spec](references/sfx-kit-spec.md), then `build <spec> --out audio/source/<category>
     --finish <finish> --variations 4`. Every area also gets its ambience loop from here;
   - realistic, at every scope: never tones or noise made by the game's code. `sfx_kit.py list`
     names the recipes made from recordings (steps, doors, breath, metal, creatures, water, places,
     frights) and `list --takes` the takes your own specs can use. Build with `--finish realistic
     --dry`, make the echo of each place once with `sfx_room.py make`, and play both with
     `audio-to-engine`'s placed sound. What the library lacks (guns, vehicles, crowds, birds) comes
     from CC0 libraries (`free-assets`; the CC0 clips of ESC-50 need no key) or supplied recordings: a spec takes any file as its `take`.
   Record source and
   licence in the asset plan.
2. **Collect raw files** in `audio/source/<category>/` (never edited in place).
3. **Process in batch** (variation count from its card).
   `python skills/audio-sfx/scripts/sfx_batch.py audio/source/footsteps/*.wav --out audio/sfx/footsteps --variations 4 --format wav`
   trims silence, peak-normalises to −1 dBFS, writes `<stem>_01..04` with ±150 cent pitch and
   up to −2 dB volume changes (seeded). Kit sounds are already trimmed, normalised and varied: skip this step for them.
   For longer sounds (ambiences over ~3 s) use
   `forjia audio normalize IN --target -18 --peak -1 --out OUT` instead.
4. **Fine edits** when a sound needs more than batch processing (fade, EQ, noise reduction,
   layering): sox or ffmpeg recipes in the reference.
5. **Loops** (engines, wind, hum): cut at zero crossings, crossfade the seam, check with
   `python skills/music-production/scripts/loop_check.py FILE.wav` (seam jump), keep the
   loop length a whole number of cycles.
6. **Name and place** per [naming](assets/naming.md): `sfx_<category>_<thing>_<action>_<nn>.wav`.
7. **Measure.** `forjia asset check audio/sfx --strict` (rate, channels, peak, duration) and
   `forjia audio report audio/sfx/**/*.wav` for loudness; fix outliers.
8. **Hand off** to `audio-to-engine` (import settings, random containers) and `audio-mix`
   (levels in game); then `verify` in the running game.

## Defaults

| Item | Default | Source |
|---|---|---|
| Working format | WAV 48 kHz 16-bit; OGG Vorbis q5 only as delivery when the engine wants it | `forjia audio normalize` writes 48 kHz; Unreal recommends 16-bit imports |
| Channels | Mono for anything placed in the world (3D); stereo for UI, music, wide ambiences | engines spatialise mono sources |
| One-shot peak | −1 dBFS after trimming | common practice; leaves headroom for codecs |
| Longer sounds | −18 LUFS integrated, −1 dBTP | common practice for asset-level consistency; per-category working levels (dialogue included) and game mix targets live in `audio-mix` |
| Silence | Trim leading silence completely (latency); trailing silence below −60 dB removed | `sfx_batch.py` |
| Variations | Footsteps 4–8 per surface; impacts and hits 3–5; UI 1–2 | common practice |
| Random pitch | ±100–200 cents per play or baked in variations | common practice |
| Length | UI 50–300 ms; impacts 0.2–1 s; one-shots rarely over 3 s | common practice |
| Naming | `sfx_<category>_<thing>_<action>_<nn>` lower case, two-digit index | `assets/naming.md` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | `sfx_synth.py` and `sfx_kit.py` plus CC0; one file per event; peak-normalise in one batch. |
| indie | Audio list, variations for repeated events, naming scheme, measured with `forjia audio report`. |
| aa | Recorded and designed sounds, layered (attack/body/tail), per-surface footstep sets, middleware or engine random containers, loudness per category documented. |
| aaa | Sound libraries with metadata, field recordings, Foley sessions, per-platform formats, automated batch processing in CI, sound designer review of every category in context. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Files valid | `forjia asset check audio/sfx --strict` | exit 0 (rate, channels, no clipping) |
| Consistent level | `forjia audio report FILES` | category outliers within ±3 dB of the category median |
| Batch processed | `sfx_batch.py` envelope | `ok: true`, file list complete |
| Loops seamless | `loop_check.py FILE` (from `music-production`) | exit 0 |
| In context | play the game (or `forjia engine run`) and listen at the mix | the user confirms each key sound reads clearly |
| Licence | asset plan | source and licence recorded for every sound |

## Gotchas

- **Sound plays late** → leading silence in the file → trim (`sfx_batch.py` does it).
- **Click at the start or end** → cut not at a zero crossing → 5–10 ms fades (`afade` in ffmpeg,
  `fade` in sox).
- **Machine-gun effect** on repeated sounds → one file, no variation → variations plus random
  pitch in the engine.
- **3D sound does not pan or fade with distance** → stereo file → mono for 3D (`audio-to-engine`).
- **Loud and quiet sounds mixed randomly** → no normalisation → batch-normalise per category,
  then set relative levels in `audio-mix`.
- **LUFS of a 100 ms click is meaningless** → integrated loudness gates on 400 ms blocks →
  peak-normalise short sounds.
- **Pitch-shifted variation sounds chipmunky** → shift too large → keep within ±200 cents;
  use different source takes for bigger differences.
- **`recorded: false` in a realistic build** → no ffmpeg, or no recording for that recipe → install
  ffmpeg (`forjia setup`), or find a CC0 take; synthesis does not pass for real.
- **Real recordings that do not sound like one place** → each keeps the room it was recorded in, or
  has none → build `--dry` and give all of them the same `sfx_room.py` echo.
- **The kit's sound is recognisable from another game** → an unchanged recipe → change its
  materials, sizes and one signature layer to the bible's sound world.
- **Open question "how should it sound?"** → a non-expert stalls → ask a card with concrete
  options and a quick sample, plus "Other".
- **An audio editor is opened and the run stalls** → it needs a window and a person → every
  edit in the reference is a sox or ffmpeg command.

## Resources

- [sources and tools](references/sources-and-tools.md): read at steps 1 and 4 (synthesis, CC0
  libraries, sox and ffmpeg recipes, noise reduction, layering).
- [naming](assets/naming.md): naming scheme and folder layout; copy into the project.
- `scripts/sfx_batch.py`: trim, peak-normalise, variations, format; `--dry-run`.
- `scripts/sfx_kit.py`: almost any effect or ambience loop from layers (`list`, `recipe`,
  `build`), with `sfx_dsp.py` and `sfx_takes.py` beside it; `--finish`, `--dry`, `--size`,
  `--distance`, `--space`, `--seed`.
- `scripts/sfx_room.py`: the echo of a room of a given size and surface, as one WAV (`list`, `make`).
- [kit spec](references/sfx-kit-spec.md): read before writing or changing a kit spec.
- `scripts/sfx_synth.py`: seeded sfxr-style presets to WAV; `--list`, `--variations`, `--seed`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `spatial-audio`: how placed sounds behave in 3D space.
- `voice-and-dialogue-audio`: recorded and synthetic voice lines.
- `asset-conventions`: project-wide naming.
