#!/usr/bin/env python3
"""Check a terrain plan: metres per vertex, height step, engine resolution rules, memory.

    terrain_plan.py terrain.json [--json]

The plan (see assets/terrain.json) gives `engine` (unreal, unity, godot or other), `size_m`
(side length of one terrain), `heightmap_px` (vertices per side), `height_range_m`, `bits`
(8 or 16), `layers` (material layers), `layers_per_component` (most layers painted in one
component or tile), `splat_px` (splat map side) and `memory_budget_mb` for height plus splat
maps.

The check fails when:
- Unity's heightmap is not 2^n + 1 between 33 and 4097;
- one height step (range / (2^bits - 1)) is above 5 cm (visible terracing at eye level);
- metres per vertex is above 4 (shapes too coarse for walking);
- height and splat maps exceed the memory budget.

Warnings: an Unreal size outside the recommended table (1009, 2017, 4033, 8129 and smaller),
metres per vertex below 0.25 (memory without visible gain), more than 4 layers per component,
a terrain over 16 km across (precision; see open-world-streaming).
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

ENGINES = ("unreal", "unity", "godot", "other")
UNREAL_SIZES = (8129, 4033, 2017, 1009, 505, 253, 127)
MAX_STEP_M = 0.05
NUMBERS = ("size_m", "heightmap_px", "height_range_m", "bits", "layers", "layers_per_component",
           "splat_px", "memory_budget_mb")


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
    if plan.get("engine") not in ENGINES:
        raise InputError(f"engine must be one of {', '.join(ENGINES)}")
    for key in NUMBERS:
        value = plan.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise InputError(f"{key} must be a number above 0")
    if plan["bits"] not in (8, 16, 32):
        raise InputError("bits must be 8, 16 or 32")
    if plan["heightmap_px"] < 2:
        raise InputError("heightmap_px must be at least 2")
    return plan


def check(plan: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings = [], []
    px = int(plan["heightmap_px"])
    m_per_vertex = plan["size_m"] / (px - 1)
    step = plan["height_range_m"] / (2 ** plan["bits"] - 1) if plan["bits"] < 32 else 0.0
    if plan["engine"] == "unity":
        n = math.log2(px - 1) if px > 1 else 0
        if not (n.is_integer() and 33 <= px <= 4097):
            problems.append(f"Unity heightmaps are 2^n + 1 from 33 to 4097; got {px}")
    if plan["engine"] == "unreal" and px not in UNREAL_SIZES:
        warnings.append(f"{px} is not an Unreal recommended landscape size "
                        f"({', '.join(map(str, UNREAL_SIZES[:4]))})")
    if step > MAX_STEP_M:
        problems.append(f"height step {step * 100:.1f} cm is above {MAX_STEP_M * 100:.0f} cm: "
                        "visible terracing")
    if m_per_vertex > 4:
        problems.append(f"{m_per_vertex:.2f} m per vertex is too coarse for walking")
    elif m_per_vertex < 0.25:
        warnings.append(f"{m_per_vertex:.2f} m per vertex costs memory without visible gain")
    if plan["layers_per_component"] > 4:
        warnings.append("more than 4 layers per component: extra passes or samplers")
    height_mb = px * px * max(plan["bits"], 8) / 8 / 1e6
    splat_mb = plan["splat_px"] ** 2 * 4 * math.ceil(plan["layers"] / 4) / 1e6
    if height_mb + splat_mb > plan["memory_budget_mb"]:
        problems.append(f"height and splat maps take {height_mb + splat_mb:.0f} MB, over "
                        f"{plan['memory_budget_mb']} MB")
    if plan["size_m"] > 16000:
        warnings.append("terrain over 16 km across: plan origin rebasing or double precision")
    data = {"metres_per_vertex": round(m_per_vertex, 3), "height_step_cm": round(step * 100, 3),
            "height_mb": round(height_mb, 1), "splat_mb": round(splat_mb, 1)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a terrain plan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("plan", help="terrain.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.plan)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Terrain plan holds." if ok else f"{len(problems)} terrain plan problem(s)."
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
