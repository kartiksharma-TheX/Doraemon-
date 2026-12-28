# Recording and cleanup chain

Contents: what good game VO sounds like; the room; microphone and position; levels and format;
sessions, takes and slates; remote sessions; file naming; the cleanup chain with ffmpeg; the same
chain in sox; levelling dialogue; barks; checklist.

Numbers below are labelled with their source. Where no published figure exists the value is
marked "common practice": treat it as a starting point and trust the ears and the checker.

## What good game VO sounds like

- Dry: no room echo. Reverb is added in the engine so the same line can sit in a cave or a
  field. A recorded room cannot be removed later.
- Close and even: every line of a character at the same distance and tone, across sessions.
- Clean edges: no breath gasp, chair creak or mouse click at the start or end.
- Mono: one voice, one channel. Panning and space come from the engine (`spatial-audio`).

## The room

Home recording fails on the room far more often than on the microphone.

- Pick the smallest, softest room: a wardrobe full of clothes, a closet, a bedroom with a bed
  and curtains (common practice). Avoid kitchens, bathrooms and empty rooms with bare walls.
- Kill reflections behind and beside the speaker's mouth: hang heavy blankets or duvets on
  stands or a clothes rack, 30–60 cm away (common practice).
- Turn off fans, fridges, heaters and computers with loud fans; close windows; record at quiet
  hours.
- Record 10 seconds of room tone (silence, nobody moving) at the start of every session. Noise
  reduction learns from it.
- Test: clap once. A ring or flutter after the clap means more absorption is needed.

## Microphone and position

- A cardioid dynamic or condenser microphone, or a good USB microphone. Same microphone for the
  whole project; switching changes the voice.
- Distance: about a hand span, 15–25 cm from the mouth (common practice). Closer adds bass
  (proximity effect) and plosives; farther adds room.
- Mark the position: tape on the floor or a fixed stand, so session two sounds like session one.
- Pop filter between mouth and microphone, or angle the microphone slightly off the mouth line,
  so "p" and "b" do not thump.
- Script on a tablet or a music stand, never rustling paper near the microphone.
- Headphones for the speaker if they need to hear direction or a reference line; never
  speakers in the room (they leak into the take).

## Levels and format

| Setting | Value | Source |
|---|---|---|
| Sample rate | 48 kHz | common practice; matches `audio-to-engine` and `audio-sfx` |
| Bit depth while recording | 24-bit | common practice: headroom for quiet lines |
| Delivered file | WAV, mono, 48 kHz, 16- or 24-bit PCM | `audio-to-engine`; the checker reads PCM only |
| Normal speech peaks while recording | around -12 dBFS | common practice |
| Shouts | set gain on the loudest shout first; no peak at 0 dBFS | common practice |

Never record at 0 dBFS peaks: a clipped take cannot be repaired cleanly. Lower the gain for
shouting lines rather than asking the actor to hold back.

## Sessions, takes and slates

- Record from the line list, in order of character, then scene, then intensity (shouts last,
  they tire the voice).
- Slate each take out loud: "npc intro 001, take 2". The slate is cut later, but it makes
  the raw file searchable.
- Record two or three takes per line (common practice). Mark the chosen take in the line list
  `notes` column during the session, not afterwards.
- Read the direction to the actor before each line: context, emotion, intensity, pronunciation
  from the line list.
- Pick-up sessions for fixes: same room, same microphone mark, same gain; record a few old
  lines again first to match tone.
- Water and breaks every 30–45 minutes for the speaker (common practice).

## Remote sessions

- The actor records locally at full quality; the call is only for direction. Never use the call
  audio as the take.
- Ask for unprocessed WAV, mono, 48 kHz, 24-bit, one file per line or one long file with
  slates.
- Send the line list ahead with the pronunciation guide; agree a file-naming rule in writing.
- Ask for 10 seconds of room tone and one test line before the session to check the room.

## File naming

- Final file name is `<line id>.wav`, exactly, lowercase: `npc.intro.001.wav`. The checker
  matches files to lines by this name.
- Keep raw takes elsewhere (`raw/npc.intro.001_t2.wav`), never in the language folder the
  game reads: an extra WAV there is reported as an orphan.
- One folder per language: `audio/vo/en/`, `audio/vo/es/`.

## The cleanup chain with ffmpeg

Order matters: remove rumble first, then noise, clicks, sibilance, then even out, then set the
level. These ffmpeg filters exist in current builds (checked with `ffmpeg -filters`):
`highpass`, `afftdn`, `anlmdn`, `adeclick`, `deesser`, `acompressor`, `loudnorm`, `silenceremove`.

```bash
ffmpeg -i raw/npc.intro.001_t2.wav -af \
  "highpass=f=80,afftdn=nr=12:nf=-50,adeclick,deesser=i=0.4,\
acompressor=threshold=-18dB:ratio=3:attack=10:release=150" \
  -ac 1 -ar 48000 -c:a pcm_s24le clean/npc.intro.001.wav
```

| Step | Filter | Starting values | Note |
|---|---|---|---|
| Rumble | `highpass=f=80` | 80 Hz for most voices (common practice) | 100–120 Hz for a thin radio voice |
| Noise | `afftdn=nr=12:nf=-50` | the filter's defaults (nr 12 dB, noise floor -50 dB) | too much sounds watery; fix the room instead |
| Clicks | `adeclick` | defaults | mouth clicks and small digital ticks |
| Sibilance | `deesser=i=0.4` | intensity 0–1, default 0 | raise until harsh "s" softens, no lisp |
| Evenness | `acompressor` | threshold -18 dB, ratio 3:1 (common practice) | gentle; heavy compression flattens acting |
| Level | `forjia audio normalize` | see below | one target for all dialogue |

Listen to every processed line. A chain that suits a calm line may ruin a whisper or a shout.

## The same chain in sox

- `sox in.wav out.wav highpass 80 noisered room.prof 0.21 compand 0.02,0.2 -60,-60,-30,-20,0,-10 -5`
  after `sox roomtone.wav -n noiseprof room.prof` (the amount 0.21 and the compand curve are
  common practice; check `man sox` for the version installed). sox has no de-esser; use
  ffmpeg's `deesser` from the table above.

## Levelling dialogue

- Normalise every final line to the dialogue working level that `audio-mix` owns (its
  Defaults: -18 LUFS integrated, -1 dBTP):
  `forjia audio normalize IN --target -18 --peak -1 --out OUT`. Use the same level for every
  line and character; if the project's mix sheet records another dialogue level, use that.
- The game's final loudness (-24 LUFS console/PC, -18 LUFS mobile, true peak -1 dBTP) is
  measured on the full mix by `audio-mix`, not per file.
- Short barks under about one second: integrated loudness gates on 400 ms blocks and is
  unreliable there; peak-normalise them to match neighbouring lines by ear.
- Keep shouts louder than whispers after levelling: normalise per intensity group, or adjust
  the shout and whisper groups by ear afterwards, so the acting survives.

## Barks

- Record 3–5 variations of every repeated bark (common practice), with different words, not
  only different readings.
- Name them `bark.<speaker>.<event>.01`, `.02`, ... so the engine can pick any file with the
  same prefix.
- Record efforts (grunts, breaths, hits) as their own lines with ids, `voice` `actor`, and text
  in square brackets such as `[grunt]` so captions can show them.

## Checklist

- Room tone recorded each session; same microphone mark each session.
- No clipped raw takes; normal speech peaks near -12 dBFS.
- Chosen take marked in the line list.
- Cleanup chain applied in order and listened to line by line.
- One dialogue working level for all lines; barks peak-matched.
- Final files are `<id>.wav`, mono, 48 kHz PCM, in the language folder; raw takes elsewhere.
- `check_vo_lines.py --audio-dir` passes.
