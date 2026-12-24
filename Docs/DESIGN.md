# Design

## Story

In October 1961 the dam above Hollowmere was opened with people still in their houses. The town kept a ledger so that nobody would be left behind. The ledger said everyone was accounted for. It was wrong by one: a child who had been carried out asleep on the last funicular car.

The count has never balanced, so it has never stopped. The Tallyman is that count, walking. He is not cruel. He is looking for one more person.

You are the night letter-carrier. You were that child, and you do not know it until the fourth letter.

**Endings.** *Delivered*: four or more promises kept, and the names read aloud. *Miscounted*: the ledger burned. *Counted*: too few promises, or out of time.

## People

| Name | Where | Role |
|---|---|---|
| Odile | The telephone exchange | Your voice on the line. She stayed to ring every house |
| Corin | Cherry Terraces | Pruner. His letter is from the sister who got out |
| Wenna | Ferry Reeds | Ferrywoman who lights a lamp for whoever stayed |
| Tobit | Millrace | The miller's son. His father closed the sluice |
| Sister Hale | Listening Chapel | Knows what the count was for |
| Bas | Bathhouse Lane | Attendant. Thinks he left a tap on |
| The Tallyman | Everywhere | A tall figure in a long coat, with a slate where a face should be |

## Dread rules

- Twelve jumpscares in total, six per part, at least 10 minutes apart, none used twice. `ScareBudget` refuses anything else.
- The Tallyman always makes a chalk scrape at least 1.5 seconds before he can chase.
- When he catches the player it is loud and close only if the scare budget allows it. Otherwise the screen goes dark and he counts. Each loud one is staged differently (`Staging`).
- He is Dormant until the story wakes him, then Wanders, Stalks with his back turned, Listens, Hunts, Chases, catches, Vanishes, and waits far away before he Wanders again.
- He sees 18 m, or 25 m if the lamp is on or the player runs. Looking at him for more than 3 seconds while he stalks costs nerve, and then he is gone.
- Six seconds out of his sight end a chase, and he may not chase again for 15 seconds. After a catch he stays away for at least 20.
- He never appears within 8 m, or where the player is looking.
- He may not hunt during story cards, travel, or a few seconds after either.
- Side events are fun first. The one uneasy detail comes last.
- Nothing fires early. Arriving before a gate opens records PENDING and gives one hint.

## Time

Story time runs from 22:47 to 03:30. Part 1 ends at 00:30. The sky goes from rose dusk to deep blue to red as the night goes on.

## World

1400 x 1400 m, one hub and twelve districts, all defined in the `Town` data table. Part 1 uses seven of them. Street call boxes connect any two places the player has already found.
