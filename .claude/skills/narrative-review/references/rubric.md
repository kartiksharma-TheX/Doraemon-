# Narrative rubric

Contents: how to score · the scale · anchors per dimension · writing scores · reporting the gap.

## How to score

- Score the writing as the player meets it: in the line tables, the scripts, the game-text table
  and the bot captures and logs. Never score from the task report or the story bible alone.
- Score against the anchors below, never against the last round or against other games of the
  same budget. Clean, typo-free writing with no voice is a 2.
- Quote line ids in `evidence`. A score without a quoted id or file is not evidence.
- When unsure between two scores, take the lower one and say why in `gap`.
- `n/a` only when the dimension cannot appear (`choices` in a game with no choices, `barks` in a
  game with no characters talking during play), with the reason in `evidence`. At most three.
- Read every flag from `prepare` first. A flagged dimension scores at most 2 until the flag is
  fixed, because the measure found a fault a reader can confirm.

## The scale

| Score | Meaning |
|---|---|
| 0 | Absent or broken: missing, contradicts play, or blocks the player. |
| 1 | Prototype: present but generic; placeholder voice, exposition dumps, one bark per situation. |
| 2 | Competent: clear and correct; a player would not quote any line or remember any character's voice. |
| 3 | Close to the target: most lines could only belong to this game and this speaker; one or two visible shortcuts. |
| 4 | Matches the target: players would quote it; every line does a job for play or character. |

## Anchors per dimension

| Dimension | 1 looks like | 2 looks like | 4 looks like |
|---|---|---|---|
| `voice` | every character speaks like the narrator; names covered, nobody is identifiable | two or three characters stand out; the rest share one register | names covered, a reader names every speaker; vocabulary, rhythm and what they avoid differ |
| `subtext` | characters state their feelings ("I am angry at you") | feelings mostly shown, key scenes still say them aloud | wants show through deflection, action and what is not said; the player infers |
| `exposition` | "As you know, brother..."; lore before the first minute of play | facts delivered in dialogue, briefly, mostly when needed | the player learns the world by playing and looking; dialogue carries only what the next action needs |
| `brevity` | paragraphs in speech bubbles; key information only in text | short lines; some key information only in a line of text | one idea per line, at most two subtitle lines; everything the player must know is also shown on screen or in play; long text is optional |
| `flow` | walls of text between play; unskippable scenes; control lost for minutes | scenes skippable, but conversations still stop play | conversations happen while walking or playing, can be interrupted and resumed, and give control back fast |
| `barks` | one line per situation, repeating every few seconds | three or more variants per situation, but no reaction to context | variants per situation and intensity, cooldowns, no repeat inside a minute, reactions to context (low health, ally down, the player hesitating, a past choice) that also tell the player what is happening |
| `choices` | options that hide what the hero will say; nothing changes | tone visible; consequences only in the next line | tone visible, options of similar length, consequences seen later in the world and remembered by characters |
| `ludonarrative` | the story says one thing, the mechanics another (the pacifist kills hundreds) | no contradiction, but the story only lives in cutscenes | every story claim is felt through a mechanic; turning points are playable |
| `environment` | the world is decoration; every fact is in dialogue | a few notes and props tell small stories | rooms, damage, props and placement tell stories the player pieces together without a word |
| `systems_text` | tutorials, items, menus and quests in a different, generic voice; "Press E" hard-coded | correct and consistent, neutral voice | item descriptions, quest log, tips and menus speak in the game's voice; prompts show the active device's input |
| `tone` | tone shifts at random; jokes undercut serious scenes | tone holds; jokes, if any, are generic | tone holds across play and text; humour, if the tone allows it, comes from character and situation and lands |

3 sits between the 2 and 4 columns: most of the 4 column, with one or two shortcuts named in `gap`.

## Writing scores

```json
"scores": {
  "voice": {"score": 3,
            "evidence": "names hidden on <scene>.<part>: three of four speakers named; <A> and <B> share short clipped lines",
            "gap": "<B> needs their own rhythm: longer sentences and words of their trade"},
  "choices": {"score": "n/a", "evidence": "the game has no dialogue choices (brief: linear story)", "gap": ""}
}
```

- `evidence`: line ids, file names, bot log lines or captures that show the score.
- `gap`: for any score under 4, the one change that would raise it, as a concrete sentence a
  writer can act on.

## Reporting the gap

`verdict` prints the percent reached and the three widest gaps. Tell the person the percent and
the three gaps in plain words, and turn each gap into a fix for the task that owns the file.
