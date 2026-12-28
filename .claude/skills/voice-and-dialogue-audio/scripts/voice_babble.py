#!/usr/bin/env python3
"""Give characters an invented voice made of syllables, with nothing installed and no AI model.

  python voice_babble.py lines docs/vo-lines.csv --voices docs/voices.json --out audio/vo/en
  python voice_babble.py blips --voices docs/voices.json --out audio/vo/blips
  python voice_babble.py example --out docs/voices.json

The player reads the text and hears the character talk in a made-up language: the vowels, pauses
and questions of the real line, in the character's own pitch, size and speed. It suits pixel art
and small stylised games, any language, and characters who are not human. It is not speech: for
words the player understands use an actor or a text-to-speech voice.

lines  writes DIR/<id>.wav for every row of the line list whose `voice` is `babble`.
blips  writes four short syllables per character, for a text box that plays one per few letters.

voices.json maps each speaker to {"pitch": Hz 50-900, "size": 0.5-2 (throat length: 2 is a giant,
0.6 a small creature), "speed": 0.4-3, "melody": 0-1 (how much the pitch moves), "breath": 0-1,
"rough": 0-1 (growl), "finish": "clean" or "chip"}. Every field is optional; a speaker with no
entry gets a voice drawn from its name, so two characters never share one by accident.

Writes 48 kHz 16-bit mono WAV, peak -3 dBFS. The same text and voice always give the same file.
Prints one JSON object. Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
import traceback
import unicodedata
import wave
from array import array
from pathlib import Path

from check_vo_lines import InputError, load

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RATE = 48000
TAU = 2 * math.pi
PEAK_DBFS = -3.0
LIPS = 0.86  # sound leaving the mouth loses its low end: difference with the last sample
VOWEL_LEVEL, CONSONANT_LEVEL = 0.2, 0.09  # average level of each sound; common practice
MAX_CHARACTERS = 600
# First three vowel resonances in Hz for an adult voice (rounded from Peterson and Barney 1952)
VOWELS = {"a": (730, 1090, 2440), "e": (530, 1840, 2480), "i": (270, 2290, 3010),
          "o": (570, 840, 2410), "u": (300, 870, 2240)}
WIDTHS, LEVELS = (70, 100, 150), (1.0, 1.0, 0.8)
HISS = {"s": 6200, "z": 5600, "c": 4200, "x": 4200, "f": 7000, "v": 5200, "h": 1500, "j": 2600}
STOPS = {"p": 700, "b": 500, "t": 3600, "d": 2800, "k": 1800, "g": 1400, "q": 1800}
HUMS = {"m": (260, 1000), "n": (280, 1500), "l": (360, 1300), "r": (420, 1200), "w": (300, 700),
        "y": (290, 2100)}
FIELDS = {"pitch": (50, 900), "size": (0.5, 2), "speed": (0.4, 3), "melody": (0, 1),
          "breath": (0, 1), "rough": (0, 1)}
EXAMPLE = {"hero": {"pitch": 210, "size": 0.95, "speed": 1.1, "melody": 0.5},
           "giant": {"pitch": 72, "size": 1.6, "speed": 0.7, "melody": 0.25, "rough": 0.5},
           "sprite": {"pitch": 520, "size": 0.6, "speed": 1.6, "melody": 0.8, "breath": 0.2},
           "robot": {"pitch": 130, "size": 1.0, "speed": 1.0, "melody": 0, "finish": "chip"}}


def voice_of(speaker: str, voices: dict) -> dict:
    rng = random.Random(f"voice:{speaker}")
    size = rng.uniform(0.75, 1.35)
    drawn = {"pitch": 165 / size ** 1.7 * rng.uniform(0.85, 1.2), "size": size,
             "speed": rng.uniform(0.85, 1.3), "melody": rng.uniform(0.3, 0.7),
             "breath": rng.uniform(0, 0.25), "rough": 0.0, "finish": "clean"}
    given = voices.get(speaker, {})
    if not isinstance(given, dict):
        raise InputError(f"voice '{speaker}' must be an object")
    for key, value in given.items():
        if key == "finish":
            if value not in ("clean", "chip"):
                raise InputError(f"voice '{speaker}': finish must be clean or chip")
        elif key not in FIELDS:
            raise InputError(f"voice '{speaker}': unknown field '{key}'")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not (
                FIELDS[key][0] <= value <= FIELDS[key][1]):
            raise InputError(f"voice '{speaker}': {key} must be {FIELDS[key][0]} to "
                             f"{FIELDS[key][1]}")
    return {**drawn, **given}


def sounds_of(text: str) -> list[tuple[str, str]]:
    """(kind, letter) for each sound. Letters outside a-z become a syllable drawn from the letter,
    so Japanese, Arabic or Russian lines babble as well as Spanish ones."""
    out: list[tuple[str, str]] = []
    plain = "".join(c for c in unicodedata.normalize("NFKD", text.lower())
                    if not unicodedata.combining(c))
    for letter in plain:
        if letter in VOWELS:
            out.append(("vowel", letter))
        elif letter in HISS or letter in STOPS or letter in HUMS:
            if not out or out[-1] != ("consonant", letter):
                out.append(("consonant", letter))
        elif letter.isalnum():
            rng = random.Random(letter)
            out += [("consonant", rng.choice("bdgklmnprst")), ("vowel", rng.choice("aeiou"))]
        elif letter in ",;:-—、،":
            out.append(("pause", "short"))
        elif letter in ".!?…。！？؟":
            out.append(("pause", "long"))
        elif letter.isspace():
            out.append(("pause", "word"))
    while out and out[-1][0] == "pause":
        out.pop()
    while out and out[0][0] == "pause":
        out.pop(0)
    return out


def resonators(freqs, size: float) -> list[tuple[float, float, float]]:
    made = []
    for freq, width in zip(freqs, WIDTHS):
        hz = min(freq / size, RATE * 0.45)
        r = math.exp(-math.pi * width / size ** 0.5 / RATE)
        made.append((2 * r * math.cos(TAU * hz / RATE), r * r, (1 - r) * 2))
    return made


def speak(text: str, voice: dict, seed: str) -> list[float]:
    rng, size, speed = random.Random(seed), voice["size"], voice["speed"]
    sounds, shout = sounds_of(text), "!" in text
    asks = text.rstrip().endswith(("?", "？", "؟"))
    if not sounds:
        raise InputError(f"nothing to say in {text!r}")
    total = len(sounds)
    out: list[float] = []
    phase, held, state = rng.random(), 0.0, [[0.0, 0.0] for _ in range(3)]
    note = 0.0  # pitch of this syllable, in semitones from the character's own
    mouth = resonators(VOWELS["a"], size)
    for spot, (kind, letter) in enumerate(sounds):
        if kind == "pause":
            out += [0.0] * int(RATE * {"word": 0.028, "short": 0.13, "long": 0.24}[letter] / speed)
            continue
        if kind == "vowel":
            seconds = rng.uniform(0.075, 0.105)
            place = spot / total
            slope = 5 * max(0, place - 0.75) * 4 if asks else -3 * place
            note = voice["melody"] * (rng.choice((-3, -1, 0, 2, 4)) + slope) + (2 if shout else 0)
            mouth, voiced, burst = resonators(VOWELS[letter], size), 1.0, 0.0
            centre = 0
        else:
            seconds = 0.04 if letter in STOPS else 0.055
            centre = HISS.get(letter) or STOPS.get(letter) or 0
            voiced = 0.0 if letter in "sfhcxptkq" else 0.45
            burst = 0.35 if centre else 0.0
            if letter in HUMS:
                mouth, voiced = resonators((*HUMS[letter], 2300), size), 0.6
        count = int(RATE * seconds / speed)
        hiss_r = 0.93
        hiss_k = 2 * hiss_r * math.cos(TAU * min(centre / size ** 0.5, 20000) / RATE)
        h1, h2, before, part = 0.0, 0.0, 0.0, []
        edge = max(1, min(count // 3, int(RATE * 0.012)))
        base = voice["pitch"] * 2 ** (note / 12)
        for i in range(count):
            step = base * (1 + 0.012 * math.sin(TAU * 5.5 * (len(out) + i) / RATE)) / RATE
            phase += step
            if phase >= 1:
                phase -= 1
                # a growl: every other pulse of the voice is weaker
                held = 0.0 if held else voice["rough"] * rng.uniform(0.5, 0.9)
            pulse = (1 - 2 * phase) * (1 - held)  # a falling saw, near the shape of a voice source
            source = pulse * voiced + voice["breath"] * (rng.random() - 0.5) * 0.9 * voiced
            mixed = 0.0
            for (k, r2, gain), memory, level in zip(mouth, state, LEVELS):
                y = gain * source + k * memory[0] - r2 * memory[1]
                memory[1], memory[0] = memory[0], y
                mixed += y * level * 6
            value, before = mixed - LIPS * before, mixed
            if burst:
                fall = (1 - i / count) ** 2 if letter in STOPS else 1
                h = (rng.random() - 0.5) * 0.35 + hiss_k * h1 - hiss_r * hiss_r * h2
                h2, h1 = h1, h
                value += h * burst * fall
            part.append(value * min(1.0, (i + 1) / edge, (count - i) / edge * 1.6))
        power = math.sqrt(sum(v * v for v in part) / count) or 1.0
        gain = (VOWEL_LEVEL if kind == "vowel" else CONSONANT_LEVEL) / power
        out += [v * gain for v in part]
    return out


def chip(signal: list[float]) -> list[float]:
    peak = max(map(abs, signal), default=0.0) or 1.0
    held, out = 0.0, []
    for i, value in enumerate(signal):
        if i % 6 == 0:  # 8 kHz, 16 levels each way
            held = round(value / peak * 16) / 16
        out.append(held)
    return out


def write(path: Path, signal: list[float], voice: dict) -> dict:
    if voice["finish"] == "chip":
        signal = chip(signal)
    peak = max(map(abs, signal), default=0.0) or 1.0
    scale = 10 ** (PEAK_DBFS / 20) / peak * 32767
    pcm = array("h", [int(v * scale) for v in signal])
    if sys.byteorder == "big":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())
    return {"seconds": round(len(signal) / RATE, 3)}


def read_voices(path: str | None) -> dict:
    if not path:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path} must map speakers to voices")
    return data


def jobs(args) -> list[tuple[Path, str, dict, str]]:
    voices, out = read_voices(args.voices), Path(args.out)
    if args.command == "blips":
        if not voices:
            raise InputError("blips needs --voices with at least one speaker")
        return [(out / f"{speaker}_blip_{n:02d}.wav", syllable, voice_of(speaker, voices),
                 f"{speaker}:{n}")
                for speaker in voices for n, syllable in enumerate(("ba", "do", "ne", "mi"), 1)]
    rows = [r for r in load(Path(args.lines)) if r["voice"].lower() == "babble"]
    if not rows:
        raise InputError("no line has voice 'babble'")
    for row in rows:
        if not row["id"] or set(row["id"]) & set("/\\") or row["id"].startswith("."):
            raise InputError(f"line id {row['id']!r} cannot name a file")
        if len(row["text"]) > MAX_CHARACTERS:
            raise InputError(f"{row['id']}: over {MAX_CHARACTERS} characters; split the line")
    return [(out / f"{r['id']}.wav", r["text"], voice_of(r["speaker"], voices),
             f"{r['speaker']}:{r['text']}") for r in rows]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("lines", "blips", "example"):
        sub = commands.add_parser(name)
        if name == "lines":
            sub.add_argument("lines", help="line list (.csv or .json)")
        if name != "example":
            sub.add_argument("--voices", help="voices.json")
        sub.add_argument("--out", required=True)
        sub.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    verb = "Would write" if args.dry_run else "Wrote"
    try:
        if args.command == "example":
            files = [{"file": args.out}]
            if not args.dry_run:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(json.dumps(EXAMPLE, indent=2) + "\n", encoding="utf-8")
        else:
            files = [{"file": str(path),
                      **({} if args.dry_run else write(path, speak(text, voice, seed), voice))}
                     for path, text, voice, seed in jobs(args)]
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "summary": f"{verb} {len(files)} file(s).",
                      "data": {"files": files, "dry_run": args.dry_run}, "warnings": [],
                      "next": "check_vo_lines.py with --audio-dir"
                      if args.command == "lines" else None}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
