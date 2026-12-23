# Sources of open-world-streaming

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine documentation, "World Partition" (cell size 12,800 cm and loading range
  25,600 cm defaults, streaming sources, data layers, One File Per Actor):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/world-partition-in-unreal-engine
- Unreal Engine documentation, "Large World Coordinates".
- Unity manual, "Addressables" and `SceneManager.LoadSceneAsync` with `LoadSceneMode.Additive`.
- Godot documentation, "Background loading" and "Large world coordinates".
- IEEE 754 single precision: 24-bit significand (spacing 2^-10 m between 8,192 and 16,384 m).
- Last verified: 2026-12-19. `stream_plan.py` is tested on fixtures.
