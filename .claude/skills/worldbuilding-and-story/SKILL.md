---
name: worldbuilding-and-story
description: >
  Builds the story foundation of a game: premise, theme, world rules, factions, act structure,
  character arcs and a story bible sized to the project's scope, and checks that the mechanics
  say the same thing as the story (ludonarrative consistency). Use when the user asks for a
  story, lore, setting, world, plot, "what is my game about" or a story bible. Not for branching
  layouts (use narrative-structure), endings (use endings), quests (use quest-design) or
  writing lines (use dialogue-writing).
---

# Worldbuilding and story

Delivers a story bible (`story-bible.md`) whose depth matches `game.scope`: a premise, the themes
as questions, world rules that gameplay obeys, an act structure carried by gameplay beats, the
cast with their arcs, and a ludonarrative map that pairs every story claim with the mechanic that
makes the player feel it. The bible is the single source the other narrative skills read.

## When to use

- A new game needs a story, a setting or lore, or the user asks "what is this game about?".
- An existing story feels disconnected from play ("the hero is a pacifist but kills 400 people").
- A team grows and needs one canon document (aa/aaa).
- Before narrative-structure, endings, quest-design or dialogue-writing start, when no bible exists.

**Not this skill:** branching layout and choice patterns (`narrative-structure`), how the game
ends (`endings`), quest chains (`quest-design`), lines and barks (`dialogue-writing`), the look of
characters (`character-design`), Ink/Yarn implementation (`dialogue-systems`).

## Inputs

1. Read `game.yaml`: `game.pitch`, `genre`, `scope`, `art_style`. Read `design-pillars` output if
   present: the story must serve the pillars, not compete with them.
2. Read the core loop from the design document: the verbs the player repeats most are what the
   story is really about, whatever the cutscenes say.
3. `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
   there. Two works the person likes go into the tone card's options.
4. Decide everything else (structure, rule set, cast size) with the defaults below and say what
   you chose.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much story should the game have? | alongside play: story beats between and inside play / in the background: told by places and objects, play comes first / drives play: the story is the main reason to keep going | *Always*, before step 1 |
| What tone should the story have? | the tone closest to the pitch first, from: hopeful / bleak / comic / eerie, each with an example work | *Always*, before step 1 |
| What feeling should the player leave with? | the feeling from `design-pillars` if recorded, else: hope / loss with meaning / wonder / unease | before step 2 |
| Who is the hero? | a person with a personal goal they could fail at / a hero the player shapes (name, look, choices) / a silent stand-in for the player, like *Link* | before step 5 |
| Should the world have groups to side with? | no factions, one clear conflict (cheapest) / two or three factions with goals the player can agree with / many factions with reputation (aa scope and up) | before step 6 |

## Workflow

1. **Premise.** Ask the story-amount and tone cards (Decision points). Write one sentence: "When
   [inciting event], [protagonist] must [goal] or else [stakes]." If the stakes are not personal,
   rewrite until they are.
2. **Theme.** Ask the feeling card if no feeling is recorded. Turn each theme into a question the
   game asks ("Is safety worth freedom?"). Keep one to three. A theme that no mechanic touches is
   decoration; drop it or give it a mechanic.
3. **Ludonarrative map.** For each theme and each major story claim, name the mechanic that
   expresses it, the way play could contradict it, and the fix. Typical fixes: change the
   mechanic (non-lethal takedowns for a pacifist), change the claim, or make the contradiction
   the point and acknowledge it in the story. Fill the table in the bible.
4. **World rules.** Write three to seven hard rules, each with what it allows, what it costs and
   who controls it. Every rule the plot depends on must hold in gameplay too: if magic costs life
   in a cutscene, it costs health in play.
5. **Protagonist and cast.** Ask the hero card. Give the protagonist a want (external goal), a need
   (inner lack) and a flaw; the arc is the move from want to need. Give each other character a want
   that collides with the protagonist's. Keep the cast to what the scope table allows.
6. **Factions** (indie and up): ask the factions card; for each faction write name, goal, method,
   what they offer the player and what siding with them costs. Two factions with the same goal and
   method are one.
7. **Structure.** Lay out acts and turning points. Attach a gameplay beat to every turning point
   (a new verb, a lost ability, a changed map, a boss). A turning point that only happens in a
   cutscene is a candidate to make playable.
8. **Environmental stories** (indie and up): for each main area, plan one to three stories the
   space tells without words (a staged scene, traces, change over time, a short note), using
   [environmental storytelling](references/environmental-storytelling.md). Fill the bible's
   Environmental stories table and hand it to `set-dressing`.
9. **Write the bible** from `assets/story-bible.md`. Delete sections the scope does not need.
10. **Check it**: `python scripts/check_bible.py story-bible.md` (scope from `game.yaml`). Fix and
   rerun until it passes.
11. **Hand off**: branching to `narrative-structure`, the finale to `endings`, missions to
    `quest-design`, voice and lines to `dialogue-writing`, looks to `character-design`.

## Defaults

| Decision | Default | Why / source |
|---|---|---|
| Story structure | Three acts with two turning points; the second act carries most of the play time | Common practice in screen and game writing |
| Themes | 1 (jam), 1–2 (indie), up to 3 (aa/aaa) | Common practice: each theme needs mechanics to carry it |
| World rules | 3–7, each with a cost | Common practice: a rule without a cost gives no drama |
| Named cast | jam 1–3, indie 3–8, aa 8–20, aaa as the bible requires | Common practice, scaled to writing and voice budget |
| Exposition | Show through environment and play before text; no lore dump before the first minute of play | Common practice |
| Ludonarrative check | Every theme maps to at least one mechanic | Clint Hocking's "ludonarrative dissonance" (2007) names the failure this prevents |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Premise, one theme, ludonarrative map. One page. |
| indie | Adds protagonist arc, world rules, act structure, cast list. 3–8 pages. |
| aa | Adds factions, locations, timeline, tone guide; second reviewer reads the bible. |
| aaa | Adds glossary, canon rules (who approves changes) and a continuity log; bible is versioned and reviewed at each milestone. |

## Review gate

- **Bible complete for scope** (always): `python scripts/check_bible.py story-bible.md
  [--scope jam|indie|aa|aaa] [--json]`. Pass: exit 0, every required section present, no
  TODO/TBD/placeholder left, one ludonarrative row per theme, every row has a mechanic and every
  risk has a resolution.
- **Ludonarrative playtest** (indie and up): after the vertical slice, ask one playtester to say
  in their own words what the game is about. Record the answer in the bible's continuity log.
  Pass: the answer matches a theme in the bible.

## Gotchas

- Lore before play → the bible has history, maps and gods but no mechanic changes → write the
  ludonarrative map first; cut lore that no player will meet.
- Protagonist preaches a value the controls punish → dissonance (stealth hero with best rewards
  for killing) → change the reward economy or the claim, then update the map.
- "Chosen one" premise with passive protagonist → stakes are not personal → make the goal
  something the protagonist wants and could fail at.
- Every faction is grey in the same way → no meaningful choice → give each a goal the player can
  agree with and a method the player may not.
- World rules quietly broken for a cutscene → players notice and trust drops → if the plot needs
  an exception, make the exception a story event.
- "What tone do you want?" asked as an open question → a non-expert stalls → ask a card with
  concrete tones and example works, plus "Other".
- Every fact delivered in dialogue or codex text → the world is decoration → move facts the
  player can see into the space (environmental stories) and cut the text.
- Model invents canon in later tasks → contradictions → every narrative skill reads the bible
  first and logs changes in the continuity log (aa/aaa).

## Resources

- `assets/story-bible.md`: the template; copy it to the project and fill it.
- `scripts/check_bible.py`: run after every edit to the bible; `--help` lists options.
- `references/story-toolkit.md`: read when building arcs, factions or act beats, or when the user
  wants more than the defaults (alternative structures, arc types, exposition techniques).
- `references/environmental-storytelling.md`: read at step 8; tools, the vignette table,
  placement, a before and after example.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `level-design`: builds and dresses the environmental stories in the spaces.
- `cutscene-script`, `game-text`: story scenes and system text written from the bible.
- `narrative-review`: scores the `ludonarrative` and `environment` dimensions.
