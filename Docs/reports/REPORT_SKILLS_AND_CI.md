# Skills and CI report

23 December 2026, branch `arena/37edd8f6-doraemon`

## Status by phase

| Phase | Status |
|---|---|
| 0. Skills | **Done.** 166 installed, 0 failed |
| 1. Android build fixed first | **Done.** Both builds green |
| 2. Sky and audio | **Sky, moon, stars, clouds, 42 sounds and layered music are in both builds.** Downloaded CC0 textures and models are not in yet |
| 3. CS-00 cutscene | **Plays in both builds.** The independent narrative review is still to do. CS-01 not started |
| 4. Map and models | **Groundwork only.** The fixed 1400 m layout, a walk-to-everywhere check, streaming in six areas and tree detail levels exist and are tested in every build. Buildings are still plain boxes with no real textures, and Unity's own NavMesh has not been proven |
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

## Green runs

| Run | Commit | Android APK (URP) | PC (HDRP) |
|---|---|---|---|
| [51344987686](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51344987686), first green | `c3d6cb0` | 44.5 MB | 139.1 MB |
| [51381511199](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51381511199), sky | `c57a56b` | 48.4 MB | 142 MB |
| [51389516308](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51389516308), opening cutscene | `2c18735` | 48.9 MB | 142.5 MB |
| [51396445974](https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51396445974), clearer PC picture | `1a486b7` | 48.9 MB | 142.5 MB |
@@LATEST@@

Runs one after another keep signing in, so the Unity seat is being given back.

## What the launches prove

Each run installs the APK on an Android 16 emulator and starts the PC version on a Windows server. Both then play the opening, start a new game, walk, and visit every sky phase. Pictures: `opening.jpg` and `skies.jpg`.

**The opening, CS-00 "The Night Before":** 43 seconds, seven shots, skipped by holding any key or a finger. It is a Timeline with Cinemachine cameras. The room, carrier, letters, telephone and satchel were modelled in Blender. The launch servers are slow, so it took 114 s and 63 s there.

**Sound:** no game sound is a code-made tone passed off as real. Where each of the 42 came from is in `Docs/SOUND.md`. The sounds are playing (measured in both builds), but nobody has listened to them in the game.

## Not proven

- A real phone, a real gaming PC, Vulkan, frame rate, heat and memory.
- Playing Part 1 from start to finish, the Tallyman's hunting, and loading saves.
- How the opening feels at full speed with sound.
- The opening's writing has not been scored. The review skill wants a reviewer who did not write it.
