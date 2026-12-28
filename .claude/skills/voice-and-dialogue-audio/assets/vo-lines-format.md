# VO line list format

The line list is the single table that recording, TTS, subtitles and translation all read. One
row per line. Export it from the dialogue tool or the `dialogue-writing` line table; never type
ids by hand twice.

## Files

- CSV: UTF-8 (a BOM is accepted), header row, one line per row.
  Example: [vo-lines.csv](vo-lines.csv).
- JSON: a list of objects, or `{"lines": [...]}`, with the same field names. Every value is a
  string; `placeholder` may also be `true` or `false`.

## Fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique key, lowercase letters, digits, dots, underscores (`npc.intro.001`). The same key names the WAV, the subtitle and the string-table entry. |
| `speaker` | yes | Character id, as in the cast list. |
| `text` | yes | The line as spoken and subtitled, in the source language. |
| `voice` | yes | `none` (text only), `actor` (a recorded person), `tts` (synthetic or AI voice) or `babble` (invented syllables from `voice_babble.py`; no licence or disclosure). |
| `file` | no | `<id>.wav` when given; any other name is a problem. |
| `voice_licence` | for `tts` | Model or service, voice name and the licence or terms that allow shipping it. |
| `placeholder` | no | `yes` for temp audio (TTS scratch, friend reads) to replace before release; empty means no. |
| `cloned_from` | no | The real person whose voice a model imitates. |
| `consent_ref` | when `cloned_from` is set | Where the signed consent is kept (file name or contract id). |
| `context`, `emotion`, `intensity`, `pronunciation`, `notes` | no | Direction for the actor or the TTS pass; `intensity` 1 (quiet) to 5 (shout) is common practice. |
| `language` | no | Language code when one file holds several languages. |

## Audio folder

One folder per language, flat, every voiced line as `<id>.wav`:

```text
audio/vo/en/npc.intro.001.wav
audio/vo/es/npc.intro.001.wav
```

Run the checker once per language folder, with that language's line list (same ids, translated
`text`), because the reading-speed check uses the `text` column. WAVs must be integer PCM (16 or
24-bit; 8-bit is read but warned): Python's `wave` module, which the checker uses, does not read
32-bit float WAV, nor WAVE_FORMAT_EXTENSIBLE headers before Python 3.12.

## Cue file

`--write-cues OUT.json` (the name must end in `.json` and differ from the line list) writes:

```json
{"cues": [{"id": "npc.intro.001", "speaker": "npc", "start": 0.0, "end": 3.912}]}
```

Times are seconds from the start of that line's audio. The engine shows the string-table text
for `id` in the player's language from `start` to `end` while the clip plays. Write one cue file
per language folder, because translated takes have different lengths.
