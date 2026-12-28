# Load report format

Keep the latest report at `docs/load-report.json` and copy each measured round to
`docs/load-reports/<date>.json`, so the history shows what each fix changed. Check it with
`python scripts/check_load_report.py docs/load-report.json`. The example is
[load-report.json](load-report.json).

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | no | Game name, for people reading the file |
| `build` | string | no | Build version and date; one report = one build |
| `budgets` | object | yes | Targets every platform must meet (below) |
| `platforms` | list | yes | One object per measured device, at least one |

## `budgets`

| Key | Unit | Meaning |
|---|---|---|
| `time_to_menu_s` | seconds | Launch (double-click, tap or console start) to the main menu accepting input |
| `time_to_gameplay_s` | seconds | Pressing Continue or New Game to the player having control |
| `max_hitch_ms` | ms | Longest frame allowed during play; longer frames must be behind a loading screen |

All three are numbers > 0. The checker compares the median of each start type (cold and warm)
with the budget, so the budget applies to a cold start too.

## `platforms[]`

| Key | Type | Required | Meaning |
|---|---|---|---|
| `id` | string | yes | Unique name, for example `pc-min-spec`, `steam-deck`, `switch-handheld` |
| `storage` | string | yes | `nvme_ssd`, `sata_ssd`, `hdd`, `sd_card`, `emmc`, `external_usb`, `console_ssd`, `optical` or `network`: where the game was installed for these runs |
| `notes` | string | no | Hardware, OS, driver, how caches were cleared |
| `runs` | list | yes | Measured runs (below); at least 3 cold and 3 warm |
| `hitches` | list | yes | Hitches seen in play and loads (below); `[]` when none |

### `runs[]`

| Key | Type | Meaning |
|---|---|---|
| `start` | `"cold"` or `"warm"` | Cold: first launch after a reboot (operating-system file cache empty). Warm: launch again right after quitting |
| `shader_cache_cleared` | bool | Cold runs only: engine and driver shader or pipeline caches were deleted first. At least one cold run per platform must have `true` |
| `time_to_menu_s` | number > 0 | Seconds, measured as in `budgets` |
| `time_to_gameplay_s` | number > 0 | Seconds, measured as in `budgets` |

Three runs per start type is common practice: the median of three ignores one outlier. The
checker warns when the slowest run is more than 25 % above the median (common practice), which
usually means a background download, an antivirus scan or a cache that was not cleared.

### `hitches[]`

| Key | Type | Meaning |
|---|---|---|
| `at_s` | number ≥ 0 | Seconds from the start of the captured run |
| `ms` | number > 0 | Length of the long frame |
| `cause` | string | `io`, `decompression`, `shader`, `instantiation`, `gc`, `streaming`, `script` or `unknown` |
| `loading_screen` | bool | `true` when the hitch happens behind a loading or "preparing" screen; default `false` |
| `note` | string | Optional: where it happened and what the profiler showed |

A hitch longer than `max_hitch_ms` fails unless `loading_screen` is `true`. `unknown` is
accepted with a warning, so the report can be written before profiling, but fix nothing until the
cause is known.

Causes:

- `io`: waiting on the disk (file reads on the game thread, many small files).
- `decompression`: CPU time unpacking compressed data.
- `shader`: shader or pipeline (PSO) compilation on first use.
- `instantiation`: creating objects, scene trees, actors, components or physics bodies.
- `gc`: garbage collection or unloading unused assets.
- `streaming`: world cells, texture mips or meshes arriving during traversal.
- `script`: game code run at load (save parsing, level setup, AI init).
- `unknown`: not profiled yet.

## Frame capture (`--frames`)

Any file `performance-budgets`' `frame_stats.py` reads, because the checker uses that script's
reader: one frame time in ms per line, a CSV with a `frame_ms`, `FrameTime` or similar column
(`--column NAME` for others, such as PresentMon's), or JSON. Blank lines and lines starting with
`#` are skipped; NaN, infinity and negative values are bad input. The performance-budgets skill
must be installed next to this one.

```text
python scripts/check_load_report.py docs/load-report.json \
  --frames captures/pc-min-spec-route.csv --frames-platform pc-min-spec
```

Frames longer than `max_hitch_ms` are placed at the time they start in the capture. A listed
hitch whose `at_s` falls inside such a frame, or within 0.25 s of it, is that hitch. A long
frame with no listed hitch is a problem until it is classified and added; so is a long frame
the list understates (listed under `max_hitch_ms` and not behind a loading screen). Start the
capture at the same moment the run's `at_s` counts from.

## Exit codes

`0` pass, `1` problems found, `2` bad input (missing file, invalid JSON, no `budgets` object,
no `platforms` list, a platform without a string `id`, duplicate ids, a report over 50 MB,
unreadable frames, or
`--frames` without a valid `max_hitch_ms`). `--json` prints one object:
`{ok, summary, data, warnings, next}` with `data.problems` and per-platform medians.
