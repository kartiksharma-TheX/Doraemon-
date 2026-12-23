# Sources of spatial-audio

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot class reference: AudioStreamPlayer3D, AudioStreamPlayer2D, AudioListener3D, Camera3D,
  Area3D, ProjectSettings (audio):
  https://docs.godotengine.org/en/stable/classes/class_audiostreamplayer3d.html (and
  class_audiostreamplayer2d, class_audiolistener3d, class_camera3d, class_area3d,
  class_projectsettings); source XML at
  https://github.com/godotengine/godot/tree/master/doc/classes
- Unity 6.7 manual, Audio Source reference, Audio Manager settings, Audio Reverb Zone:
  https://docs.unity.com/en-us/engine/6000.7/manual/audio/reference/class-audio-source/source-reference,
  https://docs.unity.com/en-us/engine/6000.7/manual/unity-editor/editor-settings-reference/comp-manager-group/class-audio-manager,
  https://docs.unity.com/en-us/engine/6000.7/manual/audio/reference/class-audio-reverb-zone
- Unreal Engine 5, Sound Attenuation, Sound Concurrency reference, Audio Volumes:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/sound-attenuation-in-unreal-engine,
  https://dev.epicgames.com/documentation/unreal-engine/sound-concurrency-reference-guide,
  https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-volumes-in-unreal-engine
- O3DE audio docs (Audio System overview, Wwise Audio Engine gem, MiniAudio gem, Audio Trigger
  component), source at https://github.com/o3de/o3de.org and
  https://docs.o3de.org/docs/user-guide/interactivity/audio/overview/
- CRYENGINE audio features and ATL docs: https://www.cryengine.com/features/view/audio,
  https://cryengine.com/docs/static/engines/cryengine-3/categories/1114113/pages/15749361
- Steam Audio (Apache-2.0, integrations): https://github.com/ValveSoftware/steam-audio,
  https://valvesoftware.github.io/steam-audio
- Resonance Audio repositories (archived): https://github.com/resonance-audio
- FMOD licensing (not readable on the check date): https://www.fmod.com/licensing; community
  Godot integration: https://github.com/utopia-rise/fmod-gdextension
- Wwise Indie licence: https://www.audiokinetic.com/en/blog/free-wwise-indie-license and
  https://www.audiokinetic.com/en/pricing/
- Xbox Accessibility Guideline 105, Audio accessibility:
  https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/105
- Game Accessibility Guidelines: no essential information by sound alone (basic), stereo/mono
  toggle (intermediate):
  https://gameaccessibilityguidelines.com/ensure-no-essential-information-is-conveyed-by-sounds-alone/,
  https://gameaccessibilityguidelines.com/provide-a-stereo-mono-toggle/
- Last verified: 2026-12-17 (Godot master/4.8 class XML, Unity 6.7 manual, Unreal Engine 5
  docs, O3DE docs source, Steam Audio 4.8.1 README). Not verified: FMOD licence terms, Wwise
  pricing page and property names, Unreal occlusion defaults, Unity voice-limit defaults,
  CRYENGINE's shipped ATL implementations.
