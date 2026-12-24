# Nightpost

A first-person horror game in two one-hour parts, made in Unity 6: HDRP on PC, URP on Android. You carry the night post to Hollowmere, a town that has been under a reservoir since 1961. You have four letters to deliver before the water comes back at 03:30, and someone very tall is counting everyone he can see.

The story, town, characters and look are original. Nightpost is a working title.

![Town plan](Docs/img/town-plan.png)

## Open it

1. Install Unity **6000.3.31f1** with Windows Build Support and Android Build Support (including OpenJDK and the SDK and NDK tools).
2. Clone the repo and open the folder in Unity Hub. The first import takes a while.
3. The setup tool runs by itself and makes the pipeline asset, the materials and `Assets/_Project/Scenes/Boot.unity`. If Unity asks to turn on the Input System, accept and restart. To run setup again, use **Nightpost > Set up project**.
4. Open `Boot.unity` and press Play.
5. To build, use **Nightpost > Build PC (HDRP)** or **Nightpost > Build Android (URP)**. Output and sizes go to `Builds/`.

## Build it without a PC

Every push builds both versions on GitHub: **Actions > Build**. The APK is the `android-apk` artifact and the PC version is `pc-windows`. A tag that starts with `v` also publishes a GitHub Release.

The workflow needs two repository secrets: `UNITY_EMAIL` and `UNITY_PASSWORD`, for a free Unity account with two-step sign-in turned off. Without them it stops at once and says "secrets missing".

## Change the names or the story

All of it is data, in `Assets/_Project/Resources/Data`: `Names` (title, town, people, story lines), `Town` (districts, landmarks, roads) and `Story` (events and their gates). Text refers to names as `{odile}`, `{town}` or `{D02}`, so a rename in the table reaches every line.

## Controls

| Action | Keyboard | Gamepad |
|---|---|---|
| Move / look | WASD, mouse | Sticks |
| Run / crouch | Shift, C | Left stick press, East |
| Interact / lamp | E, F | South, West |
| Map / pause | M, Esc | Select, Start |

Everything can be changed under Settings. On touch devices the on-screen controls can be moved, resized and hidden.

## Status

Milestones 0 and 1 (greybox) are written, and milestone 2 has started with the cherry trees. The rules, saves and town plan are covered by 34 automated tests. The Unity side has been type-checked but **has not yet been run in the Unity editor**.

## Layout

| Path | What is there |
|---|---|
| `Assets/_Project/Scripts/Core` | Rules with no Unity code: gates, scares, saves, clock, stalker, town plan |
| `Assets/_Project/Scripts/Game` | Player, world streaming, NavMesh, UI, touch controls |
| `Assets/_Project/Resources/Data` | Names, districts and events, as ScriptableObject tables |
| `Assets/_Project/Scripts/Hdrp`, `Urp` | Sky, fog, lights and post effects for PC and Android |
| `Assets/_Project/Scripts/Editor` | Project setup and builds |
| `Assets/_Project/Tests` | EditMode tests |
| `Tools/launch-check.sh`, `Tools/launch-check.ps1` | Start the APK or PC version, play past the title and take pictures |
| `Tools/OfflineCheck/run.sh` | Runs the rule tests in seconds without Unity, and can draw the map above |
| `Tools/check-tour.py` | Fails a build whose recording shows a fault we have had before |
| `Docs` | Design, decisions, third-party notes |

Code is MIT licensed. The project is non-commercial.
