# Sources and tools for sound effects

Contents: sources · synthesised effects · ffmpeg recipes · sox recipes · noise reduction · layering.

## Sources

| Source | Use | Licence notes |
|---|---|---|
| `sfx_synth.py` (sfxr-style presets) | Retro jumps, coins, lasers, explosions, power-ups, blips | Sounds you generate are yours |
| `sfx_kit.py` (layered recipes) | Footsteps by surface, weapons, doors, magic, machines, weather and place loops, in four finishes | Yours |
| ForjIA's library (`sfx_kit.py --finish realistic`, `list --takes`) | Steps, doors, breath, creatures, metal, glass, water, places, frights | CC0; no credit owed |
| CC0 libraries: Freesound filtered by CC0 (`free-assets`), Kenney audio packs | Realistic impacts, ambiences, Foley | Check each file's licence; CC-BY needs credits, CC-NC is not allowed for commercial games |
| ESC-50 on GitHub (`karolpiczak/ESC-50`), 2,000 clips of 5 s from Freesound, no key | Birds, crows, sheep, church bells, rain, wind, fire, crowds, engines: what the library lacks | Its `LICENSE` file gives each clip's author and licence: take only lines marked `[CC0]` and write the Freesound page of each in the credits. The collection as a whole is non-commercial |
| VCSL and VSCO 2 Community Edition on GitHub (`sgossner/VCSL`, `sgossner/VSCO-2-CE`) | Bells, metal, wood and drums struck once, tuned by note | CC0 |
| Recordings the person supplies at kickoff | Footsteps, cloth, objects | Theirs; record dry (small room, close mic) |
| Synthesis (`sfx_synth.py`, sox `synth`) | UI, sci-fi, magic | Yours |

Record source URL, author, licence and date in the asset plan for every downloaded file.

## Synthesised effects

```text
python skills/audio-sfx/scripts/sfx_synth.py --list
python skills/audio-sfx/scripts/sfx_synth.py coin --out audio/source/pickup --variations 4 --seed 7
```

Each preset draws wave, pitch slide, envelope and vibrato from its ranges with the seed, so the
same command always gives the same files: put the command in the asset plan instead of the
WAV's history. For anything beyond these eight, use `sfx_kit.py`. Pick the preset closest to the event, raise `--variations` and keep the ones
the reviewer accepts. For a sound no preset covers, sox can synthesise it directly:
`sox -n out.wav synth 0.3 square 440-880 fade 0 0.3 0.25 gain -3`.

## ffmpeg recipes

```bash
# trim leading and trailing silence below -60 dB
ffmpeg -i in.wav -af "silenceremove=start_periods=1:start_threshold=-60dB,areverse,silenceremove=start_periods=1:start_threshold=-60dB,areverse" out.wav
# 10 ms fade in and 50 ms fade out on a 0.8 s file
ffmpeg -i in.wav -af "afade=t=in:d=0.01,afade=t=out:st=0.75:d=0.05" out.wav
# stereo to mono
ffmpeg -i in.wav -ac 1 out.wav
# pitch up 200 cents (tape style: length changes too)
ffmpeg -i in.wav -af "asetrate=48000*1.122462,aresample=48000" out.wav
# pitch without changing length (rubberband filter, only in ffmpeg builds with librubberband)
ffmpeg -i in.wav -af "rubberband=pitch=1.122462" out.wav
# WAV to OGG Vorbis quality 5 (about 160 kbit/s)
ffmpeg -i in.wav -c:a libvorbis -q:a 5 out.ogg
# peak and mean level
ffmpeg -i in.wav -af volumedetect -f null -
```

## sox recipes

```bash
sox in.wav out.wav silence 1 0.01 1% reverse silence 1 0.01 1% reverse   # trim both ends
sox in.wav out.wav norm -1                                               # peak to -1 dBFS
sox in.wav out.wav pitch 150                                             # +150 cents, same length
sox in.wav out.wav fade t 0.01 -0 0.05                                   # fades (check stop-position syntax in man sox)
sox in.wav out.wav remix -                                               # mix channels to mono
sox in.wav -r 48000 -b 16 out.wav                                        # resample, 16-bit
```

sox `pitch` keeps the length (time-domain stretching); fine for small shifts.

## Noise reduction

For a supplied recording with hiss: take a noise profile from a silent part, then apply it.

```bash
sox in.wav -n trim 0 0.5 noiseprof hiss.prof
sox in.wav out.wav noisered hiss.prof 0.21
```

Raise the amount (0.21) slowly; above about 0.3 voices and impacts start to sound watery
(common practice).

## Layering

A designed impact often has three layers: attack (transient click, 0–30 ms), body (the material,
50–300 ms), tail (room or debris). Mix them with `sox -m attack.wav body.wav tail.wav out.wav` (or ffmpeg `amix`), one file per variation,
and vary one layer per variation so the set stays coherent.
