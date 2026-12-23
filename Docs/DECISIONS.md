# Decisions

## Original game
The brief described a game based on an existing cartoon and also ruled out copyrighted assets. Nightpost keeps the brief's structure (two one-hour parts, a 1400 m town, gated events, the scare budget, side events, controls, saves) with its own story, cast, town, stalker, travel system and look.

## Engine
Unity 6000.3.31f1 with HDRP 17.3.0. Unity 6.7 LTS came out on 9 December 2026, only two weeks ago, so 6.3 LTS is the safer base for now.

## Android (open)
The brief asks for HDRP and an Android APK for 4 GB phones. HDRP does not support Android, so one project cannot do both as written. All HDRP code sits in one small assembly behind `IAtmosphere`, so gameplay does not depend on it. Options:

1. **HDRP on PC, URP on Android.** Officially supported. Needs a second set of materials and a URP atmosphere. Recommended.
2. **`alelievr/HDRP-Mobile`.** Unofficial and Vulkan only, and its author warns that it may not work first time.

Until this is settled, the Android build command stops with an explanation.

## World
- The world is built from code at runtime. The scene list in the brief (one scene per area) becomes six streamed chunks. They can move to Addressables when real art replaces the greybox.
- The NavMesh covers 180 m around the player and rebuilds as they move. One bake for the whole map would be too heavy for phones.
- North is +Z in code. The brief used -Z.

## Where the brief disagreed with itself
| Topic | Chosen |
|---|---|
| Gap between scares in Part 2: 8 or 10 minutes | 10, as the latest instruction says |
| 12 districts, but 13 listed | One hub plus 12 |
| Six separate maps, or one of 1400 m | One of 1400 m |
| 16 or 24 side events | 16, from the newer document |

## Packages not used yet
Timeline, Cinemachine, VFX Graph, Shader Graph and Addressables are installed for milestone 2. Nothing in milestone 1 calls them.
