---
name: storyboard-and-previs
description: >
  Plans scenes before they are built: thumbnails and storyboard panels with camera and staging
  notes, an animatic with timed panels, temp dialogue and music, edited with film grammar (cut
  motivation, match cuts, J and L cuts, rhythm), then previs in the engine with grey blocking and
  real cameras. A script checks timing, dialogue fit, transitions and the link to the shot list,
  and builds an ffmpeg animatic. Use for "storyboard the intro", animatics, previs, editing a
  cutscene or "the scene drags". Not for camera lenses (use cinematography) or in-engine shot
  rules (use cinematics-and-camera).
---

# Storyboard and previs

Delivers, for each cinematic scene, a storyboard (panels with camera, action and sound notes), an
animatic (`assets/animatic.csv` plus panel images) that passes `scripts/animatic_check.py` and
plays as a video, and an in-engine previs that matches it. Problems of pacing, clarity and
staging are found while they are cheap: in drawings, not in finished animation.

## When to use

- Before building any cutscene, intro, ending, trailer sequence or scripted reveal.
- "The scene drags", "the cut feels wrong", "nobody understood what happened".
- Turning a script into shots, or timing dialogue against music.
- Blocking a scene in the engine with grey models and cameras before final art.

**Not this skill:** shot sizes, the 180-degree rule, skips and hand-off rules
(`cinematics-and-camera`), lenses and camera moves (`cinematography`), the dialogue text itself
(`dialogue-writing`), music composition (`music-production`), the trailer's marketing plan.

## Inputs

1. The script or beat outline of the scene (`dialogue-writing`, `worldbuilding-and-story`).
2. `game.yaml`: engine, `dims`, `scope`, `art_style`; and the shot list from
   `cinematics-and-camera` if one exists.
3. Temp audio: recorded or synthetic dialogue (`voice-and-dialogue-audio`) and a temp music cue.
4. `.forjia/decisions.json`. Ask only the open cards below; choose panel count, timings and
   transitions yourself.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
the shot list implies, else the recommended one, and record it with `"auto": true`. A viewing of
the animatic that waits on the person goes to a fresh reviewer agent, which watches the panels in
order and reports what it understood (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What rhythm should the scene have? | Measured: holds and few cuts / Fast: many short cuts, energy / Builds: slow start, faster to the climax | *Always*, before step 3 |
| How should the boards look? | Rough sketches or grey renders (fast) / Clean boards in the game's style (for showing others) | Before step 2 |
| What should the scene be timed to? | The dialogue / A music cue / Both: dialogue first, music cut to fit | Before step 5 |

## Workflow

1. **Beat the scene**: one line per beat (what changes), from the script. Mark the scene's one
   most important beat.
2. **Thumbnail** every beat: tiny frames, several options each, shapes and camera only. Choose
   by clarity at thumbnail size (`composition-and-framing`).
3. **Board the panels** with the rhythm and look cards: one panel per shot, extra key panels for
   camera moves or big actions. Each panel notes shot size, camera move with arrows, action,
   dialogue and sound. Draw with `art-2d`, render grey blocks with `blender-modeling`, or capture
   grey previs.
4. **Edit for meaning** (`references/editing-grammar.md`): every cut has a reason (a look, a
   sound, an action, a new idea); use match cuts to link ideas, J and L cuts to carry dialogue
   across cuts, holds for weight. Write the reason in `cut_reason`.
5. **Time the animatic** with the timing card: list panels in `assets/animatic.csv` with
   durations, dialogue, transition and audio; read dialogue aloud against the durations.
6. **Check it**: `python scripts/animatic_check.py animatic.csv --shots shot-list.csv
   --target-s 45`. It checks panel length, that dialogue fits, transitions, cut reasons, the total
   length and the link to the shot list.
7. **Render the animatic**: `python scripts/animatic_check.py animatic.csv --ffconcat
   animatic.txt`, then `ffmpeg -f concat -safe 0 -i animatic.txt -i temp_audio.wav -vf fps=24
   -pix_fmt yuv420p -shortest animatic.mp4`. Watch it with sound.
8. **Review**: a viewer (the person, or a fresh reviewer agent reading panels in order) retells
   the scene. Anything they missed gets a clearer panel, a longer hold or a cut.
9. **Previs in the engine**: grey models, real cameras and lens choices from `cinematography`,
   timed to the animatic, using the engine's sequencer (`cinematics-and-camera` step 9). Capture
   key frames and compare with the panels.
10. **Lock** the edit: the shot list, lens plan and animatic agree; changes after this point are
    expensive, so record them in the decision log.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Minimum panel on screen | 0.5 s (about 12 frames at 24 fps) | `animatic_check.py` default, common practice |
| Dialogue rate | ≈ 2.5 words per second (about 150 words per minute) | Common practice for conversational speech |
| Length tolerance | ± 10 % of the target length | `animatic_check.py` default, common practice |
| Panels per minute | ≈ 15 to 40, more for action | Common practice |
| Animatic frame rate | 24 fps video | Common practice |
| Cutscene length | As short as the beat allows; split scenes over about two minutes with control returns | Common practice, see `cinematics-and-camera` |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Beat list and rough thumbnails for the one key scene; no animatic. |
| indie | Boards and a checked animatic with temp audio for every cutscene; grey previs for the most complex one. |
| aa | Clean boards, animatics with temp music and voice, previs for every scene, edit locked before animation. |
| aaa | Story department boards, previs with mocap or virtual cameras, techvis for complex moves, editorial reviews at each stage. |

## Review gate

- **Animatic check** (indie and up): `python scripts/animatic_check.py animatic.csv --shots
  shot-list.csv --target-s N --json`. Pass: exit 0.
- **Retell test** (indie and up): a viewer who did not write the scene retells it from the
  animatic. Pass: the retelling names the most important beat.
- **Previs match** (aa and up): engine captures of key frames next to their panels; framing and
  timing match within one panel's length.

## Gotchas

- Boarding final-quality art first → slow, and nobody wants to change it → start rough.
- Every shot the same length → monotone rhythm → vary durations; hold on the important beat.
- Cuts with no reason → the scene feels choppy → write the cut reason; remove cuts that have none.
- Dialogue squeezed into short panels → rushed lines or clipped audio → the script flags lines
  that need more time.
- Animatic without sound → pacing feels wrong later → always cut against temp dialogue and music.
- Previs not linked to the shot list → final scene drifts from what was approved → keep shot ids
  the same in shot list, animatic and lens plan.
- Board shows something the engine cannot do cheaply → expensive surprises → check heavy moments
  in previs early.

## Resources

- `assets/animatic.csv`: panel list template linked to the shot list.
- `scripts/animatic_check.py`: timing, dialogue fit, transitions, shot-list link; `--ffconcat`
  writes the ffmpeg input for the animatic video.
- `references/editing-grammar.md`: read when choosing transitions, setting rhythm or fixing a
  scene that drags or confuses.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `music-production` and `adaptive-music`: the cue the edit is timed to.
