# Music structure

Contents: transition types · transition matrix · composer brief · middleware or engine ·
segment counts by scope · loop export checklist

## Transition types

| Type | How | Feels | Use |
|---|---|---|---|
| Cut on marker | Stop the current segment at the next exit marker, start the next | Direct, rhythmic | Fast state changes (combat start) |
| Crossfade on marker | Fade out and in over a beat or a bar | Smooth | Exploration ↔ tension |
| Transition segment | A short composed bridge between states | Composed, overt | Entering a boss, victory |
| Hidden transition | Segments built so any order sounds continuous | Seamless | Long exploration (Phillips contrasts overt and hidden transitions) |
| Stinger overlay | One-shot on the next beat over the current music | Accent | Events |
| Layer fade | Fade stems in or out | Gradual | Intensity within a state |

## Transition matrix

Write one row per source state and one column per destination: the cell names the transition
type, the exit timing (beat, bar, phrase) and the transition segment if any. Every cell must be
filled or marked "not possible".

## Composer brief

- Game, state list and mood per state.
- Tempo, meter and key per state (shared keys or related keys between states make switching
  easier; common practice).
- Segment lengths in bars, number of variations per state.
- Stems per layer (for example: base, percussion, melody, tension), all the same length and start.
- Exit markers: which beats or bars are allowed exits.
- Tails: in-file after the loop point, or separate tail files.
- Delivery: WAV, sample rate and bit depth of the project, naming per `asset-conventions`.

## Middleware or engine

| Need | Choice |
|---|---|
| A few loops and crossfades | Engine-native audio (see `audio-design` for Godot and Unity) |
| Segments with markers, transitions, layers, randomisation | FMOD Studio or Wwise when the engine integration exists; otherwise engine-native interactive streams where available |
| AAA interactive score | Middleware with a dedicated music designer |

Confirm features against the engine version with the engine skill before promising them.

## Segment counts by scope (common practice)

| Scope | Segments per main state | Layers |
|---|---|---|
| jam | 1 | 0–2 |
| indie | 2–3 | 2–4 for combat |
| aa | 4–10 | 3–6 |
| aaa | 10 or more per area (Spyder: over thirty per level) | As needed |

## Loop export checklist

- [ ] Exported from the same session at exact bar length (tempo × bars).
- [ ] Edges on zero crossings or with a few-millisecond fade.
- [ ] Tails handled (after loop marker or separate file).
- [ ] All stems same length and start.
- [ ] `check_loop.py` passes on every file.
