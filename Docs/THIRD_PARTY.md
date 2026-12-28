# Third-party notes

No third-party code runs in the game. Real-world sounds are CC0 recordings, listed in `CREDITS_ASSETS.csv`; music and invented sounds are our own (`Docs/SOUND.md`). `.claude/skills` holds agent instructions under their own licences (`.claude/licences`) and is not part of the game. Unity packages are fetched by the Package Manager under Unity's own licences.

| Project | Licence | Plan |
|---|---|---|
| EffekseerForUnity | MIT | Milestone 2, authored effects |
| MTree | MIT | Not needed; trees are grown in code |
| HdrpCustomSky | Unlicense | Reference only |
| Unity-Horror-AI-Manager | MIT | Reference only; `TallymanBrain` already covers this |
| Material Maker, gltfpack | MIT | Desktop tools, not installed in the project |
| eSpeak NG | GPL-3.0 | Desktop tool that speaks the stand-in telephone voice. Only its recordings are in the game, no code |
| Terrain3D, godot_voxel, ozz-animation, The Forge | - | Not used; built for other engines |

Every downloaded asset needs a row in `CREDITS_ASSETS.csv` before it is committed. If it has no licence file, it is not used.
