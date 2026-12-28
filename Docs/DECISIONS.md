# Decisions

## Owner-confirmed concept and IP boundary
Drive 24 is the current story, name, copyright, and fan-safety lock. The game is an original offline horror story: Ren enters a dead copy of Hanamori through the Wish Door, Tobi follows one second late, and the Tallyman counts wishes. The cast and display names are Ren, Tobi, The Tallyman, Mio, Dogo, Ritsu, Kairo, Yume-mochi, and Wish Door. No existing-franchise names, likenesses, art, dialogue, logos, interiors, props, or theme are used. Internal code and save identifiers are compatibility only and do not define the public premise. Drive 21 and Drive 18 supply compatible detail; Drive 23 supplies difficulty and fear systems without changing story delivery.

## Engine
Unity 6000.3.31f1 with HDRP and URP 17.3.0. Unity 6.7 LTS came out on 9 December 2026, only two weeks ago, so 6.3 LTS is the safer base for now.

## PC is HDRP, Android is URP
HDRP does not support Android, so the project has both pipelines installed and points at one of them at a time. Changing the build target, or using **Nightpost > Build PC (HDRP)** or **Build Android (URP)**, does the switch.

| | PC | Android |
|---|---|---|
| Pipeline asset | `Settings/HDRP.asset` | `Settings/URP.asset`, Forward+ renderer |
| Materials | `Art/Materials/HDRP` | `Art/Materials/URP`, same names |
| Sky, fog, light, post | `Scripts/Hdrp`, `Shaders/HdNightSky.shader` | `Scripts/Urp`, `Shaders/NightSky.shader` |
| Resolution | Full | 70 to 100% of the tier's scale, by frame time |
| Graphics API | DirectX | Vulkan, then OpenGL ES 3.1 |

Everything else is shared. `Resources/Materials.asset` lists only the current platform's materials, so neither build carries the other's. A build stops if the pipeline and platform do not match.

Forward+ is used on Android because plain Forward allows eight lights on one object, and the terrain is one object with a whole street of lamps on it.

Android tiers, tuned Medium first because the test phone has 4 GB: Low has render scale 0.7, 20 m shadows and 4 lamps. Medium has 0.75, 28 m, 6 lamps and 2x MSAA. High has 0.9, 45 m, 12 lamps and 2x MSAA. Phones with 4 GB start on Medium. Lamp shadows: none on Low and Medium, one lamp on High, because each one costs six shadow passes. The render scale also falls by itself when frames are late. These are starting values: no phone has measured them yet.

## Data tables
Names, districts and events are ScriptableObjects in `Resources/Data`. `GameData` in Core holds the rows and fills in names, and `TownPlan` and `StoryCatalogue` read from it, so the rules did not change. Ids such as `M04` and `D01` are keys used by code and saves, and must stay stable unless a migration is provided. Character and place display names remain data-table driven.

## Cloud builds
- GitHub Actions with `game-ci/unity-builder@v6`, which signs in with the Unity email and password. Version 4 needs a licence file, and free accounts can no longer make one that works on a build server.
- The APK is IL2CPP ARM64. The PC build uses Mono, because Unity can only make IL2CPP builds for Windows on Windows.
- The two builds run one after the other, because there is one Unity seat. If Unity refuses the licence, the second build is skipped so the account is not locked out.
- Each APK is signed with a new debug key, so an older one has to be uninstalled first. A fixed key is needed before release.
- The builds are then started: the APK on an Android 16 emulator, the PC version on a Windows server. Each plays past the title and takes pictures. A pass means it started. Someone still has to look at the pictures.
- The emulator must be Android 16 with `-gpu swangle_indirect`. The Android 14 one stops Unity at random, and the plain OpenGL mode cannot run URP's main shader.
- `ProjectSettings.asset` is kept in the repository, because the Input System has to be on before Unity first compiles.
- To test an earlier build again without using Unity, run the workflow by hand with `read_run` set to its run id and `relaunch` ticked.

## World
- The world is built from code at runtime. The scene list in the brief (one scene per area) becomes six streamed chunks. They can move to Addressables later.
- The NavMesh covers 180 m around the player and rebuilds as they move. One bake for the whole map would be too heavy for phones.
- The terrain is not drawn instanced. In that mode its slopes come from a picture that stays black for a terrain made while the game runs, and the ground is then lit from the wrong side.
- North is +Z in code. The brief used -Z.

## Town models and textures
- Houses and landmarks are modelled by `Tools/models/town.py` in Blender, each with a near and a far version, and placed from the town table.
- Textures and small props are CC0 files from Poly Haven. They are not in Git: `Tools/get-assets.py` fetches them by the list in `Tools/assets.csv` and checks each md5. Without them the editor falls back to plain colours, but a cloud build stops.
- `ImportRules.cs` must set everything a picture needs, because `Tools/meta.py` writes only an id. Raise its version number with every change, or cached imports keep the old settings.
- `Docs/assets.csv` is the asset plan. Milestones: vertical-slice is M2, alpha is Part 1, beta is Part 2.

## Night sky
Both versions paint the same night (`Shaders/NightSky.hlsl`): gradient, last light, stars, thin clouds and the moon. On PC it is painted behind HDRP's Physically Based Sky, which adds moonlight scattered by the air. Letting HDRP work out the whole sky was tried and dropped: at night it left the town almost unlit. Both use the Neutral curve, because ACES turns dark scenes solid black.

## Cutscenes
One data file per scene (`Resources/Cutscenes/cs00.json`, `cs01.json`) holds the shots, lights, movement, sounds and captions. `Cutscene.cs` turns it into a Timeline with Cinemachine cameras. The Blender preview and the game read the same file, so they cannot drift apart. The scripts and shot lists are in `cinematics/`.

The opening is two scenes, CS-00 at home and CS-01 stepping through the Door. Each is mandatory on first viewing: only pause is available, and skipping is allowed only after a completed viewing.

- CS-00 and CS-01 follow the Drive 24 prologue and handheld-Door step. Their JSON is the playback source; Fountain and CSV files are source notes, not a second script.
- The Door sequence and world-loading order must follow the locked script. Legacy scene generators and assets remain only as compatibility material pending scene-specific replacement review.
- In CS-01 shot 6 the head belongs to the player. The Tallyman is really there behind them; the next shot shows him to everyone.
- The Tallyman in the scene is the same model that hunts. He only stands and tilts his head, and the scene does not count as a scare.
- Radio and call-box voices remain development placeholders until natural actors are approved. Scene-specific visual review and route work remain paused until the required 3/3 escape result exists.

## Sound and music
Origins are in `Docs/SOUND.md`. Music is four layers that follow the danger. PC is mixed to -24 LUFS and phones to -18.

## The Tallyman
`TallymanBrain` decides and has no Unity code, so the fairness rules are tested against forty hours of random play in seconds. `Tallyman.cs` only senses, walks and moves the bones. The body and its seven movements come from `Tools/models/tallyman.py`, which works the legs out from where the feet stand, so feet do not slide. Clips are played by name with Unity's older `Animation` component: seven clips need no state machine, and the states are already in the brain.

- The brief gives a 20 second rest after a catch and also ten minutes between jumpscares. Both hold: he may catch again after 20 seconds, but quietly.
- Loading an older save does not bring the next jumpscare forward. The time since the last one counts from the game that was left.
- The hit when a chase begins is now a quiet accent. It used to spend the jumpscare that being caught should have.
- Going behind cover in front of his eyes does not hide the player.
- The launch check ends with a real hunt in both builds (`Tour.Hunt`), and `Tools/check-tour.py` judges it.

## Cherry trees
Trees are grown in code (`CherryTree.cs`): five shapes with three detail levels each, and a blossom texture that is also drawn in code. The brief suggested MTree. Growing them here means no third-party art, and the shapes can be tested and drawn without Unity. `Docs/img/cherry-trees.png` is an offline drawing of the meshes, not a game screenshot.

## Where the brief disagreed with itself
| Topic | Chosen |
|---|---|
| Gap between scares in Part 2: 8 or 10 minutes | 10, as the latest instruction says |
| Rest after a catch: 20 seconds or 10 minutes | Both: 20 seconds for a quiet catch, 10 minutes for a loud one |
| 12 districts, but 13 listed | One hub plus 12 in the compatibility table; Drive 17 Town Plan V2 adds the mandatory 17 landmark groups and 8×8 sector audit |
| Six separate maps, or one of 1400 m | One of 1400 m |
| 16 or 24 side events | 16, from the newer document |

## Packages not used yet
VFX Graph, Shader Graph and Addressables are installed for milestone 2. Nothing calls them yet. Timeline and Cinemachine are used by the opening.
