---
name: narrative-review
description: >
  Reviews game writing with a fresh reviewer that did not write it: scores voice, subtext,
  exposition, brevity, flow, barks, choices, ludonarrative fit, environmental storytelling,
  systems text and tone from 0 to 4 against a fixed rubric, after a script measures walls of
  text, thin bark sets, stated feelings and flat voices; then checks bot logs for repeated
  lines, long stretches without control and missing objectives. Use for "is the writing good?",
  "the dialogue is flat", a story sign-off or a narrative quality gate. Not for writing the
  lines (use dialogue-writing) or clichés and look-alikes (use game-soul).
---

# Narrative review

Judge whether the writing is good for a game, not only correct. A script measures what numbers
can show in the line tables and the bot logs; a fresh reviewer agent that did not write the text
scores eleven dimensions against the [rubric](references/rubric.md), and a second run of the
script checks that the scores are complete, backed by line ids and not above what the measures
allow. The outcome is `.forjia/narrative/review.json` with a score, evidence and gap per
dimension, `narrative_review.py verdict` passing, and `narrative_review.py play` passing on the
bot logs.

## When to use

- After dialogue, quest, cutscene-script or game-text tasks, before the reviewer accepts them.
- Before a story milestone or release: the whole game's writing at once.
- When someone says the dialogue is flat, characters sound alike, or players skip the story.

**Not this skill:** writing or fixing the lines (`dialogue-writing`, `cutscene-script`,
`game-text`); clichés, banned phrases and look-alikes (`game-soul`); subtitle fit and ids alone
(`dialogue-writing` check); whether the level can be finished (`playthrough-bot`).

## Inputs

- Line tables (`dialogue-writing` format), cutscene scripts (`cutscene-script`), the game-text
  table (`game-text`), the story bible and `docs/style-bible.md` (writing voice).
- Bot logs in `.forjia/bot-runs/` (one folder per run, `forjia play run --out`) with `line`, `control` and `objective` events
  (`playthrough-bot`, bridge reference).
- `.forjia/decisions.json`. Thresholds are yours: take the defaults below and say what you chose.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How good must the writing be before we move on? | competent everywhere, close to the target on voice and flow (floor 2) / close to the target everywhere (floor 3; more rewrite rounds) / only nothing broken (floor 1; jam) | At step 5, the first time |
| The review says a story scene runs too long without play. What do we do? | split it with a playable beat (walk-and-talk, a choice, an action) / cut lines until it fits / keep it and accept the gap (only for the ending or one turning point) | At step 6, when `play` reports a long stretch |

## Workflow

1. **Measure.** `python scripts/narrative_review.py prepare dialogue/lines.csv
   cinematics/lines.csv text/game-text.csv --out .forjia/narrative/review.json`. It records
   measures and the flags (walls of text, thin bark sets, stated feelings, "as you know"
   exposition, flat voices, lopsided choices). `verdict` caps each flagged dimension at 2 from
   the flags. Scores already written are kept.
2. **Start a fresh reviewer.** An agent that did not write the text: in a one-shot run, the
   `reviewer` role; otherwise a new subagent with only this skill, the rubric and the files.
   The writer never scores its own text, because a writer reads what it meant, not what it wrote.
3. **Read like a player.** The reviewer reads each scene with speaker names hidden first (voice),
   then in play order with the captures of bot runs, then the game text. It reads the flags.
4. **Score.** For each dimension write `score` (0–4 or `"n/a"`), `evidence` (line ids, files,
   log lines) and `gap` (one concrete change), using the rubric anchors.
5. **Check the verdict.** `python scripts/narrative_review.py verdict
   .forjia/narrative/review.json --floor 2`. Ask the floor card the first time. Each failure and
   each of the three widest gaps becomes a fix for the task that owns the file.
6. **Check play.** `python scripts/narrative_review.py play .forjia/bot-runs/<task>/`. It fails on
   the same line heard twice inside 60 s, more than 120 s without control, more than a quarter of
   the run without control, more than 60 s in control with no active objective, or an objective
   text over 80 characters. Ask the long-scene card when it reports a long stretch.
7. **Rewrite and repeat** from step 1 with the same files and a new fresh reviewer, until steps 5
   and 6 pass.

## Defaults

| Item | Default | Source |
|---|---|---|
| Floor per dimension | 2 (competent) | this skill's rubric |
| Cap on a flagged dimension | 2 until the flag is fixed | this skill |
| Long spoken line | more than 25 words | common practice |
| Long lines allowed | at most 10% of spoken lines | common practice |
| Wall of text | 4 or more lines in a row by one speaker | common practice |
| Bark variants | at least 3 per situation | `dialogue-writing` (common practice) |
| Flat voices | mean words per line of speakers with 5+ lines within 15% of each other | common practice |
| Lopsided choices | longest option more than twice the shortest | common practice |
| Repeat window | the same line twice inside 60 s | common practice |
| Longest stretch without control | 120 s | common practice |
| Share of the run without control | at most 25% | common practice |
| In control with no objective | at most 60 s | common practice; Xbox Accessibility Guideline 109 asks that the current objective is always available |
| Objective text | at most 80 characters | `quest-design` default (one HUD line; common practice) |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | `prepare` and `play` only; the reviewer writes notes on voice, brevity and flow and skips `verdict`. |
| indie | All dimensions, floor 2, one fresh reviewer per round. |
| aa | Floor 2, and 3 on voice and flow; a second reviewer on any score of 4; review per act. |
| aaa | Floor 3; review per chapter and per localised language; scores tracked per build. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Measures and flags | `python scripts/narrative_review.py prepare TABLE... --out .forjia/narrative/review.json` | exit 0; every flag fixed or its dimension scored at most 2 |
| Scores complete and honest | `python scripts/narrative_review.py verdict .forjia/narrative/review.json --floor 2` | exit 0 |
| Writing works in play | `python scripts/narrative_review.py play .forjia/bot-runs/<task>/` | exit 0 |

## Gotchas

- **The writer scores its own text 4 everywhere** → it reads intent, not text → a fresh agent
  scores, and every score quotes line ids.
- **Scores drift up round after round** → each round judged against the last → score against the
  rubric anchors only.
- **Correct, polished, forgettable lines pass** → competence mistaken for quality → no voice
  means `voice` is 2 at most, however clean the grammar.
- **Barks repeat in play although the table has variants** → the runtime picks the same one →
  `play` reports it; fix the picker (shuffle, no immediate repeat, cooldown) in
  `dialogue-systems`.
- **`play` finds no line events** → the harness does not log lines → add the `line` event to the
  bridge (`playthrough-bot`).
- **Open-world idle fails the objective check** → free roaming has no objective → give it one
  ("Explore the valley") so the player always knows a next step.
- **Flags in a language other than English are missed** → the patterns are English → the
  reviewer reads for the same faults in that language.

## Resources

- [rubric](references/rubric.md): the 0–4 scale and anchors per dimension, how to write scores.
  Read at step 3, before scoring.
- `scripts/narrative_review.py`: `prepare` (step 1), `verdict` (step 5), `play` (step 6); exit 0
  pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `worldbuilding-and-story`: the ludonarrative map and environmental storytelling plan.
- `game-orchestrator`: the reviewer role that runs this review in a one-shot run.
