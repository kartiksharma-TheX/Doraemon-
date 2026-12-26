# NOWHERE — The Wish Door

A first-person horror game in two one-hour parts, made in Unity 6: HDRP on PC, URP on Android. The locked Drive 18 story follows the **Wish Door to Nowhere**: a timid hero enters a dead copy of a Japanese suburb through the Door, follows the call-box network and tries to survive Tallyman before 03:33.

**Drive 17 town rule:** the classic Hanamori town layout, landmarks, streets, house types and architecture are mandatory corner-to-corner references. **IP rule:** direct existing-franchise characters, names, likenesses, character art/dialogue and logos are not used; character and place display names remain original data-table entries. The internal `Nightpost` namespace is only a legacy code identifier.

The game is free, offline and single-player. Nightpost/letter-carrier/Hollowmere text is legacy discrepancy, not the core premise.

![Town plan](Docs/img/town-plan.png)

## Open it

1. Install Unity **6000.3.31f1** with Windows Build Support and Android Build Support (including OpenJDK and the SDK and NDK tools).
2. Clone the repo and open the folder in Unity Hub. The first import takes a while.
3. The setup tool runs by itself and makes the pipeline asset, the materials and `Assets/_Project/Scenes/Boot.unity`. If Unity asks to turn on the Input System, accept and restart. To run setup again, use **Nightpost > Set up project**.
4. Open `Boot.unity` and press Play.
5. To build, use **Nightpost > Build PC (HDRP)** or **Nightpost > Build Android (URP)**. Output and sizes go to `Builds/`.

## Build it without a PC

Every push that changes game code builds both versions on GitHub: **Actions > Build**. The APK is the `android-apk` artifact and the PC version is `pc-windows`. A tag that starts with `v` also publishes a GitHub Release. Docs-only pushes are ignored by the workflow.

The workflow needs two repository secrets: `UNITY_EMAIL` and `UNITY_PASSWORD`, for a free Unity account with two-step sign-in turned off. Without them it stops at once and says "secrets missing". The build uses `game-ci/unity-builder@v6`; no licence file or paid service is used.

## Change the names or the story

Story, town and text are data-driven in `Assets/_Project/Resources/Data`: `Names`, `Town`, `Story` and the cutscene JSON files. Text refers to names through table keys, so a rename reaches every line. Drive 17, 18, 21 and 23 are the concept sources; legacy letter-carrier/Hollowmere text is a recorded discrepancy, not canon.

## Controls

| Action | Keyboard | Gamepad |
|---|---|---|
| Move / look | WASD, mouse | Sticks |
| Run / crouch | Shift, C | Left stick press, East |
| Interact / lamp | E, F | South, West |
| Map / pause | M, Esc | Select, Start |

Everything can be changed under Settings. On touch devices the on-screen controls can be moved, resized and hidden. During cutscenes only pause is available.

## Status

The last real Unity CI run for game-code commit `b98ca01` was green on both platforms, including builds and launch checks. The owner has now confirmed the locked horror/Drive 17 IP concept. Correction and new implementation work are in progress; new code and data changes require their own CI proof. See `PROJECT_STATE.md` and `Docs/reports/CONCEPT_AUDIT.md`.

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
| `Docs` | Design, decisions, third-party notes and reports |

Code is MIT licensed. The project is non-commercial.
