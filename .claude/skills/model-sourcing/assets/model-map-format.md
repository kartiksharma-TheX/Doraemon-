# Model map format

`docs/model-map.json` lists every model the player must see as a real model. Written by the
`model-map` task, updated by every art task, checked by `check_model_map.py`.

```json
{"models": [
   {"id": "player", "role": "player", "model": "characters/player/player.glb",
    "source": "generated",
    "tool": "make_model.py humanoid --height 1.55 --head 1.5 --top hood --seed 3",
    "tried": ["cc0: no CC0 character fits the bible's hooded fisherfolk",
              "blender: not installed and allowed.install_tools is false"]},
   {"id": "gull", "role": "creature", "model": "characters/gull/gull.glb",
    "source": "blender", "script": "art-source/gull/build_gull.py"},
   {"id": "lantern", "role": "object", "model": "props/lantern/lantern.glb",
    "source": "cc0", "url": "https://polyhaven.com/a/<id>", "licence": "CC0-1.0"},
   {"id": "crate", "role": "object", "source": "primitive", "placeholder": true,
    "tried": ["cc0: not searched yet (prototype)", "blender: generator not written yet"]}],
 "allowed_primitives": [
   {"path": "levels/level-01/walls.tscn",
    "reason": "the bible's architecture rule: plain whitewashed blocks"}]}
```

| Field | Needed | Meaning |
|---|---|---|
| `id` | always | Unique, the asset list's name. |
| `role` | always | `player` (at least one), `character`, `creature` or `object`. |
| `source` | always | `cc0`, `blender`, `generated`, `original` or `primitive`, in the order they are tried. |
| `model` | not for `primitive` | `.glb` or `.gltf` path from the engine project root. |
| `url`, `licence` | `cc0` | Where it came from; a licence other than CC0 also needs `author`. |
| `script` | `blender` | The generator script that rebuilds it. |
| `tool` | `generated`, `original` | The command or tool that made it. |
| `tried` | `generated`, `primitive` | One line per earlier source: why it was not used. |
| `placeholder` | `primitive` | Must be `true`; `--final` refuses every primitive. |
| `animated` | optional | Default `true` for player, characters and creatures: a rig and clips are required. `false` only for one that never moves (a statue). |
| `allowed_primitives` | optional | Files that may build engine primitives on purpose, each with the bible rule as `reason`. A line in code can also carry `forjia:allow-primitive <reason>`. |

Folders never scanned by `scenes`: `tests/`, `scenes/test/`, `addons/`, `node_modules/`,
`art-source/`, engine caches and build output. Add more with `--exclude`.
