# Unity 6: project structure, naming and version control

Contents: folder layout · naming · scenes and prefabs · version control · Smart Merge · LFS and
locking · large teams

## Folder layout

```text
repo/
├── art-source/                # .blend .psd .spp .kra (outside Assets: Unity never imports them)
└── Game/                      # the Unity project
    ├── Assets/
    │   ├── _Project/          # everything made for this game (keeps third-party assets apart)
    │   │   ├── Art/{Models,Textures,Materials,Animations}/
    │   │   ├── Audio/{SFX,Music}/
    │   │   ├── Prefabs/
    │   │   ├── Scenes/
    │   │   ├── Scripts/{Runtime,Editor}/   # with .asmdef per folder
    │   │   ├── Data/          # ScriptableObject assets
    │   │   ├── Settings/      # URP assets, Build Profiles, Presets
    │   │   └── UI/
    │   ├── Editor/            # ForjiaEditorTools.cs, ImportRules.cs
    │   ├── Plugins/
    │   └── Tests/{EditMode,PlayMode}/      # with test .asmdef files
    ├── Packages/manifest.json, packages-lock.json
    ├── ProjectSettings/
    ├── .gitattributes         # env/gitattributes/common + unity
    └── .gitignore             # env/gitignore/unity.gitignore
```

forjia's defaults (`Assets/Models`, `Assets/Scripts`, ...) are fine for jam scope; move to the
`_Project` layout from indie up by moving inside the Unity editor (or MCP), never in the file
manager, so GUIDs stay intact. Mirror the `art-source/` structure inside `Assets/_Project/Art/`.

## Naming

- C#: `PascalCase` types, methods and files; one MonoBehaviour per file, file name = class name.
- Assets: `PascalCase` or `snake_case`, one convention per project; common prefixes `SM_`
  (static mesh), `SK_` (skinned), `T_` (texture) with suffixes `_D`, `_N`, `_ORM`, `M_`
  (material), `P_` or no prefix for prefabs; follow `asset-conventions` when it defines a scheme.
- No spaces in folder names used by scripts or command lines.
- Assembly definitions: `Company.Game.Runtime`, `Company.Game.Editor`, `Company.Game.Tests`.

## Scenes and prefabs

- Scene-dependent data (lighting, lightmaps, environment) stays in scenes; everything else in
  prefabs.
- Edit nested prefabs in Prefab Mode; keep nesting under about 5–7 levels; use variants only for
  simple differences.
- Keep pooling systems out of prefabs; keep animated hierarchies at the scene root; flat UGUI
  canvases.
- Use Shader Graph and VFX Graph sub-graphs so shared nodes do not conflict across graphs.

## Version control

1. Before the first asset: Asset Serialization = Force Text; Version Control mode = Visible Meta
   Files (both in Project Settings).
2. `git init`, `git lfs install`.
3. `.gitattributes` = `env/gitattributes/common.gitattributes` + `env/gitattributes/unity.gitattributes`.
4. `.gitignore` = `env/gitignore/unity.gitignore` (ignores `Library/`, `Temp/`, `Obj/`, `Logs/`,
   `UserSettings/`, `Build(s)/`, generated `.csproj`/`.sln`, `.forjia/`).
5. Commit `Assets/` with every `.meta`, `Packages/manifest.json`, `Packages/packages-lock.json`,
   `ProjectSettings/`.
6. Every asset and its `.meta` move, rename and commit together. A pull request that adds an asset
   without its `.meta` (or the reverse) is rejected.

## Smart Merge

Add to `.git/config` (or `~/.gitconfig`), replacing the path with the editor's UnityYAMLMerge
(Windows `C:\Program Files\Unity\Hub\Editor\<version>\Editor\Data\Tools\UnityYAMLMerge.exe`,
macOS `/Applications/Unity/Hub/Editor/<version>/Unity.app/Contents/Helpers/UnityYAMLMerge`,
Linux `~/Unity/Hub/Editor/<version>/Editor/Data/Tools/UnityYAMLMerge`):

```ini
[merge]
tool = unityyamlmerge

[mergetool "unityyamlmerge"]
trustExitCode = false
cmd = '<path to UnityYAMLMerge>' merge -p "$BASE" "$REMOTE" "$LOCAL" "$MERGED"
```

Resolve with `git mergetool`. UnityYAMLMerge merges `.unity`, `.prefab` and `.meta`; other YAML
assets only with `--force`.

`env/gitattributes/unity.gitattributes` also sets `merge=unityyamlmerge` on YAML assets. That
attribute only takes effect when a merge driver of that name is defined; Unity's manual documents
the mergetool above, not a driver. A driver such as
`git config merge.unityyamlmerge.driver "'<path>' merge -h -p --force %O %B %A %A"` is common
practice (not in Unity's manual); without it Git falls back to its normal text merge for those
files.

## LFS and locking

- Binary content (textures, audio, FBX, `.unitypackage`, native plugins) is in LFS through the
  attribute files.
- When several people edit the same scenes or prefabs and the team cannot afford a bad merge, mark
  them lockable and lock before editing:

```gitattributes
*.unity lockable
*.prefab lockable
```

```bash
git lfs lock Assets/_Project/Scenes/Level01.unity
git lfs locks
git lfs unlock Assets/_Project/Scenes/Level01.unity
```

Locking needs a Git host with the LFS locking API (GitHub, GitLab, Gitea, Bitbucket support it).

## Large teams

- Split levels into additive scenes per area and per discipline (lighting, gameplay, audio).
- Separate repositories or sparse checkouts for heavy source art, so programmers do not sync it.
- Unity Version Control or Perforce are common at aa/aaa for exclusive checkout of binaries.
