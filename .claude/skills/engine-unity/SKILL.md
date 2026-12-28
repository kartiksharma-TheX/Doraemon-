---
name: engine-unity
description: >
  Operates Unity 6 projects through the ForjIA engine contract: batch-mode create, import,
  compile, -executeMethod editor scripts, -runTests and player builds, plus the official Unity
  MCP only when a person keeps the editor open, and version-control setup (Force Text, Visible
  Meta Files, Smart Merge, Git LFS locking). Use when game.yaml names Unity, or the user says
  "open it in Unity", "build the player" or "the scene has merge conflicts". Not for C# gameplay
  code (use unity-csharp-scripting and the other unity-* skills) or picking an engine (use
  gamedev-start).
---

# Engine: Unity 6

Drive a Unity 6 project through `forjia engine <op>`: batch mode for anything that must be
repeatable (import, compile, tests, builds), an MCP server for live scene and GameObject work,
and editor scripts called with `-executeMethod` for everything in between. Scenes and prefabs are
changed only by Unity itself, never by editing their YAML.

## When to use

- `game.yaml` has `engine.name: unity`, or the folder holds `ProjectSettings/ProjectVersion.txt`.
- The user wants to create a project, import assets, add scenes or objects, write scripts, test,
  or build a Unity player.
- A project shows missing scripts, broken `.meta` files, merge conflicts in `.unity`/`.prefab`
  files, or an MCP connection problem.

**Not this skill:** C# gameplay, physics, input, animation and build-pipeline code
(`unity-csharp-scripting`, `unity-physics`, `unity-input-system`, `unity-animation`,
`unity-build-pipeline` and the rest in Related skills), Blender exports (`blender-to-engine`),
store uploads (`build-and-ship`).

## Inputs

- `game.yaml`: `engine.version` (keep it; Unity upgrades rewrite assets), `engine.access`
  (`mcp` first when a server is connected), `game.targets`.
- `ProjectSettings/ProjectVersion.txt` (`m_EditorVersion: 6000.7.0f1`) is the truth; forjia
  picks the installed editor that matches it.
- `Packages/manifest.json`: render pipeline (URP/HDRP), Input System, Test Framework, MCP
  packages. Read with `forjia engine project.info`.
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points.
  Account steps forjia cannot do (Unity ID sign-in, licence activation, Unity Cloud project link
  for the official MCP) go to the person as numbered steps.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Work inside your open Unity editor, or with Unity closed? | Batch mode, Unity closed while the AI works (recommended: no window, runs alone and in CI) / connect the official Unity MCP package to see changes live (needs the editor open and a Unity Cloud link) | At step 3 in guided mode when no access choice is recorded; one-shot runs never ask and use batch mode |
| Which lighting quality fits the game? | Runs everywhere (recommended: phones and web included; Unity's URP) / richest lighting, high-end PC and consoles only (Unity's HDRP) | At step 2 on a new aa or aaa project that targets only PC or consoles |

## Workflow

| User says | Operation | Command (MCP first when `engine.access` starts with `mcp`) |
|---|---|---|
| "Start a new game" | project.create | `forjia engine project.create --path Game` |
| "What's in it?" | project.info | `forjia engine project.info` |
| "Use this model/texture/sound" | asset.import | `forjia engine asset.import --file hero.fbx` (MCP or batch import, checks the `.meta`) |
| "Make a level" | scene.create | MCP route, or `forjia engine run --method Forjia.EditorTools.CreateScene` with the editor script in the contract reference |
| "Put X in the level" | scene.add | MCP route, or an `-executeMethod` editor script |
| "Add logic" | script.add | `forjia engine script.add --name PlayerMove --code-file PlayerMove.cs` (writes `Assets/Scripts/`, batch compile) |
| "Jump with space or A" | input.map | write the `.inputactions` asset with `unity-input-system`, then batch-open to import |
| "Does it run?" | run | `forjia engine run --method Forjia.EditorTools.Smoke`; Play mode needs the editor or MCP |
| "Show me" | capture | MCP screenshot tool, or the camera-render editor method (needs a GPU, no `-nographics`) |
| "Any errors?" | logs | `forjia engine logs` (Editor.log) or the MCP console tool |
| "Test it" | test | `forjia engine test --suite EditMode` then `--suite PlayMode` |
| "Make a build" | build | `forjia engine build --platform windows` (or `--method` for a build script) |

1. **Read state.** `forjia engine project.info`. Mismatch between `ProjectVersion.txt` and
   `game.yaml` → stop and report.
2. **Configure version control before the first asset** (ask the render-pipeline card first on a
   new aa or aaa project) (see
   [project structure](references/project-structure.md)): Force Text, Visible Meta Files,
   `.gitattributes`, `.gitignore`, Smart Merge, LFS.
3. **Choose the access level** once per session: ask the editor-link card, then MCP if
   connected and approved (see [setup](references/setup.md)), else batch mode. Batch mode cannot open the project while the
   editor has it open; with the editor open, use MCP or ask the user to close it.
4. **Import** with `asset.import`; enforce import settings with an `AssetPostprocessor` or
   Presets instead of per-file clicks (contract reference).
5. **Scenes and prefabs** change only through MCP tools or editor scripts that call Unity APIs.
6. **Code** comes from `unity-csharp-scripting`; apply with `script.add`; a compile error fails
   the envelope.
7. **Data** (items, tuning) goes into ScriptableObject assets created from code
   (`unity-scriptableobjects`), not into scenes.
8. **Verify**: compile → tests → capture → logs; hand off to `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Version for new projects | Unity 6.7 LTS (6000.7); existing 6.3 LTS projects stay on 6000.3 | VERSION-SUPPORT baseline 2026-12-16 |
| Render pipeline | URP for most games; HDRP only for high-end PC/console at aa/aaa | common practice |
| Input | Input System package with an actions asset | `unity-input-system` (the old Input class is legacy) |
| Asset serialization | Force Text | Unity version-control guidance |
| Meta files | Visible Meta Files, always committed with their asset | Unity version-control guidance |
| Merge | UnityYAMLMerge (Smart Merge) for `.unity`, `.prefab`, `.meta` | Unity manual, Smart merge |
| Large files | Git LFS; `lockable` for scenes and prefabs edited by several people | Unity blog, scenes and prefabs with version control |
| Prefab nesting | at most 5–7 levels | Unity blog, scenes and prefabs with version control |
| 3D exchange | FBX or glTF (glTFast package), 1 unit = 1 m | common practice |
| Tests | Unity Test Framework, EditMode for logic, PlayMode for behaviour | Unity Test Framework |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One scene, built-in Input System defaults, batch compile + one desktop build; tests optional. |
| indie | Prefabs per entity, ScriptableObject data, EditMode tests, AssetPostprocessor for import rules, LFS. |
| aa | Additive scenes per area, Addressables, PlayMode tests in CI, build scripts via `-executeMethod`, locking for scenes. |
| aaa | Everything above plus Unity Version Control or Perforce, per-team scene ownership, automated performance captures, platform-holder SDKs installed by the licensee. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Project opens headless | `forjia engine asset.import ...` or `forjia engine run --method Forjia.EditorTools.Smoke` | exit 0, no `error CS` lines, no exceptions |
| Scripts compile | `forjia engine script.add ...` | `ok: true` |
| Tests pass | `forjia engine test --suite EditMode` (and `PlayMode`) | `failed` = 0, `total` > 0 |
| Capture non-blank | MCP screenshot or capture method | PNG exists, not a flat colour, shows the change |
| Logs clean | `forjia engine logs` | no errors; warnings explained |
| Build exists | `forjia engine build --platform P` | `data.artifact` exists |

## Gotchas

- **Batch mode hangs or fails "project is open"** → the editor holds the project lock → close the
  editor or use MCP for that step.
- **Script compiles in the editor, fails in batch** → API Updater did not run → add
  `-accept-apiupdate` to the raw command after an upgrade.
- **Missing script / pink objects after pull** → a `.cs` or asset committed without its `.meta`,
  or a `.meta` regenerated with a new GUID → always commit asset and `.meta` together; never
  delete a `.meta` to "fix" something.
- **Hand-edited `.unity` or `.prefab` YAML** → fileIDs and GUIDs break silently → change scenes
  only through Unity (MCP or editor scripts); use YAML only to read.
- **`-runTests` with `-quit`** → tests never run → forjia omits `-quit` for tests; do the same by
  hand.
- **Capture in batch is black** → `-nographics` disables the GPU → run the capture method without
  `-nographics` on a machine with a GPU, or use MCP.
- **Merge conflict in a scene** → two people edited the same scene → configure Smart Merge,
  split scenes additively, lock scenes with `git lfs lock`.
- **Official MCP rejects the agent** → pending connection not accepted, Unity Cloud project not
  linked, or no AI subscription/trial → accept the connection in Project Settings > AI > Unity MCP
  or use batch mode.
- **MCP exposed** → editor bridges run arbitrary editor actions without strong auth → keep them on
  loopback, never forward the port, stop the bridge when idle.

## Resources

- [contract](references/contract.md): read before any operation by hand, writing editor scripts
  (`-executeMethod`, AssetPostprocessor, capture), or when a forjia command fails.
- [setup](references/setup.md): read when installing Unity, activating a licence, connecting the
  official MCP, or setting project settings.
- [project structure](references/project-structure.md): read when creating a project, adding
  folders, configuring Git, LFS, locking and Smart Merge.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `unity-csharp-scripting`: MonoBehaviour code, serialization, GC, `.meta`/GUID issues, tests in code.
- `unity-scriptableobjects`: data assets and event channels.
- `unity-input-system`: actions assets, PlayerInput, control schemes.
- `unity-physics`, `unity-navmesh`, `unity-animation`, `unity-tilemap-2d`: their systems.
- `unity-build-pipeline`: Build Profiles, IL2CPP, scripted builds, Addressables, CI.
- `unity-build-size`: shrinking builds.
- `unity-shaders`: Shader Graph, URP HLSL and SRP Batcher checks.
- `verify`, `blender-to-engine`, `build-and-ship`, `game-code-quality`.
- `decision-cards`: how every question here is asked.
