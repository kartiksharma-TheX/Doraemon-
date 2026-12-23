# Dialogue craft

Contents: subtext techniques · scene shapes · bark sets · barks in context · conversations
during play · choices that are remembered · humour · localisation notes · voice recording notes

## Subtext techniques

- **Deflection**: the character answers a different question.
- **Action over statement**: they do something that shows the feeling (put the gun down, keep
  polishing the glass).
- **Understatement**: a small word for a big event ("Bit of a mess.").
- **Repetition with a change**: a phrase from earlier returns with new meaning.
- **Silence**: an empty choice or a pause the player controls.

## Scene shapes

| Shape | Use |
|---|---|
| Negotiation (each side wants something) | Most quest-giver scenes |
| Interrogation (one side hides something) | Investigation, mystery |
| Confession (a want finally said aloud) | Turning points; use rarely |
| Argument (two values collide) | Faction choices, companion conflict |
| Banter (relationship, no plot) | Travel, idle moments; keep interruptible |

Start late, end early: enter the conversation at the first line that matters and leave as soon as
the want is resolved (common screenwriting practice).

## Bark sets

Per enemy or NPC type, write sets for: idle, notice (suspicious), spotted, lost target, search,
hurt, ally down, reloading or recovering, victory, flee. At least three variations each (common
practice), from mild to intense. Barks double as gameplay information: "Reloading!" tells the
player there is an opening, so write them to be heard, not read.

## Barks in context

A bark set is a situation plus a condition. Write the condition in the context column, so
`dialogue-systems` can pick the right set:

| Situation | Condition examples | Tells the player |
|---|---|---|
| hurt_low | the speaker is below a quarter of health | this enemy is close to breaking |
| ally_down | an ally of the speaker was just defeated | the fight is turning |
| player_hesitates | the player has not acted for several seconds in a fight or a puzzle | a hint, from a companion |
| player_hidden | the enemy lost sight of the player | stealth is working |
| callback | a flag from an earlier choice is set | the world remembers |
| repeat_fail | the player failed the same thing twice | a hint, never mockery |

- Give every set a priority (danger first, flavour last) and a cooldown; the runtime never plays
  the same line twice inside a minute and never repeats the last variant (implementation in
  `dialogue-systems`; measured by `narrative-review play`).
- Companion hints after hesitation escalate: a nudge, then a direction, then the answer.
- One speaker barks at a time; overlapping barks cancel each other out.

## Conversations during play

- Prefer walk-and-talk: the conversation plays while the player keeps control.
- Write every line to survive interruption: when combat or a pickup cuts in, the runtime stops
  at the end of the line and resumes with a bridge line ("Where was I?" and the topic).
- Write one or two bridge lines per conversation that can be interrupted.
- Keep the information the player needs for the next action out of interruptible banter; put it
  in the objective or on screen too.
- The player does not read: one idea per line, at most two subtitle lines, the key word near the
  start of the line.

## Choices that are remembered

- Each meaningful choice sets a flag; at least one later line, bark or object reads it (a
  callback). A choice with no callback is labelled as flavour or cut.
- Name the callback in the choice line's context ("sets helped_<character>; echoed in
  bark.<character>.callback.*").
- Callbacks are cheap and powerful: one line three hours later proves the game listened.

## Humour

- Humour comes from character (want against obstacle, a voice pushed to its edge) and situation,
  not from jokes pasted on. Write the straight line first, then find the character's angle on it.
- Rule of three, understatement and callbacks work across languages better than puns.
- Never undercut a serious beat the bible marks as one; humour after it, as release, is fine.
- Barks can be funny only when they still carry their gameplay information.
- Give translators the intent of every joke in the context column and allow a different joke.

## Choice wording

- Write what the protagonist says or does, not a summary ("Lie about the map", not "Deception").
- Show tone: icons or short tags (`[Lie]`, `[Threaten]`) help when the line is ambiguous.
- Keep options parallel in length so none looks like the "right" one.
- Mark choices that end the conversation or have lasting effects when the genre expects it.

## Localisation notes

- One full sentence per id; no concatenation.
- Named placeholders with a comment saying what they contain and an example value.
- Context column for every ambiguous line: who speaks to whom, tone, whether it is a question.
- Separate lines for gender and plural variants when target languages need them.
- Avoid puns and idioms that the plot depends on; if needed, explain them in context for
  translators.
- Expect expansion: many languages run longer than English, so leave space in UI and avoid
  tight character limits on story text (common practice).

## Voice recording notes

- Script export by character, in scene order, with context and the previous line.
- Mark efforts (grunts, breaths) as their own ids.
- Record barks with several intensities.
- Keep ids identical between script, audio files and subtitles.
