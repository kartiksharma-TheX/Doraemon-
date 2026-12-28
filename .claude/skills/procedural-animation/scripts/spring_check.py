#!/usr/bin/env python3
"""Check procedural springs: stability at the lowest frame rate, overshoot and settle time.

    spring_check.py springs.json [--json]

The file (see assets/procedural-animation.json) gives `min_fps` and `springs`, each with
`name`, `frequency_hz` (f), `damping` (z) and optionally `response` (r, default 0) and
`max_settle_s`. These are second-order dynamics parameters:
k1 = z / (pi f), k2 = 1 / (2 pi f)^2, k3 = r z / (2 pi f).

Semi-implicit integration of y + k1 y' + k2 y'' = x + k3 x' is stable while
dt < sqrt(4 k2 + k1^2) - k1 (t3ssel8r). The check fails when:
- frequency or damping is not above 0;
- the frame time at min_fps is above a spring's stable step (sub-step or clamp it);
- the 2 % settle time exceeds the spring's max_settle_s.

Reported per spring: stable step, overshoot (z < 1: exp(-z pi / sqrt(1 - z^2))) and settle time
(about 4 / (z omega) when z < 1, about 5.8 / omega when z = 1, longer when z > 1).
Warning: damping under 0.3 (keeps wobbling) or response under -1 (strong anticipation).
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


def num(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{name} must be a number")
    return float(value)


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"{path.name} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("springs"), list) \
            or not data["springs"]:
        raise InputError("the file needs a non-empty springs list")
    if num(data.get("min_fps"), "min_fps") <= 0:
        raise InputError("min_fps must be above 0")
    for spring in data["springs"]:
        if not isinstance(spring, dict) or not spring.get("name"):
            raise InputError("each spring needs a name")
        num(spring.get("frequency_hz"), f"{spring['name']}.frequency_hz")
        num(spring.get("damping"), f"{spring['name']}.damping")
        num(spring.get("response", 0), f"{spring['name']}.response")
    return data


def settle_time(f: float, z: float) -> float:
    omega = 2 * math.pi * f
    if z < 1:
        return 4 / (z * omega)
    if z == 1:
        return 5.8 / omega
    slow = omega * (z - math.sqrt(z * z - 1))  # slower real pole
    return 4 / slow


def check(data: dict) -> tuple[dict, list[str], list[str]]:
    problems, warnings, rows = [], [], []
    dt = 1 / data["min_fps"]
    for spring in data["springs"]:
        name, f, z = spring["name"], spring["frequency_hz"], spring["damping"]
        r = spring.get("response", 0)
        if f <= 0 or z <= 0:
            problems.append(f"{name}: frequency and damping must be above 0")
            continue
        k1 = z / (math.pi * f)
        k2 = 1 / (2 * math.pi * f) ** 2
        stable_dt = math.sqrt(4 * k2 + k1 * k1) - k1
        overshoot = math.exp(-z * math.pi / math.sqrt(1 - z * z)) if z < 1 else 0.0
        settle = settle_time(f, z)
        rows.append({"name": name, "stable_dt": round(stable_dt, 4),
                     "overshoot": round(overshoot, 3), "settle_s": round(settle, 3)})
        if dt > stable_dt:
            problems.append(f"{name}: unstable at {data['min_fps']} fps (dt {dt:.4f} s > "
                            f"stable {stable_dt:.4f} s); sub-step or clamp dt")
        limit = spring.get("max_settle_s")
        if isinstance(limit, (int, float)) and not isinstance(limit, bool) and settle > limit:
            problems.append(f"{name}: settles in {settle:.2f} s, over {limit} s")
        if z < 0.3:
            warnings.append(f"{name}: damping {z} under 0.3 keeps wobbling")
        if r < -1:
            warnings.append(f"{name}: response {r} gives strong anticipation")
    return {"dt": round(dt, 4), "springs": rows}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check procedural animation springs.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("springs", help="procedural-animation.json")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = check(load(Path(args.springs)))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = "Every spring is stable." if ok else f"{len(problems)} spring problem(s)."
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for row in data.get("springs", []):
            print(f"  {row['name']}: overshoot {row['overshoot']:.0%}, settles in "
                  f"{row['settle_s']} s, stable below dt {row['stable_dt']} s")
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
