#!/usr/bin/env python3
"""Check a shot list: durations, the 180-degree rule, skippable cutscenes and camera hand-off.

Input: CSV (UTF-8) with columns
    scene, shot, duration_s, size, axis_side, player_control, skippable, handoff
- size: ews, ws, ms, mcu, cu, ecu, ots, pov, insert (shot grammar abbreviations);
- axis_side: L or R of the line of action, `neutral` for a shot on the line, or `-` when the
  scene has no line of action;
- player_control: none, partial or full;
- skippable: yes or no; every shot where the player has no control must be skippable;
- handoff: on the last shot of each scene, how the gameplay camera takes over (for example
  "blend 0.5s to follow cam behind player"); blank on other shots.

Rule: inside a scene the camera may not jump from L to R (or R to L) without a neutral shot
between them, so screen direction stays readable.

See assets/shot-list.csv. Exit codes: 0 pass, 1 problems found, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COLUMNS = {"scene", "shot", "duration_s", "size", "axis_side", "player_control", "skippable",
           "handoff"}
SIZES = {"ews", "ws", "ms", "mcu", "cu", "ecu", "ots", "pov", "insert"}
SIDES = {"l", "r", "neutral", "-"}
CONTROL = {"none", "partial", "full"}


class InputError(Exception):
    pass


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"Missing column(s): {', '.join(sorted(missing))}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def analyse(rows: list[dict]) -> tuple[list[str], dict]:
    problems: list[str] = []
    scenes: dict[str, list[dict]] = {}
    for row in rows:
        scenes.setdefault(row["scene"], []).append(row)
    total = 0.0
    for scene, shots in scenes.items():
        last_side = None
        for index, shot in enumerate(shots):
            name = f"{scene}/{shot['shot'] or index + 1}"
            try:
                duration = float(shot["duration_s"])
                if duration <= 0:
                    raise ValueError
                total += duration
            except ValueError:
                problems.append(f"{name}: duration_s must be a positive number")
            if shot["size"].lower() not in SIZES:
                problems.append(f"{name}: size must be one of {', '.join(sorted(SIZES))}")
            side = shot["axis_side"].lower()
            if side not in SIDES:
                problems.append(f"{name}: axis_side must be L, R, neutral or -")
            elif side in ("l", "r"):
                if last_side and last_side != side:
                    problems.append(f"{name}: crosses the line of action ({last_side.upper()} "
                                    f"to {side.upper()}) without a neutral shot")
                last_side = side
            elif side == "neutral":
                last_side = None
            control = shot["player_control"].lower()
            if control not in CONTROL:
                problems.append(f"{name}: player_control must be none, partial or full")
            if control == "none" and shot["skippable"].lower() != "yes":
                problems.append(f"{name}: the player has no control, so the shot must be "
                                "skippable")
            is_last = index == len(shots) - 1
            if is_last and not shot["handoff"]:
                problems.append(f"{name}: last shot of the scene needs a camera hand-off")
    return problems, {"scenes": len(scenes), "shots": len(rows), "seconds": round(total, 2)}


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
    parser = argparse.ArgumentParser(description="Check a cinematic shot list (CSV).",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="shot-list CSV")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, stats = analyse(load(Path(args.table)))
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    ok = not problems
    summary = (f"{stats['shots']} shot(s) in {stats['scenes']} scene(s), {stats['seconds']} s, "
               "pass." if ok else f"{len(problems)} shot-list problem(s).")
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
