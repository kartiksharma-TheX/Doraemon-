# Face acting and lip sync

Contents: action units · expressions · mouth shapes and mappings · Rhubarb in practice ·
eyes and blinks · acting a line · 2D and 3D notes

## Action units

The Facial Action Coding System (Ekman and Friesen) describes faces as action units (AUs), one
per muscle movement. The ones that matter most for game faces:

| AU | Movement | Reads as |
|---|---|---|
| 1 | Inner brow raise | Worry, sadness, pleading |
| 2 | Outer brow raise | Surprise, interest |
| 4 | Brow lowerer | Anger, concentration, pain |
| 5 | Upper lid raise | Fear, surprise, alarm |
| 6 | Cheek raise | Genuine smile, squint |
| 7 | Lid tighten | Anger, suspicion |
| 9 | Nose wrinkle | Disgust |
| 10 | Upper lip raise | Disgust, contempt |
| 12 | Lip corner pull | Smile |
| 15 | Lip corner depress | Sadness |
| 20 | Lip stretch | Fear |
| 23 | Lip tighten | Anger, holding back |
| 26 | Jaw drop | Surprise, awe |

A smile without AU6 reads as polite or fake; that difference is an acting tool.

## Expressions

- Build the six core emotions first (joy, sadness, anger, fear, surprise, disgust), then the
  character's own blends (smug = AU12 on one side + AU2; worried smile = AU12 + AU1).
- Asymmetry makes faces human: one brow higher, one mouth corner stronger.
- Stylised faces push shapes further and hold them longer; realistic faces move less and faster.

## Mouth shapes and mappings

| Rhubarb | Sounds | Common viseme or blend shape equivalent |
|---|---|---|
| A | M, B, P (closed, pressed) | PP viseme; jawOpen 0, mouthClose / mouthPress |
| B | Most consonants, EE | SS / DD / kk / nn visemes; slight jawOpen, teeth together |
| C | EH, AH, EY | E / aa visemes; jawOpen medium |
| D | AA, AE, AY | aa viseme; jawOpen high |
| E | AO, UH, OW | O viseme; mouthFunnel medium |
| F | UW, OY, W | U viseme; mouthPucker high |
| G | F, V | FF viseme; lower lip under upper teeth |
| H | L | Like C with the tongue raised |
| X | Rest | sil viseme; relaxed, lips together |

ARKit-style rigs (52 blend shapes such as `jawOpen`, `mouthFunnel`, `mouthPucker`,
`mouthClose`) are a common target for 3D faces; map each Rhubarb shape to a small mix of them.

## Rhubarb in practice

- `rhubarb -f json -o line.json line.wav` writes the track; `--dialogFile line.txt` with the
  written line improves recognition; `--extendedShapes` lists the optional shapes to use
  (default `GHX`).
- Its built-in recogniser targets English; for other languages use its phonetic recogniser
  (`-r phonetic`) and check the result by eye.
- Run it in batch over all voice files; keep the JSON next to each WAV with the same name.
- Check every track with `scripts/lipsync_check.py` before import.

## Eyes and blinks

- Blink about 15 to 20 times a minute at rest; fewer when concentrating; more when nervous.
- Blink at thought changes and at the start of big head turns.
- A blink closes faster than it opens; half-blinks read as tiredness.
- Eye darts (saccades) between the listener's eyes and mouth keep a stare alive.
- Gaze leads the head: eyes move first, the head follows a few frames later.

## Acting a line

1. Read the line and write its subtext in a word or two ("covering fear").
2. Find the thought change in the line; that is where the expression changes.
3. Start the change a few frames before the word that expresses it.
4. Hold expressions long enough to read; settle back towards neutral without going dead.
5. In dialogue, the listener acts too: react, blink, nod.

## 2D and 3D notes

- 2D: one mouth sprite per shape per angle; brows and eyes as separate layers for expression
  changes; keep the mouth anchored to avoid jitter.
- 3D blend shapes: blend between mouth shapes over 1 to 3 frames; add the expression on a
  separate layer from the lip sync so they combine.
- 3D bones: jaw rotation carries most of the openness; lip corners and puckering on extra bones.
- Engines: drive shapes from an animation track (Godot AnimationPlayer blend shape tracks, Unity
  SkinnedMeshRenderer blend shapes on Timeline, Unreal morph targets or Control Rig on
  Sequencer); see the engine skills.
