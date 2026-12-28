# Skills and CI report

24 December 2026, branch `arena/37edd8f6-doraemon`

## Status by phase

| Phase | Status |
|---|---|
| 0. Skills | **Done.** 166 installed, 0 failed |
| 1. Android build fixed first | **Done.** Both builds green |
| 2. Sky and audio | **Sky, moon, stars, clouds, 42 sounds, layered music, and 12 downloaded CC0 textures and models are in both builds** |
| 3. CS-00 cutscene | **Plays in both builds.** The independent narrative review is still to do. CS-01 not started |
| 4. Map and models | **Town built.** 37 landmarks and 5 kinds of house modelled in Blender, with near and far versions, real brick, plaster, slate and cobbles. Unity's own NavMesh reaches every district and every event. Still to do: terrain erosion, merged far buildings, and detailed Open Lot and Orchard |
| 5. This report | Done, and updated as work goes on |

## Skills

| Source | Installed |
|---|---|
| gamedev-skills (82 and the router) | 83 |
| forjia | 41 |
| Ido Cohen Unity knowledge | 23 |
| scenario-labs Unity set | 14 |
| movement, 3d-animator, unity-hdrp, blender-pro-modeling, genny | 1 each |
| **Total** | **166** |

- **Failed:** none. **Left out:** `scenario-skyboxes`, `scenario-meshy` and `blender-kiln`, because they need a paid or separate server.
- **genny check:** `wrote /tmp/coin.wav (0.43s, mono, 44100 Hz)`.
- **Blender check:** 4.4.0. It came from Blender's own Python package (`bpy` 4.4.0), not the download in the instructions, because this workspace cannot reach download.blender.org.
- `genny` and `blender-pro-modeling` have no licence file, so they are used here but not committed to the repository.
- The router line is in `AGENTS.md`.

## CI: first error and fix

**First error (run 51339570264):** both builds stopped with a layout mismatch in `DebugActionDesc.buttonAction`.
**Cause:** Unity started with the old input setting and the project changed it half way through, so the editor and the game were compiled differently.
**Fix:** `ProjectSettings.asset`, with the Input System already on, is now in the repository.

**Two later faults, both fixed:**

| Fault | Cause | Fix |
|---|---|---|
| Android launch check failed at its second start | The script looked for the app before Android had made its process. The game itself had not crashed | The script waits for the process |
| PC sky had no moon and the ground was black | HDRP was left to work the whole sky out from faint lights, which left almost no light for the town. Its default ACES curve then crushed the rest | The night is painted behind HDRP's scattered moonlight, and lights the town. Neutral curve |
| The town had flat colours, although the build was green | The `.meta` files held only an id, so Unity imported every picture as a cube map and the game found no texture. The moon's face had never shown for the same reason | The import rules set the shape. A test and the build itself now fail if a texture is missing |
| PC ground looked like fog or water | HDRP cleared the ground material's bump and shine settings when Unity first imported it, so the build left those shaders out | They are set again after the import, and a test checks them |
| Street lamps and the moon did not light the ground properly, and nothing cast a shadow on it, on both platforms | The ground was drawn in Unity's instanced mode. That reads slopes from a picture that stayed black, so the ground faced the wrong way | Instanced mode is off for the ground. This costs more draw calls, and their effect on a phone's frame rate has not been measured |

## Green runs

| Run | Commit | Android APK (URP) | PC (HDRP) |
|---|---|---|---|
| [51344987686](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51344987686), first green | `c3d6cb0` | 44.5 MB | 139.1 MB |
| [51381511199](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51381511199), sky | `c57a56b` | 48.4 MB | 142 MB |
| [51389516308](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51389516308), opening cutscene | `2c18735` | 48.9 MB | 142.5 MB |
| [51396445974](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51396445974), clearer PC picture | `1a486b7` | 48.9 MB | 142.5 MB |
| [51403755566](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51403755566), darker blue and red nights | `ab28a0c` | 48.9 MB | 142.5 MB |
| [51473895106](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51473895106), real town | `528d197` | 83.5 MB | 306.6 MB |

The latest builds are larger because of the downloaded textures.

Runs one after another keep signing in, so the Unity seat is being given back.

## What the launches prove

Each run installs the APK on an Android 16 emulator and starts the PC version on a Windows server. Both then play the opening, start a new game, walk, and visit every sky phase. Pictures: `town.jpg`, `opening.jpg` and `skies.jpg`.

**The opening, CS-00 "The Night Before":** 43 seconds, seven shots, skipped by holding any key or a finger. It is a Timeline with Cinemachine cameras. The room, carrier, letters, telephone and satchel were modelled in Blender. The launch servers are slow, so it took longer there: up to 113 s on Android and 75 s on PC.

**Sound:** no game sound is a code-made tone passed off as real. Where each of the 42 came from is in `Docs/SOUND.md`. The sounds are playing (measured in both builds), but nobody has listened to them in the game.

## Assets

`Docs/assets.csv` lists 95 assets: 60 in the game, 11 stand-ins, 24 not started. The largest gaps are the Tallyman's body, the six townspeople, recorded voices and cutscenes CS-01 to CS-08. The skill's checker passes it for a game that is sold. Downloads come from Poly Haven through the build server, checked by md5, and are credited in `CREDITS_ASSETS.csv`.

## Not proven

- A real phone, a real gaming PC, Vulkan, frame rate, heat and memory.
- Playing Part 1 from start to finish, the Tallyman's hunting, and loading saves.
- How the opening feels at full speed with sound.
- The opening's writing has not been scored. The review skill wants a reviewer who did not write it.
