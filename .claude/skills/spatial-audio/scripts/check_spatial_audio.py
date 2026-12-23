#!/usr/bin/env python3
"""Check a spatial audio spec: categories, distances, listener, reverb, occlusion and voices.

Reads the JSON spec described in assets/spatial-audio-format.md (example:
assets/spatial-audio.json) and checks that:
- every sound category says whether it is "2d" or "3d";
- every 3D category has 0 < min_distance < max_distance, a known curve and mono_source: true;
- the listener placement is declared;
- reverb is declared; its zones have unique ids and exactly one default (fallback) zone, unless
  the mode is "none";
- occlusion, when on, has a low-pass cutoff between 20 and 20000 Hz and a volume change
  between -96 and 0 dB (obstruction values too, when given);
- voice limits exist globally and per category, no category exceeds the global limit, and
  every category has a numeric priority;
- every gameplay-critical category declares a visual indicator or an accessibility fallback;
- the Doppler factor, when given, is between 0 and 5.

Usage: check_spatial_audio.py SPEC.json [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; category names may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

SPACES = {"2d", "3d"}
CURVES = {"inverse", "inverse_square", "logarithmic", "linear", "natural", "custom"}
PLACEMENTS = {"camera", "character", "between"}
OCCLUSION_MODES = {"none", "simple", "raycast", "middleware"}
REVERB_MODES = {"none", "global", "per_area"}
STEAL_RULES = {"oldest", "farthest", "quietest", "lowest_priority", "prevent_new"}
AUDIBLE_HZ = (20.0, 20000.0)  # the usual limits of human hearing
VOLUME_DB = (-96.0, 0.0)  # 0 dB = no change; -96 dB is about the floor of 16-bit audio
DOPPLER_FACTOR = (0.0, 5.0)  # checker limit: 1 is physical, above a few sounds broken


class InputError(Exception):
    pass


def load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:  # not UTF-8, too deep, huge numbers
        raise InputError(f"Cannot read {path} as UTF-8 JSON: {exc}") from exc
    if not isinstance(spec, dict):
        raise InputError("The spec must be a JSON object with a 'categories' list.")
    categories = spec.get("categories")
    if not isinstance(categories, list) or not categories:
        raise InputError("'categories' must be a non-empty list.")
    seen = set()
    for index, cat in enumerate(categories):
        if not isinstance(cat, dict) or not isinstance(cat.get("id"), str) or not cat["id"]:
            raise InputError(f"categories[{index}] must be an object with a string 'id'.")
        if cat["id"] in seen:
            raise InputError(f"Duplicate category id '{cat['id']}'.")
        seen.add(cat["id"])
    for key in ("listener", "occlusion", "reverb", "voices", "doppler", "output"):
        if key in spec and not isinstance(spec[key], dict):
            raise InputError(f"'{key}' must be a JSON object.")
    return spec


def number(value) -> float | None:
    """A finite real number, or None (booleans, strings, NaN and infinity are not numbers)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    try:
        result = float(value)
    except OverflowError:
        return None
    return result if math.isfinite(result) else None


def whole(value) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def known(value, options: set[str]) -> bool:
    """True when value is one of the allowed strings (lists and objects are never allowed)."""
    return isinstance(value, str) and value in options


def in_range(value, low: float, high: float) -> bool:
    found = number(value)
    return found is not None and low <= found <= high


def check_category(cat: dict, global_max: int | None, problems: list[str],
                   warnings: list[str]) -> None:
    cid = cat["id"]
    space = cat.get("space")
    if not known(space, SPACES):
        problems.append(f"category '{cid}': 'space' must be \"2d\" or \"3d\", got {space!r}")
    if space == "3d":
        low, high = number(cat.get("min_distance")), number(cat.get("max_distance"))
        if low is None or low <= 0:
            problems.append(f"category '{cid}': min_distance must be a number > 0")
        if high is None or high <= 0:
            problems.append(f"category '{cid}': max_distance must be a number > 0")
        if low is not None and high is not None and low >= high:
            problems.append(f"category '{cid}': min_distance ({low:g}) must be less than "
                            f"max_distance ({high:g})")
        curve = cat.get("curve")
        if not known(curve, CURVES):
            problems.append(f"category '{cid}': unknown curve {curve!r} "
                            f"(use one of {', '.join(sorted(CURVES))})")
        if cat.get("mono_source") is not True:
            problems.append(f"category '{cid}': 3D sounds need \"mono_source\": true; "
                            "engines spatialise mono files, stereo ones do not pan")
    voices = whole(cat.get("max_voices"))
    if voices is None or voices < 1:
        problems.append(f"category '{cid}': max_voices must be a whole number ≥ 1")
    elif global_max is not None and voices > global_max:
        problems.append(f"category '{cid}': max_voices {voices} exceeds the global limit "
                        f"{global_max}")
    if number(cat.get("priority")) is None:
        problems.append(f"category '{cid}': needs a numeric 'priority' so voice stealing "
                        "knows what to keep")
    steal = cat.get("steal")
    if steal is not None and not known(steal, STEAL_RULES):
        problems.append(f"category '{cid}': unknown steal rule {steal!r} "
                        f"(use one of {', '.join(sorted(STEAL_RULES))})")
    elif steal is None:
        warnings.append(f"category '{cid}': no 'steal' rule; the engine default decides")
    if cat.get("gameplay_critical") is True:
        indicator = cat.get("visual_indicator")
        fallback = cat.get("accessibility_fallback")
        if not (isinstance(indicator, str) and indicator.strip()) and \
                not (isinstance(fallback, str) and fallback.strip()):
            problems.append(f"category '{cid}' is gameplay-critical but has no "
                            "'visual_indicator' or 'accessibility_fallback': deaf players "
                            "and players with the sound off miss it")


def check_listener(spec: dict, problems: list[str], warnings: list[str]) -> None:
    listener = spec.get("listener", {})
    placement = listener.get("placement")
    if not known(placement, PLACEMENTS):
        problems.append(f"listener: 'placement' must be one of {', '.join(sorted(PLACEMENTS))}"
                        f"; got {placement!r}")
    elif placement == "camera" and spec.get("camera_view") == "third_person":
        warnings.append("listener on the camera in a third-person game: sounds near the "
                        "character pan and fade by the camera's position; consider "
                        "\"character\" or \"between\"")


def check_reverb(spec: dict, problems: list[str], data: dict) -> None:
    reverb = spec.get("reverb")
    if reverb is None:
        problems.append("reverb: not declared; set \"mode\": \"none\" if rooms do not "
                        "change sound")
        return
    mode = reverb.get("mode", "per_area")
    if not known(mode, REVERB_MODES):
        problems.append(f"reverb: unknown mode {mode!r} (use one of "
                        f"{', '.join(sorted(REVERB_MODES))})")
        return
    zones = reverb.get("zones", [])
    if not isinstance(zones, list):
        problems.append("reverb: 'zones' must be a list")
        return
    data["reverb_zones"] = len(zones)
    if mode == "none":
        return
    if not zones:
        problems.append(f"reverb: mode '{mode}' needs at least one zone, marked default")
        return
    ids: list[str] = []
    defaults = 0
    for index, zone in enumerate(zones):
        if not isinstance(zone, dict) or not isinstance(zone.get("id"), str) or not zone["id"]:
            problems.append(f"reverb: zones[{index}] needs a string 'id'")
            continue
        if zone["id"] in ids:
            problems.append(f"reverb: zone id '{zone['id']}' is used twice")
        ids.append(zone["id"])
        if zone.get("default") is True:
            defaults += 1
        fade = zone.get("fade_seconds")
        if fade is not None and (number(fade) is None or number(fade) < 0):
            problems.append(f"reverb: zone '{zone['id']}' fade_seconds must be a number ≥ 0")
    if defaults == 0:
        problems.append("reverb: no zone has \"default\": true; sounds outside every zone "
                        "get no reverb or a random one")
    elif defaults > 1:
        problems.append(f"reverb: {defaults} zones are marked default; mark exactly one")


def check_occlusion(spec: dict, problems: list[str]) -> None:
    occ = spec.get("occlusion")
    if occ is None:
        problems.append("occlusion: not declared; set \"mode\": \"none\" if walls do not "
                        "change sound")
        return
    mode = occ.get("mode")
    if not known(mode, OCCLUSION_MODES):
        problems.append(f"occlusion: 'mode' must be one of {', '.join(sorted(OCCLUSION_MODES))}"
                        f"; got {mode!r}")
        return
    if mode == "none":
        return
    for prefix in ("", "obstruction_"):
        hz_key, db_key = f"{prefix}low_pass_hz", f"{prefix}volume_db"
        if prefix and hz_key not in occ and db_key not in occ:
            continue
        if not in_range(occ.get(hz_key), *AUDIBLE_HZ):
            problems.append(f"occlusion: {hz_key} must be a number from {AUDIBLE_HZ[0]:g} to "
                            f"{AUDIBLE_HZ[1]:g} Hz")
        if not in_range(occ.get(db_key), *VOLUME_DB):
            problems.append(f"occlusion: {db_key} must be a number from {VOLUME_DB[0]:g} to "
                            f"{VOLUME_DB[1]:g} dB (a cut, never a boost)")
    rate = occ.get("update_hz")
    if rate is not None and not in_range(rate, 0.1, 120):
        problems.append("occlusion: update_hz must be a number from 0.1 to 120")


def check_doppler(spec: dict, problems: list[str]) -> None:
    doppler = spec.get("doppler", {})
    factor = doppler.get("factor")
    if doppler.get("enabled") is True and factor is None:
        problems.append("doppler: enabled but no 'factor'")
    if factor is not None and not in_range(factor, *DOPPLER_FACTOR):
        problems.append(f"doppler: factor must be a number from {DOPPLER_FACTOR[0]:g} to "
                        f"{DOPPLER_FACTOR[1]:g} (1 is physical)")


def check(spec: dict) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    categories = spec["categories"]
    data: dict = {"categories": len(categories),
                  "three_d": sorted(c["id"] for c in categories if c.get("space") == "3d"),
                  "two_d": sorted(c["id"] for c in categories if c.get("space") == "2d"),
                  "gameplay_critical": sorted(c["id"] for c in categories
                                              if c.get("gameplay_critical") is True),
                  "max_voices": None, "reverb_zones": 0}

    global_max = whole(spec.get("voices", {}).get("max_voices"))
    if global_max is None or global_max < 1:
        problems.append("voices: a global 'max_voices' (whole number ≥ 1) is required")
        global_max = None
    data["max_voices"] = global_max

    check_listener(spec, problems, warnings)
    for cat in categories:
        check_category(cat, global_max, problems, warnings)
    check_reverb(spec, problems, data)
    check_occlusion(spec, problems)
    check_doppler(spec, problems)

    if global_max is not None:
        total = sum(v for c in categories if (v := whole(c.get("max_voices"))) and v > 0)
        if total > global_max:
            warnings.append(f"category limits add up to {total}, above the global {global_max}: "
                            "fine if they rarely peak together; stealing decides the rest")
    if data["gameplay_critical"] and spec.get("output", {}).get("mono_option") is not True:
        warnings.append("gameplay-critical sounds but no mono option (output.mono_option); "
                        "players deaf in one ear miss sounds on that side")
    return problems, warnings, data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="spatial audio spec (JSON)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        spec = load(Path(args.path))
        problems, warnings, data = check(spec)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"Spatial audio spec passes: {data['categories']} categories "
               f"({len(data['three_d'])} 3D, {len(data['two_d'])} 2D), "
               f"{data['max_voices']} voices." if ok
               else f"{len(problems)} spatial-audio problem(s).")
    data["problems"] = problems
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
