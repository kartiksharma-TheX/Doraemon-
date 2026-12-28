# Engine audio import settings

Contents: Godot · Unity · Unreal · O3DE · loop points · random containers.

## Godot 4

Import dock (select files in the FileSystem dock, change, Reimport):

| Option | WAV | Ogg Vorbis / MP3 |
|---|---|---|
| Force > Mono | On for 3D sources | n/a (encode mono) |
| Force > Max Rate | Lower rate for low-frequency sounds | n/a |
| Edit > Trim | On for one-shots (500-sample fade) | n/a |
| Edit > Normalize | Off (levels come from `audio-sfx`) | n/a |
| Edit > Loop Mode | Detect from WAV, Disabled, Forward, Ping-Pong, Backward; Loop Begin/End in samples | Loop on/off, Loop Offset in seconds |
| Compress > Mode | Quite OK Audio (default), IMA ADPCM, PCM | n/a |
| BPM, Beat Count, Bar Beats | n/a | For interactive music |

Players: AudioStreamPlayer (2D/UI/music), AudioStreamPlayer2D, AudioStreamPlayer3D (mono
sources, attenuation and max distance on the node). Defaults can be stored per file type in
Project Settings > Import Defaults.

## Unity

Audio Clip import settings (Inspector, per platform overrides):

| Setting | Short frequent | Medium | Music / long |
|---|---|---|---|
| Force To Mono | On if 3D | On if 3D | Off |
| Load In Background | Off | Off | On |
| Load Type | Decompress On Load | Compressed In Memory | Streaming |
| Preload Audio Data | On | On | Off (load when needed) |
| Compression Format | ADPCM (footsteps, impacts) or PCM | Vorbis | Vorbis |
| Sample Rate Setting | Preserve, or Optimize | Preserve | Preserve |

AudioSource: Spatial Blend 1 for 3D, 0 for 2D; Volume Rolloff curve; Doppler 0 for most games.
Save a Preset per class and apply it by folder with the Preset Manager.

## Unreal

- Import: drag WAV (16-bit) into the Content Browser or `forjia engine asset.import`. Each file
  becomes a Sound Wave.
- Sound Wave: Looping (for music beds), Compression Quality, Loading Behavior Override
  (Inherited, Retain On Load, Prime On Load, Load On Demand, Force Inline; applies with stream
  caching), Sound Class.
- 3D: assign a Sound Attenuation asset (spatialisation, falloff distance) on the Sound Cue,
  MetaSound or component. Mono sources spatialise.
- Variation: Sound Cue with Random and Modulator (pitch/volume range) nodes, or MetaSounds.

## O3DE

Audio goes through the Audio Translation Layer with an audio gem (Wwise, or the MiniAudio gem).
File preparation is the same (WAV/OGG, mono for 3D, 48 kHz); import rules come from the gem's
documentation for the installed O3DE version.

## Loop points

| Engine | Loop start set as | Notes |
|---|---|---|
| Godot WAV | Loop Begin / Loop End in samples | Loop End −1 = end of file |
| Godot OGG/MP3 | Loop Offset in seconds | Advanced Import Settings dialog previews it |
| Unity | No import loop points; AudioSource.loop for whole-file loops; intro + loop via two clips scheduled with `PlayScheduled` | sample-accurate with `AudioSettings.dspTime` |
| Unreal | Looping whole Sound Wave; intro + loop with a Sound Cue (Concatenator + Looping) or MetaSound | |

Convert samples to seconds: seconds = samples / sample rate (from `loop_check.py` or the plan).

## Random containers

| Engine | Tool | Settings |
|---|---|---|
| Godot | AudioStreamRandomizer resource | Streams list, Random Pitch (e.g. 1.1 = ±10 %), Random Volume Offset dB, Playback Mode Random (avoid repeats) |
| Unity | Small script on the AudioSource: random clip from an array, `pitch = Random.Range(0.95f, 1.05f)` | avoid the same clip twice in a row |
| Unreal | Sound Cue: Random node (with "Randomize Without Replacement") + Modulator (pitch 0.95–1.05) | or MetaSound with a random get node |
