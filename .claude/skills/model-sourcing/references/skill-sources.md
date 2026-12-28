# Sources of model-sourcing

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Khronos glTF 2.0 specification (skins, inverse bind matrices, animations, Y up, metres, +Z
  front): https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html
- Godot `PrimitiveMesh` classes (BoxMesh, CapsuleMesh, SphereMesh, CylinderMesh, PrismMesh,
  TorusMesh): https://docs.godotengine.org/en/stable/classes/class_primitivemesh.html
- three.js geometries (BoxGeometry, CapsuleGeometry, SphereGeometry, ...):
  https://threejs.org/docs/#api/en/geometries/BoxGeometry
- Unity `GameObject.CreatePrimitive`:
  https://docs.unity3d.com/ScriptReference/GameObject.CreatePrimitive.html
- Smooth minimum used by `blend`: https://iquilezles.org/articles/smin
- Working order (parts, seeded build, preview of the exported file, repeat) shared with
  https://github.com/Yuki001/game-dev-skills and https://github.com/img2threejs/img2threejs
  (Apache-2.0); no code copied.
- glTF metallic-roughness materials: Khronos glTF 2.0 specification, section 3.9.
- MakeHuman base mesh, shapes, clothes and skins (CC0; its licence covers the exported models too):
  http://www.makehumancommunity.org/wiki/FAQ:Can_I_create_a_commercial_closed_source_game_with_models_generated_by_MakeHuman%3F
- Quaternius animated models (CC0): https://quaternius.com. Loop subdivision: C. Loop, "Smooth
  Subdivision Surfaces Based on Triangles", University of Utah, 1987. Fur as shells: J. Lengyel and
  others, "Real-Time Fur over Arbitrary Surfaces", 2001.
- Last verified: 2026-12-22 (every person recipe and creature has no errors in the Khronos glTF
  validator 2.0 and plays in three.js; none was opened in Godot, Unity or Unreal. Every recipe, in both finishes, passes the Khronos glTF validator 2.0
  without errors and plays in three.js; make_model.py output was imported into Blender 5.3 on 2026-12-19).
