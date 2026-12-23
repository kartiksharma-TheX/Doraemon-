---
name: adaptive-music
description: >
  Designs music that follows gameplay: horizontal re-sequencing of segments switched at beat or
  bar markers, randomised segment order for variety, vertical layering by intensity, stingers for
  events, and seamless loops cut on zero crossings with handled tails, planned in a cue sheet and
  checked per segment by a loop script. Use for dynamic or interactive music, combat music, "the
  loop is noticeable", music transitions or a music brief. Not for engine playback code and beat
  sync (use audio-design) or mixing levels (use audio-mix).
---

# Adaptive music

Delivers a music cue sheet (`music-cue-sheet.csv`) that maps game states to segments, layers,
transitions and stingers, and a set of segments that loop cleanly on whole bars. Composing and producing
the music is done by the user, a composer, a generation tool or `music-production`; this skill decides the structure the music needs and
checks the delivered files. Playback code is handed to `audio-design` and the engine skills.

## When to use

- Music must react to exploration, combat, danger, success or story moments.
- Loops are noticeable, transitions jump, or the same track tires players.
- Writing a music brief for a composer or a music generator.

**Not this skill:** engine playback, stem sync and beat-quantised code (`audio-design`,
`godot-audio`), mix levels and ducking (`audio-mix`), importing and compression
(`audio-to-engine`), composing and producing tracks (`music-production`), sound effects
(`audio-sfx`).

## Inputs

1. `game.yaml`: `genre`, `scope`, engine and audio middleware (FMOD, Wwise or engine-native).
2. The game states that should change the music (from the design document): exploration,
   tension, combat, boss, victory, defeat, menus.
3. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
   still open, plus two reference soundtracks.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What style of music? | Match the art style and genre (consistent) / Chiptune / Orchestral / Synth and electronic | *Always*, before step 1; ask for two reference soundtracks |
| Who makes the music? | Composed here with `music-production` (note data rendered with free instruments, no cost) / Free CC0 or CC-BY tracks (`free-assets`; credits for CC-BY) / A composer you hire (most polish, costs money) / A music generator through an API (key and budget at kickoff; check its licence) | *Always*, before step 5 |
| How should the music react to play? | Switch to a new piece on the beat when the situation changes, e.g. exploring → fighting / Add instruments as action grows, same piece / One piece per area with short stingers for events (simplest) | Before step 2 |
| How much variety? | Several pieces per situation in random order (players cannot predict it, more music to make) / One loop per situation (fastest, repeats sooner) | Before step 3 |

## Workflow

1. **Map states to music** in the cue sheet: one row per segment with state, technique, length in
   bars, tempo and meter, exit points, possible next segments and intensity layers.
2. **Pick the technique per state** from the react card's answer:
   - **horizontal re-sequencing** when the state changes the musical material (exploration →
     combat): segments switch at exit markers, on a beat or at the start of a bar;
   - **vertical layering** when intensity changes within a state (combat getting harder): stems of
     the same length play in sync, layers fade in and out;
   - **stingers** for one-off events (discovery, kill, level-up), played on the next beat over
     the current music;
   - **transition segments** (in/out pieces) when the change must feel composed rather than cut.
3. **Plan variety** per the variety card: several interchangeable segments per state with randomised
   order, so players cannot predict the music. Winifred Phillips' Spyder score used over thirty
   music segments per level, randomised.
4. **Set markers** at each segment's allowed exits: every beat for fast reactions, every bar for
   most cases, phrase ends for big changes.
5. **Write the brief** for whoever composes (the who-makes card): tempo, meter, key, segment lengths
   in bars, stems per layer, exits, tails, file format, using the cue sheet.
6. **Check every loopable segment**: `python scripts/check_loop.py segment.wav --bpm 90
   --beats-per-bar 4 [--tail-ms N]`. It checks the loop is a whole number of bars and that its
   edges sit on zero crossings with no jump at the seam.
7. **Handle tails**: reverb and release after the loop end either live in a separate tail file
   played on exit, or in the segment past the loop point (pass `--tail-ms`); the engine or
   middleware must loop at the marker, not at the file end.
8. **Hand off** playback to `audio-design` (stem sync, bar-quantised switches, intensity with
   hysteresis) and levels to `audio-mix`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| State change technique | Horizontal re-sequencing with exit markers on beats or bar starts | Phillips, GDC 2021 (via Game Developer) |
| Variety | Several segments per state in randomised order | Phillips: Spyder used over thirty segments per level |
| Intensity within a state | Vertical layering of synced stems | Common practice; detailed in Phillips' companion article series |
| Event accents | Stingers on the next beat | Common practice |
| Loop length | Whole bars at the segment's tempo | Common practice; checked by `check_loop.py` |
| Loop edges | Zero crossings; seam jump ≤ 0.02 of full scale | Common practice; script default |
| Intensity changes | Hysteresis (rise fast, fall slowly) so music does not flicker | Common practice (implementation in `audio-design`) |
| Delivery format | WAV for checks and masters; the engine format per `audio-to-engine` | ForjIA convention |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One loop per main state, cross-fade between them, loop check. |
| indie | Cue sheet; 2–3 segments per main state with random order; combat layers; stingers; all loops checked. |
| aa | Composer brief per area; middleware project (FMOD/Wwise) with transitions; music review in context. |
| aaa | Full interactive score: per-area segment libraries, layered stems, transition matrix, live recording sessions, automated loop checks on every delivery. |

## Review gate

- **Loop check** (always, for every looping segment and stem): `python scripts/check_loop.py
  FILE.wav --bpm BPM --beats-per-bar N [--tail-ms MS] [--json]`. Pass: exit 0; length within
  2 ms of a whole number of bars, edges near zero and no jump at the seam.
- **Cue sheet coverage** (indie and up): every game state in the design has a row in
  `music-cue-sheet.csv` with exits and next segments; review it with the user.
- **In-context listen** (indie and up): a capture switching between all states, reviewed by the
  user. Pass: no audible clicks, gaps or off-beat switches.

## Gotchas

- Loop length not a whole number of bars → the beat stumbles on every repeat → the script reports
  the bar error; re-export at the exact length.
- Loop cut off a zero crossing → click at the seam → cut on zero crossings or a short crossfade.
- Reverb tail cut at the loop point → dry jump on repeat → keep the tail after the loop marker or
  in a separate file.
- Switching music the moment the state changes → off-beat jumps → wait for the next marker.
- Layers exported at different lengths or start offsets → drift → export all stems from the same
  session with identical start and length.
- Intensity flips on every enemy → music flickers → hysteresis and minimum durations.
- One long track for the whole game → fatigue → several segments per state, randomised.
- "What music do you want?" asked openly → a non-expert stalls → ask the style card with
  concrete options and reference soundtracks, plus "Other".
- Mobile game with many simultaneous stems → memory and CPU → fewer layers; stream long files.

## Resources

- `assets/music-cue-sheet.csv`: cue sheet template with exploration, combat and a stinger.
- `scripts/check_loop.py`: run on every delivered loop and stem.
- `references/music-structure.md`: read when designing transitions, writing a composer brief,
  choosing middleware or segment counts per scope.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `endings` and `cinematics-and-camera`: music for finales and scenes.
