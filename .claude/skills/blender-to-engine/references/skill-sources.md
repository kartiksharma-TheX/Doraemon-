# Sources of blender-to-engine

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot import name suffixes (`-col`, `-convcol`, `-colonly`, `-convcolonly`, `-navmesh`, `-occ`,
  `-occonly`, `-rigid`, `-vehicle`, `-wheel`, `-noimp`, `-alpha`, `-vcol`; separators `-`, `$`,
  `_`; case-insensitive; `loop`/`cycle` for animations): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html
- Unreal FBX static mesh pipeline (`UBX_`, `UCP_`, `USP_`, `UCX_<RenderMeshName>_##`, `SOCKET_`): https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine
- Unity LOD import naming (`_LOD0`, up to 8 levels, FBX): https://docs.unity3d.com/Manual/importing-lod-meshes.html
- Blender glTF exporter: https://docs.blender.org/manual/en/latest/addons/import_export/scene_gltf2.html
- Blender FBX exporter: https://docs.blender.org/manual/en/latest/addons/import_export/scene_fbx.html
- Last verified: 2026-12. Presets exported successfully with the bpy 5.0.1 module.
