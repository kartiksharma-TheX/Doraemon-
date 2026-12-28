# Unity 6: install, licence, MCP and settings for AI work

Contents: install · licence · packages · official Unity MCP · project
settings · CI machine · checks

## Install

1. Unity Hub: `winget install -e --id Unity.UnityHub` (Windows), `brew install --cask unity-hub`
   (macOS), Linux: the official Hub package from https://unity.com/download.
2. In the Hub: Installs > Install Editor > the version in `ProjectVersion.txt` (new projects:
   6000.7 LTS). Add the modules for each target in `game.yaml` (Windows/Mac/Linux Build Support,
   Android, iOS, Web).
3. `forjia env detect` must list the editor; forjia picks the one whose folder name matches the
   project version.

Never open a project in another editor version without the user's agreement: Unity upgrades
assets in place and there is no automatic downgrade.

## Licence

A personal or paid licence must be active before batch mode works. Sign in once in the Hub. For
CI, the licence steps (serial, `-username`, `-password`, licence files) depend on the plan; follow
Unity's licensing documentation and keep credentials in the CI secret store, never in the
repository or in `game.yaml`.

## Packages

Add in Window > Package Manager (or `Packages/manifest.json`):

| Package | When |
|---|---|
| `com.unity.inputsystem` | always (input) |
| `com.unity.test-framework` | always (tests; usually present) |
| `com.unity.cloud.gltfast` | when importing glTF |
| `com.unity.addressables` | aa/aaa content loading |
| `com.unity.ai.assistant` | when using the official Unity MCP |

## Official Unity MCP

Part of Unity AI (open beta in 2026; features can change).

Requirements: Unity 6 (6000.0+), the `com.unity.ai.assistant` package, the project connected to
Unity Cloud, and an active Unity AI trial or subscription.

1. Edit > Project Settings > AI > Unity MCP: Unity Bridge shows Running (press Start if Stopped).
2. Integrations: pick the agent and press Configure (supported clients).
3. Other clients: register a stdio server whose command is the relay binary with the argument
   `--mcp`:
   - macOS Apple Silicon `~/.unity/relay/relay_mac_arm64.app/Contents/MacOS/relay_mac_arm64`
   - macOS Intel `~/.unity/relay/relay_mac_x64.app/Contents/MacOS/relay_mac_x64`
   - Windows `%USERPROFILE%\.unity\relay\relay_win.exe`
   - Linux `~/.unity/relay/relay_linux`
4. On first connection a Pending Connection appears in the same settings page: review and Accept.
5. Test: ask the agent to read the Unity console and summarise errors.

Tools cover scenes and GameObjects, C# scripts, console, component values, build settings, and
custom tools registered in C#.

## MCP security

- Editor bridges can create, delete and run code in the project. Keep them on loopback; never
  expose their port through firewall rules, tunnels or container port mappings.
- Accept only connections you started. Revoke clients you no longer use in the settings page.
- Stop the bridge when no agent is working.

## Project settings for AI work

| Setting | Value | Why |
|---|---|---|
| Edit > Project Settings > Editor > Asset Serialization > Mode | Force Text | readable diffs, Smart Merge |
| Edit > Project Settings > Version Control > Mode | Visible Meta Files | `.meta` files committed next to assets |
| Player > Other Settings > Active Input Handling | Input System Package | one input path |
| Player > Other Settings > Api Compatibility Level | .NET Standard 2.1 (default) | portable code |
| Preferences > General > Script Changes While Playing | Recompile After Finished Playing | predictable reloads |
| Preset Manager | defaults per folder | import settings without per-file clicks |
| Enter Play Mode Settings | domain reload on (default) until the code handles static resets | avoids stale static state |

## CI machine

- Install the matching editor and modules with Unity Hub CLI or a container image that matches the
  version; activate the licence from secrets.
- Run EditMode tests with `-nographics`; PlayMode tests and captures need a GPU or a software
  renderer.
- Cache the `Library/` folder between runs keyed by Unity version and `Packages/packages-lock.json`.

## Checks

- `forjia env detect` lists the editor and version.
- `forjia engine project.info` shows `mcp_package: true` when `com.unity.ai*` is installed.
- `forjia engine run --method Forjia.EditorTools.Smoke` exits 0.
