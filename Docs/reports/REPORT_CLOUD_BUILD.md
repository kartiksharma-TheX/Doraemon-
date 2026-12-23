# Cloud build report

23 December 2026, branch `arena/37edd8f6-doraemon`

## Status

| Item | Result |
|---|---|
| Workflow `.github/workflows/build.yml` | Written, accepted by GitHub, and run |
| Android (URP) build | **Not built: secrets missing** |
| PC Windows (HDRP) build | **Not built: secrets missing** |
| APK launched on a phone or emulator | **No.** There is no APK yet |
| Build sizes, game screenshots | None yet, because nothing has been built |

First run: https://github.com/kartiksharma-TheX/Doraemon-/actions/runs/51282510254

It stopped at the secrets check with this message:

> secrets missing: Not set: UNITY_LICENSE.

`UNITY_EMAIL` and `UNITY_PASSWORD` are both set. Whether Unity accepts them has not been tested.

## The licence file step in the plan probably cannot work

Plan 09 asks for the contents of `Unity_lic.ulf`, which needs a computer. Two findings from GameCI, the makers of the build tool, say this would not help even with a computer:

- Unity stopped offline activation for free Personal accounts, so a usable file can no longer be made. Source: https://github.com/game-ci/cli/pull/246
- A file made on one computer is refused on another with "Machine bindings don't match", and every cloud build is a different machine. Source: `activate.sh` in https://github.com/game-ci/cli

GameCI's version 4 guide still describes the old file method, so the sources do not fully agree.

The newer method signs in with only the Unity email and password. **It needs no computer.** Another project reports it working with Unity 6000.3.28f1: https://github.com/jvanekel-pixel/Islandia/pull/8

It means using `game-ci/unity-builder@v6` instead of `@v4`, and no longer requiring `UNITY_LICENSE`. Both differ from the instructions, so this needs the owner's decision. Things to know first:

- Two-step sign-in must be off for the Unity account, because the build cannot answer a code.
- GameCI advises a separate Unity account for builds, and calls sharing one a grey area in Unity's terms.
- Unity does not document this sign-in method and could change it.

## What the workflow does

1. Checks the three secrets. If any is missing it fails with "secrets missing" and builds nothing.
2. Android: URP asset, IL2CPP, ARM64, API 26 to 36. Uploads `android-apk`.
3. PC: HDRP asset, 64-bit Windows. Uploads `pc-windows`. It runs after Android, because there is one Unity seat, and still runs if the Android build fails.
4. Both write `Builds/sizes.txt` with the size, the pipeline used and the build time.
5. Starts the APK on an emulator, waits for the title screen and takes a screenshot. Unity does not support emulators, so a crash there would need checking on a phone.
6. Copies any errors into a check on the commit, where they can be read and fixed.
7. On a `v*` tag, publishes a GitHub Release with the APK, the PC version and the sizes.

The PC build uses Mono, not IL2CPP, because Unity can only make IL2CPP builds for Windows on Windows.

## Names, districts and events are now data

They are in three ScriptableObject tables in `Assets/_Project/Resources/Data`: `Names`, `Town` and `Story`. Text refers to names as `{odile}` or `{D02}`, so one change in a table reaches every line.

The rules did not change. All 29 events have exactly the same content as before, and the generated town map is identical byte for byte. 34 tests pass outside Unity (31 before, 3 new).

## Still unproven

No version of Unity has opened this project yet. Import, shaders, rendering and both builds are untested, so the first real build will probably show errors to fix.
