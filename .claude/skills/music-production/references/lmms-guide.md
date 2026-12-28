# LMMS guide

Contents: project structure · editing `.mmp` files · instruments · tempo and song end ·
rendering · versions.

## Project structure

```text
music/
  src/            .mmp projects (XML, diffable) and project samples
    samples/      WAV samples referenced with relative paths
  render/         WAV renders and stems (not committed or under Git LFS)
  level1_loop.ogg delivered files the engine imports
```

Save projects as `.mmp` (plain XML), not `.mmpz` (compressed), so changes can be reviewed in
pull requests and edited by the agent.

## Editing `.mmp` files

An `.mmp` file is XML: `<lmms-project>` → `<song>` → `<trackcontainer>` → `<track>` elements.
Instrument tracks (`type="0"`) hold an `<instrumenttrack>` (instrument and its settings) and
`<pattern>` elements with `<note>` children (`pos` and `len` in ticks, `key` as MIDI note
number, `vol`). The tempo is the `bpm` attribute of `<head>`.

- Ticks: LMMS uses 192 ticks per bar in 4/4 (48 per beat). A note at bar 2, beat 1 has
  `pos="192"`. (Check against a project saved by the installed version: open one, place a note
  on bar 2, save, read the XML.)
- Make the agent's edits small and reviewable: add a pattern, transpose notes, change
  velocities; then the user opens the project and listens.
- After editing, open the project in LMMS once to confirm it loads (LMMS reports XML errors on
  load).

## Instruments

Prefer LMMS's built-in instruments so renders match on every machine: TripleOscillator (synth
leads, bass), Kicker (kick drums), AudioFileProcessor (samples), SF2 Player (SoundFonts: keep the
`.sf2` in the repository and check its licence), BitInvader, Monstro, Nescaline and Freeboy
(chiptune styles). Avoid VST plug-ins unless every machine that renders has them.

## Tempo and song end

- Whole-number tempos (90, 100, 120, 140) keep bar lengths exact.
- Bar length in seconds = beats per bar × 60 / BPM (4/4 at 120 BPM: 2 s).
- The loop render stops at the end of the last pattern in the Song Editor. Make the song end on
  a bar line (extend the last pattern to the bar end with an empty note area if needed).

## Rendering

```bash
lmms render music/src/level1.mmp -f wav -o music/render/level1_loop.wav -l -s 48000
lmms rendertracks music/src/level1.mmp -f wav -o music/render/level1_stems/ -l -s 48000
lmms render music/src/level1.mmp -f ogg -b 192 -o music/render/level1.ogg -l
```

`render` and `rendertracks` are actions (LMMS 1.2 and later). Options: `-f wav|ogg|mp3`
(`flac` in 1.3 builds), `-o` output file (render) or existing folder (rendertracks), `-l`
loop mode (no tail), `-s` sample rate 44100–192000, `-b` OGG bitrate in kbit/s (default 160),
`-a` 32-bit float, `-i` interpolation, `-x` oversampling. On Linux without a display LMMS may
still need an X server for rendering; use `xvfb-run -a lmms render ...` if it fails to start
(common practice, not documented).

## Versions

LMMS 1.2.2 is the last stable release on many package managers; 1.3 development builds add
features (e.g. FLAC output) and may change the file format. Record the LMMS version in
`game.yaml` `tools` and render with the same version on every machine.
