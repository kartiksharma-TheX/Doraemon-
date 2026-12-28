# Sources of music-production

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- LMMS command line (`render`, `rendertracks`, `-f`, `-o`, `-l`, `-s`, `-b`): https://manpages.opensuse.org/Tumbleweed/lmms/lmms.1.en.html
  (1.3 development: wav, flac, ogg, mp3) and https://manpages.ubuntu.com/manpages/jammy/man1/lmms.1.html (1.2.2: wav, ogg, mp3)
- LMMS documentation: https://docs.lmms.io/
- Standard MIDI File format (header, tracks, variable-length deltas, tempo and time-signature
  meta events, channel 10 drums): https://midi.org/standard-midi-files-specification
- FluidSynth command line (`-n`, `-i`, `-F` fast render to file, `-r` sample rate):
  https://github.com/FluidSynth/fluidsynth/wiki/UserManual
- Godot audio import (Ogg Vorbis for music, loop and loop offset): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_audio_samples.html
- NES audio hardware (pulse duty cycles, 32-step triangle, noise register), the model for the chip
  set: https://www.nesdev.org/wiki/APU
- EBU R 128 loudness: https://tech.ebu.ch/publications/r128
- Last verified: 2026-12.
