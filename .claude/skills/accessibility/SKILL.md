---
name: accessibility
description: >
  Makes games playable by more people using the Game Accessibility Guidelines (basic,
  intermediate, advanced) and the Xbox Accessibility Guidelines: subtitles, remapping, colour-
  blind-safe information, shake and flash toggles, text size, audio options and difficulty
  choices, with the basic tier as a gate before every build and a checklist that requires
  evidence for each item. Use for accessibility options, subtitles, colour-blind modes, "can
  deaf or one-handed players play this?" or a pre-release audit. Not for HUD layout (use
  ui-hud-design) or general usability (use ux-onboarding).
---

# Accessibility

Deliver a game whose basic accessibility is never skipped: a checklist in the project where every
item is done with evidence (a capture, a settings screenshot, a test) or marked not applicable with
a reason, checked by a script before each build, and deeper tiers added as scope grows. Most basic
items cost little when planned from the start and a lot when retrofitted.

## When to use

- At project start (plan the options), before every build (the gate), and before release (audit).
- Adding subtitles, remapping, colour-blind support, text scaling, difficulty or assist options.
- A user asks whether players with motor, vision, hearing, speech or cognitive impairments can play.

**Not this skill:** HUD hierarchy and contrast checks (`ui-hud-design`, whose script checks the
numbers); onboarding and usability (`ux-onboarding`); shake and flash implementation (`game-feel`);
difficulty tables (`combat-design`); subtitle text and timing files (`dialogue-writing`,
`localization`).

## Inputs

- `game.yaml` (`targets`, `genre`, `scope`, `multiplayer`): VR, touch and online play add items.
- The settings menu, input map, HUD spec and subtitle system if they exist.
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Never ask anything technical.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Your game relies on something some players cannot do (precise rhythm, voice chat, colour puzzles). What do we do? | offer an alternative that keeps the challenge (a toggle, a pattern next to the colour, text chat) / an assist mode that removes it / keep it, and say so on the store page | *Always*, before step 2, when the game relies on one |
| How should difficulty be chosen? | at the start and changeable at any time during play / at the start only / one difficulty plus assist options (e.g. slower game speed) | before step 2 |
| Should subtitles be on from the first launch? | on by default (players can turn them off) / asked on the first screen, before any speech | before step 2, when the game has speech |
| How far should accessibility go? | the tier for your project size (Depth by scope) / one tier above it (more work, more players reached) / basic only, the minimum gate | before step 7, indie scope and above |

## Workflow

1. **Copy the checklist**: [accessibility checklist](assets/accessibility-checklist.md) to
   `docs/accessibility-checklist.md`. Mark items that cannot apply `[n/a]` with `reason:` (touch
   items on a PC-only game, VR items on a flat game).
2. **Plan the systems that make items cheap**, before content exists, after the alternative,
   difficulty and subtitles cards (Decision points): remappable input actions (`forjia engine
   input.map`), a subtitle system with speaker names and size/background options, separate audio
   buses (effects, speech, music), one feedback entry point with a shake slider and reduce-flash
   (`game-feel`), a settings file saved on change. See [implementation
   notes](references/implementation-notes.md).
3. **Implement the basic tier** with the engine skill.
4. **Collect evidence** for each item: a capture of the setting (`forjia engine capture`), a capture
   of the effect (subtitle on screen, colour-blind simulation), or a test log. Save under
   `captures/accessibility/` and write `evidence: captures/accessibility/NAME.png` on the line.
5. **Check colour independence** by simulating protanopia, deuteranopia and tritanopia on key
   captures (image tools or the engine's post-process) and confirming each signal still reads.
6. **Run the gate** before every build: `python scripts/check_checklist.py
   docs/accessibility-checklist.md --tier basic --root .`.
7. **Raise the tier** with scope (Depth by scope), or as the how-far card chose, and add the
   accessibility features to the store page and in-game (XAG 121).
8. **Ask for feedback**: include players with impairments in playtests at aa and above; link a
   contact on the store page.

## Defaults

| Item | Default | Source |
|---|---|---|
| Gate before each build | basic tier complete with evidence | Game Accessibility Guidelines, basic |
| Subtitles | on by default or offered before any speech; ≤ 2 lines; ≤ ~40 characters per line; speaker named on change; background opacity 0–100 % | XAG 104 |
| Text | ≥ 26 px at 1080p console, ≥ 18 px PC; scalable to 200 % | XAG 101 |
| Contrast | ≥ 4.5:1 text, ≥ 3:1 large text and key visuals | XAG 102 |
| Colour | never the only carrier of essential information | GAG basic; XAG 103 |
| Sound | never the only carrier of essential information; separate volume for effects, speech, music | GAG basic; XAG 103, 105 |
| Remapping | every action remappable, prompts follow the mapping | GAG basic; XAG 107 |
| Shake | slider 0–100 % | XAG 117 |
| Flashing | ≤ 3 flashes per second for large bright flashes; reduce-flash option | WCAG 2.3.1; XAG 118 |
| Difficulty | a wide choice of levels; changeable during play at intermediate tier | GAG basic, intermediate; XAG 108 |
| Settings | saved and remembered | GAG basic |

## Depth by scope

| Scope | Tier that must pass before each build |
|---|---|
| jam | basic items that apply to the jam build (remap may be n/a with reason if using engine defaults; subtitles for any speech; no flashing). |
| indie | basic tier, all items; intermediate items planned in the backlog. |
| aa | basic and intermediate; playtests with disabled players at each milestone; store-page documentation. |
| aaa | basic, intermediate and the advanced items that apply (screen reader, audio description, profiles); external accessibility review; platform accessibility requirements met. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Tier complete with evidence | `python scripts/check_checklist.py docs/accessibility-checklist.md --tier TIER --root . --json` | exit 0 |
| Contrast and text size | the `ui-hud-design` review gate (its `check_hud.py` on `docs/hud-spec.csv`) | exit 0 for every target platform |
| Subtitles on screen | `forjia engine capture` during speech | two lines max, speaker named, readable plate |
| Colour independence | captures through three colour-blind simulations | each critical signal still distinguishable |

## Gotchas

- **Accessibility left for the end** → remapping and subtitles need system changes → plan them at
  step 2.
- **Ticked without evidence** → "we think it works" → the script fails `[x]` lines with no evidence.
- **Colour-blind "filter" over the whole screen** → changes everything, fixes little → change the
  signal itself (shape, icon, pattern, label) and offer palettes for key colours.
- **Subtitles only for cutscenes** → gameplay speech and important sounds missed → all important
  speech, plus captions for significant sounds at intermediate tier.
- **Prompts that ignore remapping** → wrong button shown → input tokens resolved at runtime.
- **Difficulty only at the start** → players stuck mid-game → allow changes during play.
- **"Hardcore" framing of easy modes** → players avoid them → neutral names, no shaming.
- **Hold and mash inputs required** → impossible for some motor impairments → toggle alternatives.
- **"Do you need accessibility?" as an open question** → a non-expert says "no" or stalls → ask a
  card with concrete options and what each changes for players, plus "Other".
- **n/a without a reason** → hides skipped work → the script requires `reason:`.

## Resources

- [Implementation notes](references/implementation-notes.md): read at step 2 for subtitles,
  remapping, colour, audio, motion and difficulty systems, and the tier map to XAG numbers.
- [Accessibility checklist](assets/accessibility-checklist.md): copy at step 1.
- `scripts/check_checklist.py`: run at step 6 before every build. `--help`, `--json`; exit 0 pass,
  1 open items, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `spatial-audio`: which sounds are gameplay-critical, and the audio hooks for their visual
  indicators and the mono downmix.
- `voice-and-dialogue-audio`: subtitle cue timing from the voice files (this skill owns the
  subtitles-on card).
- `settings-and-options`: the settings screen, comfort toggles and their persistence.
- `menu-system`: menu navigation, focus and Back; `ui-art-direction`: focus visibility, UI
  contrast and reduced UI motion.
- `release-checklist`: store-page accessibility documentation.
