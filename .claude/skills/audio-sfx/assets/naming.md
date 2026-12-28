# Sound naming and folders

Pattern: `<type>_<category>_<thing>_<action>[_<variant>]_<nn>.<ext>`, lower case, ASCII,
underscores, two-digit index starting at 01.

| Part | Values | Example |
|---|---|---|
| type | `sfx`, `amb` (ambience), `ui`, `vo` (voice), `mus` (music, see music-production) | `sfx` |
| category | `player`, `enemy`, `weapon`, `env`, `item`, `vehicle` | `player` |
| thing | the source object | `boots` |
| action | what happens | `step` |
| variant | surface, size or material | `grass` |
| nn | variation index | `03` |

Examples:

```text
sfx_player_boots_step_grass_01.wav ... _06.wav
sfx_weapon_pistol_fire_01.wav ... _04.wav
sfx_item_coin_pickup_01.wav
ui_menu_button_click_01.wav
amb_env_forest_day_loop_01.ogg
```

Folders:

```text
audio/
  source/      raw downloads and recordings, never edited in place (Git LFS)
  sfx/<category>/   processed one-shots
  amb/         ambience loops
  ui/
  music/       see music-production
```

Loops end in `_loop` before the index. Keep the asset plan's event name (`player_step`) and the
file prefix the same so engine-side containers can be filled by pattern.
