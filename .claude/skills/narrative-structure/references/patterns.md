# Standard patterns in choice-based games

Contents: pattern table · cost notes · combining patterns · picking by scope · before and after

Patterns from Sam Kabo Ashwell, "Standard Patterns in Choice-Based Games" (2015). Descriptions
paraphrase the original; cost columns are this skill's reading of it (common practice).

## Pattern table

| Pattern | Shape | Endings | State tracking | Authoring cost | Player agency | Good for | Examples cited by Ashwell |
|---|---|---|---|---|---|---|---|
| Time cave | Heavy branching, little rejoining, choices of similar weight | Many, short runs | None needed | High per playthrough length: most content unseen in one run | Vast freedom, little grasp of the whole | Surreal, open-ended, replay-driven | The Cave of Time, Sugarcane Island |
| Gauntlet | Linear spine; side branches end in death, backtrack or rejoin fast | Few, often one final choice | Rarely | Lowest; perhaps the easiest to author | Constrained | Hazardous worlds, darkly comic, linear story games | Zork: The Forces of Krill |
| Branch and bottleneck | Branches rejoin at events shared by all versions | Few to several | Heavy | Medium; needs a fairly large piece to work | Shapes the character's personality | Character growth, most narrative games with plot choices | Long Live the Queen, Choice of Games titles |
| Quest | Distinct branches rejoin to a few winning endings | Few, often one | Needed | High; minimum size relatively large | Many ways through each situation; episodic | Journeys with a purpose, organised by geography | Fighting Fantasy, Lone Wolf, 80 Days |
| Open map | Quest with reversible travel: a static geography | Few | Heavy, explicit and hidden | High | Free roaming; story less directed | Exploration, parser-like play | Duelmaster |
| Sorting hat | Heavy early branching assigns the player to one major branch, which is then mostly linear | One set per branch | Early, then light | High: several games in one | Strong influence early | Breadth then depth, route-based stories | Katawa Shoujo |
| Floating modules | No spine; encounters unlock by state or randomness | Varies | Everything is state | Highest; hard to write because little about the past can be assumed | Exposed stats, grinding can be a feature | Systemic games, quality-based narrative | King of Chicago, StoryNexus |
| Loop and grow | A central thread loops; state opens and closes options each lap | Varies | Needed | Medium; content reused each lap | Limited by regularity | Routines, time loops, roguelikes; spoke-and-hub variant | Bee, Solarium |

## Cost notes

- Cost grows with **unique content per playthrough** divided by **total content**. Gauntlet and
  branch-and-bottleneck show most content in one run; time cave and sorting hat hide most of it.
- State is cheap to add and expensive to test: every flag doubles the combinations a later scene
  may face. Keep flags few and meaningful.
- Bottlenecks are where you spend on set pieces (animation, voice, music): every player sees them.

## Combining patterns

- **Branch and bottleneck per act inside a gauntlet spine**: the common shape of story-driven
  action games.
- **Sorting hat into branch and bottleneck routes**: route-based visual novels.
- **Hub (loop and grow) with quest spokes**: open-world games with a home base.
- **Floating modules on top of any spine**: side content that unlocks by state.

## Picking by scope

| Scope | Recommended | Avoid |
|---|---|---|
| jam | Gauntlet, small time cave | Open map, floating modules |
| indie | Branch and bottleneck, loop and grow, small sorting hat | Floating modules as the main structure |
| aa | Quest, open map, branch and bottleneck with heavy state | Untested state explosions |
| aaa | Combinations; floating modules for side content | A single graph file for the whole game |

## Before and after

Before (a time cave by accident: every choice splits, nothing is remembered):

```text
start -> help_smuggler -> smuggler_route -> ending_a
start -> refuse_smuggler -> guard_route -> ending_b
```

Two full routes for one choice, and the choice is forgotten once the route starts.

After (branch and bottleneck with a flag and a callback):

```text
start -> help_smuggler (sets trusted_smuggler) -> city_gate
start -> refuse_smuggler -> city_gate
city_gate -> ending_home (requires trusted_smuggler: the smuggler opens the gate)
city_gate -> ending_home (else: the player picks the lock)
```

One shared bottleneck, the choice remembered by a character at the gate, half the scenes.

