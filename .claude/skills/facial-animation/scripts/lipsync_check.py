#!/usr/bin/env python3
"""Check a lip-sync track before it goes on a face.

Input: Rhubarb Lip Sync JSON (`rhubarb -f json`: {"metadata": {"duration": s},
"mouthCues": [{"start": s, "end": s, "value": "A"}]}) or a CSV with columns start, end, value.
Mouth shapes follow Rhubarb's set: A (closed, M/B/P), B (slightly open, clenched teeth),
C (open), D (wide open), E (rounded), F (puckered, W/OO), and the optional G (F/V, lower lip
bitten), H (L, tongue up) and X (rest).

Checks:
- cues are in order, with no gap or overlap larger than half a frame;
- the track covers the line: starts within one frame of 0 and ends within one frame of the
  audio duration (from the JSON metadata or --duration);
- every value is a known shape, and, with --shapes, every shape used was drawn or modelled;
  a missing optional shape is reported with Rhubarb's documented fallback (G to B, H to C,
  X to A);
- no more than --max-short (default 20 %) of cues last under --min-hold-frames frames
  (default 2) at --fps (default 30): faster than that, mouths flicker (common practice);
- the track ends on a closed or rest shape (A or X), so the face does not freeze open.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from itertools import pairwise
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASIC = set("ABCDEF")
EXTENDED = {"G": "B", "H": "C", "X": "A"}
SHAPES = BASIC | set(EXTENDED)


class InputError(Exception):
    pass


def load(path: Path) -> tuple[list[dict], float | None]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
        cues = data.get("mouthCues") if isinstance(data, dict) else None
        if not isinstance(cues, list):
            raise InputError("JSON needs a 'mouthCues' list (Rhubarb format)")
        duration = (data.get("metadata") or {}).get("duration")
    else:
        reader = csv.DictReader(text.splitlines())
        if not {"start", "end", "value"} <= set(reader.fieldnames or []):
            raise InputError("CSV needs columns start, end, value")
        cues, duration = list(reader), None
    out = []
    for index, cue in enumerate(cues):
        try:
            start, end = float(cue["start"]), float(cue["end"])
            value = str(cue["value"]).strip().upper()
        except (KeyError, TypeError, ValueError) as exc:
            raise InputError(f"cue {index + 1} needs numeric start/end and a value") from exc
        if end <= start:
            raise InputError(f"cue {index + 1}: end must be after start")
        out.append({"start": start, "end": end, "value": value})
    if not out:
        raise InputError("track has no cues")
    return out, float(duration) if duration is not None else None


def analyse(cues: list[dict], duration: float | None, args: argparse.Namespace
            ) -> tuple[dict, list[str]]:
    problems: list[str] = []
    frame = 1 / args.fps
    for prev, cue in pairwise(cues):
        jump = cue["start"] - prev["end"]
        if abs(jump) > frame / 2:
            kind = "gap" if jump > 0 else "overlap"
            problems.append(f"{kind} of {abs(jump):.3f}s at {prev['end']:.2f}s")
    if cues[0]["start"] > frame:
        problems.append(f"track starts at {cues[0]['start']:.2f}s, not at 0")
    if duration is not None and abs(cues[-1]["end"] - duration) > frame:
        problems.append(f"track ends at {cues[-1]['end']:.2f}s but the line lasts "
                        f"{duration:.2f}s")
    unknown = sorted({c["value"] for c in cues} - SHAPES)
    if unknown:
        problems.append(f"unknown shape(s) {', '.join(unknown)}; use A-H and X")
    used = {c["value"] for c in cues} & SHAPES
    if args.shapes:
        drawn = {s.strip().upper() for s in args.shapes.split(",") if s.strip()}
        if not drawn >= BASIC:
            problems.append(f"basic shape(s) {', '.join(sorted(BASIC - drawn))} not drawn; "
                            "A-F are the minimum set")
        for shape in sorted(used - drawn):
            if shape in EXTENDED:
                problems.append(f"{shape} used but not drawn; rerun Rhubarb with "
                                f"--extendedShapes limited to the drawn ones, or map {shape} "
                                f"to {EXTENDED[shape]}")
    min_hold = args.min_hold_frames * frame
    short = [c for c in cues if c["end"] - c["start"] < min_hold - 1e-9]
    share = 100 * len(short) / len(cues)
    if share > args.max_short:
        problems.append(f"{share:.0f}% of cues are shorter than {args.min_hold_frames} frames "
                        f"at {args.fps:g} fps (max {args.max_short:g}%); the mouth will "
                        "flicker; merge or drop the shortest")
    if cues[-1]["value"] not in ("A", "X"):
        problems.append(f"track ends on {cues[-1]['value']}; end on A or X so the mouth closes")
    counts: dict[str, int] = {}
    for cue in cues:
        counts[cue["value"]] = counts.get(cue["value"], 0) + 1
    report = {"cues": len(cues), "length_s": round(cues[-1]["end"] - cues[0]["start"], 2),
              "short_pct": round(share, 1), "shapes": dict(sorted(counts.items()))}
    return report, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a lip-sync (viseme) track.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("track", help="Rhubarb JSON or start,end,value CSV")
    parser.add_argument("--duration", type=float, help="audio length in seconds")
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--min-hold-frames", type=float, default=2.0)
    parser.add_argument("--max-short", type=float, default=20.0, help="max %% of short cues")
    parser.add_argument("--shapes", help="comma list of shapes that exist, e.g. A,B,C,D,E,F,X")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.fps <= 0:
            raise InputError("--fps must be positive")
        cues, duration = load(Path(args.track))
        report, problems = analyse(cues, args.duration or duration, args)
    except InputError as exc:
        ok, summary, report, problems, code = False, str(exc), {}, [], 2
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Lip-sync track is complete and holds every shape long enough." if ok \
            else f"{len(problems)} lip-sync problem(s)."
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**report, "problems": problems},
                          "warnings": [], "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in report.items():
            print(f"  {key}: {value}")
        for line in problems:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
