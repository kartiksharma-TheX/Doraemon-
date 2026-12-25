# Concept audit — owner-confirmed locked horror concept

## Decision

The authoritative concept is the **Drive 18 locked horror story**, with **Drive 17's mandatory Kasukabe/Doraemon town layout and architecture** and **original data-table character names/designs**. The story follows the Anywhere Door to Nowhere: a timid hero enters Nowhere through the Door, the companion follows one second late, the Door seals, and the familiar town becomes a dead copy. Tallyman, the call-box network and the four cursed items remain part of the locked story.

Drive 18 keeps Bible v1.0 as the base. Drive 21 expands that story with twists, lore and EXTREME material; Drive 23 adds NOWHERE difficulty and fear systems. Neither document authorizes inventing a replacement premise.

## Drive 17 IP boundary

- **Mandatory:** the classic Doraemon town map, Kasukabe/Saitama layout, landmarks, house types, streets and architecture must match corner-to-corner in Town Plan V2.
- **Not allowed:** direct Doraemon character names, likenesses, character art/dialogue or logos. All character and place display names remain original data-table entries.
- The internal `Nightpost` namespace/assembly names are legacy compatibility identifiers, not the game's public premise.

## Letter-posting finding and correction

There is no decided letter-posting core concept in Drive 17, 18, 21 or 23. Drive 17 mentions a post box and letters only as minor lore/interaction examples.

The repository previously contained a conflicting night letter-carrier, Hollowmere, four-letters, 1961 reservoir/dam and ledger story. The earlier commit `a666504` incorrectly treated Nightpost as the core premise. The owner has now explicitly confirmed the locked horror concept and directed that Nightpost/letter-carrier be removed from the core premise. That earlier alignment is superseded; legacy content must be audited and rebuilt, not used to guide new work.

## Canonical alignment

- Core story: Drive 18 Bible v1.0, with Drive 21/23 extensions.
- World: mandatory Kasukabe-style town layout and Japanese architecture from Drive 17.
- Characters: original data-table names/designs only; no direct Doraemon IP.
- Keep the Door, dead-copy town, Tallyman, call-box network, cursed items, locked cutscene rules and horror/ending structure.
- Preserve ₹0/free-only tooling, offline single-player, no multiplayer, PC=HDRP, Android=URP, Android Medium 4 GB first, unity-builder@v6 and Drive-only delivery.

## Legacy locations found

`Docs/DESIGN.md`, `Docs/DECISIONS.md`, `README.md`, `Assets/_Project/Resources/Data/Names.asset`, `Story.asset`, `Town.asset`, `Docs/assets.csv`, `cinematics/*`, `Tools/models/*`, `Tools/OfflineCheck/plan.py` and related tests/models contain legacy letter-carrier/Hollowmere/funicular wording or references. They are tracked for separate WIP alignment; this audit is not proof that the game content is rebuilt.

## Proof status

This is a source-document and owner-decision audit, not a Unity build or story-compliance certificate. CI and launch evidence are required before any implementation claim is called done.
