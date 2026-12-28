# Engine playback for voice

Contents: what every engine needs; the dialogue player; barks and repetition control; memory and
streaming; Godot 4; Unity 6; Unreal Engine 5; O3DE; CRYENGINE; localised voice files; in-engine
check; checklist.

Engine facts come from each engine's documentation (see the skill's Sources). Import settings
per file (load type, compression) belong to `audio-to-engine`; this file covers how voice lines
are played, queued and localised. Details marked *unverified* were not confirmed in the docs:
check the engine version in use.

## What every engine needs

1. **A dialogue bus** (mixer group, sound class) that every voice line plays through, so the
   voice volume slider, ducking (`audio-mix`) and the subtitle system all hook into one place.
2. **One dialogue player** that takes a line id, finds `<id>` in the current voice language,
   plays it, shows the cue, and reports when it ends.
3. **A cue table** loaded from the cue file per language (`check_vo_lines.py --write-cues`).
4. **A bark selector** with variations, cooldowns and priorities.
5. **Language switching** that swaps the voice folder independently from the text language when
   the game offers that.

## The dialogue player

- Input: line id. Output: audio playing on the dialogue bus, subtitle shown from the cue, a
  "finished" event for the conversation system (`dialogue-systems`).
- One line at a time per speaker; a new line from the same speaker stops or waits for the old
  one (common practice).
- Priorities: story lines over barks over ambient chatter. A story line stops barks; barks never
  interrupt story lines (common practice).
- Drive subtitles and lip sync from the clip's playback position, not a separate timer, so a
  paused game or a hitch stays in sync.
- Pause voice with the game's pause, except lines meant to play over menus.
- Positional or not: story lines in cutscenes usually play non-positional; barks in the world
  play as 3D sources (mono files) through `spatial-audio`.

## Barks and repetition control

Players hear barks hundreds of times. Without control, the same line repeats and the game
sounds broken.

- 3–5 variations per bark event (common practice), named with a shared prefix:
  `bark.guard.alert.01` to `.05`.
- No immediate repeat: pick at random from the variations not played last; a shuffle bag
  (play each once before any repeats) is the simplest (common practice).
- Cooldown per event and per speaker, so a guard does not shout "There!" every frame the player
  is seen. Start with a few seconds per event and tune in play (common practice).
- Global limit: at most one or two barks at once in the same area (common practice); more turns
  into noise and buries story lines.
- Rare lines: give some variations a low weight so they stay fresh.
- Log which bark ids play in a long play session; ids that never play are wasted recording.

## Memory and streaming

- Short barks: load into memory so they start instantly.
- Long lines and cutscene speech: stream from disk.
- The exact per-engine load types, thresholds and compression are in `audio-to-engine`; run its
  import plan on the voice folders.
- Preload the next conversation's lines during the previous one when streaming starts late on
  slow storage.

## Godot 4

| Need | Godot feature |
|---|---|
| Dialogue bus | a bus named `Dialogue` in the Audio bus layout; set `bus` on each AudioStreamPlayer / AudioStreamPlayer2D / AudioStreamPlayer3D |
| Play a line | load the stream for `<id>` and call `play()`; the `finished` signal ends the line |
| Duration | `AudioStream.get_length()` |
| Playback position | `get_playback_position()` on the player |
| Localised voice | Project Settings > Localization > Remaps: map the source-language resource to one per locale |
| Variations | `AudioStreamRandomizer` for simple bark variation; a script for cooldowns and shuffle bags |

Remaps swap files by locale automatically; for voice language chosen separately from text
language, load from `audio/vo/<lang>/` in the dialogue player instead.

## Unity 6

| Need | Unity feature |
|---|---|
| Dialogue bus | an Audio Mixer group `Dialogue`; set each AudioSource's output to it |
| Play a line | assign the AudioClip for `<id>` to an AudioSource and play it |
| Duration | `AudioClip.length` |
| Playback position | `AudioSource.time` |
| Localised voice | Localization package: an Asset Table with one AudioClip per locale, used through `LocalizedAudioClip` |
| Streaming | AudioClip import Load Type (see `audio-to-engine`) |

The Localization package swaps clips with the selected locale; voice language separate from
text language needs its own locale selection for the asset table *unverified*.

## Unreal Engine 5

| Need | Unreal feature |
|---|---|
| Dialogue bus | a Sound Class or Submix for dialogue that voice assets route to |
| Line asset | Dialogue Wave: a spoken line with speaker and listener contexts, each pointing to a Sound Wave |
| Subtitles from text | the Dialogue Wave's spoken text, with optional subtitle overrides |
| Localised voice | localization dialogue export: per-culture `{TargetName}Dialogue.csv` sheets with SpokenDialogue and AudioFileName; recorded audio in a culture subfolder; per-culture assets under `/Game/L10N/<culture>/` |
| Separate voice language | assign SoundWave and DialogueWave to an "Audio" asset group in `DefaultGame.ini` |
| Subtitle timing | Subtitles and Closed Captions plugin: `UseSoundDuration` ends a subtitle with its sound (UE 5.9 docs) |

Name Sound Waves `<id>` so the AudioFileName column matches the line list.

## O3DE

- Audio runs through a gem: the MiniAudio gem (MiniAudio Listener and MiniAudio Playback
  components) or the Wwise Audio Engine gem (O3DE docs). The Audio Translation Layer sits
  between game code and the middleware.
- With Wwise, dialogue routing, streaming and localised voice are set up in the Wwise project;
  follow Audiokinetic's localisation workflow *unverified for the current O3DE release*.
- With MiniAudio, play each `<id>` through a MiniAudio Playback component; queueing, cues and
  localisation are game code.

## CRYENGINE

- Audio runs through the Audio Translation Layer (ATL) with a middleware implementation: Wwise or
  SDL Mixer (CRYENGINE docs; FMOD Ex is listed as deprecated).
- The documentation has an "SDL Mixer & Localization" page for localised audio with SDL Mixer;
  its exact folder rules were not readable when this file was written *unverified*.
- Use the Audio Controls Editor to create triggers per line or per bark event, named by id.

## Localised voice files

- One folder per language, same file names: `audio/vo/en/<id>.wav`, `audio/vo/es/<id>.wav`.
- One cue file and one lip-sync folder per language; timing differs per language.
- A missing translated file falls back to the source language with translated subtitles, and
  the fallback is logged (common practice); never play silence.
- Run `check_vo_lines.py` once per language folder with that language's line list.

## In-engine check

1. Play every conversation once with subtitles on: each line plays, subtitle text matches the
   audio, the subtitle disappears when the audio ends.
2. Trigger each bark event ten times: no immediate repeats, cooldown respected.
3. Move the voice slider to 0 and back: only voice changes.
4. Switch voice language: the right folder plays and cues follow.
5. Keep a sound recording of the above (the engine's movie tool or an OS recorder) and
   `forjia engine capture` PNGs of the subtitles as the review artifact; `engine capture`
   records images only.

## Checklist

- Dialogue bus exists and every voice routes through it.
- One dialogue player; subtitles and lip sync follow playback position.
- Bark variations, no immediate repeat, cooldowns and a global limit.
- Long lines stream, barks load in memory (`audio-to-engine` plan applied).
- Per-language folders, cues and lip sync; fallback logged.
