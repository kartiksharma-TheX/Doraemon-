---
name: audio-sourcing
description: >
  Decides what makes every sound of a game, from a tiny pixel game to a photorealistic open world:
  reads the look, the scope and the computer, names the sound world (chip, retro, designed,
  realistic) and gives the order of sources for effects, ambience, music and voice, always ending
  in a generator that needs nothing installed. Runs open AI audio models (Stable Audio, ACE-Step,
  Kokoro, Qwen3-TTS) on the person's computer when they agree. Use for "the sound is too basic",
  "realistic sound", "AI music", "AI voices". Not for making one effect (use audio-sfx).
---

# Audio sourcing

Every game sounds like its own size and look. This skill picks the sound world and, for effects,
ambience, music and voice, the first source that fits the game and works on this computer. A small
pixel game is not loaded with recordings and models it does not need, and a big realistic game does
not stop at beeps. AI models are an extra the person agrees to; without them every part still has a
source.

## When to use

- At the start of the audio direction of any game, and in a one-shot run's `audio-direction`,
  `sfx`, `music` and `voice` tasks.
- The sound feels too simple, too heavy or from another game than the picture.
- The person asks for AI-made effects, music or voices, or which tool to use for sound.

**Not this skill:** making effects (`audio-sfx`), composing (`music-production`), voice lines and
consent (`voice-and-dialogue-audio`), what each sound should be (`audio-design`, `game-soul`),
speech made while the game runs (`local-ai-runtime`).

## Inputs

- `.forjia/brief.json`: `style_family`, `scope`, `content`, `allowed`; or `game.yaml`.
- A saved `forjia env detect` result, for memory and graphics card.
- `docs/style-bible.md`, Sound and Music sections: they win over the family's default world.
- `.forjia/decisions.json`: choices already made.

## Decision points

Decision cards (`decision-cards`). In a one-shot run (`collaboration.mode: oneshot` or `phased`)
ask nothing after the kickoff: take the brief's answer; with no answer do not use AI models, and
record it with `"auto": true`.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| May I use free AI models on your computer for sounds my own tools cannot make well? | No: free recordings and my own generators (nothing to declare) / Yes: more realistic music, voices and places; the store page must say it, and the download takes several GB | At step 2, only when `offer` is not empty; store as `allowed.ai_audio` |

## Workflow

1. **Route.** `forjia env detect > .forjia/env.json`, then
   `python scripts/audio_route.py --brief .forjia/brief.json --env .forjia/env.json`. Without a
   brief use `--style-family` and `--scope`. When the bible sets another sound world (pixel art with
   a recorded orchestra), add `--world`.
2. **Offer the models** once if `offer` is not empty, then run step 1 again with the answer
   (`--ai yes|no`, or `allowed.ai_audio` in the brief).
3. **Write it down** in `docs/audio-direction.md`: the world, its finish, the ambience layers and
   the source order per part. Every audio task reads it, so the whole game uses one finish.
4. **Make each sound from the first source that works**, and note why the earlier ones did not:
   - `library` (ForjIA's own recordings), `chip-synth` and `kit`: `audio-sfx`. `cc0`:
     `free-assets`. `composed`: `music-production`.
     `babble`, `actor` and `tts:`: `voice-and-dialogue-audio`.
   - `ai:<model>`: [the models reference](references/ai-models.md), then `python
     scripts/ai_audio.py setup <model>` and `sfx`, `music` or `voice`. If it fails (exit 1 or 3),
     take the next source; never wait for it.
5. **Match them.** Put every source through the same processing: finish, room, loudness. A
   recording beside a kit sound must not sound like another game.
6. **Declare.** With AI files, `python scripts/ai_audio.py disclosure <audio folders>`: its text
   goes to the store task and `CREDITS.md`.

## Defaults

| World | Looks | Effects | Ambience | Music | Voice |
|---|---|---|---|---|---|
| chip | pixel art, 8 and 16-bit console | `sfx_synth.py`, then the kit's `chip` finish | none or one quiet loop | composed, `--sound chip` | babble |
| retro | early 3D | kit `retro`, then CC0 | one loop per area | composed | babble, Piper |
| designed | low poly, cartoon, toon, voxel, illustrated, HD-2D and similar | kit `designed`, then CC0 | one or two loops | composed, `--sound studio`; an AI bed from aa | babble at small scope, speech from aa |
| realistic | realistic, stylised realism, noir | recordings: ForjIA's library, CC0, AI; the kit alone only without ffmpeg | a bed, a middle layer and random one-shots | AI from indie, else composed | actors from aa, AI speech, Piper |

The map is common practice (`assets/sound-worlds.json`). A model is used only where
`assets/ai-models.json` says this computer can run it.

## Depth by scope

| Scope | What changes |
|---|---|
| jam | ForjIA's own generators and recordings, in one finish; no model, no download. A realistic game uses recordings at this size too. |
| indie | More CC0 recordings for a realistic game; AI models offered only for that look. |
| aa | AI beds and speech also for designed looks; layered ambience per area; actors for main roles. |
| aaa | Recordings, actors and composers first; AI and the kit for placeholders, variations and minor sounds. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Route recorded | `docs/audio-direction.md` | names the world, the finish and a source per part, as `audio_route.py` printed |
| Models allowed | `python scripts/ai_audio.py disclosure <audio folders>` | no AI file unless the person agreed; every one listed for the store |
| Realistic games play recordings | `python scripts/check_sound_sources.py <project>` | exit 0: no oscillator or noise made by the code, audio files present |
| One sound world | the guardian hears effects, a cue and a voice together | accepted as one game |
| Files | `forjia asset check audio --strict` | exit 0 |

## Gotchas

- **A tiny game with a cinematic soundtrack** → the biggest tool was used because it was there →
  follow the world; chip and retro never take AI models.
- **A realistic game that beeps** → `sfx_synth.py`, or oscillators and noise in the game's code →
  recordings from the library, with ambience in every area; `check_sound_sources.py` finds it.
- **AI music will not loop or line up with layers** → the model decides the real tempo → use it for
  beds and compose what must line up.
- **The run waits for a download or an account** → the model was treated as required → take the next
  source and list the step in the report.
- **`ai_audio.py` exits 3 with "Hugging Face refused"** → the terms were not accepted → the person
  accepts them and sets `HF_TOKEN`.
- **AI use found at the store form** → nobody kept a list → the `.ai.json` files and `disclosure`.

## Resources

- `scripts/audio_route.py`: the sound world and the source order; run at steps 1 and 2.
- `scripts/check_sound_sources.py`: a realistic game that makes its sounds in code fails; run
  before the sound task ends.
- `scripts/ai_audio.py`: `models`, `setup`, `sfx`, `music`, `voice`, `disclosure`; run at steps 4
  and 6. `ai_voice_worker.py` runs inside the voice models' environment.
- [Open audio models](references/ai-models.md): read before step 2's card and before the first
  generation: licences, account steps, prompts, what to declare.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `art-style-profiles`: the style family this skill reads.
- `audio-mix`: levels once everything is in the game.
- `release-checklist`: the store's AI form.
