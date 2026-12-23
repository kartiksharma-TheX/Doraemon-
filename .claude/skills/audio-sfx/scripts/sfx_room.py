#!/usr/bin/env python3
"""Make the echo of a real place, so every sound of a scene stands in the same room.

  python sfx_room.py list
  python sfx_room.py make corridor --out public/audio/room.wav
  python sfx_room.py make --box 3.4 3.1 32 --surface tile --open 0.05 --out public/audio/room.wav

Writes the impulse response of a box-shaped place as a stereo WAV: the first reflections from
their true distances and directions, then a tail that fades at each pitch as fast as the surfaces
and the air absorb it. It holds the echo only, never the direct sound, scaled for a sound recorded
at 1 metre: play the dry sound at gain 1 / distance and send it to the echo at gain 1 whatever the
distance. Near sounds then come out dry and far ones washed, as in a real place. In Web Audio load
it in a ConvolverNode with `normalize = false`.

--box is width, height and length in metres; --open is the share of the surface that is openings
(doors, windows, holes), which let sound out. Prints one JSON object with the seconds each octave
rings (RT60). Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import cmath
import json
import math
import random
import sys
import traceback
import wave
from itertools import zip_longest
from pathlib import Path

import sfx_dsp as dsp

SPEED = 343.0  # metres per second
BANDS = (125, 250, 500, 1000, 2000, 4000, 8000)
# Share of the sound each surface absorbs per octave of BANDS; typical published coefficients.
SURFACES = {
    "concrete": (0.01, 0.01, 0.02, 0.02, 0.02, 0.03, 0.04),
    "tile": (0.01, 0.01, 0.01, 0.01, 0.02, 0.02, 0.03),
    "plaster": (0.14, 0.10, 0.06, 0.05, 0.04, 0.03, 0.03),
    "brick": (0.03, 0.03, 0.03, 0.04, 0.05, 0.07, 0.08),
    "wood": (0.15, 0.11, 0.10, 0.07, 0.06, 0.07, 0.07),
    "rock": (0.02, 0.03, 0.04, 0.05, 0.07, 0.09, 0.12),
    "metal": (0.05, 0.10, 0.10, 0.10, 0.07, 0.02, 0.02),
    "furnished": (0.12, 0.16, 0.22, 0.28, 0.32, 0.34, 0.36),
    "earth": (0.15, 0.25, 0.40, 0.55, 0.60, 0.60, 0.60),
}
AIR = (0.0001, 0.0003, 0.0006, 0.001, 0.0019, 0.0058, 0.0203)  # energy lost per metre, 20 C
PLACES = {  # box in metres, surface, share of openings
    "room": ((4, 2.6, 5), "furnished", 0.02),
    "bathroom": ((2.2, 2.5, 3), "tile", 0.05),
    "corridor": ((2.6, 3, 24), "plaster", 0.05),
    "hall": ((14, 8, 22), "plaster", 0.03),
    "warehouse": ((20, 8, 40), "concrete", 0.06),
    "stairwell": ((4, 12, 6), "concrete", 0.05),
    "tunnel": ((5, 4, 60), "concrete", 0.05),
    "cave": ((12, 9, 25), "rock", 0.05),
    "street": ((14, 14, 60), "brick", 0.45),
    "outdoors": ((40, 20, 60), "earth", 0.6),
}
EARLY_S = 0.06  # after this the single reflections are too many to tell apart
MAX_S = 5.0


class InputError(Exception):
    pass


def ring_times(box, surface: str, opening: float) -> list[float]:
    """Seconds to fade by 60 dB in each octave (Eyring's formula, with the air)."""
    w, h, d = box
    volume, area = w * h * d, 2 * (w * h + w * d + h * d)
    times = []
    for share, air in zip(SURFACES[surface], AIR):
        mean = min(0.95, share * (1 - opening) + opening)
        times.append(0.161 * volume / (-area * math.log(1 - mean) + 4 * air * volume))
    return times


def reflections(box, surface: str, opening: float, rng: random.Random) -> list[tuple]:
    """(seconds, gain, side from -1 to 1, bounces) of every image of the source heard early."""
    ear = [box[0] * 0.45, min(1.6, box[1] * 0.6), box[2] * 0.42]
    source = [box[0] * 0.58, min(1.1, box[1] * 0.4), box[2] * 0.42 + min(1.5, box[2] * 0.25)]
    mean = SURFACES[surface][3] * (1 - opening) + opening
    reach, found = EARLY_S * SPEED, []
    counts = [int(reach / (2 * side)) + 1 for side in box]
    for i in range(-counts[0], counts[0] + 1):
        for j in range(-counts[1], counts[1] + 1):
            for k in range(-counts[2], counts[2] + 1):
                for flips in range(8):
                    gap, bounces = [], 0
                    for axis, n in enumerate((i, j, k)):
                        flip = flips >> axis & 1
                        place = 2 * n * box[axis] + (-source[axis] if flip else source[axis])
                        gap.append(place - ear[axis])
                        bounces += abs(2 * n - flip) if flip else abs(2 * n)
                    far = math.sqrt(sum(v * v for v in gap))
                    if not bounces or far > reach or far < 0.3:
                        continue
                    gain = (1 - mean) ** (bounces / 2) / far
                    found.append((far / SPEED * rng.uniform(0.985, 1.015), gain,
                                  gap[0] / far, bounces))
    return found


def impulse(box, surface: str, opening: float, seed: int = 1) -> list[list[float]]:
    rng = random.Random(f"room:{seed}")
    times = ring_times(box, surface, opening)
    count = dsp.seconds(min(MAX_S, max(times) * 0.85 + EARLY_S))
    volume = box[0] * box[1] * box[2]
    # the energy that images of the source bring per sample, before anything absorbs it
    dense = math.sqrt(4 * math.pi * SPEED / volume / dsp.RATE)
    early, fade_in = reflections(box, surface, opening, rng), dsp.seconds(EARLY_S)
    out = []
    for side in range(2):
        first = [0.0] * count
        for at, gain, lean, _ in early:
            ear = lean if side else -lean
            spot = int((at - 0.0003 * ear) * dsp.RATE)
            if 0 <= spot < count - 1:
                first[spot] += gain * (0.75 + 0.25 * ear) * rng.choice((1, 1, 1, -1))
        rough = dsp.filtered(first, "low", 7000)  # walls blur a reflection
        total = [v * (1 if i < fade_in * 0.7 else max(0.0, 1 - (i / fade_in - 0.7) / 0.3))
                 for i, v in enumerate(rough)]
        for centre, ring in zip(BANDS, times):
            length = min(count, dsp.seconds(ring * 1.1 + EARLY_S))
            hiss = [rng.gauss(0, 1) for _ in range(length)]
            low = centre / 2 ** 0.5 if centre > BANDS[0] else 40
            band = dsp.banded(hiss, [low, min(centre * 2 ** 0.5, 16000)])
            # white noise keeps in a band the share of energy that the band is wide
            fall = math.exp(-6.91 / ring / dsp.RATE)
            level = dense
            for i, value in enumerate(band):
                rise = min(1.0, i / fade_in) ** 2
                total[i] += value * level * rise
                level *= fall
        tail = dsp.seconds(0.05)
        for i in range(tail):
            total[count - 1 - i] *= i / tail
        out.append(total)
    return out


def turn(values: list[complex], back: bool) -> list[complex]:
    """Fourier transform of a power-of-two list (recursive, on whole slices)."""
    count = len(values)
    if count == 1:
        return values
    even, odd = turn(values[::2], back), turn(values[1::2], back)
    angle = (2 if back else -2) * math.pi / count
    odd = [cmath.rect(1, angle * i) * v for i, v in enumerate(odd)]
    return [a + b for a, b in zip(even, odd)] + [a - b for a, b in zip(even, odd)]


def convolve(signal: list[float], echo: list[float]) -> list[float]:
    """The signal heard through the echo. Both go through one transform, as real and imaginary."""
    total = len(signal) + len(echo) - 1
    size = 1 << (total - 1).bit_length()
    both = [complex(a, b) for a, b in zip_longest(signal, echo, fillvalue=0.0)]
    both = turn(both + [0j] * (size - len(both)), False)
    product = []
    for i, value in enumerate(both):
        other = both[-i].conjugate()
        product.append((value + other) * (value - other) * -0.25j)
    return [v.real / size for v in turn(product, True)[:total]]


def place(name: str) -> tuple:
    if name not in PLACES:
        raise InputError(f"no place called '{name}'; one of {', '.join(PLACES)}, or --box")
    return PLACES[name]


def write_wav(path: Path, channels: list[list[float]]) -> float:
    """Write 16-bit and return the gain that brings the file back to its true level."""
    peak = max(abs(v) for c in channels for v in c) or 1.0
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(dsp.RATE)
        out.writeframes(dsp.pcm16(channels, -0.5))
    return peak / 10 ** (-0.5 / 20)


def make(args) -> dict:
    box, surface, opening = place(args.place) if args.place else (args.box, "plaster", 0.05)
    if box is None:
        raise InputError("give a place name or --box WIDTH HEIGHT LENGTH")
    box, surface = args.box or box, args.surface or surface
    opening = opening if args.open is None else args.open
    if not all(1 <= side <= 200 for side in box) or not 0 <= opening <= 0.9:
        raise InputError("--box takes metres from 1 to 200 and --open a share from 0 to 0.9")
    data = {"file": args.out, "box": list(box), "surface": surface, "open": opening,
            "rt60": {str(b): round(t, 2) for b, t in
                     zip(BANDS, ring_times(box, surface, opening))}, "dry_run": args.dry_run}
    if not args.dry_run:
        channels = impulse(box, surface, opening, args.seed)
        data["gain"] = round(write_wav(Path(args.out), channels), 4)
        data["seconds"] = round(len(channels[0]) / dsp.RATE, 2)
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    maker = commands.add_parser("make")
    maker.add_argument("place", nargs="?")
    maker.add_argument("--box", type=float, nargs=3, metavar=("WIDTH", "HEIGHT", "LENGTH"))
    maker.add_argument("--surface", choices=sorted(SURFACES))
    maker.add_argument("--open", type=float)
    maker.add_argument("--seed", type=int, default=1)
    maker.add_argument("--out", required=True)
    maker.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            data = {"places": {name: {"box": box, "surface": surface, "open": opening}
                               for name, (box, surface, opening) in PLACES.items()},
                    "surfaces": sorted(SURFACES)}
            summary = f"{len(PLACES)} places."
        else:
            data = make(args)
            summary = (f"{'Would write' if args.dry_run else 'Wrote'} the echo of the place; it "
                       f"rings {data['rt60']['1000']} s. Play it at the gain in data.gain.")
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "summary": summary, "data": data, "warnings": [],
                      "next": None}, ensure_ascii=False))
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
