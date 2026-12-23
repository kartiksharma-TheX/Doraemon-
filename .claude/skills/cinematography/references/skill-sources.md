# Sources of cinematography

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Thin-lens field of view, hyperfocal distance and depth of field formulas: standard optics.
- Godot `CameraAttributesPhysical` (36 × 24 mm sensor, CoC = diagonal / 1500, focal length
  overrides `Camera3D.fov`) and `Camera3D.fov` (vertical, default 75°): Godot engine
  documentation and source.
- Unreal Engine "Cinematic Cameras" documentation (CineCameraActor filmback, focal length,
  aperture, focus); Unity physical camera documentation.
- three.js 0.187.0 source (`PerspectiveCamera`, `DepthOfFieldNode`, `VelocityNode`).
- Lens language, shutter angle and camera move grammar: common practice in cinematography.
- Last verified: 2026-12-22.
