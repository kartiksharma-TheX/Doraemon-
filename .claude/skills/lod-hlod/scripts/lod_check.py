#!/usr/bin/env python3
"""Check LOD chains: reduction per step, switch order and pixels per triangle at each switch.

    lod_check.py lods.json [--height 1080] [--json]

The table (see assets/lods.json) lists `meshes`, each with `name` and `lods`: entries with
`tris` and `screen_size`, the share of the screen height the object's bounds cover when that
LOD starts (LOD 0 usually 1.0). Optional per mesh: `cull_screen_size`, below which the mesh is
hidden. Optional at the top: `min_pixels_per_tri` (default 10) and `max_ratio` (default 0.6).

At a switch the object covers about (screen_size x height)^2 x pi / 4 pixels (a disc). The
check fails when:
- screen sizes do not strictly decrease along the chain;
- a LOD keeps more than max_ratio of the previous LOD's triangles (the step barely helps), or
  does not reduce at all;
- the previous LOD, at the moment it hands over (its last screen size), has fewer than
  min_pixels_per_tri pixels per triangle (tiny triangles waste quad shading).

Warning: a mesh above 5,000 triangles with only one LOD, or no cull size.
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


class InputError(Exception):
    pass


def positive(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise InputError(f"{name} must be a number above 0")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    meshes = data.get("meshes") if isinstance(data, dict) else None
    if not isinstance(meshes, list) or not meshes:
        raise InputError("the table needs a non-empty meshes list")
    for mesh in meshes:
        if not isinstance(mesh, dict) or not mesh.get("name"):
            raise InputError("each mesh needs a name")
        lods = mesh.get("lods")
        if not isinstance(lods, list) or not lods:
            raise InputError(f"{mesh['name']}: lods must be a non-empty list")
        for lod in lods:
            if not isinstance(lod, dict):
                raise InputError(f"{mesh['name']}: each LOD needs tris and screen_size")
            positive(lod.get("tris"), f"{mesh['name']}.tris")
            positive(lod.get("screen_size"), f"{mesh['name']}.screen_size")
    return data


def pixels(screen_size: float, height: int) -> float:
    return (screen_size * height) ** 2 * math.pi / 4


def check(data: dict, height: int) -> tuple[dict, list[str], list[str]]:
    problems, warnings, rows = [], [], []
    min_ppt = data.get("min_pixels_per_tri", 10)
    max_ratio = data.get("max_ratio", 0.6)
    for mesh in data["meshes"]:
        name, lods = mesh["name"], mesh["lods"]
        handover = []
        for i in range(1, len(lods)):
            prev, cur = lods[i - 1], lods[i]
            if cur["screen_size"] >= prev["screen_size"]:
                problems.append(f"{name}: LOD {i} screen size does not decrease")
                continue
            ratio = cur["tris"] / prev["tris"]
            if ratio >= 1:
                problems.append(f"{name}: LOD {i} does not reduce triangles")
            elif ratio > max_ratio:
                problems.append(f"{name}: LOD {i} keeps {ratio:.0%} of LOD {i - 1}'s triangles")
            ppt = pixels(cur["screen_size"], height) / prev["tris"]
            handover.append(round(ppt, 1))
            if ppt < min_ppt:
                problems.append(f"{name}: LOD {i - 1} hands over at {ppt:.1f} pixels per "
                                f"triangle (under {min_ppt}); switch earlier")
        if len(lods) == 1 and lods[0]["tris"] > 5000:
            warnings.append(f"{name}: {int(lods[0]['tris'])} triangles with a single LOD")
        if "cull_screen_size" not in mesh:
            warnings.append(f"{name}: no cull_screen_size")
        rows.append({"name": name, "lods": len(lods), "pixels_per_tri_at_switch": handover})
    return {"height": height, "meshes": rows}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check LOD chains.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="lods.json")
    parser.add_argument("--height", type=int, default=1080, help="screen height in pixels")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.height <= 0:
            raise InputError("--height must be above 0")
        data, problems, warnings = check(load(Path(args.table)), args.height)
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"All {len(data['meshes'])} LOD chains hold at {args.height}p." if ok
                   else f"{len(problems)} LOD problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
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
