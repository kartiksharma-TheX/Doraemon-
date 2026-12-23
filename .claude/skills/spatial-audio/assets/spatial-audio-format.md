# Spatial audio spec format

Copy [spatial-audio.json](spatial-audio.json) to `docs/spatial-audio.json` in the game project,
edit it, and run `python scripts/check_spatial_audio.py docs/spatial-audio.json`. One JSON
object, UTF-8 (a byte-order mark is accepted). Distances are in the engine's world units
(metres in Godot, Unity and O3DE; centimetres in Unreal: write the number you will type).

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | no | working title, for the reader |
| `mode` | string | no | `3d` or `2d` game, for the reader |
| `camera_view` | string | no | `first_person`, `third_person`, `top_down`, `side`; `third_person` with a camera listener warns |
| `output` | object | no | `default` (`speakers` or `headphones`), `hrtf_option`, `mono_option` (booleans); no mono option with gameplay-critical sounds warns |
| `listener` | object | yes | `placement`: `camera`, `character` or `between` (position at the character, rotation from the camera); `notes` |
| `doppler` | object | no | `enabled` (boolean), `factor` (0–5, 1 is physical), `categories` (ids, for the reader) |
| `occlusion` | object | yes | see below |
| `reverb` | object | yes | `mode` (`per_area` default, `global`, `none`) and `zones`; write `{"mode": "none"}` for no reverb |
| `voices` | object | yes | `max_voices` (whole number ≥ 1, the real voices mixed at once), `max_virtual` (for the reader) |
| `categories` | list | yes | the sound categories below, ids unique |
| `notes` | string | no | middleware, licence tier and date checked, `unit_size` choices; ignored |

## Occlusion

| Key | Type | Meaning |
|---|---|---|
| `mode` | string | `none`, `simple` (one ray, muffle), `raycast` (several rays or obstruction), `middleware` (FMOD, Wwise or Steam Audio does it) |
| `low_pass_hz` | number | cutoff when fully occluded, 20–20000 |
| `volume_db` | number | volume change when fully occluded, −96 to 0 |
| `obstruction_low_pass_hz`, `obstruction_volume_db` | number | the same for partial blocking; both checked when either is present |
| `update_hz` | number | ray checks per second, 0.1–120 |
| `fade_seconds` | number | for the reader: how fast the filter moves |

## Reverb zone

| Key | Type | Meaning |
|---|---|---|
| `id` | string, unique | the area's name |
| `default` | boolean | exactly one zone is the fallback used outside every other zone |
| `preset` | string | the engine preset or bus name, for the reader |
| `fade_seconds` | number ≥ 0 | crossfade time when the listener enters or leaves |

## Category

| Key | Type | Meaning |
|---|---|---|
| `id` | string, unique | `player_footsteps`, `weapons`, `ambience_beds`... |
| `space` | string | `3d` (placed in the world) or `2d` (no position: UI, music, beds) |
| `curve` | string | 3D only: `logarithmic`, `inverse`, `inverse_square`, `linear`, `natural`, `custom` |
| `min_distance` | number > 0 | 3D only: full volume inside this distance |
| `max_distance` | number > min | 3D only: silent or no further fade beyond it (engine-dependent) |
| `mono_source` | boolean | 3D only: must be `true` |
| `max_voices` | whole number ≥ 1 | at most this many of the category at once, ≤ the global limit |
| `priority` | number | importance when voices run out; write it on the engine's scale and keep one direction in the file |
| `steal` | string | `oldest`, `farthest`, `quietest`, `lowest_priority`, `prevent_new`; missing warns |
| `gameplay_critical` | boolean | the player must hear it to play well (enemy steps, a timer, a warning) |
| `visual_indicator` | string | what the screen shows instead (needed when critical, or the next key) |
| `accessibility_fallback` | string | subtitles, captions, haptics or another non-audio channel |
| `notes` | string | free text, ignored |

## Rules the checker applies

- Every category has `space` `2d` or `3d`.
- 3D categories: both distances > 0, `min_distance` < `max_distance`, a known `curve`,
  `mono_source: true`.
- `listener.placement` is one of the three values.
- Reverb declared; unless its mode is `none`: at least one zone, unique ids, exactly one `default: true`,
  `fade_seconds` ≥ 0.
- Occlusion declared; when not `none`, cutoff 20–20000 Hz and volume −96 to 0 dB.
- Global `voices.max_voices`; every category has `max_voices` ≤ the global limit and a
  numeric `priority`; a known `steal` rule when given.
- Every `gameplay_critical` category has `visual_indicator` or `accessibility_fallback`.
- `doppler.factor` 0–5 when given; required when `doppler.enabled` is true.

Warnings (do not fail): a camera listener in a third-person game, no `steal` rule, category
limits that add up past the global limit, gameplay-critical sounds without a mono option.

Exit codes: 0 pass, 1 problems, 2 bad input (not JSON, not an object, no categories, a
category without a string id, duplicate ids, a section that is not an object, nesting too deep).
