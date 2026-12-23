# Sound kit spec

Contents: commands · a spec · layers · recordings · the echo of a place · shared fields · whole-sound fields · materials · spaces ·
finishes · making a recipe the game's own · checks.

`sfx_kit.py` builds a sound from layers, the way a designed effect is made: an attack, a body and
a tail, each from a source that behaves like the real thing. Nothing is downloaded; recordings are
read with ffmpeg.

## Commands

```bash
python scripts/sfx_kit.py list
python scripts/sfx_kit.py recipe door_wood --out art-source/audio/sfx/vault_door.json
python scripts/sfx_kit.py build art-source/audio/sfx/vault_door.json --out audio/sfx/env \
    --name sfx_env_vault_door_open --variations 4 --finish realistic --size 1.8 --space cave
```

One spec gives a whole family: `--size` for a light or heavy version, `--distance` for near and
far, `--space` for each place, `--variations` for repeats.

## A spec

```json
{"space": "room", "space_mix": 0.2, "drive": 0.2,
 "layers": [
  {"type": "strike", "material": "hollow", "size": 1.4, "hardness": 0.5, "gain": 1},
  {"type": "noise", "color": "pink", "band": [200, 3000], "env": [0, 0.01, 0.12], "gain": 0.6},
  {"type": "grains", "rate": 120, "grain_ms": [4, 25], "band": [500, 4500],
   "env": [0.01, 0.1, 0.6], "gain": 0.5, "at": 0.03, "thin_out": true}]}
```

## Layers

| Type | Sounds like | Fields (required in bold) |
|---|---|---|
| `strike` | one object hit once | **`material`**, `size` (1 is hand-sized), `hardness` 0 to 1 (rubber to steel contact), `damp` 0 to 0.99 (held or blocked) |
| `noise` | air, friction, water, blasts | **`band`** [low, high] Hz, `band_end` (the band glides there), `color` white, pink or brown, `q` (above 1.2 whistles), **`env`** |
| `tone` | electronics, engines, magic, low thumps | **`freq`** [start, end] Hz, `wave` sine, triangle, saw or square, `voices` and `detune`, `vibrato` [depth, Hz], `fm` [ratio, index], **`env`** |
| `grains` | gravel, leaves, rain drops, sparks, debris | **`rate`** per second, `grain_ms` [short, long], **`band`**, `thin_out` (most come early), **`env`** |
| `bubbles` | water drops, liquid, slime | **`rate`**, **`band`**, **`env`** |
| `recording` | the real thing | **`take`** (a library name or an audio file), and the fields under Recordings |
| `pulses` | engines, creaks, rattles | **`freq`** [start, end] firings per second, `rough` 0 to 1, **`band`**, **`env`** |

`env` is [attack, hold, decay] in seconds; the decay falls to -60 dB. A `strike` rings by its
material instead. In a loop, `env` is ignored.

## Recordings

`list --takes` shows the library (`assets/recordings/`, all CC0, credits in its `index.json`): steps
by surface, cloth, blows, breath, screams, creatures, doors, metal, wood, glass, stone, water, rain,
wind, rooms, and low drums and cymbals for frights. The `realistic` finish uses a recipe made from
them wherever there is one (`recorded: true` in the output); `recipe NAME --recorded` copies it.
`--synthetic` turns them off.

```json
{"layers": [
  {"type": "recording", "take": "slam_metal", "pitch": -5, "gain": 1},
  {"type": "recording", "take": "metal_sheet", "pitch": -9, "band": [40, 900], "at": 0.04, "gain": 0.5},
  {"type": "recording", "take": "rubble", "band": [900, 9000], "at": 0.12, "gain": 0.2}]}
```

| Field | Meaning |
|---|---|
| `take` | a library name (one of its files is picked, never the same twice running) or a path to your own file |
| `pitch` | semitones, by playing slower or faster: -5 is a bigger, heavier thing |
| `vary` | semitones each variation may differ (0.6 when absent) |
| `part` | [start, end] seconds of the file |
| `reverse` | plays backwards: a swell before a fright |
| `band`, `band_end`, `env` | as in the other layers; without `env` the recording keeps its own shape |
| `per_minute` | in a loop, scatters the take that many times a minute instead of repeating it |

A designed realistic sound is two to four takes: the thing itself, a lower one for weight, a small
bright one for detail. One take alone is stock; three pitched and filtered ones are the game's own.

## The echo of a place

Recordings from ten sources become one place when they share one echo. Build them with `--dry`, then
`python scripts/sfx_room.py make --box 3.4 3.1 32 --surface plaster --out audio/room.wav` computes
the echo of a corridor of that size in metres (`list` shows places and surfaces). Play every placed
sound dry, falling with distance, and send it to the echo at a constant level, with the `gain` the
command prints: near things are clear and far things are washed, as in a real corridor.
`audio-to-engine` has that player for three.js; other engines load the WAV in a convolution reverb.

## Shared fields

`at` (start in seconds), `gain` (layers are brought to one level first, so 1 is as loud as any
other 1), `swell` [depth 0 to 1, seconds] for gusts and waves, `tremolo` [depth, Hz].

## Whole-sound fields

`length` in seconds (required for a loop), `loop`, `stereo` (wide ambiences only), `space` and
`space_mix` 0 to 1, `drive` 0 to 1 (saturation: denser and louder), `about`, `group`.

## Materials

wood, hollow (boxes, barrels, floors), stone, metal, sheet (doors, grates, shields), blade, glass,
ceramic, coin, bell, plastic, flesh, earth.

## Spaces

room, hall, corridor, street, cave, outdoors. For a sound that plays in many places, build it dry
(`space_mix` 0) and let the engine's reverb zones place it (`spatial-audio`).

## Finishes

| Finish | What it does | For |
|---|---|---|
| `chip` | 12 kHz, 16 levels, dry, mono, shorter | small pixel art, 8-bit and 16-bit consoles |
| `retro` | 22 kHz, 256 levels, half the room, mono | 16-bit, early 3D |
| `designed` | full band, slightly saturated, less air | cartoon, low poly, toon, illustrated |
| `realistic` | recordings where they exist, the computed echo of the place, stereo ambiences | realistic, noir, stylised realism |

`audio_route.py` (`audio-sourcing`) names the finish for the game's look. Use one finish for the
whole game.

## Making a recipe the game's own

An unchanged recipe is a stock sound. Change what the style bible's Sound section names: the
material and size of the objects, one signature layer that several effects share (for example a
small bell under every pickup), the space, the lengths.

## Checks

Measure with `forjia audio report`; for a loop, `seam_jump` in the output must be about 1 or less
and `loop_check.py` must pass. Compare variations side by side, then hear the sound in the game:
no script judges whether it is good.
