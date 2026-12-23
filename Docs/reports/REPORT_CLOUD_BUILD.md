# Cloud build report

23 December 2026, branch `arena/37edd8f6-doraemon`

## Status

| Item | Result |
|---|---|
| Android APK (URP, ARM64, IL2CPP) | **Built.** 46.5 MB |
| PC Windows (HDRP, Mono) | **Built.** 139.1 MB unpacked |
| APK launched | **Yes, on an Android 16 emulator.** Title, new game, first story card, turning and walking |
| PC version launched | **Yes, on a Windows server without a graphics card.** The same steps, plus the autosave |
| Tried on a real phone or a real gaming PC | **No** |

Run with everything green: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51361837479

Pictures from those launches: `android-build.jpg` and `pc-build.jpg`. Sizes: `BUILD_SIZES.txt`.

## Getting the APK

1. Sign in to GitHub in the phone's browser and open the run above.
2. Under Artifacts, download `android-apk`. It is a zip and is kept for 14 days.
3. Open the zip and install `Nightpost.apk`. Allow installs from the browser or file manager if Android asks.

Each build is signed with a new test key, so uninstall the old version before installing a newer one. That also deletes its saves.

## What had to be fixed

| Problem | Cause | Fix |
|---|---|---|
| Both builds failed at the end | Unity started on the old input setting and changed half way | `ProjectSettings.asset` is now in the repository |
| Android: the player fell through the ground | The Android build left out the ground's collider, because no code named it | The code names it, and the game will not start without solid ground |
| Android: windows and lamps did not glow | A material flag made URP switch the glow off | Flag corrected |
| Android: almost everything was black | The ACES colour curve and very low ambient light | Neutral curve, brighter moon and ambient |

The last three were in a build whose checks were all green. The checks prove that the game starts, not that it looks right, so the screenshots have to be looked at each time.

## About the emulator

- The Android 14 emulator stops Unity at random with an illegal instruction. Another project has traced this to that emulator's ARM translator. Android 16 does not have the problem.
- The emulator's usual OpenGL mode is too limited for URP and draws wrong colours and block letters. The check now uses its ANGLE mode.
- The emulator used OpenGL. **Vulkan, which most phones will use, has not been tested.**
- Everything was drawn in software, so frame rate, heat and memory use are still unknown.

## Unity sign-in

It works with `UNITY_EMAIL` and `UNITY_PASSWORD` alone, using `unity-builder@v6`. The log says the seat was given back after the build.

## Not tested yet

- A full play through Part 1, the Tallyman hunting, the Door Map, saving and loading on Android.
- Sound, because neither test machine has any.
- Unity's own test runner. The rules pass 34 tests outside Unity, last run before these fixes, which did not touch the rules.

This is still the greybox: plain houses and ground. The detailed Open Lot and Orchard, VFX Graph petals and Effekseer effects are milestone 2.
