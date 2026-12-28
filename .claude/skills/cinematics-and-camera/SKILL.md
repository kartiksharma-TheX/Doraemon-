---
name: cinematics-and-camera
description: >
  Plans in-engine cutscenes and scripted camera moments: shot grammar (sizes, angles, coverage),
  the 180-degree rule, keeping the player in control where possible, skippable scenes, pacing,
  and a clean hand-off back to the gameplay camera, recorded in a shot list a script checks. Use
  for cutscenes, cinematics, intros, boss reveals, scripted camera moves or "the cutscene feels
  off". Not for gameplay camera code such as follow, orbit or deadzones (use camera-systems) or
  screen shake (use game-feel).
---

# Cinematics and camera

Delivers a shot list (`shot-list.csv`) for each cinematic moment, built with film shot grammar,
that keeps screen direction readable, gives control back as early as possible and returns to the
gameplay camera without a jump. The camera code itself belongs to `camera-systems` and the engine
skill; this skill decides what the camera shows and when.

## When to use

- Intros, story scenes, boss reveals, level fly-throughs, dialogue staging, ending sequences.
- Scripted camera moments inside gameplay (a door opening, a reveal while the player walks).
- A cutscene feels confusing, too long or disconnected from play.

**Not this skill:** follow, orbit, deadzones, collision and camera rigs (`camera-systems`), shake
and impact (`game-feel`), what the scene says (`dialogue-writing`), the ending's design
(`endings`), lighting the shot (`lighting-and-mood`).

## Inputs

1. The scene's story beat (story bible, story graph node or quest step) and its dialogue lines.
2. `game.yaml`: `dims`, `genre`, `scope`, engine (for the sequencer it offers).
3. The gameplay camera the scene starts from and returns to.
4. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should story scenes be told? | while playing: the player keeps control, the camera guides the eye / walk-and-talk: the player can move or look while it plays / cutscenes for big moments only | *Always*, before step 1 |
| What mood should this scene have? | the mood the story beat calls for, plus two contrasting ones (e.g. tense / tender / triumphant) | before step 3 |
| How long may this scene take? | as short as the beat allows / longer, a showcase moment for a key story beat | before step 5 |
| Should scenes have black cinema bars? | no, keep the full screen and HUD visible / yes, during cutscenes only | before step 9, when the scene has no player control |

## Workflow

1. **Decide the control level first** with the story-scenes card (Decision points), cheapest
   loss of control first:
   - **full**: player keeps control; camera hints only (look-at, framing, a slow-down zone);
   - **partial**: player can move or look while the scene plays (walk-and-talk);
   - **none**: a cutscene. Use it only for what the player cannot do or should not miss.
2. **Write the beat in one line**: what changes for the player after this scene. A scene without a
   change is a candidate to cut or make playable.
3. **Break it into shots** for the mood card (sizes and grammar in `references/shot-grammar.md`):
   establish (wide), relate (medium, over-the-shoulder), emphasise (close-up), react. Vary sizes
   between consecutive shots.
4. **Set the line of action** between the two main subjects and keep every shot on one side of
   it (the 180-degree rule) so characters keep their screen direction. To change sides, use a
   shot on the line or a camera move across it that the player sees happen.
5. **Time it**: a duration per shot, read the dialogue aloud against it, keep the scene as long
   as the length card allows.
6. **Make it skippable**: every shot without player control can be skipped; a skip jumps to the
   same end state (flags, positions, items) the full scene produces.
7. **Plan the hand-off**: the last shot ends close to the gameplay camera position, or blends to it
   over a short time; the player character faces the direction play continues in.
8. **Fill the shot list** from `assets/shot-list.csv` and check it:
   `python scripts/check_shot_list.py shot-list.csv`.
9. **Block in engine** (letterbox as the bars card chose) with the engine's sequencer (Godot
   AnimationPlayer, Unity Timeline with Cinemachine, Unreal Sequencer), capture key frames with
   `forjia engine capture` and review them with the user. Implementation details go to the engine
   skill and `camera-systems`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Control level | Highest the beat allows: full > partial > none | Common practice; see also `endings` on playable climaxes |
| Screen direction | 180-degree rule; cross only on a neutral shot or a visible move | Film grammar, common practice |
| Skipping | Every non-interactive scene is skippable and produces the same end state | Common practice; accessibility expectation |
| Pausing | Cutscenes can be paused | Common practice |
| Subtitles | On by default during scenes with speech | Common practice; sizes in `dialogue-writing` |
| Letterboxing | Optional; keep HUD-critical information visible when control is partial | Common practice |
| Hand-off | Short blend to the gameplay camera, not a cut, unless the cut is motivated | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Camera hints during play; at most one short skippable scene. |
| indie | Shot list per scene checked by the script; blocking captures reviewed. |
| aa | Storyboards or animatics, previs in engine, performance capture or keyed acting, editing pass. |
| aaa | Cinematics team pipeline: script → storyboard → previs → mocap → layout → lighting → final; shot lists tracked per milestone; localisation timing for all languages. |

## Review gate

- **Shot list** (indie and up; always when there is a cutscene): `python
  scripts/check_shot_list.py shot-list.csv [--json]`. Pass: exit 0; positive durations, valid
  shot sizes, no L↔R jump across the line of action without a neutral shot, every no-control
  shot skippable, a hand-off on the last shot of every scene.
- **Blocking captures** (indie and up): one capture per shot via `forjia engine capture` (or the
  engine's recorder), shown to the user. Pass: user approves framing and order.
- **Skip test** (always when a scene can be skipped): skip at three points (start, middle, last
  shot) and compare saved state with a full playthrough. Pass: identical flags and positions.

## Gotchas

- Long unskippable intro → players quit before playing → start with play, skippable scenes,
  pause support.
- Characters swap sides between shots → viewers lose who is where → keep to one side of the line;
  cross on a neutral shot.
- Hard cut from cutscene to gameplay camera behind a wall → disorientation → end the scene where
  the gameplay camera can take over and blend.
- Skip leaves flags unset → broken quests → skipping must apply the scene's end state.
- Every shot the same size → flat scene → vary wide, medium and close.
- "Do you want cutscenes?" asked as an open question → a non-expert stalls → ask a card with
  concrete ways to tell the scene, plus "Other".
- Gameplay event happens in a cutscene the player cannot affect → loss of agency → make it
  playable or show it in a partial-control moment.

## Resources

- `assets/shot-list.csv`: blank shot list for one scene.
- `scripts/check_shot_list.py`: run after every shot-list change.
- `references/shot-grammar.md`: read when choosing shot sizes, angles and moves, staging
  dialogue, or planning playable cinematic moments.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `cinematography`: lens, focus, shutter and camera moves per shot (the lens plan).
- `storyboard-and-previs`: boards, animatic and previs before the shot list is built.
- `composition-and-framing`: what goes where inside each frame.
- `facial-animation`: lip sync and expressions in dialogue close-ups.
- `animation`: performance in the scene.
