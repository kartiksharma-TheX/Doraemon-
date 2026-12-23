#!/usr/bin/env python3
"""Check an open-world streaming plan: lead time at top speed, throughput, memory, precision.

    stream_plan.py streaming.json [--json]

The plan (see assets/streaming.json) gives `world_size_m` (side), `cell_size_m`,
`loading_range_m`, `max_speed_mps` (fastest traversal), `cell_load_s` (worst measured load time
of one cell on the slowest device), `parallel_loads`, `cell_memory_mb` (resident memory of a
typical cell), `memory_budget_mb` and `precision` (single, double or rebase; rebase also needs
`rebase_distance_m`).

The check fails when:
- lead time is short: a cell starts loading when it enters the loading range and must be ready
  before the player reaches its edge, so (loading_range - cell_size) / max_speed < cell_load_s;
- throughput is short: moving one cell forward brings a row of ceil(2 x range / cell) + 1 new
  cells, which must load in the time it takes to cross one cell;
- resident cells ((2 x ceil(range / cell) + 1)^2) x cell memory exceed the memory budget;
- with single precision (no rebasing), the float spacing at the farthest coordinate is about
  2 mm (2^-9 m, from 16,384 m out; the farthest coordinate is half the world size with the
  origin at the centre, or the rebase distance).

Warning: float spacing of about 1 mm (2^-10 m, from 8,192 m out).
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

NUMBERS = ("world_size_m", "cell_size_m", "loading_range_m", "max_speed_mps", "cell_load_s",
           "parallel_loads", "cell_memory_mb", "memory_budget_mb")
PRECISIONS = ("single", "double", "rebase")


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(plan, dict):
        raise InputError("the plan must be a JSON object")
    for key in NUMBERS:
        value = plan.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise InputError(f"{key} must be a number above 0")
    if plan.get("precision", "single") not in PRECISIONS:
        raise InputError(f"precision must be one of {', '.join(PRECISIONS)}")
    if plan.get("precision") == "rebase":
        value = plan.get("rebase_distance_m")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise InputError("rebase needs rebase_distance_m above 0")
    return plan


def float_spacing(coordinate: float) -> float:
    """Distance between adjacent single-precision floats at this magnitude, in metres."""
    if coordinate < 1:
        return 2.0 ** -24
    return 2.0 ** (math.floor(math.log2(coordinate)) - 23)


def check(plan: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    cell, rng, speed = plan["cell_size_m"], plan["loading_range_m"], plan["max_speed_mps"]
    lead_s = (rng - cell) / speed
    if lead_s < plan["cell_load_s"]:
        problems.append(f"lead time {max(lead_s, 0):.2f} s at {speed} m/s is under the "
                        f"{plan['cell_load_s']} s cell load: the player reaches unloaded cells")
    row = math.ceil(2 * rng / cell) + 1
    row_load_s = row * plan["cell_load_s"] / plan["parallel_loads"]
    cross_s = cell / speed
    if row_load_s > cross_s:
        problems.append(f"a row of {row} cells takes {row_load_s:.2f} s to load but one cell "
                        f"is crossed in {cross_s:.2f} s: loading falls behind")
    side = 2 * math.ceil(rng / cell) + 1
    resident = side * side
    memory = resident * plan["cell_memory_mb"]
    if memory > plan["memory_budget_mb"]:
        problems.append(f"{resident} resident cells take {memory:.0f} MB, over "
                        f"{plan['memory_budget_mb']} MB")
    precision = plan.get("precision", "single")
    far = plan["world_size_m"] / 2
    if precision == "rebase":
        far = min(far, plan["rebase_distance_m"])
    spacing = 0.0 if precision == "double" else float_spacing(far)
    if spacing >= 2.0 ** -9:
        problems.append(f"float spacing {spacing * 1000:.2f} mm at {far:.0f} m from the "
                        "origin: use doubles or origin rebasing")
    elif spacing >= 2.0 ** -10:
        warnings.append(f"float spacing {spacing * 1000:.2f} mm at {far:.0f} m from the origin")
    data = {"lead_time_s": round(lead_s, 2), "row_cells": row,
            "row_load_s": round(row_load_s, 2), "cross_cell_s": round(cross_s, 2),
            "resident_cells": resident, "resident_mb": round(memory, 1),
            "far_coordinate_m": far, "float_spacing_mm": round(spacing * 1000, 4)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an open-world streaming plan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("plan", help="streaming.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.plan)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = ("Streaming keeps ahead of the player within memory." if ok
                   else f"{len(problems)} streaming plan problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            print(f"  {key}: {value}")
        for line in problems + [f"warning: {w}" for w in warnings]:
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
