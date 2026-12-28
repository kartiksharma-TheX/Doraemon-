# Design

## Story — Drive 24 canon

**NOWHERE — The Wish Door** is an original, free, offline, single-player first-person horror game in two parts. Ren enters **Nowhere**, a dead copy of **Hanamori**, through the **Wish Door** at 22:47. Tobi follows one second late; the Door seals behind them. The copy has out-of-season blossoms, wrong lights, empty streets, fog walls, and a chime that should not ring.

The Tallyman is a black-chime shadow of Tobi with white pupil-less eyes. He mimics, whispers, counts wishes, and wants Ren's future; Tobi remains a victim and never chooses evil. Ren must find four **Yume-mochi**, survive, and decide what the Door keeps. The call-box network connects discovered places; it is not a letter-delivery system.

The timeline is story-locked: 22:12 Ren cries alone after a failed test; 22:47 he types `NOWHERE`; 22:48 he steps through; gameplay runs from 22:50 to 03:33. Part 1 ends at 00:30 with the Door locking, a checkpoint, and a Continue in Part 2 screen; Part 2 begins with a recap card. CS-04 is authored at 00:45, CS-07 at 02:15, and the ending decision at 03:33. There is no second Door at 03:33.

Drive 24 is the current story, name, copyright, and fan-safety lock. Drive 21 and Drive 18 supply compatible twists, lore, and cutscene detail; Drive 23 supplies difficulty and fear systems without changing story delivery. Ren is never mocked, Mio is never ridiculed, and the twists target the Tallyman's goal and Ren's trauma rather than a character's loyalty.

## People and places

Names and designs remain original data-table entries. No existing-franchise names, likenesses, character art, dialogue, logos, interiors, props, or theme are used. The internal `Nightpost` namespace and old keys are retained only for code/save compatibility; they do not define the public premise.

| Role | Place / system |
|---|---|
| Ren | The player; enters Nowhere through the Wish Door |
| Tobi | Follows one second late; his chime and corruption arc are story-locked |
| The Tallyman | The Shadow antagonist; hunts through sound, sight, and patience |
| Kairo | A filtered radio voice only |
| Mio | Memory fragments and proof that happiness was real |
| Dogo and Ritsu | School and street echoes of pain, never jokes |
| Townspeople | Six data-table-driven roles with schedules and interactions |
| Call boxes | Fast travel between discovered locations, subject to difficulty rules |

The playable town remains the thirteen-district `Town.asset` with stable internal IDs, coordinates, roads, and geometry inputs. Drive 17 landmark/layout detail remains subject to Drive 24 precedence. Town Plan V2 is a separate **owner-review draft**; owner approval is required before further greybox work, and the existing blockout is not visual approval.

## Dread rules

- Cutscenes are watched, not controlled: movement, look and interaction are disabled; only pause is allowed.
- First viewing cannot be skipped. After first completion, skipping is allowed only under the locked rules.
- Cutscenes use 2.39:1 letterbox, subtitles always on, multi-shot cameras and autosave only at the end.
- Jumpscares remain rare and budgeted: Part 1 has at most five planned scares, Part 2 has seven to nine, with at least 10 minutes between heavy scares and no repeated scare.
- Tallyman always gives a fair warning before a chase. Escape routes remain bot-verified; difficulty never removes progress or autosaves.
- Drive 21's EXTREME tier and Oppression Zones add dread, not extra jumpscares.

## World and town plan

The world is a 1400 × 1400 m data-driven town with districts, roads, a canal, bridges and call boxes. Town Plan V2 uses an 8 × 8 sector grid (64 sectors) so every sector has identifiable content and receives a CI screenshot for review. The current greybox is a separate starting blockout, not proof of corner-to-corner alignment or hyper-realism; it is not authorized by this story migration.

## Difficulty and distribution

NOWHERE is the default intended difficulty. HARD unlocks after any ending; STORY is available in Settings for accessibility. Difficulty changes numbers and systems, never the story or twist delivery. The game is free, offline and single-player; there are no accounts, servers, multiplayer, ads or paid services.
