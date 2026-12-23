# Synthetic voice, licences and consent

Contents: when synthetic voice fits; the three uses; Piper (open-source TTS); reading a Piper
voice licence; generating one WAV per line; Kokoro and Chatterbox; commercial services; voice cloning and consent;
union performers; store disclosure; recording it in the line list; placeholder workflow;
checklist.

This is not legal advice. When a game will be sold and a licence or consent question is not
clear-cut, tell the person to ask a lawyer before release.

## When synthetic voice fits

- Placeholder audio during development, so timing, subtitles and lip sync can be built before
  actors record.
- Characters that are meant to sound synthetic: robots, radios, announcers, ship computers.
- Release voices for a small team that cannot record, when every voice's licence allows it and
  the store disclosure is done.

It fits badly for emotional lead characters: synthetic voices are weakest at acting, and
players notice.

## The three uses

| Use | Ships in the game? | Licence needed | Disclosure |
|---|---|---|---|
| Placeholder, replaced before release | no | the tool's terms for internal use | none for the shipped game, if every placeholder is replaced |
| Release voice for a robot, radio or minor role | yes | must allow commercial use and redistribution of the output | yes, on Steam (pre-generated AI content) |
| Live-generated at runtime (TTS inside the game) | the model or service is part of the game | must allow shipping or calling it at runtime | yes, plus a description of the guardrails (Steam) |

## Piper (open-source TTS)

- Piper is a local neural TTS engine. The maintained code is `OHF-Voice/piper1-gpl`; the engine
  is GPL-3.0-or-later (its LICENSING page).
- Install: `pip install piper-tts`. List voices: `python3 -m piper_tts.download_voices`.
  Download one: `python3 -m piper_tts.download_voices <voice>` (its CLI page).
- Run: `python3 -m piper_tts -m <voice> -f out.wav -- 'Text.'`.
- Using the GPL engine as a tool to make WAV files does not put the game under the GPL in the
  usual reading; shipping the engine inside the game is a different matter (runtime TTS): check
  GPL obligations before doing that.
- Samples of every voice: https://rhasspy.github.io/piper-samples/

## Reading a Piper voice licence

The Piper project grants no licence over voice models. Each voice's rights come from its
training recordings (Piper LICENSING page):

1. Open the voice's `MODEL_CARD`. The `License` line covers only that voice's own dataset.
2. Read its `Training` line. If it says it was fine-tuned from another voice, open that voice's
   `MODEL_CARD` and repeat until a voice says "Trained from scratch".
3. Every dataset licence in the chain applies. The lessac base (`en_US-lessac-medium`) comes
   from a corpus limited to research use that excludes commercial use of the synthesis; many
   voices were fine-tuned from it.
4. Prefer voices on Piper's COMMERCIAL_USE list: every dataset in their chain is CC0, public
   domain, CC BY, CC BY-SA, Apache 2.0, or a custom licence that permits commercial use.
5. Check the copy on disk: voices retrained to drop the lessac base kept their names, and a copy
   downloaded before the retrain is still the old version. Its `MODEL_CARD` says which.
6. CC BY in the chain (for example the hifi_tts_92 base) means attribution: put it in the
   credits.
7. If the voice file itself ships in the game (runtime TTS), ship its `MODEL_CARD` with it; the
   `.onnx.json` config carries no licence information.

Record the result in `voice_licence`, for example
`Piper <voice>; chain CC0 per MODEL_CARD; checked 2026-12-17`.

## Generating one WAV per line

Piper can write one WAV per input line:

```bash
python3 -m piper_tts -m <voice> --input-file lines.txt --output-dir wavs
```

Its files are numbered in input order by default, not named by id. Rename each output to
`<id>.wav` with a short script that reads the same id order as `lines.txt`, then convert to the
project format (mono, 48 kHz) with ffmpeg if the voice's native rate differs. Raw phonemes can
be inserted with `[[ ... ]]` blocks for names the voice mispronounces (Piper CLI page); copy the
fix into the line list's `pronunciation` column so an actor gets the same guidance.

## Kokoro and Chatterbox

More local engines for voices made during development. Neither belongs inside the game:
runtime speech is left out by `local-ai-runtime`.

| Engine | Licence | Size and hardware | Spanish | Notes |
|---|---|---|---|---|
| Piper | engine GPL-3.0-or-later; each voice has its own chain | small, CPU | several voices | default; licence chain per voice (above) |
| Kokoro-82M | code and weights Apache-2.0 | 82M parameters, small enough for a CPU (common practice) | `ef_dora`, `em_alex`, `em_santa`, no published grade | needs espeak-ng (GPL) installed as a tool; non-English voices may be thin |
| Chatterbox Multilingual v3 | MIT | 0.5B; the examples use a CUDA GPU | `es`, with Spain and Mexico packs | every output carries an inaudible PerTh watermark; open source but no longer updated after August 2026 |
| Qwen3-TTS 1.7B | Apache-2.0 | GPU | yes, one of ten languages | makes a voice from a description, then keeps it for every line; run by `ai_audio.py voice` (`audio-sourcing`) |
| XTTS v2, F5-TTS | weights non-commercial | | | do not use for a game that will be sold |

Kokoro (24 kHz output; resample to 48 kHz with ffmpeg):

```python
from kokoro import KPipeline
import soundfile as sf

pipeline = KPipeline(lang_code="e")  # "e" is Spanish; "a" American English
for i, (_, _, audio) in enumerate(pipeline(text, voice="ef_dora")):
    sf.write(f"{line_id}_{i}.wav", audio, 24000)
```

Install with `pip install "kokoro>=0.9.2" soundfile` plus the `espeak-ng` package. One input can
yield several chunks; join them with ffmpeg before naming the file `<id>.wav`.

Chatterbox Multilingual (`pip install chatterbox-tts`):

```python
import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

model = ChatterboxMultilingualTTS.from_pretrained(device="cuda", t3_model="v3")
ta.save(f"{line_id}.wav", model.generate(text, language_id="es"), model.sr)
```

Its voice cloning from a reference recording falls under the consent rules below. Record the
watermark in `voice_licence` (for example `Chatterbox v3 MIT; PerTh watermark; checked
2026-12-18`) so the disclosure is accurate.

## Commercial services

- Read the current terms for three things: commercial use of the output, use inside a
  distributed game, and what happens to rights if the subscription ends.
- Save a copy or a dated link of the terms with the project; terms change.
- Prefer stock voices the service says are licensed for commercial use over community or
  user-uploaded voices, whose rights are harder to trace.
- Never upload a real person's recordings to clone them without that person's written consent
  (see below), whatever the service's own rules say.

## Voice cloning and consent

- Never clone or imitate a real person's voice without their written consent: not a friend,
  not an actor from another game, not a celebrity. This holds for placeholders too, because
  placeholders leak into builds, trailers and streams.
- The consent says: whose voice, which project, which uses (placeholder, release, marketing,
  sequels), for how long, payment, and how to withdraw.
- Keep the signed document; put its file name or contract id in `consent_ref`. The checker
  refuses a line with `cloned_from` and no `consent_ref`.
- Sound-alikes of a famous voice are a legal risk even without cloning; avoid them.

## Union performers

The SAG-AFTRA 2025 Interactive Media Agreement (approved by members in July 2025) requires the
performer's consent for a digital replica of their voice, with a reasonably specific description
of the intended use, and usage reports from the producer (per the union's published summary and
law-firm summaries of it). Projects that hire union performers follow that agreement in full;
read the current text with the union or a lawyer.

## Store disclosure

- Steam: the Content Survey asks about AI-generated content. Pre-generated content (made with AI
  during development) is disclosed and reviewed like other content; live-generated content (made
  while the game runs) is also disclosed, with the guardrails that stop it producing illegal
  content (Steamworks Content Survey page).
- In January 2026 Valve reworded the survey to focus on AI content that ships with the game and
  is consumed by players, and on marketing material; AI tools used only for efficiency behind
  the scenes are not its focus (reported by PC Gamer). Shipped synthetic voice lines are content
  players hear, so disclose them.
- itch.io has its own AI disclosure field (`itch-publish`). Other stores: check their current
  rules at submission (`release-checklist`).
- The checker lists every `tts` line that is not a placeholder under `ai_disclosure`; copy the
  count and the characters into the disclosure text.

## Recording it in the line list

| Column | Value for a TTS line |
|---|---|
| `voice` | `tts` |
| `voice_licence` | engine or service, voice, licence chain, date checked |
| `placeholder` | `yes` until an actor replaces it |
| `cloned_from` | the real person, only if the voice imitates one |
| `consent_ref` | the signed consent, required with `cloned_from` |

## Placeholder workflow

1. Generate every voiced line with one or two TTS voices; mark them `placeholder` `yes`.
2. Build timing, subtitles, lip sync and the mix around them.
3. Record actors from the same line list; drop each take in as `<id>.wav`, set `voice` to
   `actor` and `placeholder` to `no`.
4. Rerun the checker and regenerate cues and lip sync: real takes are longer or shorter.
5. Before release the checker's placeholder warning must be empty, or the remaining TTS lines
   become release lines with a licence and a disclosure.

## Checklist

- Every `tts` line has `voice_licence` with the full chain checked.
- No cloned voice without signed consent on file.
- Placeholders replaced, or promoted to release lines on purpose.
- Store disclosure filled from the checker's `ai_disclosure` list.
- CC BY voices credited.
