# Accessibility checklist

Copy to `docs/accessibility-checklist.md` in the game project. Mark each line:
`[x]` done, with `evidence:` (a capture, a settings screenshot, a test or log path);
`[n/a]` does not apply, with `reason:`; `[ ]` not done yet.
Tiers follow the Game Accessibility Guidelines (basic, intermediate, advanced); `XAG` numbers
point to the Xbox Accessibility Guidelines. Check with
`python scripts/check_checklist.py docs/accessibility-checklist.md --tier basic`.

## Motor

- [ ] [basic] Controls can be remapped / reconfigured (XAG 107)
- [ ] [basic] Control sensitivity can be adjusted
- [ ] [basic] Every menu works with the same input method as gameplay (XAG 112)
- [ ] [basic] Controls are as simple as possible, or a simpler alternative exists
- [ ] [basic] Haptics have a toggle or slider (XAG 110)
- [ ] [basic] Game speed can be adjusted, where timing matters
- [ ] [basic] Touch targets are large and well spaced (touch platforms)
- [ ] [intermediate] Holding a button can be switched to a toggle
- [ ] [intermediate] No required button-mashing or quick-time events, or an alternative exists
- [ ] [intermediate] More than one input device is supported
- [ ] [advanced] Precise timing is not essential, or an assist removes it

## Cognitive

- [ ] [basic] Interactive tutorials teach by doing
- [ ] [basic] Text prompts advance at the player's own pace
- [ ] [basic] Language is simple and clear
- [ ] [basic] Play starts without navigating several menu levels
- [ ] [basic] No flickering images or repetitive patterns (XAG 118)
- [ ] [intermediate] Current objective can be recalled during play
- [ ] [intermediate] Controls can be recalled during play
- [ ] [intermediate] A practice space without failure exists
- [ ] [intermediate] Autosave exists
- [ ] [advanced] All narrative and instructions can be replayed

## Vision

- [ ] [basic] Text and UI have high contrast with the background (XAG 102)
- [ ] [basic] Default font size is easily readable (XAG 101)
- [ ] [basic] Text formatting is simple and clear
- [ ] [basic] No essential information is conveyed by colour alone (XAG 103)
- [ ] [basic] Field of view default suits the viewing distance (3D only)
- [ ] [basic] No VR simulation-sickness triggers (VR only)
- [ ] [intermediate] Interface and text can be resized (XAG 101, up to 200 %)
- [ ] [intermediate] Field of view can be adjusted (3D only)
- [ ] [intermediate] Background movement can be turned off (XAG 117)
- [ ] [intermediate] Crosshair / cursor colour and design can be changed
- [ ] [advanced] Screen reader support for menus (XAG 106)

## Hearing

- [ ] [basic] Subtitles for all important speech, on by default or offered before the first line (XAG 104)
- [ ] [basic] Subtitles are clear: at most two lines, about 40 characters per line, speaker named, background plate (XAG 104)
- [ ] [basic] Separate volume for effects, speech and music (XAG 105)
- [ ] [basic] No essential information is conveyed by sound alone (XAG 103)
- [ ] [intermediate] Subtitle size and background opacity can be changed (XAG 104)
- [ ] [intermediate] Captions or visuals for significant background sounds
- [ ] [intermediate] Mono / stereo toggle

## Speech

- [ ] [basic] Speech input is never required

## Photosensitivity and comfort

- [ ] [basic] Screen shake has a 0-100 % slider (XAG 117)
- [ ] [basic] Flashing can be reduced; large flashes stay at or under three per second (XAG 118, WCAG 2.3.1)
- [ ] [intermediate] Camera motion (bob, zoom punch, motion blur) can be reduced (XAG 117)

## General

- [ ] [basic] A wide choice of difficulty levels (XAG 108)
- [ ] [basic] All settings are saved and remembered
- [ ] [basic] Accessibility features are described in game (XAG 121)
- [ ] [basic] Accessibility features are described on the store page or website (XAG 121)
- [ ] [basic] Accessibility feedback is asked for (playtests, store page contact)
- [ ] [intermediate] Difficulty can change during play
- [ ] [intermediate] Playtests include people with impairments
- [ ] [advanced] Settings can be saved to profiles
