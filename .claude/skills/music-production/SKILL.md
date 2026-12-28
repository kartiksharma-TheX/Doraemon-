---
name: music-production
description: >
  Produces game music files with no window: songs composed as note data, written as MIDI and
  rendered with FluidSynth and a General MIDI SoundFont, or with built-in instruments
  (a stereo studio set and an 8-bit chip set) when nothing is installed, full tracks and stems, sample-accurate loops at the right tempo length, export formats
  and loudness for delivery, and a check script that catches clicks at the loop seam, render
  tails and drifting lengths. Use when the user asks for a soundtrack, a menu or level theme,
  "make a loop", stems or "the music clicks when it repeats". Not for designing how music reacts
  to gameplay (use adaptive-music) or the game's overall mix (use audio-mix).
---

# Music production

Deliver music as files the game can use directly: full tracks and stems rendered from song files
(note data as JSON, or LMMS projects) kept in the repository, loops whose length is an exact number of bars, no click
at the seam, consistent loudness, and the loop points written down for the engine.

## When to use

- Writing or arranging a menu theme, level music, combat or ambient tracks.
- Rendering stems for vertical layering, or segments for horizontal re-sequencing, that
  `adaptive-music` planned.
- Fixing loops that click, drift or have a gap; converting and delivering music files.

**Not this skill:** the interactive music design, cue sheet and transition rules
(`adaptive-music`), mixing the whole game (`audio-mix`), sound effects (`audio-sfx`), engine
import and streaming (`audio-to-engine`).

## Inputs

- The music brief or cue sheet from `adaptive-music` (cues, mood, tempo, length, layers,
  transitions). Without one, read `.forjia/decisions.json`, ask the open cards in Decision points
  plus one or two reference tracks, then decide the rest.
- `game.yaml`: `game.genre`, `game.art_style` (chiptune, orchestral, synth), `targets`.
- The style bible's Music section (`game-soul`): instruments, key and mode, tempo range and the
  motif every cue quotes, so the whole score sounds like one game.
- The source of each cue from `audio_route.py` (`audio-sourcing`): composed here, or an AI bed when
  the person agreed.
- FluidSynth and a SoundFont on the machine (`forjia env detect`, tool `fluidsynth`) for the
  best instruments; without them `midi_song.py` renders with its built-in instruments
  (`--synth builtin`), so music is never missing for lack of a tool.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What style of music? | Match the art style: chiptune for pixel art, orchestral or synth for others (consistent) / Chiptune (like *Shovel Knight*) / Orchestral / Synth and electronic | *Always*, before step 1, when the brief does not say; render a short sketch with `midi_song.py` to play with the card |
| What energy should this piece have? | Steady, mid tempo (fits exploration) / Calm and slow / Fast and driving (combat, chases) | Before step 1, for each cue the brief leaves open |
| How long before the music repeats? | Shorter loop (less to compose, repeats sooner) / longer loop (repeats less often, more composing) | Before step 1, when the brief gives no length |

## Workflow

1. **Fix tempo, metre and length per cue** before writing, from the style, energy and length cards:
   e.g. 120 BPM, 4/4, 16 bars = 32 s. Lengths in whole bars make loops and transitions land on the
   beat.
2. **Compose as a song file** (`music/src/<cue>.json`): tempo, metre, `bars`, and one track per
   instrument with General MIDI program and notes (beat, length, pitch, velocity); name tracks for
   their stem group (`drums` on channel 9, `bass`, `harmony`, `melody`, `fx`). Use only the
   bible's instruments, key and tempo range, and quote its motif in every cue; write the melody
   from the seed's mood (`game-soul`), not a stock progression. For richer synths, an LMMS
   project (`.mmp` XML the agent writes) rendered by LMMS's command line:
   [LMMS guide](references/lmms-guide.md).
3. **Loop-ready arrangement**: the last bar leads into the first; reverb and delay tails that
   should continue across the seam are written into the start of the loop (the "tail wrap").
4. **Render the full mix.** `python skills/music-production/scripts/midi_song.py
   music/src/level1.json --out music/src/level1.mid --render music/render/level1_loop.wav
   --soundfont SOUNDFONT.sf2` (every track ends on the loop end, from `bars`). Without
   `--soundfont` it looks for `FORJIA_SOUNDFONT` and the usual system paths; with no FluidSynth
   or SoundFont it renders with the built-in synthesiser and says so in `warnings`. LMMS projects:
   `lmms render music/src/level1.mmp -f wav -o music/render/level1_loop.wav -l -s 48000`.
   For chip music add `--sound chip`: pulse waves, a stepped triangle bass and noise drums; keep to
   three voices and drums, as the hardware had. For the built-in studio set choose each track's
   `instrument` (`pad`, `strings`, `epiano`, `synthbass`...), `pan`, `echo` and `reverb`, and the
   song's `room`; its tails already ring into the loop start, so step 3's tail wrap is done.
5. **Render stems** when layering: add `--stems music/render/level1_stems/` (one WAV per track,
   same length as the mix); LMMS: `lmms rendertracks ...` (the output folder must exist).
6. **Check every loop and stem.**
   `python skills/music-production/scripts/loop_check.py music/render/level1_loop.wav --bpm 120 --bars 16`.
   Fix seam jumps (crossfade end into start, cut on zero crossings) and length errors (song
   end marker on the bar line), then render again.
7. **Loudness for delivery.** `forjia audio normalize music/render/level1_loop.wav --target -18 --peak -1 --out music/level1_loop.wav --no-trim`
   (never trim loops: silence at the start is part of the timing). Stems are not normalised
   individually: apply one gain to all stems of a cue so their balance stays.
8. **Encode** for the engine: OGG Vorbis for music (`ffmpeg -i in.wav -c:a libvorbis -q:a 6 out.ogg`),
   then run `loop_check.py` again on the OGG (encoders can add padding).
9. **Write loop data** into the cue sheet: BPM, bars, beats per bar, loop length in samples
   (from `loop_check.py`), intro length if the loop starts after an intro. Hand off to
   `audio-to-engine` and `adaptive-music`; then `verify` by listening in the game.

## Defaults

| Item | Default | Source |
|---|---|---|
| Sample rate / depth for renders | 48 kHz, 16-bit WAV masters | common practice for games; LMMS `-s` accepts 44100–192000 |
| Delivery format | OGG Vorbis q6 (≈ 190 kbit/s) for music | common practice; Godot recommends Ogg Vorbis for music |
| Music level (per file) | −18 LUFS integrated, −1 dBTP before the game mix | common practice; the game's mix target is set in `audio-mix` |
| Loop length | Whole bars; ±2 ms of the tempo grid | `loop_check.py` |
| Cue length | Exploration 1–3 min loop; combat 1–2 min; menu 1–2 min | common practice |
| Stems | 3–5 per cue (drums, bass, harmony, melody, fx) | common practice; match `adaptive-music` layers |
| Tails | Wrapped into the loop start, not rendered after the end | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One looping track (or a CC0/licensed track); `loop_check.py` once. |
| indie | A cue per area plus menu and combat; LMMS projects in the repo; loops checked; stems for one or two layered cues. |
| aa | Full cue sheet, stems for every adaptive cue, stingers and transitions rendered per key, live instruments recorded where needed, music review in context. |
| aaa | Composer and orchestration pipeline, middleware integration (beat-synced transitions), per-platform encodes, licensing and publishing paperwork, music director review. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Seamless loop, right length | `loop_check.py FILE --bpm B --bars N` | exit 0 |
| Stems aligned | `loop_check.py` on each stem | same `samples` value for all stems of a cue |
| Delivery loudness | `forjia audio report music/*.ogg` | within ±1 LU of −18 LUFS per file (stems excepted) |
| Encoded file still seamless | `loop_check.py FILE.ogg ...` | exit 0 |
| In game | play the level past two loop repetitions | no click, gap or drift (user confirms) |

## Gotchas

- **Gap when the music repeats** → render tail of reverb or silence after the song end → render
  with `-l`; `loop_check.py` reports trailing silence.
- **Click at the loop point** → waveform jumps at the seam → crossfade or cut on zero
  crossings; seam jump over 0.05 of full scale fails the check.
- **Loop drifts against the beat** → song end not on a bar line, or tempo with long decimals →
  set the end marker on a bar; keep tempos whole numbers.
- **OGG loop has a tiny gap** → encoder or engine adds priming samples → check the OGG with
  `loop_check.py`; set the loop in the engine by samples; for Godot set Loop on import.
- **Stems drift apart** → rendered with different lengths or start offsets → render all stems
  with `rendertracks` in one run.
- **Trimming silence from a loop** breaks the timing → always `--no-trim` on music.
- **Open question "what music do you want?"** → a non-expert stalls → ask the style card with a
  short sketch and example games, plus "Other".
- **Renders differ between machines** → a different SoundFont or missing samples → name the
  SoundFont in the song's notes and keep project-relative samples in the repository.
- **The game has no music because FluidSynth or a SoundFont is missing** → the render stopped
  at exit 3 and the task was dropped → the default `--synth auto` falls back to the built-in
  synthesiser; install FluidSynth later and render again for richer instruments.
- **Each level's music sounds like a different game** → every cue picked its own instruments
  and style → one instrument list, key, tempo range and motif from the bible for every cue.
- **The music sounds like a MIDI demo** → default programs, flat velocities, quantised to the
  grid → vary velocity on accents, pick programs that fit the style, layer two programs for the
  lead, and add reverb in the mix (`audio-mix`).

## Resources

- `scripts/midi_song.py`: steps 2, 4 and 5; song JSON to MIDI, checks, FluidSynth or built-in
  render, and stems.
- `scripts/synth_voices.py`: the built-in instruments, used by `midi_song.py`; the names for a
  track's `instrument` are at its top.
- [LMMS guide](references/lmms-guide.md): read at steps 2–5 when using LMMS (project structure,
  editing `.mmp`, instruments, render commands, version differences).
- `scripts/loop_check.py`: seam, length against tempo, tail silence, clipping; reads WAV, and
  OGG/other formats through ffmpeg.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
