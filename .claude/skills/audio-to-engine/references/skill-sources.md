# Sources of audio-to-engine

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot audio import (formats, sizes, Quite OK Audio default, loop modes, Loop Offset, BPM): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_audio_samples.html
- Unity Audio Clip import settings (load types, compression formats, Force To Mono, 200 KB streaming overhead): https://docs.unity3d.com/Manual/class-AudioClip.html
- Unreal audio import (formats .wav .ogg .flac .aif .opus .mp3; 16/24-bit; 16-bit recommended): https://dev.epicgames.com/documentation/en-us/unreal-engine/importing-audio-files
- Unreal Sound Wave loading behaviour (Retain On Load, Prime On Load, Load On Demand, Force Inline): https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ESoundWaveLoadingBehavior
- Unreal audio stream caching: https://dev.epicgames.com/documentation/unreal-engine/an-overview-of-audio-stream-caching-in-unreal-engine
- Last verified: 2026-12.
