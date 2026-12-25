# Design

## Story — locked horror concept

The game is a first-person horror experience in two parts, following the Drive 18 locked script. A timid, kind hero enters **Nowhere** through the Anywhere Door at 22:47. The companion follows one second late; the Door seals behind them. The familiar town is a dead copy: out-of-season cherry blossoms, wrong lights, empty streets, fog walls and a bell that should not ring.

The antagonist is **Tallyman**: a black bell, white pupil-less eyes and the companion's reversed, slowed voice. He mimics, whispers and appears when the player looks away. The hero must survive, recover the Door and reach the ending determined by the locked script. The call-box network connects places already discovered; it is not a letter-delivery system.

The timeline is story-locked: 22:12 the boy cries alone, 22:47 the hero types `NOWHERE`, 22:48 the step through the Door, 22:50–03:33 gameplay in two parts, and 03:33 the ending decision. Part 1 ends at 00:30 with the Door locking, a checkpoint and a Continue in Part 2 screen; Part 2 begins with a recap card. There is no second Door at 03:33.

The base script is Bible v1.0 as locked by Drive 18. Drive 21 adds twists, lore layers and optional expansion episodes; Drive 23 adds difficulty and fear systems without changing story delivery.

## People and places

Names and designs remain original data-table entries. No character names, likenesses, character art/dialogue or logos from Doraemon or another franchise are used. The internal `Nightpost` namespace is retained only for code/save compatibility.

| Role | Place / system |
|---|---|
| Hero | The player; enters Nowhere through the Door |
| Companion | Follows the boy; the bell and corruption arc are story-locked |
| Tallyman | The Shadow antagonist; hunts through sound, sight and patience |
| Radio voice | A filtered 22nd-century signal; voice only |
| Echoes and Memory | Laughter, school echoes and fragments of real happiness |
| Townspeople | Six data-table-driven roles with schedules and interactions |
| Call boxes | Fast travel between discovered locations, subject to difficulty rules |

The town is a 1400 × 1400 m plan with 17 mandatory landmark groups from Drive 17: vacant lot, canal/footbridge, shrine/torii, school, hero home, friend home, grocer, piano house, top-student house, shopping street, rail crossing, park, street network, back alleys, outskirts, town edge and call-box network. Town Plan V2 must follow the classic Kasukabe/Doraemon town corner-to-corner. The exact plan remains **owner review pending**; greyboxing is authorized and is not a compliance certificate.

## Dread rules

- Cutscenes are watched, not controlled: movement, look and interaction are disabled; only pause is allowed.
- First viewing cannot be skipped. After first completion, skipping is allowed only under the locked rules.
- Cutscenes use 2.39:1 letterbox, subtitles always on, multi-shot cameras and autosave only at the end.
- Jumpscares remain rare and budgeted: Part 1 has at most five planned scares, Part 2 has seven to nine, with at least 10 minutes between heavy scares and no repeated scare.
- Tallyman always gives a fair warning before a chase. Escape routes remain bot-verified; difficulty never removes progress or autosaves.
- Drive 21's EXTREME tier and Oppression Zones add dread, not extra jumpscares.

## World and town plan

The world is a 1400 × 1400 m data-driven town with districts, roads, a canal, bridges and call boxes. Town Plan V2 uses an 8 × 8 sector grid (64 sectors) so every sector has identifiable content and receives a CI screenshot for review. The current greybox is a starting blockout, not proof of corner-to-corner alignment or hyper-realism.

## Difficulty and distribution

NOWHERE is the default intended difficulty. HARD unlocks after any ending; STORY is available in Settings for accessibility. Difficulty changes numbers and systems, never the story or twist delivery. The game is free, offline and single-player; there are no accounts, servers, multiplayer, ads or paid services.
