---
name: audio-mix
description: >
  Mixes a game to a measurable standard: bus layout, dialogue as the anchor, ducking, variations
  for repeated sounds, and loudness of the full mix against platform targets (-24 LUFS console,
  -18 LUFS mobile, true peak -1 dBTP, loudness range 20 LU, 30-minute capture), verified with
  forjia's loudness tools and a mix check script. Use for "the mix is muddy", "too loud", "can't
  hear dialogue", loudness, mastering or a mix review. Not for engine audio APIs and adaptive
  music code (use audio-design or the engine audio skill) or composing music (use adaptive-music).
---

# Audio mix

Delivers a mix sheet (`mix-sheet.csv`: buses, default gains, ducking, variations) and a measured
full-mix capture that meets the platform loudness recommendation. The mix is judged on a recording
of real gameplay, not on single files: each sound can be fine on its own and the game still too
loud, too quiet or too dynamic. Engine implementation (buses, sliders, sidechains, randomisers) is
handed to `audio-design` and the engine audio skill.

## When to use

- Setting up the mix structure at the start of audio work.
- Players cannot hear dialogue, the game is louder or quieter than others, sounds repeat
  noticeably, or the mix pumps or clips.
- Before a milestone or release: measure the mix against the target.

**Not this skill:** engine bus and slider code, sidechain setup and beat sync (`audio-design`,
`godot-audio`), importing and compressing audio files (`audio-to-engine`), creating sound
effects (`audio-sfx`), composing (`music-production`), structuring music (`adaptive-music`),
barks and lines (`dialogue-writing`).

## Inputs

1. `game.yaml`: `targets` (console/PC vs mobile decides the loudness target), `scope`, engine and
   any audio middleware.
2. The sound list or folder; dialogue lines if voiced.
3. `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
   still open.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What overall sound do you want? | Punchy and clear (action and arcade games) / Cinematic and wide: quiet moments, big hits / Calm and soft (cosy or puzzle games) | *Always*, before step 1 |
| Where will people mostly listen? | TV or PC at home (-24 LUFS, the console and PC target) / Phones and handhelds (-18 LUFS, the mobile target, louder) | *Always*, before step 8, when `game.yaml` `targets` does not say |
| When everything plays at once, what must stay clear? | Dialogue first, then threats and player feedback / Threats and player feedback first (little or no dialogue) / Music first (music-driven or rhythm games) | Before step 2 |
| How much should music drop when someone speaks? | Gently, about -6 dB (speech clear, music still there) / Strongly (clearest speech, music nearly gone) / Not at all (music stays constant) | Before step 4, when the game has dialogue |

## Workflow

1. **Bus layout** from `assets/mix-sheet.csv`, shaped by the overall-sound card: master ← music, sfx
   (player, world), dialogue, ui. Every sound goes through a bus so settings sliders and ducking
   work.
2. **Anchor on the priority card's answer** (dialogue by default). Set dialogue first at a
   comfortable level, then fit everything else around it; dialogue intelligibility outranks music
   and ambience.
3. **Priorities.** Rank sound categories by gameplay importance (threat cues and player feedback
   above ambience) and give the top ranks their own space in level and frequency.
4. **Duck** (strength from its card) music and ambience under dialogue and, if needed, under big
   impacts. Start from the values in the mix sheet and tune by ear; avoid pumping (slow enough
   release).
5. **Variations** for repeated sounds (footsteps, impacts, weapon fire): several takes with small
   random pitch and volume offsets and no immediate repeats. Implementation through
   `audio-design`.
6. **Prepare assets**: normalise single files to their category's working level (Defaults)
   with `forjia audio normalize IN --target -18 --peak -1 --out OUT` before mixing (a per-file
   working level, not the mix target; one per category, kept for the whole project).
7. **Capture the mix**: record at least 30 minutes of representative gameplay (combat,
   exploration, dialogue, menus) from the game's output.
8. **Measure**: `forjia audio report capture.wav > report.json`, then
   `forjia review loudness capture.wav --platform console|mobile|pc` and
   `python scripts/check_mix.py report.json --platform console`.
9. **Adjust the mix, not the master**: move bus gains until integrated loudness lands in range,
   rather than squashing the master with a limiter; re-capture and re-measure.
10. Record the final values in the mix sheet and hand engine changes to `audio-design`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Integrated loudness, console/home and PC | -24 LUFS ±2 LU | PlayStation recommendation, via Audiokinetic (Feb 2024); also Sony ASWG-R001 |
| Integrated loudness, mobile/portable | -18 LUFS ±2 LU | Same |
| True peak | ≤ -1 dBTP | Same |
| Loudness range | ≤ 20 LU | PlayStation recommendation, via Audiokinetic |
| Measurement | ≥ 30 minutes of representative gameplay | PlayStation recommendation, via Audiokinetic |
| No platform standard | Measure reference titles in the genre and match them | Audiokinetic |
| Mix anchor | Dialogue | Common practice |
| Ducking start | Music -6 dB, ambience -3 dB under dialogue; attack ≈ 100 ms, release ≈ 400 ms | Common practice; tune by ear |
| Variations for repeated sounds | 4 or more takes plus pitch/volume randomisation, no immediate repeat | Common practice |
| Per-file working level | One target per category with `forjia audio normalize`; -18 LUFS integrated, -1 dBTP for longer sounds (`audio-sfx`) | Common practice; ForjIA toolkit |
| Dialogue working level | -18 LUFS integrated per line, -1 dBTP, the same for every line and character; this skill owns it, `voice-and-dialogue-audio` applies it | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Buses and sliders, dialogue audible, no clipping. One short capture measured. |
| indie | Mix sheet, ducking, variations, 30-minute capture passing both gates. |
| aa | Mix passes per milestone, dynamic mix snapshots per game state, review on TV speakers, headphones and handheld. |
| aaa | Dedicated mix stage, per-platform loudness profiles, automated capture-and-measure in soak tests, dynamic range options for players (night mode, wide). |

## Review gate

- **Loudness and peak** (always before a milestone): `forjia review loudness CAPTURE.wav
  --platform console|mobile|pc`. Pass: `"ok": true`; integrated loudness within ±2 LU of the
  target and true peak at or below -1 dBTP.
- **Range and length** (indie and up): `forjia audio report CAPTURE.wav > report.json` then
  `python scripts/check_mix.py report.json --platform console [--minutes N] [--json]`. Pass:
  exit 0; also loudness range ≤ 20 LU and a capture of at least 30 minutes.
- **Dialogue check** (always with dialogue): during the capture's loudest combat, a listener who
  did not write the lines repeats three lines correctly.

## Gotchas

- Measuring single files and calling the mix done → the sum is louder → measure a gameplay
  capture.
- A 2-minute capture of the menu → unrepresentative → 30 minutes across all game states.
- Fixing loudness with a hard limiter on master → flat, tiring sound and pumping → move bus
  gains.
- Music mastered like a streaming release (around -14 LUFS) → the game is too loud next to
  others → the game target is the whole mix at -24 (console) or -18 (mobile).
- Ducking with fast release → music breathes after every line → slower release or lower ratio.
- One footstep sample → machine-gun repetition → several takes and randomisation.
- Every sound "important" → nothing stands out → rank categories and give way to the top ones.
- "What feel do you want?" asked openly → a non-expert stalls → ask the overall-sound card with
  concrete options, plus "Other".
- Loudness range far above 20 LU → players ride the volume knob → compress quiet-to-loud jumps at
  bus level or raise quiet scenes.

## Resources

- `assets/mix-sheet.csv`: bus layout and starting ducking and variation values.
- `scripts/check_mix.py`: loudness range and capture-length check on a `forjia audio report`
  output.
- `references/mix-practice.md`: read when building buses for a specific genre, setting snapshots
  per game state, or preparing a capture session.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `spatial-audio`: attenuation, occlusion, reverb zones and voice limits.
