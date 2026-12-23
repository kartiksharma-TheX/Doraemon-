# Sources of loading-and-streaming

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine, PSO Precaching:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/pso-precaching-for-unreal-engine
- Unreal Engine, Manually Creating Bundled PSO Caches:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/manually-creating-bundled-pso-caches-in-unreal-engine
- Unreal Engine, Asynchronous Asset Loading:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/asynchronous-asset-loading-in-unreal-engine
- Unreal Engine, Streaming project settings:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/streaming-settings-of-the-unreal-engine-project-settings
- Unreal Engine, World Partition:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/world-partition-in-unreal-engine
- Unreal Engine, Texture Streaming Configuration:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/texture-streaming-configuration-in-unreal-engine
- Unreal Engine, Oodle Data: https://dev.epicgames.com/documentation/en-us/unreal-engine/oodle-data
- Unity 6 manual, PSO tracing and warming (`GraphicsStateCollection`):
  https://docs.unity.com/en-us/engine/6000.7/manual/materials-and-shaders/shaders/shader-troubleshooting/shader-reduce-stalling/shader-prevent-stutter/shader-pso-trace-warming
  and https://docs.unity3d.com/6000.4/Documentation/Manual/shader-prewarm.html
- Unity manual, other shader warm-up methods:
  https://docs.unity3d.com/6000.4/Documentation/Manual/shader-prewarm-other.html
- Unity manual, shader variant stripping: https://docs.unity3d.com/Manual/shader-variant-stripping.html
- Unity, `AsyncOperation.allowSceneActivation`:
  https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/asyncoperation/allowsceneactivation
- Unity Addressables, loading scenes:
  https://docs.unity.com/en-us/com.unity.addressables/4.1.2/manual/loading-scenes
- Unity manual, AssetBundle compression formats:
  https://docs.unity.com/zh-cn/engine/6000.7/manual/assets-and-media/assets-managing-runtime/assetbundles-section/creating/compression-format
- Unity, `Resources.UnloadUnusedAssets`:
  https://docs.unity.com/en-us/engine/6000.7/script-reference/unityengine/resources/unloadunusedassets
- Unity manual, configure mipmap streaming:
  https://docs.unity.com/en-us/engine/6000.5/manual/materials-and-shaders/textures/texture-loading/texture-streaming/configure
- Unity manual, DirectStorage on Windows:
  https://docs.unity.com/en-us/engine/current/manual/platform-specific/windows/develop/directstorage;
  Unity Discussions, "Direct Storage in Unity - Where We Are and What's Next":
  https://discussions.unity.com/t/direct-storage-in-unity-where-we-are-and-whats-next/1716802
- Godot docs, Reducing stutter from shader (pipeline) compilations:
  https://docs.godotengine.org/en/stable/tutorials/performance/pipeline_compilations.html
- Godot docs, Background loading:
  https://docs.godotengine.org/en/stable/tutorials/io/background_loading.html; class
  reference XML: https://github.com/godotengine/godot/blob/master/doc/classes/ResourceLoader.xml
- Godot texture streaming (4.8): https://docs.godotengine.org/en/stable/tutorials/rendering/texture_streaming.html,
  https://github.com/godotengine/godot/blob/master/doc/classes/TextureStreaming.xml,
  https://godotengine.org/article/dev-snapshot-godot-4-8-dev-5/
- O3DE docs, Shader Build Pipeline, Shader Variant Options, Fallback Key, Spawn and Despawn a
  Prefab: https://docs.o3de.org/docs/atom-guide/dev-guide/shaders/shader-build-pipeline/,
  https://docs.o3de.org/docs/atom-guide/dev-guide/shaders/azsl/shader-variant-options/,
  https://docs.o3de.org/docs/learning-guide/tutorials/entities-and-prefabs/spawn-a-prefab/
  (source: https://github.com/o3de/o3de.org)
- CRYENGINE 5 docs, ShaderCache Generation (page did not render on the check date):
  https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756813/pages/23306646
- Last verified: 2026-12-17 (UE 5.x docs pages for 5.9, Unity 6.4–6.7 manual, Addressables
  4.1.2, Godot 4.8 stable and master class XML, O3DE docs source). Not verified: CRYENGINE
  shader cache cvars and pak names, O3DE pipeline cache and runtime variant compilation,
  Unreal PC DirectStorage, engine cache folder paths per OS, CRYENGINE and O3DE streaming APIs.
