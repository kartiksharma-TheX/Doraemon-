#!/usr/bin/env python3
"""Synthesise retro game sound effects (sfxr style) to WAV from presets, with no window.

Usage:
  python sfx_synth.py PRESET --out DIR [--variations N] [--seed S] [--name NAME] [--dry-run]
  python sfx_synth.py --list

Presets: coin, jump, hit, explosion, powerup, laser, blip, select. Each variation draws its
parameters (wave, start and end pitch, envelope, vibrato) from the preset's ranges with a seeded
random generator, so the same seed always gives the same files. Writes 44.1 kHz 16-bit mono WAV,
peak-normalised to -1 dBFS, with no leading silence. Prints one JSON object with each file's
duration and peak. Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import struct
import sys
import traceback
import wave
from pathlib import Path

RATE = 44100
PEAK_DBFS = -1.0  # common practice for game effects before the mix
# name: wave choices, start Hz, end Hz (ranges), attack, sustain, decay s, vibrato (depth, Hz)
PRESETS = {
    "coin": (("square",), (900, 1300), (1300, 2000), 0.0, (0.04, 0.08), (0.12, 0.25), (0, 0)),
    "jump": (("square",), (250, 400), (600, 900), 0.0, (0.05, 0.1), (0.08, 0.18), (0, 0)),
    "hit": (("noise", "square"), (180, 300), (60, 120), 0.0, (0.01, 0.03), (0.08, 0.15),
            (0, 0)),
    "explosion": (("noise",), (90, 160), (30, 60), 0.0, (0.05, 0.15), (0.4, 0.9), (0, 0)),
    "powerup": (("square", "saw"), (300, 450), (900, 1400), 0.0, (0.15, 0.3), (0.15, 0.3),
                (0.08, 10)),
    "laser": (("saw", "square"), (1200, 1800), (200, 400), 0.0, (0.05, 0.1), (0.08, 0.15),
              (0, 0)),
    "blip": (("square", "sine"), (700, 1100), (700, 1100), 0.0, (0.02, 0.04), (0.03, 0.06),
             (0, 0)),
    "select": (("sine", "square"), (500, 700), (900, 1200), 0.0, (0.03, 0.05), (0.05, 0.1),
               (0, 0)),
}


def pick(rng: random.Random, span) -> float:
    low, high = span
    return rng.uniform(low, high)


def synth(preset: str, rng: random.Random) -> list[float]:
    waves, start, end, attack, sustain, decay, vibrato = PRESETS[preset]
    shape = rng.choice(waves)
    f0, f1 = pick(rng, start), pick(rng, end)
    hold, fall = pick(rng, sustain), pick(rng, decay)
    depth, speed = vibrato
    total = int((attack + hold + fall) * RATE)
    out, phase, noise, noise_left = [], 0.0, 0.0, 0
    for i in range(total):
        t = i / RATE
        progress = i / max(1, total - 1)
        freq = f0 * (f1 / f0) ** progress  # exponential slide, as sfxr's frequency ramp
        if depth:
            freq *= 1 + depth * math.sin(2 * math.pi * speed * t)
        phase = (phase + freq / RATE) % 1.0
        if shape == "square":
            sample = 1.0 if phase < 0.5 else -1.0
        elif shape == "saw":
            sample = 2 * phase - 1
        elif shape == "sine":
            sample = math.sin(2 * math.pi * phase)
        else:  # noise held per cycle, so the pitch slide still colours it
            if noise_left <= 0:
                noise, noise_left = rng.uniform(-1, 1), max(1, int(RATE / max(freq * 8, 1)))
            noise_left -= 1
            sample = noise
        envelope = 1.0 if t < attack + hold else max(0.0, 1 - (t - attack - hold) / fall)
        out.append(sample * envelope)
    return out


def write_wav(path: Path, samples: list[float]) -> float:
    peak = max((abs(s) for s in samples), default=0.0) or 1.0
    gain = 10 ** (PEAK_DBFS / 20) / peak
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * gain)) * 32767))
                                    for s in samples))
    return PEAK_DBFS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("preset", nargs="?")
    parser.add_argument("--out")
    parser.add_argument("--variations", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--name")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps({"ok": True, "summary": f"{len(PRESETS)} presets.",
                          "data": {"presets": sorted(PRESETS)}, "warnings": [], "next": None}))
        return 0
    if args.preset not in PRESETS or not args.out or not 1 <= args.variations <= 32:
        print(json.dumps({"ok": False, "summary": "give a preset from --list, --out DIR and "
                          "--variations 1 to 32", "data": {}, "warnings": [], "next": None}))
        return 2
    out, name = Path(args.out), args.name or args.preset
    files = []
    for index in range(1, args.variations + 1):
        rng = random.Random(f"{args.preset}:{args.seed}:{index}")
        samples = synth(args.preset, rng)
        path = out / f"{name}_{index:02d}.wav"
        if not args.dry_run:
            out.mkdir(parents=True, exist_ok=True)
            write_wav(path, samples)
        files.append({"file": str(path), "seconds": round(len(samples) / RATE, 3),
                      "peak_dbfs": PEAK_DBFS})
    print(json.dumps({"ok": True, "summary": f"{'Would write' if args.dry_run else 'Wrote'} "
                      f"{len(files)} {args.preset} variation(s).",
                      "data": {"files": files, "seed": args.seed, "dry_run": args.dry_run},
                      "warnings": [], "next": "sfx_batch.py for loudness and trimming"}))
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
