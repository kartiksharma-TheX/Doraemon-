# Pipeline split: PC = HDRP, Android = URP

23 December 2026. Branch `arena/37edd8f6-doraemon`.

**The code is written and type-checked. It has not been run in Unity, and no build has been made, so there are no build sizes yet.** The work environment has no Unity and cannot download it.

## What changed
- URP 17.3.0 is installed next to HDRP 17.3.0. Both packages declare Unity 6000.3.
- **Nightpost > Build PC (HDRP)** and **Nightpost > Build Android (URP)** each switch platform, pipeline and materials, then build. The old Android blocker is gone.
- Every material has an HDRP and a URP version with the same name. Each build contains only its own set.
- Android has its own sky, fog, lights and post effects.
- Android resolution adjusts between 70% and 100% of the quality tier's scale, by frame time.
- Phones with 4 GB start on Medium, 6 GB and up on High.
- Android: ARM64, IL2CPP, Android 8.0 or newer, Vulkan first, then OpenGL ES 3.1.
- Code, town, meshes, NavMesh, AI, events, saves and UI are shared.

## Checked
- 31 of 31 offline tests pass.
- Core and Game compile against a Unity 6000.3.31f1 engine library built from Unity's published source, for PC and Android.
- The HDRP, URP and editor code compile only against hand-written stand-ins, with the main calls compared to Unity's source.

## Still needs a real Unity run
| File | What to look for |
|---|---|
| `Packages/manifest.json` | All packages resolve together |
| `Editor/ProjectSetup.cs` | Assets are created, platform switching works, both builds finish |
| `Hdrp/HdrpAtmosphere.cs` | Sky, fog, exposure and light brightness |
| `Urp/UrpAtmosphere.cs` | Light brightness (`CandelaToUrp` is an estimate), fog, post effects |
| `Shaders/GradientSky.shader` | Compiles on Vulkan and OpenGL ES |
| `Game/World.cs` | Trees, blossom cut-out, streaming speed on a 4 GB phone |
| `Game/GameRoot.cs` | Resolution scaling on a real phone |

## Get the build sizes
1. Open the project in Unity 6000.3.31f1 with Windows and Android build support.
2. Run both Nightpost build commands.
3. Sizes are written to `Builds/sizes.txt`.

Effekseer is not installed yet.
