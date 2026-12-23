# Unity 6: the twelve contract operations

Contents: access levels · raw batch command · operation table · editor tools script ·
asset.import and import rules · scene work · script.add · input.map · run · capture · logs ·
test · build · MCP routing

`Unity` below is the editor binary: `C:\Program Files\Unity\Hub\Editor\<version>\Editor\Unity.exe`,
`/Applications/Unity/Hub/Editor/<version>/Unity.app/Contents/MacOS/Unity`, or
`~/Unity/Hub/Editor/<version>/Editor/Unity` on Linux. forjia picks the one matching
`ProjectVersion.txt`.

## Access levels

| Level | Used for | Notes |
|---|---|---|
| MCP | asset.import, scene.create, scene.add, script.add, capture, logs | when `engine.access` starts with `mcp`: forjia returns `route: mcp` and an `intent`; list the server's tools and call the one matching it |
| CLI | project.create, project.info, asset.import, script.add, test, build, logs; anything else through `-executeMethod` | the editor must not have the project open |
| Manual | Play-mode checks by a person, licence sign-in, Unity Cloud link | numbered steps, then a CLI check |

## Raw batch command

```bash
Unity -batchmode -nographics -quit -projectPath "$PROJECT" -logFile - [-executeMethod Ns.Class.Method] [-accept-apiupdate]
```

- `-batchmode`: no UI, no dialogs; exceptions and failed operations exit with code 1.
- `-nographics`: no GPU device (CI without GPU). Omit it for anything that renders.
- `-quit`: quit after the other commands. Omit it with `-runTests`.
- `-logFile -`: log to stdout (forjia captures it); `-logFile path` writes a file.
- `-executeMethod`: a static method in an editor assembly; throw or call
  `EditorApplication.Exit(1)` to fail with a non-zero code.
- `-accept-apiupdate`: run the API Updater in batch mode (after version upgrades).

## Operation table

| Operation | forjia | Raw / API | Verified by |
|---|---|---|---|
| project.create | `project.create --path Game` | `Unity -batchmode -nographics -quit -createProject Game -logFile -` | exit 0; `ProjectSettings/ProjectVersion.txt` exists |
| project.info | `project.info` | reads `ProjectVersion.txt`, `EditorBuildSettings.asset`, `Packages/manifest.json` | — |
| asset.import | `asset.import --file F` | copy into `Assets/<Models/Textures/Audio/Scripts/Imported>/`, open in batch mode | `.meta` written, no errors |
| scene.create | MCP, or `run --method Forjia.EditorTools.CreateScene` | `EditorSceneManager.NewScene` + `SaveScene` | `.unity` file exists and opens |
| scene.add | MCP, or an editor method | `PrefabUtility.InstantiatePrefab` / `GameObject.CreatePrimitive` + `SaveScene` | object in hierarchy (MCP read or log line) |
| script.add | `script.add --name N --code-file F` | write `Assets/Scripts/N.cs`, open in batch | no `error CS` lines |
| input.map | manual in forjia; write `.inputactions` | Input System actions asset (JSON) | asset imports, `InputActionAsset` loads in a test |
| run | `run --method Ns.Class.Method` | `-executeMethod` | exit 0, no exceptions |
| capture | MCP, or the capture method without `-nographics` | `Camera.Render` into a `RenderTexture`, `EncodeToPNG` | PNG exists, non-blank |
| logs | `logs` | reads Editor.log | — |
| test | `test --suite EditMode` or `PlayMode` | `Unity -batchmode -projectPath P -runTests -testPlatform EditMode -testResults results.xml -logFile -` | NUnit XML: failed = 0 |
| build | `build --platform windows/linux/macos [--out F]` | `-buildTarget Win64 -buildWindows64Player out.exe` (Linux64 / OSXUniversal) | artifact exists |

Editor.log locations: Windows `%LOCALAPPDATA%\Unity\Editor\Editor.log`, macOS
`~/Library/Logs/Unity/Editor.log`, Linux `~/.config/unity3d/Editor.log`.

## Editor tools script

Put this in `Assets/Editor/ForjiaEditorTools.cs` (an `Editor` folder keeps it out of builds). Each
method prints a `FORJIA_RESULT` line and exits non-zero on failure. Extra arguments after the
standard ones are read from the command line (Unity passes unknown arguments through; common
practice, keep names unique such as `-forjiaScene`).

```csharp
using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Forjia
{
    public static class EditorTools
    {
        static string Arg(string name, string fallback)
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, name);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : fallback;
        }

        static void Result(bool ok, string message)
        {
            Debug.Log("FORJIA_RESULT {\"ok\": " + (ok ? "true" : "false") + ", \"message\": \"" + message + "\"}");
            if (Application.isBatchMode) EditorApplication.Exit(ok ? 0 : 1);
        }

        public static void Smoke() => Result(true, "project opened and compiled");

        public static void CreateScene()
        {
            string path = Arg("-forjiaScene", "Assets/Scenes/Level01.unity");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var scene = EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
            bool saved = EditorSceneManager.SaveScene(scene, path);
            Result(saved, path);
        }

        public static void AddPrefab()
        {
            string scenePath = Arg("-forjiaScene", "Assets/Scenes/Level01.unity");
            string prefabPath = Arg("-forjiaPrefab", "");
            var scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (prefab == null) { Result(false, "prefab not found: " + prefabPath); return; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, scene);
            go.transform.position = Vector3.zero;
            Result(EditorSceneManager.SaveScene(scene), go.name);
        }

        public static void Capture()
        {
            string scenePath = Arg("-forjiaScene", "Assets/Scenes/Level01.unity");
            string outPath = Arg("-forjiaOut", "Captures/capture.png");
            EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            var cam = Camera.main;
            if (cam == null) { Result(false, "no camera tagged MainCamera"); return; }
            var rt = new RenderTexture(1280, 720, 24);
            cam.targetTexture = rt;
            cam.Render();
            RenderTexture.active = rt;
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0);
            tex.Apply();
            cam.targetTexture = null;
            RenderTexture.active = null;
            Directory.CreateDirectory(Path.GetDirectoryName(outPath));
            File.WriteAllBytes(outPath, tex.EncodeToPNG());
            Result(true, outPath);
        }
    }
}
```

Run them:

```bash
forjia engine run --method Forjia.EditorTools.Smoke
Unity -batchmode -nographics -quit -projectPath P -logFile - -executeMethod Forjia.EditorTools.CreateScene -forjiaScene Assets/Scenes/Level02.unity
Unity -batchmode -quit -projectPath P -logFile - -executeMethod Forjia.EditorTools.Capture -forjiaOut Captures/level02.png   # no -nographics
```

`Camera.Render` from an editor script works for the built-in and URP pipelines in common use;
with HDRP, prefer the MCP screenshot tool (HDRP camera rendering outside Play mode: not verified).

## asset.import and import rules

- forjia copies by extension: `.fbx .glb .gltf` → `Assets/Models`, `.png` → `Assets/Textures`,
  `.wav .ogg` → `Assets/Audio`, `.cs` → `Assets/Scripts`, others → `Assets/Imported`. glTF needs
  the glTFast package (`com.unity.cloud.gltfast`).
- Enforce settings with code, not clicks. Example rule set in `Assets/Editor/ImportRules.cs`:

```csharp
using UnityEditor;

class ImportRules : AssetPostprocessor
{
    void OnPreprocessTexture()
    {
        var importer = (TextureImporter)assetImporter;
        if (assetPath.Contains("/UI/")) importer.textureType = TextureImporterType.Sprite;
        if (assetPath.EndsWith("_n.png")) importer.textureType = TextureImporterType.NormalMap;
        importer.maxTextureSize = 2048;
    }

    void OnPreprocessModel()
    {
        var importer = (ModelImporter)assetImporter;
        importer.materialImportMode = ModelImporterMaterialImportMode.None; // materials made in Unity
    }
}
```

- Presets: save an importer's settings as a `.preset` and register it in
  Project Settings > Preset Manager with a filter (for example `glob:"Assets/Audio/Music/**"`), so
  new files get the settings without code.
- Keep source files (`.blend`, `.psd`, `.spp`) outside `Assets/` and export into a mirrored
  folder, so Unity imports only game-ready files.

## Scene work

- Never write `.unity` or `.prefab` YAML. Use MCP tools or editor methods; read YAML only to
  inspect (search for `m_Name:`).
- Prefer prefabs for everything placed in a scene; keep lighting and environment settings in the
  scene itself.
- Large worlds: additive scenes (`EditorSceneManager.OpenScene(path, OpenSceneMode.Additive)`)
  split by area or by discipline (lighting, gameplay, audio).

## script.add

forjia writes `Assets/Scripts/<Name>.cs` and opens the project in batch mode; any `error CS`
line fails the envelope. Class name must equal file name for MonoBehaviours. Editor-only code
goes in an `Editor` folder or an editor-only assembly definition. Code content: `unity-csharp-scripting`.

## input.map

forjia has no CLI writer for Unity input. Create or edit the `.inputactions` asset (JSON) with the
`unity-input-system` skill, batch-open to import, and verify with an EditMode test that loads the
asset and finds each action (`asset.FindAction("Jump", throwIfNotFound: true)`).

## run

Play mode cannot be driven headless by forjia. Options: an `-executeMethod` smoke method; a
PlayMode test (`forjia engine test --suite PlayMode`) that loads the scene and checks behaviour;
or MCP play/stop tools when the server exposes them; or ask the user to press Play and then read
`forjia engine logs`.

## logs

`forjia engine logs` returns error and warning lines plus `error CS` compiler lines from
Editor.log. With MCP, the console tool returns the same with stack traces.

## test

- `-testPlatform EditMode` (default), `PlayMode`, or a BuildTarget value (runs on a player).
- `-testResults path.xml`: NUnit XML; forjia reads `total/passed/failed/skipped`.
- Filters: `-testFilter "Name1;Name2"` (regex, `!` negates), `-testCategory`, `-assemblyNames`.
- `-quit` is not supported while tests run; Unity exits by itself.
- Exit codes are not documented as a contract; trust the XML.

## build

- forjia: `-buildTarget Win64 -buildWindows64Player`, `Linux64 -buildLinux64Player`,
  `OSXUniversal -buildOSXUniversalPlayer`. Default output `Builds/<platform>/`.
- Build Profiles (Unity 6): `-activeBuildProfile Assets/Settings/Build Profiles/Windows.asset -build out/Game.exe`.
- Mobile, web and consoles: a build script called with `--method` (see `unity-build-pipeline`).

## MCP routing

With `engine.access: [mcp, cli]`, forjia answers the six MCP operations with
`{"route": "mcp", "intent": ..., "params": ...}`. Do this:

1. List the connected server's tools.
2. Pick the tool matching `data.intent` (scene management, GameObject create/modify, script
   create, console read, screenshot).
3. Call it with `data.params`; then verify with a CLI or MCP read (hierarchy, console).
4. If no server is connected: `forjia engine OP --access cli` (or the editor method above).
