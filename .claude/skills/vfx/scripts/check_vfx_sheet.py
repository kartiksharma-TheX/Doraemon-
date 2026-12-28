#!/usr/bin/env python3
"""Check a VFX sheet: timing phases, gameplay colour reservation and the particle budget.

Input: CSV (UTF-8) with columns
    effect, role, owner, anticipation_ms, impact_ms, dissipation_ms, max_particles,
    max_instances, colour_key
- role: telegraph, hit, projectile, pickup, ambient, ui or environment;
- owner: player, enemy, ally or world;
- colour_key: the colour family the effect uses (for example "enemy-red", "player-cyan").

Rules:
- an enemy telegraph needs anticipation_ms > 0, so the player can read it;
- hit effects need impact_ms > 0 and dissipation_ms > 0, so they land and fade instead of
  popping out;
- colour keys used by enemy or player gameplay effects are reserved: ambient and environment
  effects may not use them, so decoration never looks like danger;
- the player's own actions show something (one effect or more with owner player) and the place
  moves by itself (one ambient or environment effect or more);
- with --played, every effect of the sheet was seen in a bot run: the game logs
  {"event": "vfx", "id": "<effect>"} each time one starts;
- the worst-case particle count (sum of max_particles x max_instances) stays within
  --budget when one is given.

See assets/vfx-sheet.csv. Exit codes: 0 pass, 1 problems found, 2 bad input.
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

COLUMNS = {"effect", "role", "owner", "anticipation_ms", "impact_ms", "dissipation_ms",
           "max_particles", "max_instances", "colour_key"}
ROLES = {"telegraph", "hit", "projectile", "pickup", "ambient", "ui", "environment"}
OWNERS = {"player", "enemy", "ally", "world"}
DECORATIVE = {"ambient", "environment"}
GAMEPLAY_OWNERS = {"player", "enemy"}
NUMBERS = ("anticipation_ms", "impact_ms", "dissipation_ms", "max_particles", "max_instances")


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
        rows = []
        for number, row in enumerate(reader, 2):
            item = {k: (v or "").strip() for k, v in row.items() if k}
            try:
                for key in NUMBERS:
                    item[key] = int(item[key] or 0)
            except ValueError as exc:
                raise InputError(f"row {number}: {exc}") from exc
            item["role"], item["owner"] = item["role"].lower(), item["owner"].lower()
            rows.append(item)
        return rows


def played(paths: list[str]) -> set[str]:
    """Ids of the `vfx` events in the events.jsonl files of bot runs."""
    files = []
    for raw in paths:
        path = Path(raw)
        found = sorted(path.rglob("events.jsonl")) if path.is_dir() else [path]
        if not found or not found[0].is_file():
            raise InputError(f"No events.jsonl in {raw}")
        files += found
    seen = set()
    for file in files:
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            try:
                event = json.loads(line) if line.strip() else {}
            except json.JSONDecodeError as exc:
                raise InputError(f"{file} line {number}: {exc}") from exc
            if isinstance(event, dict) and event.get("event") == "vfx":
                seen.add(str(event.get("id")))
    return seen


def missing(rows: list[dict], seen: set[str] | None) -> list[str]:
    """What a game without effects lacks: an answer to the player, a moving place, a real play."""
    problems = []
    if not any(r["owner"] == "player" for r in rows):
        problems.append("no effect has owner player: moving, acting and landing show nothing")
    if not any(r["role"] in DECORATIVE for r in rows):
        problems.append("no ambient or environment effect: the place stands still")
    if seen is not None:
        problems += [f"{r['effect']}: never played in the bot runs (no vfx event with this id)"
                     for r in rows if r["effect"] not in seen]
    return problems


def analyse(rows: list[dict], budget: int | None) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    reserved = {r["colour_key"] for r in rows
                if r["owner"] in GAMEPLAY_OWNERS and r["role"] not in DECORATIVE
                and r["colour_key"]}
    for r in rows:
        name = r["effect"] or "(unnamed)"
        if r["role"] not in ROLES:
            problems.append(f"{name}: role must be one of {', '.join(sorted(ROLES))}")
        if r["owner"] not in OWNERS:
            problems.append(f"{name}: owner must be one of {', '.join(sorted(OWNERS))}")
        if any(r[key] < 0 for key in NUMBERS):
            problems.append(f"{name}: values cannot be negative")
        if r["role"] == "telegraph" and r["owner"] == "enemy" and r["anticipation_ms"] <= 0:
            problems.append(f"{name}: enemy telegraph has no anticipation time")
        if r["role"] == "hit" and (r["impact_ms"] <= 0 or r["dissipation_ms"] <= 0):
            problems.append(f"{name}: hit effect needs impact_ms and dissipation_ms")
        if r["role"] in DECORATIVE and r["colour_key"] in reserved:
            problems.append(f"{name}: decorative effect uses gameplay colour "
                            f"'{r['colour_key']}'")
        if not r["colour_key"]:
            warnings.append(f"{name}: no colour_key")
        if r["max_instances"] == 0:
            warnings.append(f"{name}: max_instances is 0; set the worst case on screen")
    peak = sum(r["max_particles"] * max(r["max_instances"], 1) for r in rows)
    if budget is None:
        warnings.append("no --budget given; set one from the platform profile")
    elif peak > budget:
        problems.append(f"worst-case {peak} particles exceed the budget of {budget}")
    return problems, warnings, {"effects": len(rows), "peak_particles": peak, "budget": budget,
                                "reserved_colours": sorted(reserved)}


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a VFX sheet (CSV).",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="VFX sheet CSV")
    parser.add_argument("--budget", type=int, help="max particles alive at once, worst case")
    parser.add_argument("--played", nargs="+", metavar="RUN",
                        help="bot run folders or events.jsonl files that must show every effect")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        rows = load(Path(args.table))
        problems, warnings, stats = analyse(rows, args.budget)
        problems += missing(rows, played(args.played) if args.played else None)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{stats['effects']} effect(s) pass; worst case {stats['peak_particles']} "
               "particles." if ok else f"{len(problems)} VFX problem(s).")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, warnings, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
