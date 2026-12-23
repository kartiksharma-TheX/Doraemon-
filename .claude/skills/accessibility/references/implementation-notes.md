# Implementation notes

Contents: systems to build first; subtitles and captions; remapping and input; colour; audio;
motion, shake and flashing; difficulty and assists; menus and documentation; tier map.

## Systems to build first

These make most basic items nearly free if they exist before content:

1. **Input actions**, never raw keys, with a rebinding screen and saved bindings
   (`forjia engine input.map`; upstream `input-systems`).
2. **A subtitle system** fed by the dialogue data (speaker, line, duration), with size, background
   opacity and speaker-name options.
3. **Audio buses**: master, music, effects, speech, UI, each with a volume slider in the settings.
4. **One feedback entry point** for shake, flash and rumble with global multipliers (`game-feel`).
5. **A settings store** written on every change and loaded at start-up.
6. **Input tokens in text** (`{jump}`) resolved to the current device's glyph.

## Subtitles and captions

From XAG 104:

- On by default, or offered before any sound plays, so the opening is not missed; use the
  platform's caption setting by default where possible.
- At most two lines on screen (three only in exceptional cases); avoid lines over about 40
  characters, break lines at sensible points by hand.
- Name the speaker when a new speaker starts talking.
- Player-adjustable size (minimum default per XAG 101, scalable to at least 200 %) and background
  opacity from 0 to 100 %.
- Captions for important non-speech sounds (intermediate tier): "[explosion behind you]",
  "[footsteps approaching]".

## Remapping and input

- Every action remappable, including menus; conflicts detected and shown.
- Hold actions can be switched to toggles; repeated presses (mashing) have an alternative.
- Sensitivity sliders for camera and aim.
- All UI reachable with the same input as gameplay (no mouse-only screens).

## Colour

- Essential information is never colour alone: add shape, icon, pattern, position or label.
- Check key captures with protanopia, deuteranopia and tritanopia simulations.
- Offer selectable palettes for the few colours that carry meaning (team colours, rarity, hazards),
  rather than a full-screen filter.
- Crosshair and cursor colour choice (intermediate tier).

## Audio

- Essential information is never sound alone: directional damage indicators, on-screen cues for
  off-screen threats, captions.
- Separate volumes for effects, speech and music; mono/stereo toggle (intermediate).
- Keep background noise low under speech (ducking, `audio-mix`).

## Motion, shake and flashing

- Screen shake slider 0–100 % (XAG 117); reduce camera motion (head bob, zoom punch, motion blur).
- Large bright flashes at or under three per second (WCAG 2.3.1, XAG 118); a reduce-flash option
  replaces flashes with a steady tint.
- Field of view: a sensible default for the viewing distance, adjustable at intermediate tier.
- VR: avoid sickness triggers (artificial acceleration, forced camera movement); offer teleport or
  snap turning.

## Difficulty and assists

- A wide choice of difficulty levels (basic), changeable during play (intermediate).
- Assists as independent toggles: aim assist, longer telegraphs, slower game speed, skip encounter,
  invulnerability. Expose them as multipliers on the combat tables (`combat-design`).
- Name difficulty levels neutrally and never punish the choice with achievements loss unless the
  user decides so.

## Menus and documentation

- Start the game without navigating several menu levels.
- Describe accessibility features in game (an Accessibility menu page) and on the store page or
  website (XAG 121).
- Menu narration / screen reader support at the advanced tier (XAG 106).

## Tier map (selected items)

| Item | GAG tier | XAG |
|---|---|---|
| Remapping | basic | 107 |
| Same input method for all UI | basic | 112 |
| Subtitles for important speech, presented clearly | basic | 104 |
| Separate volume controls | basic | 105 |
| No info by colour or sound alone | basic | 103 |
| Readable default font size, high contrast | basic | 101, 102 |
| Wide choice of difficulty | basic | 108 |
| Avoid flicker and repetitive patterns | basic | 118 |
| Subtitle customisation, captions for background sounds | intermediate | 104 |
| Resizable interface | intermediate | 101 |
| Turn off background movement | intermediate | 117 |
| Difficulty changeable during play | intermediate | 108 |
| Screen reader support | advanced | 106 |
| Audio description | advanced | 111 |
| Settings profiles | advanced | — |
