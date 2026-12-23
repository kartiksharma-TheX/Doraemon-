#!/usr/bin/env python3
"""Check the level progression of a whole game: which level teaches what, and how hard each is.

Reads the JSON written from assets/level-progression.json: the levels in play order, each with
`id`, `purpose` (teach, develop, twist, test, rest, story), `new` (the mechanics it introduces),
`uses` (mechanics from earlier levels it builds on) and `intensity` 0..1 (planned difficulty).
An optional top-level `basics` lists what the first level assumes: the verbs of the genre a player
knows at once (move, jump, look) and the things met without a lesson (pickups, checkpoints).

Checks that:
- the first level teaches, and no level introduces more than one new mechanic (common practice);
- every mechanic a level uses is a basic or was introduced in that level or an earlier one;
- at most --max-basics basics, and none of them introduced again by a level;
- every mechanic is introduced once, and used again in a later level (develop, twist, test);
- with --mechanics docs/mechanics.json: every core mechanic of the sheet is introduced, and
  every mechanic named here exists in the sheet (by id or verb);
- difficulty rises in waves: the last third is harder on average than the first third, no
  step up between two levels is larger than --max-step, no more than --max-rise rises in a row
  without an easier level, and the last level is among the hardest (common practice);
- with --levels DIR: each level spec DIR/<id>.json teaches only mechanics introduced by now
  and its beats use nothing that is not introduced yet.

Usage: check_progression.py PROGRESSION.json [--mechanics SHEET] [--levels DIR] [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PURPOSES = {"teach", "develop", "twist", "test", "rest", "story"}
MAX_NEW = 1  # new mechanics per level; common practice (Unity, Level design basics)
MAX_BASICS = 4  # what a first level can assume before it is a tutorial; common practice
MAX_BYTES = 2_000_000


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    if not path.is_file():
        raise InputError(f"{what} not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{what} is larger than 2 MB: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc


def names(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def load(path: Path) -> tuple[list[dict], list[str]]:
    data = read_json(path, "progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list) or not levels:
        raise InputError("the progression needs a non-empty 'levels' list")
    basics = data.get("basics", [])
    if not isinstance(basics, list) or len(names(basics)) != len(basics):
        raise InputError("'basics' must be a list of mechanic ids")
    seen = set()
    for index, level in enumerate(levels, start=1):
        if not isinstance(level, dict) or not isinstance(level.get("id"), str):
            raise InputError(f"level {index}: needs an 'id'")
        if level["id"] in seen:
            raise InputError(f"level {index}: id '{level['id']}' is used twice")
        seen.add(level["id"])
        intensity = level.get("intensity")
        if isinstance(intensity, bool) or not isinstance(intensity, int | float) or \
                not math.isfinite(intensity) or not 0 <= intensity <= 1:
            raise InputError(f"level '{level['id']}': 'intensity' must be a number from 0 to 1")
    return levels, basics


def check_teaching(levels: list[dict], basics: list[str],
                   max_basics: int) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    introduced: dict[str, int] = {}
    used_later: set[str] = set()
    if len(basics) > max_basics:
        problems.append(f"{len(basics)} basics ({', '.join(basics)}); at most {max_basics}, "
                        "introduce the others in a level")
    if levels[0].get("purpose") != "teach":
        problems.append(f"the first level '{levels[0]['id']}' has purpose "
                        f"'{levels[0].get('purpose')}', not teach")
    for index, level in enumerate(levels):
        label = f"level '{level['id']}'"
        if level.get("purpose") not in PURPOSES:
            problems.append(f"{label}: purpose must be one of {', '.join(sorted(PURPOSES))}")
        new = names(level.get("new"))
        if len(new) > MAX_NEW:
            problems.append(f"{label}: introduces {len(new)} mechanics ({', '.join(new)}); "
                            f"at most {MAX_NEW} per level, split it or move one later")
        for mechanic in new:
            if mechanic in basics:
                problems.append(f"{label}: '{mechanic}' is in 'basics' and introduced here; "
                                "keep one of the two")
            elif mechanic in introduced:
                problems.append(f"{label}: '{mechanic}' was already introduced in level "
                                f"'{levels[introduced[mechanic]]['id']}'")
            else:
                introduced[mechanic] = index
        for mechanic in names(level.get("uses")):
            if mechanic in basics:
                continue
            if mechanic not in introduced:
                problems.append(f"{label}: uses '{mechanic}' before any level introduces it")
            elif introduced[mechanic] < index:
                used_later.add(mechanic)
        if new and level.get("purpose") in {"test", "rest"}:
            warnings.append(f"{label}: a {level.get('purpose')} level introduces "
                            f"{', '.join(new)}; teach it safely first")
    last = len(levels) - 1
    for mechanic, index in introduced.items():
        if mechanic not in used_later and index < last:
            warnings.append(f"'{mechanic}' is introduced in level '{levels[index]['id']}' and "
                            "never used again; develop, twist or test it later, or cut it")
    return problems, warnings, introduced


def check_sheet(sheet_path: Path, introduced: dict) -> tuple[list[str], list[str]]:
    sheet = read_json(sheet_path, "mechanics sheet")
    mechanics = sheet.get("mechanics") if isinstance(sheet, dict) else None
    if not isinstance(mechanics, list):
        raise InputError("the mechanics sheet needs a 'mechanics' list")
    known, core = set(), []
    for item in mechanics:
        if isinstance(item, dict):
            ids = {v for v in (item.get("id"), item.get("verb")) if isinstance(v, str)}
            known |= ids
            if item.get("core") is True:
                core.append((item.get("id"), ids))
    problems = [f"core mechanic '{name}' is never introduced by any level"
                for name, ids in core if not ids & set(introduced)]
    warnings = [f"'{name}' is not a mechanic id or verb in the mechanics sheet"
                for name in introduced if name not in known]
    return problems, warnings


def check_curve(levels: list[dict], max_step: float, max_rise: int) -> list[str]:
    values = [float(level["intensity"]) for level in levels]
    problems = []
    if len(values) >= 3:
        third = max(1, len(values) // 3)
        if statistics.fmean(values[-third:]) <= statistics.fmean(values[:third]):
            problems.append("the last third of the game is not harder on average than the "
                            "first third")
        if values[-1] < max(values) - 0.1:
            problems.append(f"the last level '{levels[-1]['id']}' ({values[-1]:g}) is not "
                            f"among the hardest (peak {max(values):g})")
    rises = 0
    for index in range(1, len(values)):
        step = values[index] - values[index - 1]
        if step > max_step:
            problems.append(f"level '{levels[index]['id']}': difficulty jumps by {step:.2f} "
                            f"(more than {max_step:g}); add a level in between or ease it")
        rises = rises + 1 if step > 0 else 0
        if rises > max_rise:
            problems.append(f"level '{levels[index]['id']}': {rises} harder levels in a row; "
                            "put an easier level (rest, story or a gentle teach) before it")
            rises = 0
    return problems


def check_specs(levels: list[dict], folder: Path,
                basics: list[str]) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    known = set(basics)
    for level in levels:
        known |= set(names(level.get("new")))
        path = folder / f"{level['id']}.json"
        if not path.is_file():
            warnings.append(f"level '{level['id']}': no spec at {path.name} yet")
            continue
        spec = read_json(path, "level spec")
        beats = spec.get("beats") if isinstance(spec, dict) else None
        for beat in beats if isinstance(beats, list) else []:
            mechanic = beat.get("mechanic") if isinstance(beat, dict) else None
            if isinstance(mechanic, str) and mechanic not in known:
                problems.append(f"level '{level['id']}': a beat uses '{mechanic}', which the "
                                "progression has not introduced by this level")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="level progression JSON")
    parser.add_argument("--mechanics", help="mechanics sheet (docs/mechanics.json)")
    parser.add_argument("--levels", help="folder with one level spec per level id")
    parser.add_argument("--max-step", type=float, default=0.3,
                        help="largest rise in intensity between two levels (common practice)")
    parser.add_argument("--max-rise", type=int, default=3,
                        help="harder levels allowed in a row before an easier one")
    parser.add_argument("--max-basics", type=int, default=MAX_BASICS,
                        help="mechanics the first level may assume (common practice)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        levels, basics = load(Path(args.path))
        problems, warnings, introduced = check_teaching(levels, basics, args.max_basics)
        placed = {**introduced, **dict.fromkeys(basics, 0)}
        problems += check_curve(levels, args.max_step, args.max_rise)
        if args.mechanics:
            p, w = check_sheet(Path(args.mechanics), placed)
            problems += p
            warnings += w
        if args.levels:
            p, w = check_specs(levels, Path(args.levels), basics)
            problems += p
            warnings += w
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = ("Progression passes: one new mechanic at a time, each reused, difficulty in "
               "waves." if ok else f"{len(problems)} progression problem(s).")
    data = {"levels": len(levels), "basics": basics, "mechanics": sorted(introduced),
            "problems": problems}
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2, ensure_ascii=False))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
