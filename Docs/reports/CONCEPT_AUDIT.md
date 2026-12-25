# Concept audit — decided Nightpost concept

## Decision

The decided game is **Nightpost**, a single-player, offline first-person horror game in two parts. Its story is the locked **Anywhere Door to Nowhere** story: the hero enters Nowhere through the Door, the town is a dead copy of a **Kasukabe/Saitama-style Japanese suburb**, the antagonist is **Tallyman**, and the **call-box network** connects discovered places. The four cursed items and Nightpost names remain data-table driven.

Drive 17 permits and requires the town map, layout, landmarks, house types, streets and architecture to follow the classic Doraemon town / Kasukabe inspiration. It does **not** permit character names, character likenesses or logos. Drive 18 keeps Bible v1.0 as the story base. Drive 21 expands that story; Drive 23 adds the NOWHERE difficulty and the ₹0/offline/no-multiplayer locks.

## Letter-posting finding

There is **no decided letter-posting core concept** in Drive 17, 18, 21 or 23. Drive 17 mentions a post box and letters only as minor lore/interaction examples. Those examples do not make letter delivery the game's premise.

The repository had a conflicting legacy concept in `Docs/DESIGN.md`, `README.md`, `Names.asset`, `Story.asset`, cutscene scripts and asset plans: a night letter-carrier, Hollowmere, four letters, a 1961 reservoir/dam and a ledger. That text is a discrepancy, not canon. It must not guide new work.

## Canonical alignment

- Use **Nightpost / Anywhere Door to Nowhere / Nowhere** for title and story.
- Use the **Kasukabe-style town layout and 17 landmark groups** from Drive 17, with original Nightpost data-table names and no copied character identity.
- Keep **Tallyman**, the **call-box network**, the Door, the cursed items, the locked cutscene rules and the horror/ending structure.
- Layer Drive 21 twists and Drive 23 systems on top; do not replace Bible v1.0 or invent a new premise.
- Preserve ₹0/free-only tooling, offline single-player, no multiplayer, PC=HDRP, Android=URP, Android Medium 4 GB first, unity-builder v6 and Drive-only delivery.

## Legacy locations found

`Docs/DESIGN.md`, `Docs/DECISIONS.md`, `README.md`, `Assets/_Project/Resources/Data/Names.asset`, `Story.asset`, `Town.asset`, `Docs/assets.csv`, `cinematics/*`, `Tools/models/*`, `Tools/OfflineCheck/plan.py` and related tests/models contain legacy letter-carrier/Hollowmere/funicular wording or references. They are being aligned in separate WIP commits; an audit document alone is not proof that the game content is rebuilt.

## Proof status

This is a source-document audit, not a Unity build or story-compliance certificate. CI and launch evidence are required before any implementation claim is called done.
