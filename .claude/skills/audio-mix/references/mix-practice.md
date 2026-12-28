# Mix practice

Contents: bus layouts by genre · snapshots per game state · priority and voice limits ·
capture session · reading the report

Layouts and values here are common practice starting points; the gates decide.

## Bus layouts by genre

| Genre | Extra buses | Notes |
|---|---|---|
| Shooter | weapons (player / enemy), impacts, foley | Enemy weapon cues carry gameplay information; keep them audible |
| Action-adventure | combat, traversal, creatures | Duck ambience in combat |
| Narrative / adventure | voice, ambience beds, music | Dialogue anchor; generous ducking |
| Strategy / sim | ui, alerts, unit voice | Alerts above everything; limit simultaneous unit voices |
| Horror | ambience, stingers, creature | Wide dynamic range by design; still keep loudness range ≤ 20 LU |
| Mobile casual | ui, sfx, music | Mobile target -18 LUFS; test on the device speaker |

## Snapshots per game state

Define a snapshot (a set of bus gains and effects) per state: exploration, combat, dialogue,
cutscene, pause menu, low health. Blend between them over a short time. Pause menus usually low-
pass the game buses rather than stopping them.

## Priority and voice limits

- Give each category a priority; when the voice limit is reached, drop the lowest.
- Limit instances per sound (for example, a few simultaneous footsteps) so crowds do not sum to
  noise.
- Distance attenuation per category: gameplay cues stay audible further than decoration.

## Capture session

1. Build with final mix settings, master at default, player sliders at default.
2. Record the game's output (system loopback or the engine's recorder) as WAV for at least 30
   minutes.
3. Cover every state in proportion to how players experience them: combat, exploration,
   dialogue, cutscenes, menus.
4. Note timestamps of states so problems can be located.

## Reading the report

- `forjia audio report` prints integrated loudness (LUFS), true peak (dBTP) and loudness range
  (LU) per file.
- Too quiet or too loud overall → move bus gains together.
- True peak over -1 dBTP → find the transient (explosions, gunfire) and lower that bus or add a
  bus limiter.
- Loudness range too high → quiet exploration far below combat; raise ambience beds or tame the
  loudest bus.
