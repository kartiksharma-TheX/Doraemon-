# Physical cameras per engine

Contents: Unreal · Unity · Godot · three.js · converting FOV · checking the result

Read the version notes of the engine skill before relying on a property name; these are the
names in the engines' documentation at the date in the skill's Sources.

## Unreal Engine

- Use a **CineCameraActor** (not the plain CameraActor) in Sequencer. Its Filmback sets the
  sensor width and height from presets of real camera bodies; Lens Settings set the focal range
  and aperture range; Focus Settings set manual focus distance or tracking.
- Read the Filmback values in the Details panel and pass them to `lens_calc.py --sensor WxH`.
- The plain camera's Field Of View is horizontal.
- Motion blur and depth of field come from the camera's post-process settings (or a post-process
  volume); keep exposure in one place (camera or volume), not both.
- Rails (Camera Rig Rail) and cranes (Camera Rig Crane) give dolly and crane moves in Sequencer.

## Unity

- Turn on **Physical Camera** on the Camera: Sensor Size, Focal Length, Gate Fit, and with HDRP
  the aperture, shutter speed and ISO used for exposure and depth of field.
- Cinemachine cameras (Cinemachine 3: CinemachineCamera) carry lens settings including physical
  properties; drive them from Timeline.
- URP's depth of field is a Volume override (Bokeh or Gaussian mode); match its focus distance to
  the plan.
- Gate Fit decides which axis keeps the FOV when the screen aspect differs from the sensor.

## Godot 4

- Add a **CameraAttributesPhysical** resource to the Camera3D's `attributes`. Its
  `frustum_focal_length` (mm) overrides `Camera3D.fov` and `keep_aspect`; it assumes a 36 × 24 mm
  sensor and computes a vertical FOV.
- `frustum_focus_distance` (m), `exposure_aperture` (f-stop) and `exposure_shutter_speed` (as
  1/N seconds) set focus, depth of field and exposure; aperture and shutter speed are only
  available when `rendering/lights_and_shadows/use_physical_light_units` is enabled in Project
  Settings.
- Animate the camera and its attributes with an AnimationPlayer; blend to the gameplay camera at
  the end (`cinematics-and-camera`).
- Without physical attributes, `Camera3D.fov` is vertical by default (`keep_aspect` =
  keep height), 75°.

## three.js

three.js has no physical camera. `assets/threejs-cine-camera.js` gives it one:

- `CineCamera(camera, LOOKS)`: a look per moment of `docs/lens-plan.csv`. `cut(name)` and
  `to(name, seconds)` change focal length, aperture and handheld together; `focusOn(object)` pulls
  focus; `move({ to, lookAt, seconds })` is an eased dolly or crane that can be stopped by a skip.
- The game moves `cine.body` and never the camera inside it, so handheld does not fight follow code.
- `lensEffects(image, cine, buffers, { shutter })` adds depth of field (three.js `dof` node, with
  the blur size computed from the lens) and motion blur. It needs `WebGPURenderer`. With the
  realistic pipeline of `threejs-tsl`: `createRealisticPipeline(renderer, scene, camera, { lens:
  (image, buffers) => lensEffects(image, cine, buffers) })`. Write `velocity` in the scene pass of
  any other pipeline.
- With `WebGLRenderer` import only the class part, with `three` in place of `three/webgpu`: lenses
  and moves work, blur does not.
- `PerspectiveCamera.setFocalLength()` uses a 35 mm gauge on the longer side, so its angle depends on
  the aspect ratio and is not the one of `lens_calc.py`. `CineCamera` uses the 24 mm height.
- `PerspectiveCamera.fov` is vertical.

## Converting FOV

- `python scripts/lens_calc.py focal --vfov 75` → focal length on the reference sensor.
- `python scripts/lens_calc.py fov --focal 35 --sensor 23.76x13.365` → horizontal and vertical
  FOV for that sensor.
- When porting between engines, convert through focal length and sensor, never by copying the
  FOV number, because engines lock different axes.

## Checking the result

1. Capture the shot with `forjia engine capture`.
2. Compare the framing against the storyboard panel.
3. Run `focal_check.py` (composition) on the capture with the subject as focus.
4. Read the camera's FOV back from the engine and compare with `lens_calc.py fov`.
