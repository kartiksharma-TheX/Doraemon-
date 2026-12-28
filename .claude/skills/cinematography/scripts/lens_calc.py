#!/usr/bin/env python3
"""Virtual camera maths for game cinematography, and a check for a lens plan.

Subcommands:
  fov      --focal MM [--sensor WxH | --preset NAME]      horizontal, vertical, diagonal FOV
  focal    (--vfov DEG | --hfov DEG) [--sensor | --preset] focal length that gives that FOV
  dof      --focal MM --fstop N --focus-m M [--coc MM]     near and far limits, hyperfocal
  shutter  --angle DEG --fps N                            exposure time and motion blur share
  plan     CSV [--sensor | --preset] [--min-dof-m M] [--moments title,explore,ending]
                                                          check and fill a lens plan

Formulas (thin-lens, standard photography):
  FOV = 2 atan(sensor / (2 f));  hyperfocal H = f^2 / (N c) + f;
  near = s (H - f) / (H + s - 2 f);  far = s (H - f) / (H - s) when s < H, else infinite;
  exposure time = (shutter angle / 360) / fps.
The circle of confusion defaults to sensor diagonal / 1500, the rule Godot's
CameraAttributesPhysical uses (with a 36 x 24 mm sensor and vertical FOV).

Lens plan CSV columns: scene, shot, focal_mm, fstop, focus_m, shutter_angle
(optional: moment, fps, notes). --moments names the moments of the game that need a row; a row for
explore, action or aim must stay sharp over PLAY_DEPTH_M, because the player reads it.
The check fails on values outside real lens ranges and, with
--min-dof-m, on shots whose depth of field is thinner than that, which in real time looks like a
focus mistake when characters move.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Sensor sizes in millimetres (width x height). Common practice values; check the engine's
# camera inspector (Unreal filmback, Unity physical camera sensor) and pass --sensor to match.
PRESETS = {
    "ff": (36.0, 24.0),        # full frame stills; Godot's physical camera assumes this
    "s35": (24.89, 18.66),     # Super 35 (4-perf)
    "apsc": (23.6, 15.6),
    "m43": (17.3, 13.0),       # Micro Four Thirds
}
COLUMNS = {"scene", "shot", "focal_mm", "fstop", "focus_m", "shutter_angle"}
FOCAL_RANGE = (4.0, 1200.0)
FSTOP_RANGE = (0.7, 64.0)
MOMENTS = ("title", "explore", "action", "aim", "dialogue", "reveal", "menu", "intro", "cutscene",
           "ending")
PLAY = ("explore", "action", "aim")
PLAY_DEPTH_M = 5.0  # common practice


class InputError(Exception):
    pass


def sensor_of(args: argparse.Namespace) -> tuple[float, float]:
    if getattr(args, "sensor", None):
        try:
            w, h = (float(v) for v in args.sensor.lower().split("x"))
        except ValueError as exc:
            raise InputError("--sensor takes WIDTHxHEIGHT in mm, e.g. 23.76x13.365") from exc
        if w <= 0 or h <= 0:
            raise InputError("--sensor sizes must be positive")
        return w, h
    return PRESETS[getattr(args, "preset", None) or "ff"]


def fov(focal: float, sensor: tuple[float, float]) -> dict:
    if focal <= 0:
        raise InputError("focal length must be positive")
    w, h = sensor
    angle = lambda size: round(math.degrees(2 * math.atan(size / (2 * focal))), 2)  # noqa: E731
    return {"focal_mm": focal, "sensor_mm": [w, h], "hfov": angle(w), "vfov": angle(h),
            "dfov": angle(math.hypot(w, h))}


def focal_for(angle: float, size: float) -> float:
    if not 0 < angle < 180:
        raise InputError("FOV must be between 0 and 180 degrees")
    return round(size / (2 * math.tan(math.radians(angle) / 2)), 2)


def dof(focal: float, fstop: float, focus_m: float, coc: float) -> dict:
    if focal <= 0 or fstop <= 0 or focus_m <= 0 or coc <= 0:
        raise InputError("focal, f-stop, focus distance and CoC must be positive")
    s = focus_m * 1000
    if s <= focal:
        raise InputError("focus distance must be beyond the focal length")
    hyper = focal * focal / (fstop * coc) + focal
    near = s * (hyper - focal) / (hyper + s - 2 * focal)
    far = s * (hyper - focal) / (hyper - s) if s < hyper else math.inf
    return {"hyperfocal_m": round(hyper / 1000, 3), "near_m": round(near / 1000, 3),
            "far_m": None if far == math.inf else round(far / 1000, 3),
            "depth_m": None if far == math.inf else round((far - near) / 1000, 3),
            "coc_mm": round(coc, 4)}


def shutter(angle: float, fps: float) -> dict:
    if not 0 < angle <= 360 or fps <= 0:
        raise InputError("shutter angle must be in (0, 360] and fps positive")
    exposure = angle / 360 / fps
    return {"exposure_s": round(exposure, 5), "as_fraction": f"1/{round(1 / exposure)}",
            "blur_share_of_frame": round(angle / 360, 3)}


def moment_problems(rows: list[dict], needed: list[str]) -> list[str]:
    seen = {row.get("moment", "") for row in rows}
    found = [f"no row for the moment '{name}'" for name in needed if name not in seen]
    found += [f"unknown moment '{name}' (use {', '.join(MOMENTS)})"
              for name in sorted(seen - {""} - set(MOMENTS))]
    return found


def plan(path: Path, sensor: tuple[float, float], min_dof: float | None,
         needed: list[str]) -> tuple[list[dict], list[str]]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"Missing column(s): {', '.join(sorted(missing))}")
        rows = [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]
    if not rows:
        raise InputError("lens plan has no shots")
    coc = math.hypot(*sensor) / 1500
    out, problems = [], moment_problems(rows, needed)
    for index, row in enumerate(rows):
        name = f"{row['scene']}/{row['shot'] or index + 1}"
        try:
            focal, fstop = float(row["focal_mm"]), float(row["fstop"])
            focus, angle = float(row["focus_m"]), float(row["shutter_angle"])
            fps = float(row.get("fps") or 24)
        except ValueError:
            problems.append(f"{name}: focal_mm, fstop, focus_m and shutter_angle must be numbers")
            continue
        if not FOCAL_RANGE[0] <= focal <= FOCAL_RANGE[1]:
            problems.append(f"{name}: focal {focal} mm is outside real lenses "
                            f"({FOCAL_RANGE[0]:g}-{FOCAL_RANGE[1]:g})")
            continue
        if not FSTOP_RANGE[0] <= fstop <= FSTOP_RANGE[1]:
            problems.append(f"{name}: f/{fstop} is outside real lenses")
            continue
        try:
            depth = dof(focal, fstop, focus, coc)
            blur = shutter(angle, fps)
        except InputError as exc:
            problems.append(f"{name}: {exc}")
            continue
        entry = {"shot": name, **fov(focal, sensor), **depth, **blur}
        out.append(entry)
        if min_dof is not None and depth["depth_m"] is not None and depth["depth_m"] < min_dof:
            problems.append(f"{name}: depth of field {depth['depth_m']} m (min {min_dof}); "
                            "stop down or step back, or the subject drifts out of focus")
        if row.get("moment") in PLAY and (depth["depth_m"] or math.inf) < PLAY_DEPTH_M:
            problems.append(f"{name}: only {depth['depth_m']} m are sharp while playing "
                            f"(min {PLAY_DEPTH_M:g}); stop down, or leave depth of field out")
    return out, problems


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for key, value in data.items():
            if key not in ("problems", "shots"):
                print(f"  {key}: {value}")
        for shot in data.get("shots", []):
            print(f"  {shot['shot']}: {shot['focal_mm']} mm, vfov {shot['vfov']}, "
                  f"dof {shot['near_m']}-{shot['far_m']} m, {shot['as_fraction']} s")
        for line in data.get("problems", []):
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lens, depth of field and shutter maths.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    sub = parser.add_subparsers(dest="command", required=True)

    def with_sensor(p: argparse.ArgumentParser) -> None:
        p.add_argument("--sensor", help="WIDTHxHEIGHT in mm")
        p.add_argument("--preset", choices=sorted(PRESETS), help="sensor preset (default ff)")

    p = sub.add_parser("fov")
    p.add_argument("--focal", type=float, required=True)
    with_sensor(p)
    p = sub.add_parser("focal")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--vfov", type=float)
    group.add_argument("--hfov", type=float)
    with_sensor(p)
    p = sub.add_parser("dof")
    p.add_argument("--focal", type=float, required=True)
    p.add_argument("--fstop", type=float, required=True)
    p.add_argument("--focus-m", type=float, required=True)
    p.add_argument("--coc", type=float, help="circle of confusion in mm (default diag/1500)")
    with_sensor(p)
    p = sub.add_parser("shutter")
    p.add_argument("--angle", type=float, default=180.0)
    p.add_argument("--fps", type=float, default=24.0)
    p = sub.add_parser("plan")
    p.add_argument("csv")
    p.add_argument("--min-dof-m", type=float)
    p.add_argument("--moments", default="", help="comma-separated moments that need a row")
    with_sensor(p)
    args = parser.parse_args(argv)
    try:
        if args.command == "fov":
            return emit(args.json, True, "Field of view.", fov(args.focal, sensor_of(args)), 0)
        if args.command == "focal":
            w, h = sensor_of(args)
            focal = focal_for(args.vfov, h) if args.vfov else focal_for(args.hfov, w)
            return emit(args.json, True, "Focal length.", fov(focal, (w, h)), 0)
        if args.command == "dof":
            sensor = sensor_of(args)
            coc = args.coc or math.hypot(*sensor) / 1500
            return emit(args.json, True, "Depth of field.",
                        dof(args.focal, args.fstop, args.focus_m, coc), 0)
        if args.command == "shutter":
            return emit(args.json, True, "Shutter.", shutter(args.angle, args.fps), 0)
        needed = [name.strip() for name in args.moments.split(",") if name.strip()]
        if unknown := [name for name in needed if name not in MOMENTS]:
            raise InputError(f"unknown moment(s) {', '.join(unknown)}; use {', '.join(MOMENTS)}")
        shots, problems = plan(Path(args.csv), sensor_of(args), args.min_dof_m, needed)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    ok = not problems
    summary = (f"Lens plan of {len(shots)} shot(s) is physically sound." if ok
               else f"{len(problems)} lens problem(s).")
    return emit(args.json, ok, summary, {"shots": shots, "problems": problems},
                0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
