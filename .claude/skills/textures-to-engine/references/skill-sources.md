# Sources of textures-to-engine

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- glTF 2.0 materials (occlusion R, roughness G, metallic B; sRGB base colour): https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- KTX2 and Basis Universal (`KHR_texture_basisu`): https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_texture_basisu
- Unity URP Lit (Metallic map, smoothness in alpha): https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@latest/index.html?subfolder=/manual/lit-shader.html
- Unity HDRP mask map: https://docs.unity3d.com/Packages/com.unity.render-pipelines.high-definition@latest/index.html?subfolder=/manual/Mask-Map-and-Detail-Map.html
- Unreal texture compression settings: https://dev.epicgames.com/documentation/en-us/unreal-engine/texture-format-support-and-settings-in-unreal-engine
- Godot texture import and ORMMaterial3D: https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_images.html and https://docs.godotengine.org/en/stable/classes/class_ormmaterial3d.html
- Block compression (BC1–BC7): https://learn.microsoft.com/en-us/windows/win32/direct3d11/texture-block-compression-in-direct3d-11
- ASTC bit rates: https://github.com/ARM-software/astc-encoder/blob/main/Docs/FormatOverview.md
- Last verified: 2026-12.
