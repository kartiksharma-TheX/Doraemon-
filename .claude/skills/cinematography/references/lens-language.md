# Lens language and camera moves

Contents: focal length and emotion · camera personality · depth of field · camera moves ·
special techniques · real-time limits

All of this is common practice in cinematography; focal lengths are full-frame equivalents.

## Focal length and emotion

| Lens | Range | Space | Faces | Use |
|---|---|---|---|---|
| Ultra wide | 12-18 mm | Huge depth, fast motion | Strong distortion up close | Scale, chaos, disorientation, tight interiors |
| Wide | 18-28 mm | Deep, dynamic | Distorts at close range | Action, establishing, immersion beside the character |
| Normal | 35-50 mm | Close to human perception | Natural | Dialogue, walk-and-talk, neutral storytelling |
| Short tele | 75-105 mm | Compressed | Flattering | Close-ups, emotion, isolation |
| Long tele | 135 mm+ | Very flat, layers stacked | Flat | Surveillance, heat haze, a crowd pressing in, distance |

Rules:
- Wide and close feels involved and urgent; long and far feels observed and lonely.
- A character growing more isolated can be shot on progressively longer lenses.
- Keep the same lens across a dialogue's reverse shots so faces match.

## Camera personality

| Personality | Lenses | Moves | Feels |
|---|---|---|---|
| Classic film | 35-85 mm primes | Dolly, crane, slow pans, locked-off | Composed, timeless |
| Documentary | 50-135 mm | Handheld, reframes late, zooms | Real, tense, reactive |
| Stylised action | 14-28 mm close to subjects | Fast arcs, whip pans, speed ramps | Energetic, comic-book |
| Contemplative | 24-50 mm | Long static takes, slow push-ins | Calm, meditative |

## Depth of field

- Shallow depth isolates the subject and tells the viewer where to look; deep focus lets them
  explore the frame (useful for environmental storytelling).
- Rack focus moves attention from one subject to another without a cut: motivate it by a sound,
  a look or an entrance.
- Depth of field depends on focal length, aperture and distance: a long lens at f/2 close up is
  very thin; a wide lens at f/8 is almost all sharp.
- Real-time depth of field can show halos at edges; avoid hard foreground edges in focus
  transitions.

## Camera moves

| Move | Motivation | Feels |
|---|---|---|
| Push-in (dolly in) | Realisation, decision, growing tension | Intimacy, importance |
| Pull-out (dolly out) | Isolation, reveal of context | Loneliness, scale |
| Truck / track | Follow movement | Momentum, journey |
| Crane / jib up | Reveal, ending | Transcendence, scope |
| Crane down | Arrival | Grounding, entering a world |
| Orbit / arc | Showing a hero or a decision from all sides | Importance, spectacle |
| Pan / tilt | Follow a look or connect two subjects | Connection, discovery |
| Handheld | Chaos, subjectivity | Urgency, realism |
| Locked-off | Observation, comedy, dread | Objectivity, tension |

Every move starts and ends on a composed frame. Ease in and out over about a fifth of the move
(common practice). Do not move without a reason the viewer can feel.

## Special techniques

- **Dolly zoom**: move the camera while changing focal length in the opposite direction so the
  subject stays the same size; the background stretches or compresses. Use once, at a moment of
  shock.
- **Speed ramp**: slow motion inside a cut for an impact; keep audio in sync.
- **Focus pull to reveal**: start out of focus on the subject, pull in as the beat lands.
- **Camera shake**: small, motivated by impacts; through `game-feel` rules, with a toggle.

## Real-time limits

- Depth of field, motion blur and high-quality bokeh cost GPU time; use lower quality on weak
  targets and in gameplay.
- In playable scenes, the player controls part of the camera: cinematography becomes framing
  hints, look-at targets and lens changes, not locked shots (`cinematics-and-camera`).
- Ultra-wide lenses in VR or first person cause discomfort; keep first-person FOV in the range the
  `accessibility` and `settings-and-options` skills give players control over.
