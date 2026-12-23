#!/usr/bin/env python3
"""Check that a music segment loops cleanly and lasts a whole number of bars.

Reads a PCM WAV (8, 16, 24 or 32-bit integer, any channel count) and reports:
- length in bars at --bpm and --beats-per-bar, and whether it is whole within --tolerance-ms;
- the seam: the jump between the last and the first sample of each channel, and how far the
  first and last samples sit from zero (a loop point on a zero crossing does not click);
Use --tail-ms when the file carries a release tail after the loop end (the tail is excluded
from the bar count and from the seam check, which then compares the loop end with the start).

Thresholds are starting points (common practice), not published figures.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
import wave
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DEFAULT_SEAM = 0.02   # about -34 dBFS; a starting point (common practice), tune by ear
DEFAULT_TOLERANCE_MS = 2.0


class InputError(Exception):
    pass


def _sample(frame: bytes, channel: int, width: int) -> float:
    chunk = frame[channel * width:(channel + 1) * width]
    if width == 1:
        return (chunk[0] - 128) / 128
    value = int.from_bytes(chunk, "little", signed=True)
    return value / float(1 << (8 * width - 1))


def read_edges(path: Path, tail_ms: float) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        with wave.open(str(path), "rb") as handle:
            rate, channels, width = (handle.getframerate(), handle.getnchannels(),
                                     handle.getsampwidth())
            frames = handle.getnframes()
            loop_frames = frames - round(tail_ms / 1000 * rate)
            if loop_frames < 2:
                raise InputError("The loop is shorter than two samples after removing the tail.")
            first = handle.readframes(1)
            handle.setpos(loop_frames - 1)
            last = handle.readframes(1)
    except (wave.Error, EOFError) as exc:
        raise InputError(f"{path.name} is not a PCM WAV this script can read: {exc}") from exc
    return {"rate": rate, "channels": channels, "loop_frames": loop_frames,
            "first": [_sample(first, c, width) for c in range(channels)],
            "last": [_sample(last, c, width) for c in range(channels)]}


def analyse(edges: dict, bpm: float, beats_per_bar: int, tolerance_ms: float,
            seam_limit: float) -> tuple[list[str], dict]:
    problems = []
    seconds = edges["loop_frames"] / edges["rate"]
    bar_seconds = beats_per_bar * 60.0 / bpm
    bars = seconds / bar_seconds
    whole = round(bars)
    error_ms = abs(seconds - whole * bar_seconds) * 1000
    if whole < 1 or error_ms > tolerance_ms:
        problems.append(f"loop is {bars:.3f} bars at {bpm:g} BPM; the nearest whole length "
                        f"({max(whole, 1)} bars) is {error_ms:.1f} ms away "
                        f"(max {tolerance_ms:g} ms)")
    seam = max(abs(a - b) for a, b in zip(edges["first"], edges["last"]))
    edge = max(abs(v) for v in edges["first"] + edges["last"])
    if seam > seam_limit:
        problems.append(f"seam jump {seam:.3f} of full scale (max {seam_limit}); move the loop "
                        "points to zero crossings or add a short crossfade")
    if edge > seam_limit:
        problems.append(f"loop edge sits {edge:.3f} from zero (max {seam_limit}); cut on a "
                        "zero crossing")
    return problems, {"seconds": round(seconds, 4), "bars": round(bars, 3),
                      "bar_error_ms": round(error_ms, 2), "seam_jump": round(seam, 4),
                      "edge_level": round(edge, 4), "channels": edges["channels"],
                      "rate": edges["rate"]}


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []):
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a music loop: whole bars, clean seam.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("wav", help="PCM WAV segment")
    parser.add_argument("--bpm", type=float, required=True, help="tempo in beats per minute")
    parser.add_argument("--beats-per-bar", type=int, default=4, help="default 4")
    parser.add_argument("--tail-ms", type=float, default=0.0,
                        help="release tail after the loop end, excluded from the checks")
    parser.add_argument("--tolerance-ms", type=float, default=DEFAULT_TOLERANCE_MS,
                        help=f"allowed bar-length error (default {DEFAULT_TOLERANCE_MS:g})")
    parser.add_argument("--seam", type=float, default=DEFAULT_SEAM,
                        help=f"max seam jump and edge level, full scale = 1 (default "
                             f"{DEFAULT_SEAM})")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.bpm <= 0 or args.beats_per_bar <= 0 or args.tail_ms < 0:
            raise InputError("--bpm and --beats-per-bar must be positive, --tail-ms not negative")
        problems, stats = analyse(read_edges(Path(args.wav), args.tail_ms), args.bpm,
                                  args.beats_per_bar, args.tolerance_ms, args.seam)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    ok = not problems
    summary = (f"Loop is {round(stats['bars'])} whole bar(s) with a clean seam." if ok
               else f"{len(problems)} loop problem(s).")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
