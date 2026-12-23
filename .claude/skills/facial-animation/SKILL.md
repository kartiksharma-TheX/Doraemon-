---
name: facial-animation
description: >
  Makes faces act in cutscenes and dialogue: an expression sheet per character built on facial
  action units, a mouth-shape set and lip sync generated with Rhubarb Lip Sync and checked by a
  script, blinks, eye darts and gaze that make characters feel alive, and acting choices that
  follow the line's subtext. Covers 2D mouth swaps, 3D blend shapes and bones. Use for lip sync,
  "the faces look dead", expressions, eyes and blinking, or dialogue close-ups. Not for body
  animation (use animation), rigging the face (use blender-rigging-anim) or recording voices (use
  voice-and-dialogue-audio).
---

# Facial animation

Delivers, per speaking character, an expression sheet (`assets/expression-sheet.md`), a mouth
shape set, lip-sync tracks that pass `scripts/lipsync_check.py`, and a face layer (blinks, gaze,
micro-motion) that runs under every dialogue. Close-ups read the emotion the line means, not
only the words.

## When to use

- Any game with dialogue on screen: close-ups, talking heads, portraits or 3D faces.
- "The faces look dead", "the mouth flaps", "lip sync is off", "eyes stare".
- Creating expressions, mouth shapes or blend shapes for a character.
- Planning which lines get full facial animation and which get an automatic pass.

**Not this skill:** body and gesture animation (`animation`), building face rigs and shape keys
(`blender-rigging-anim`), voice recording, synthesis and subtitles
(`voice-and-dialogue-audio`), the dialogue text (`dialogue-writing`), character visual design
(`character-design`).

## Inputs

1. `game.yaml`: `dims`, `art_style` (and `style_family`), engine, `scope`.
2. The character sheets (`character-design`) and the face rig or sprite set if they exist.
3. Dialogue lines with their voice files (`voice-and-dialogue-audio`) and the scene's emotion
   (`dialogue-writing`, shot list).
4. `.forjia/decisions.json`. Ask only the open cards below; choose shape sets, tool flags,
   blink timings and curves yourself.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief, the
style or the scope implies, else the recommended one, and record it with `"auto": true`. A
watch-through of a scene that waits on the person goes to a fresh reviewer agent, which checks the
captures and the lip-sync report (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How expressive should faces be? | Readable and stylised: clear, slightly exaggerated / Subtle and realistic / Iconic: few shapes, like a mascot | *Always*, before step 1 |
| How detailed should lip sync be? | Automatic lip sync for all lines, hand polish for key scenes / Simple open-close mouth / Full hand animation for every line (costly) | *Always*, before step 3 |
| Which lines get close-up acting? | Story-critical scenes only / All cutscenes / Every line, including in-game barks | Before step 6, at indie and up |

## Workflow

1. **Expression sheet**: for each character, six core emotions plus the character's own ones
   (smug, worried, stubborn), each built from facial action units (brow, lids, cheeks, mouth
   corners) at the expressiveness card's strength (`references/face-acting.md`). Fill
   `assets/expression-sheet.md` with a drawing, render or shape-key list per row.
2. **Mouth set**: draw or sculpt Rhubarb's basic shapes A to F, and G, H and X if budget allows;
   for 3D, map them to blend shapes or bones (a mapping to visemes or ARKit-style shapes is in
   the reference). Silhouette test each shape at the camera's distance.
3. **Generate lip sync** with the detail card: `rhubarb -f json -o line.json line.wav`, adding
   `--dialogFile line.txt` (the written line) for better accuracy, and
   `--extendedShapes` set to the optional shapes that exist (for example `GX`, or `""` for none).
4. **Check each track**: `python scripts/lipsync_check.py line.json --fps 30 --shapes
   A,B,C,D,E,F,X`. Fix gaps, flicker (too many one-frame shapes) and open endings before import.
5. **Import** into the engine: 2D swaps a mouth sprite per cue; 3D keys blend shapes with short
   blends (about 1 to 3 frames, common practice) instead of hard switches. Offset the mouth a frame
   or two early if it looks late; people notice late lips more than early ones.
6. **Act the line** with the close-up card: pick the subtext (what the character feels, not
   says) and key the expression changes on the thought, a little before the words. Eyes and brows
   lead, mouth follows.
7. **Face layer** under every line: blinks at a natural rate, extra blinks at thought changes,
   eye darts between targets, gaze to the listener, small head motion. Never a frozen face.
8. **Capture** the close-ups with `forjia engine capture` at key moments; compare with the
   expression sheet.
9. **Polish** only the lines the close-up card marked; the rest keep the automatic pass.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Mouth shapes | Rhubarb's A-F minimum; G, H, X optional | Rhubarb Lip Sync documentation |
| Minimum shape hold | 2 frames at 30 fps; at most 20 % shorter cues | `lipsync_check.py` defaults, common practice |
| Blend between mouth shapes (3D) | 1 to 3 frames | Common practice |
| Spontaneous blink rate | About 15 to 20 per minute at rest, fewer when focused or reading | Bentivoglio et al. 1997 (mean ≈ 17/min at rest) |
| Blink duration | About 0.1 to 0.4 s, close faster than open | Common practice from physiology literature |
| Expression timing | Expression changes start before the line that motivates them | Common practice (animation acting) |
| Coding expressions | Facial Action Coding System action units | Ekman and Friesen, FACS (1978) |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Open-closed mouth or 3 shapes driven by audio volume; blinking. |
| indie | Expression sheet per speaking character, Rhubarb lip sync checked by the script for every voiced line, blinks and gaze layer. |
| aa | Extended mouth set, hand-polished key scenes, eye darts and micro-expressions, facial capture where budget allows. |
| aaa | FACS-based rigs, performance capture with cleanup, per-language lip sync for localised voices, facial review per scene. |

## Review gate

- **Lip-sync check** (indie and up, every voiced line): `python scripts/lipsync_check.py
  line.json --shapes LIST --json`. Pass: exit 0.
- **Expression read** (indie and up): show each expression capture without context to a fresh
  reviewer agent or the person. Pass: they name the intended emotion for each core expression.
- **Scene watch** (aa and up): captures or a recording of each key scene; no frozen face longer
  than about 4 s (common practice) and the mouth closes on bilabials (M, B, P).

## Gotchas

- Mouth flapping on every syllable → chattering, unreadable lips → drop one-frame shapes; the
  check limits them.
- Lips late against the audio → feels dubbed → shift the track one or two frames earlier.
- Open mouth at the end of a line → characters freeze mid-word → end every track on A or X.
- Perfect lip sync, dead eyes → uncanny → the eyes and brows carry emotion; add blinks, darts and
  gaze changes.
- Symmetric expressions → mask-like faces → add slight asymmetry in brows and mouth corners.
- Extended shapes used but never drawn → missing sprite or snapping → limit Rhubarb's
  `--extendedShapes` to what exists; the check reports the fallback.
- Localised voices reuse the original lip sync → mismatched mouths → regenerate tracks per
  language (`localization`).

## Resources

- `assets/expression-sheet.md`: per-character expressions with action units and notes.
- `assets/lipsync-sample.json`: a Rhubarb-format track that passes the check.
- `scripts/lipsync_check.py`: checks a Rhubarb JSON or CSV track.
- `references/face-acting.md`: read when building expressions, mapping mouth shapes to blend
  shapes, or acting a line.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `cinematography`: close-up lenses and focus on the eyes.
