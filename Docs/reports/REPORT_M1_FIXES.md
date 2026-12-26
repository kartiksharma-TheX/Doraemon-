# M1 status

23 December 2026. Branch `arena/37edd8f6-doraemon`.

**The Unity check of M1 has not happened.** The work environment has no Unity and cannot download it. `Boot.unity` has not been opened, Play mode has not run, and no Console errors have been seen or fixed. There are no game screenshots.

## Done without Unity
- The game code compiles for PC and Android, and 31 of 31 offline tests pass.
- The code that sets up HDRP and URP is now marked so that code stripping cannot remove it from a build.
- Fog shaders are kept in the build. Unity would otherwise strip them, because the Boot scene has no fog of its own.

## Theme
The game remains Nightpost, with its own story, cast, town and look. The existing-franchise re-skin was not done, so there is no `REPORT_NOWHERE_RESKIN`. The repository name is unchanged.

## M2 so far
The cherry trees are written: five shapes, three detail levels, and a blossom texture, all made in code. `cherry-trees.png` is an offline drawing of those meshes, not a game screenshot.

Not started: detailed ground and buildings for the first two areas, VFX Graph petals, Effekseer bursts, crows, fireflies.

## Known gaps
- No game code triggers a jumpscare yet. The limits (12 in total, 10 minutes apart) are written and tested.
- Side events are text cards, not minigames. Story cards stand in for cutscenes.
- Missing menus: Chapter Select, Photo Mode, Gallery, Credits.
- Missing touch options: gyro, gadget wheel, heal button, dynamic stick.

## Next step
Open the project in Unity 6000.3.31f1, let setup run, and send the red Console errors.
