# Open audio models: what each one gives and asks

Contents: before using one · the models · first-time steps · prompts for effects · prompts for
music · voices · after generating · what to declare · checklist.

Not legal advice. When the game will be sold and a licence or claim question is not clear, tell the
person to ask a lawyer.

## Before using one

- The person said yes at the kickoff (`allowed.ai_audio: true`). An AI-made sound changes what the
  store page says, so it is their decision, never a default.
- `audio_route.py` puts the model in the order for this game and this computer.
- For effects, a free recording did not give the sound.

## The models

`ai_audio.py models` prints this with what is installed.

| Id | Makes | Needs | Licence | Training data, as published |
|---|---|---|---|---|
| `stable-audio-sfx` | effects and ambience up to 120 s | a normal processor (the project lists it as CPU); 2.4 GB of memory at 120 s on a graphics card | Stability AI Community License: free under USD 1M of yearly revenue, registration for commercial use | AudioSparx and Freesound (CC0, CC BY, CC Sampling+) |
| `stable-audio-music` | instrumental music up to 120 s | the same | the same | its prompt guide names the same two sources |
| `ace-step` | music up to 10 minutes | a graphics card; its README says under 4 GB works, ForjIA asks for 6 | MIT, code and weights | "licensed, royalty-free, public domain and synthetic"; sources not named |
| `kokoro` | speech with preset voices | a normal processor, `espeak-ng` | Apache-2.0 | see its card |
| `qwen3-tts` | speech in a voice made from a description; ten languages, Spanish among them | a graphics card; 8 GB is an estimate | Apache-2.0 | not listed |

Never use weights with a non-commercial licence (XTTS v2, F5-TTS) in a game that may be sold.

## First-time steps

1. `python scripts/ai_audio.py setup <id>` downloads the project into its own folder. The weights
   (several GB) download at the first generation.
2. Stable Audio only: the person opens the model's page on Hugging Face with a free account, accepts
   the terms, creates a read token and sets it as `HF_TOKEN` before the run. In a one-shot run this
   is a one-time account step at the kickoff. Never write the token to a file.
3. For a game that will be sold, the person registers with Stability AI (its licence page).

## Prompts for effects

Say the source, the action, then the microphone and the room, in English, with a short duration:
"heavy steel vault door sliding shut on rails, ending in a deep clunk, close microphone, concrete
garage". Ask for one sound per file. Make 3 to 5 seeds and keep the best ones.

## Prompts for music

Name genre, instruments from the bible's list, mood and production; give tempo, bars and key as
options, not in the prompt. Never name an artist, a band, a game or a song. Use it for title,
ending, trailer and area beds. Combat layers, stingers and anything that must line up to the beat
stay composed (`music-production`). To keep one score, give the bed the bible's key and tempo and
quote the motif in the composed cues.

## Voices

`docs/tts-voices.json` gives each speaker a preset (Kokoro) or a description and a language
(Qwen3-TTS). Describe age, pitch, texture and pace, never a real person: `voice-and-dialogue-audio`
owns consent. `voice_licence` in the line list gets the model, its licence and the date.

## After generating

1. `loop_check.py FILE --bpm B --bars N` (`music-production`) proves the length and the seam, not
   that the model kept the tempo. A fresh reviewer, or the person, listens to two repeats.
2. Process like any raw source: `sfx_batch.py` for effects, `forjia audio normalize` for the rest,
   the same room as the other sounds.
3. Keep every `.ai.json` file beside its sound in the source folder, and add the row to the asset
   ledger.

## What to declare

`python scripts/ai_audio.py disclosure <audio folders>` lists every AI-made file and gives a
sentence for the store. Steam asks for AI-made content that players hear; the person submits the
form. Copy the models and licences to `CREDITS.md`.

## Checklist

- The person's yes is in the brief.
- Every AI file has its `.ai.json`, and `disclosure` lists it.
- No prompt names an artist or a real person.
- The licence fits the person's revenue, and the registration is done when the game is sold.
