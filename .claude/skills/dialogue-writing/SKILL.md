---
name: dialogue-writing
description: >
  Writes game dialogue: a distinct voice per character, subtext, barks, branching conversations
  and choice text, with lines short enough for subtitles and safe to localise. Delivers a line
  table with stable ids and checks it for subtitle length, reading speed and placeholder safety.
  Use for dialogue, conversations, barks, NPC chatter, choice wording, "characters all sound the
  same" or subtitles that overflow. Not for the dialogue runtime in Ink, Yarn or JSON (use
  dialogue-systems) or the story itself (use worldbuilding-and-story).
---

# Dialogue writing

Delivers dialogue as a line table (`lines.csv`: id, speaker, text, context, duration) plus a voice
sheet per speaking character. Every line has a stable id for localisation and voice recording,
fits a two-line subtitle, and sounds like the character who says it. Implementation (Ink, Yarn,
JSON runner, conditions) is handed to `dialogue-systems`.

## When to use

- Writing conversations, cutscene scripts, barks, ambient chatter, choice options.
- Characters all sound alike, lines are too long, or subtitles overflow.
- Preparing lines for voice recording or translation.

**Not this skill:** running dialogue in the engine (`dialogue-systems`), the branching shape of the
story (`narrative-structure`), the plot and cast (`worldbuilding-and-story`), text box UI
(`ui-hud-design`), VN reader features (`visual-novel`).

## Inputs

1. The story bible: cast entries with want, flaw and voice words.
2. The node or scene from the story graph or quest sheet the lines belong to.
3. `game.yaml`: `scope`, target languages if listed, whether lines will be voiced.
4. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What tone should the characters speak in? | the bible's tone if it has one, else: serious / playful / dry | *Always*, before step 1, when the bible does not set the tone |
| Will characters have recorded voices? | text only (cheapest; any change is free) / voice for key scenes only / fully voiced (cost per line and per language) | *Always*, before step 1 |
| How should the player pick what to say? | short options showing what the hero will say and its tone / short labels for intent ("Lie", "Comfort") / no choices, linear conversations | before step 4, when the scene has choices |
| How much do enemies and NPCs talk during play? | a few short barks per situation / none, sounds only / lots of chatter that reacts to the player (more writing and recording) | before step 5 |

## Workflow

1. **Voice sheet first.** Ask the tone and voice-acting cards (Decision points). For each speaking
   character fill `assets/voice-sheet.md`: three voice words, vocabulary they use and avoid,
   sentence length, what they never say directly, a sample line. Test: cover the speaker names in a
   scene; you should still know who speaks.
2. **Write the scene goal.** One line: what each speaker wants from the conversation. Dialogue is
   people trying to get something; lines without a want are exposition.
3. **Draft with subtext.** Characters rarely say what they feel; let the want show through what
   they avoid, deflect or do. Keep exposition to what the player needs for the next action.
   Compare your draft with the pairs in `references/before-after.md` before moving on.
   The player does not read: one idea per line, the key word near the start, and anything the
   player must know for the next action also shown on screen or in play.
   Prefer conversations during play (walk-and-talk) over conversations that stop play; write a
   bridge line for each conversation that can be interrupted ("Where was I?" and the topic).
4. **Branching lines.** Ask the choice-style card. Write choice text as what the protagonist will
   say or do, in 3–8 words (common practice), and make the tone of each option visible; the player
   should never be surprised by what their character says. Every choice gets a reply that
   acknowledges it. Keep options of similar length, so none reads as the right one. Every
   meaningful choice sets a flag that at least one later line, bark or object reads (a callback);
   name it in the context column.
5. **Barks.** Ask the barks card. Write barks in sets per situation (spotted, lost track, hurt,
   reloading, idle) and per context (low health, ally down, the player hesitating, a callback to
   a past choice), with at least three variations per set (common practice) so repetition is not
   noticed. Write the condition, priority and cooldown of each set in the context column for
   `dialogue-systems`. Keep them short; they compete with gameplay audio, and each one also tells
   the player something about the fight.
6. **Fit subtitles.** At most 40 characters per subtitle line and 2 lines per subtitle (3 only in
   exceptional cases), per Xbox Accessibility Guideline 104 and the Game Accessibility
   Guidelines. Split longer lines into several lines with their own ids.
7. **Write for localisation.** Whole sentences per line (never build a sentence from fragments),
   named placeholders (`{player_name}`), context for every line that could be read two ways,
   gender and plural variants as separate lines when the target languages need them. Leave room:
   translations often run longer than English (common practice: budget extra width in UI).
8. **Fill the line table** from `assets/line-table.csv`; ids as `scene.part.number`
   (lowercase, dots, underscores). Add `duration_s` once voice or timing exists.
9. **Check**: `python scripts/check_lines.py lines.csv`. Fix and rerun.
10. **Quality review**: hand the table to `narrative-review`; a fresh reviewer scores it. Rewrite
    until its verdict passes.
11. **Hand off** the table to `dialogue-systems` for implementation and to the audio team for
    recording.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Subtitle line length | ≤ 40 characters | Xbox Accessibility Guideline 104; Game Accessibility Guidelines |
| Lines per subtitle | 2 (3 only in exceptional cases) | Same |
| Speaker label | Name the speaker when a new speaker starts | Xbox Accessibility Guideline 104 |
| Subtitle font size | ≥ 46 px at 1080p by default or by option | Game Accessibility Guidelines |
| Reading speed | ≤ 180 words per minute when lines are timed | Upper end of the BBC subtitle guideline (160–180 wpm) |
| Line ids | `scene.part.number`, never reused after deletion | Common practice for localisation and VO |
| Barks | ≥ 3 variations per situation, no repeat inside 60 s | Common practice |
| Lines in a row by one speaker | at most 3 during play | Common practice; `narrative-review` flags 4 or more |
| Choice text | 3–8 words, tone visible | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Lines for the critical path; one voice word list per character. Check optional. |
| indie | Voice sheets, line table with ids, check passes, one read-aloud pass. |
| aa | Writer per area plus an editor; table read with actors or team; localisation kit with context and character limits. |
| aaa | Dialogue database with ids, VO script export, pickup tracking, localisation QA per language, line-level change history. |

## Review gate

- **Line table** (indie and up; always when there are subtitles): `python scripts/check_lines.py
  lines.csv [--width 40] [--max-wpm 180] [--json]`. Pass: exit 0; unique stable ids, speaker and
  text on every line, no speaker name inside the text, every line fits 2 subtitle lines, timed
  lines at or below the reading speed, only named placeholders, every bark set with 3 or more
  variants.
- **Quality** (indie and up): `narrative-review` verdict passes on the table, scored by an agent
  that did not write it.
- **Voice test** (indie and up): a reader sees one scene with speaker names hidden and names the
  speakers. Record the result in the voice sheet. Pass: every speaker identified.

## Gotchas

- Everyone talks like the narrator → no voice sheets → write the sheets first; vary sentence
  length and vocabulary.
- "As you know, brother, our father the king…" → exposition dressed as dialogue → give the line a
  want or move the fact into the environment.
- Choice says "Ask politely", character insults the NPC → broken trust → show tone in the option
  text.
- Sentences built from fragments ("You found " + count + " coins") → untranslatable → one full
  line with `{count}`, plural variants as separate lines.
- Long lines wrap into four subtitle rows → unreadable → the script reports them; split.
- One bark per situation → repetition noticed quickly → three or more variations, no immediate
  repeats (implementation in `dialogue-systems` or `audio-design`).
- "What tone do you want?" asked as an open question → a non-expert stalls → ask a card with
  concrete tones and a sample line for each, plus "Other".
- Ids renumbered after edits → recordings and translations no longer match → never reuse or
  renumber ids.
- Five lines in a row from the quest giver → the player waits and skips → cut to two, move the
  rest into the world or the quest log.
- A choice the game never mentions again → feels like a lie → add a callback line or label it as
  flavour.
- Jokes pasted on every line → tone collapses → humour from character and situation, never on a
  serious beat (`references/dialogue-craft.md`, Humour).

## Resources

- `assets/line-table.csv`: blank line table: scene lines, a choice and bark variations.
- `assets/voice-sheet.md`: one per speaking character.
- `scripts/check_lines.py`: run after every edit of the table.
- `references/dialogue-craft.md`: read for subtext techniques, bark sets and context, conversations
  during play, callbacks, humour, choice wording and localisation notes.
- `references/before-after.md`: read at step 3; default lines a model writes and their rewrites.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `voice-and-dialogue-audio`: recording or generating the written lines, lip sync and subtitle timing.
- `cutscene-script`: story scenes in screenplay form; its lines live in this table.
- `game-text`: tutorial, item, quest and menu text in the same voice.
- `quest-design`: quest-giver lines and journal voice.
- `localization`: string tables, translation workflow and language QA.
- `accessibility`: subtitle presentation options and other player settings.
- `audio-mix`: dialogue as the anchor of the mix.
