# Lip sync and subtitle timing

Contents: choosing a lip-sync level; mouth flaps from loudness; Rhubarb Lip Sync; Rhubarb mouth
shapes; running Rhubarb in batch; using Rhubarb output in an engine; engine and face-rig
visemes; subtitle cues from the audio; reading speed; line length and splitting; speaker
names and sound captions; timing in other languages; checklist.

## Choosing a lip-sync level

| Level | Looks like | Cost | Fits |
|---|---|---|---|
| None | portraits or no visible mouths | nothing | top-down, text-heavy, distant cameras |
| Mouth flaps | mouth opens with loudness | an open and a closed frame or blend shape | 2D portraits, stylised 3D, jam and indie |
| Rhubarb visemes | 6–9 mouth shapes timed to speech | 6–9 drawings or blend shapes per face, a batch step | 2D cartoon faces, indie 3D close-ups |
| Engine or face-rig visemes | full phoneme-driven faces | rigged faces, often commercial tools | AA/AAA close-up cinematics |

Pick per camera distance: if the mouth is a few pixels tall, flaps are enough.

## Mouth flaps from loudness

- Read the playing clip's output level each frame (engine bus or source meter) and open the
  mouth above a threshold.
- Smooth it: hold open for a few frames so the mouth does not flicker (common practice).
- Works in every language without extra data, and for TTS placeholders.

## Rhubarb Lip Sync

- Command-line tool that turns a recording into mouth-shape timing for animation.
- Licence: MIT, with permissively licensed dependencies; the generated lip-sync data belongs to
  the user (its LICENSE file).
- Input audio: WAV or Ogg Vorbis.
- Recognisers: `pocketSphinx` (default, English) and `phonetic` (language-independent, for
  other languages).
- `--dialogFile` (`-d`) takes the expected text as a plain file and improves recognition;
  write the line's text from the line list into it.
- Output formats: TSV (default), XML, JSON, and DAT (for Moho and OpenToonz).
- Source and releases: https://github.com/DanielSWolf/rhubarb-lip-sync

## Rhubarb mouth shapes

Six basic shapes A to F and three optional extended shapes G, H and X (X is the idle, closed
rest pose). Draw or sculpt every shape the face uses before running the batch. Read the
README's pictures for what each letter looks like; do not guess the mapping. To use fewer
extended shapes, pass `--extendedShapes` with the letters kept (default `GHX`; `""` for the six
basic shapes only).

## Running Rhubarb in batch

For each voiced line in one language folder:

```bash
printf '%s\n' "The line exactly as recorded." > /tmp/npc.intro.001.txt
rhubarb -f json -d /tmp/npc.intro.001.txt -o lipsync/en/npc.intro.001.json \
  audio/vo/en/npc.intro.001.wav
```

- Name output files by line id, one folder per language, beside the cue files.
- Use `-r phonetic` for languages other than English.
- Rerun after every audio replacement (placeholder to actor, re-record); old timing on a new
  take looks wrong at once.

## Using Rhubarb output in an engine

- The JSON holds a `mouthCues` list of `{ "start", "end", "value" }` entries (seconds and a
  shape letter). At runtime, read the
  current playback position of the dialogue clip and show the shape whose cue contains it.
- Drive it from the clip's playback position, not from a separate timer, so pauses and frame
  drops stay in sync.
- 2D: one sprite frame per letter. 3D: one blend shape (morph target) per letter, blended over
  a short time to avoid snapping (common practice).
- Ready-made importers exist for some tools (for example Blender add-ons around Rhubarb); check
  their licence and maintenance before relying on them.

## Engine and face-rig visemes

- Some engines and middleware offer audio-driven facial animation; these are engine- and
  version-specific and often commercial. Check the engine's current documentation and licence
  before planning on one, and note it in the decision log.
- Whatever drives the face, key it by line id so a re-recorded line regenerates its animation.

## Subtitle cues from the audio

`check_vo_lines.py --audio-dir DIR --write-cues cues.json` writes one cue per voiced line: id,
speaker, start 0, end = the clip's duration. The engine shows the string-table text for that id
in the player's language while the clip plays.

- One cue per clip is the simple case. Split a line too long for one subtitle into two line ids
  and two clips (`npc.intro.001_a`, `npc.intro.001_b`), or let the engine split the text
  at a sentence break and divide the time in proportion to characters (common practice).
- Unreal's Subtitles and Closed Captions plugin can end a subtitle when its sound finishes
  (`UseSoundDuration`), which matches these cues (Unreal Engine 5.9 documentation).

## Reading speed

- The checker fails a clip shorter than the time needed to read its text at `--cps` characters
  per second. Default 17: Netflix's limit for children's programmes; Netflix allows up to 20
  for adult programmes (Netflix English (USA) Timed Text Style Guide).
- `dialogue-writing` checks text at 180 words per minute, the upper end of the BBC's 160–180
  words per minute.
- When a clip is too short for its text: shorten the text (best), hold the subtitle on screen
  after the clip ends, or slow the delivery in a re-take.

## Line length and splitting

- At most 2 lines per subtitle (3 only in exceptional cases) and about 40 characters per line
  (Xbox Accessibility Guideline 104). These are already checked on the text by `dialogue-writing`
  and set in the HUD by `ui-hud-design`.
- Break lines at sense breaks by hand where possible (XAG 104).

## Speaker names and sound captions

- Name the speaker when a new speaker begins, and again after a long pause (XAG 104 says more
  than 1–2 minutes).
- Colour may mark speakers, but never alone; add the name (XAG 104).
- Efforts and important non-speech sounds (`[grunt]`, `[door slams]`) are captions; give them
  ids and cues like lines.
- Subtitles are on by default, or offered before any speech (XAG 104); `accessibility` asks
  that card and owns the default.

## Timing in other languages

- Translated takes are longer or shorter. Write cues and run lip sync per language folder; never
  reuse English timing.
- German and French text often runs longer than English: expect more failures of the reading
  speed check in those languages and budget time for text edits (`localization`).
- When voices stay English with translated subtitles, the cue end comes from the English clip
  and the reading speed check must run on the translated text: build a line list per language
  with the translated `text` and point `--audio-dir` at the English folder.

## Checklist

- Lip-sync level chosen per camera distance.
- Rhubarb (if used) run per language with the dialog file, output named by id.
- Cues regenerated after every audio change.
- Reading speed passes in every subtitle language.
- Speaker names and sound captions present; subtitle default as `accessibility` recorded.
