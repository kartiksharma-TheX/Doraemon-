# Guidance and teaching

Contents: the seven guidance techniques; balancing subtle and obvious; teaching one mechanic;
the four-beat structure; environmental storytelling; consistency.

## The seven guidance techniques

From Unity's "Level design basics" (2026), with how to apply each in a greybox:

1. **Starting orientation.** Spawn the player facing the right way with a clear view of the path
   ahead. In the greybox, capture the spawn camera first; the goal or the first landmark should be
   in frame.
2. **Lighting.** Light exits, paths, points of interest and a new enemy's first appearance.
   Players move toward light; shadow reads as optional or dangerous. In the greybox, a single
   bright light over the exit is enough to test it.
3. **Contrast and colour.** Give interactive things one consistent colour (every climbable ledge,
   every breakable wall). Some games hide markers on purpose; decide once and keep it.
4. **Leading lines.** Pipes, hedges, cables, roads and texture changes guide the eye, but only
   where the player has a real choice. A one-way corridor needs none.
5. **Landmarks.** A large, unique silhouette on the horizon gives a long-term goal. **Reward and
   denial**: show the goal, hide it on the route, then reveal it again up close; the reveal is a
   reward.
6. **Breadcrumbs.** Similar objects (coins, lights, scratches) trace a route. They range from
   subtle (a faint crack) to obvious (a collectible trail); platformers use them to show a jump arc.
7. **Movement and sound.** Moving things (birds, NPCs, a swinging lamp) and sounds (water, music,
   a voice) pull attention. Players look where they move and rarely look up unless something draws
   them.

## Subtle first, obvious where needed

Start with subtle guidance and add obvious help only where playtests show players lost; heavy
signposting makes a world feel like a theme park. Escalation order when a playtest shows a
problem: improve the sightline → add light → add a landmark → add breadcrumbs → add movement or
sound → as a last resort, UI (marker, objective text).

## Teaching one mechanic

Introduce one new thing at a time:

1. **Show it**: the player sees the mechanic or its result (another character uses it, a hazard
   triggers on its own).
2. **Try it safely**: the first use cannot kill or cost much; failure is a small reset.
3. **Prove it**: a challenge that cannot be passed without the mechanic. A gate that opens only by
   using the new ability once is a common way to confirm it was learned.

Let players practise on harmless targets before real enemies.

## The four-beat structure (kishōtenketsu)

Common practice in Nintendo-style level design, attributed to Super Mario 3D Land's director:
each mechanic gets four beats across a level.

| Beat | Purpose | Example with a moving platform |
|---|---|---|
| Introduce (ki) | the mechanic alone, safe | a platform moves over solid ground |
| Develop (shō) | practice with something at stake | the platform moves over a gap |
| Twist (ten) | a surprise that changes how it is used | platforms that move only when you jump |
| Conclude (ketsu) | a final test or a satisfying use | a sequence of twisted platforms to the goal |

In the level spec, give these beats the types `teach`, `develop`, `twist` and `test` with the same
`mechanic` value. The checker warns when a mechanic is taught but never developed or tested.

## Environmental storytelling

Object placement can tell a story and warn without text: a scorched figure beside an electric
fence, claw marks before a monster's lair, a barricade facing the wrong way. Rules:

- Place the clue before the danger and in the player's path of sight.
- One idea per scene; a cluttered room tells nothing.
- Keep it consistent with the rules: if hiding spots look safe, they must be safe (horror may
  break this on purpose, once).
- Coordinate with `narrative-structure` so the clues match the story.

## Consistency

Rules that look the same must behave the same. Track the visual language in the level brief: which
colour means climbable, which texture means breakable, which light means exit. Re-check it after
dressing; art passes often break it by accident.
