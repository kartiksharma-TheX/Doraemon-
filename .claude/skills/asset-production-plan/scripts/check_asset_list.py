#!/usr/bin/env python3
"""Validate the asset list (docs/assets.csv): fields, states, licences and milestone targets.

Checks every row: unique id; valid type, state, source and milestone; external assets have a
licence and a URL; attribution licences (CC-BY, CC-BY-SA, OFL) have an author; AI-generated
assets name the tool; non-commercial licences fail with --commercial.
Options: --milestone M fails when assets due by M are not verified; --files ROOT checks that
integrated and verified assets exist under ROOT; --notices FILE checks that every author who
needs attribution is credited in that file.

Exit codes: 0 valid, 1 problems found, 2 bad input.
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

REQUIRED = ("id", "name", "type", "owner_tool", "state", "milestone", "source", "licence",
            "author", "url", "ai_tool")
TYPES = {"mesh", "skeletal-mesh", "texture", "material", "animation", "sprite", "tileset", "ui",
         "vfx", "font", "sfx", "music", "ambience", "voice", "level", "cinematic", "other"}
STATES = ("brief", "blockout", "final", "integrated", "verified")
CUT = "cut"
SOURCES = {"original", "external", "ai-generated"}
MILESTONES = ("concept", "prototype", "vertical-slice", "alpha", "beta", "release")
ATTRIBUTION = ("CC-BY-", "OFL-")
NON_COMMERCIAL = ("-NC",)
KNOWN_LICENCES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-SA-4.0", "CC-BY-3.0", "CC-BY-SA-3.0",
                  "OFL-1.1", "MIT", "Apache-2.0", "Unlicense", "store-licence", "commissioned",
                  "original"}


def load_rows(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]


def check_licence(row: dict, label: str, commercial: bool) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    licence, source = row["licence"], row["source"]
    if source == "external":
        if not licence:
            problems.append(f"{label}: external asset needs a licence")
        if not row["url"]:
            problems.append(f"{label}: external asset needs the URL where it was obtained")
    if source == "ai-generated":
        if not row["ai_tool"]:
            problems.append(f"{label}: AI-generated asset needs ai_tool (tool and model)")
        warnings.append(f"{label}: AI-generated; check the tool's terms and store disclosure rules")
    if licence and licence not in KNOWN_LICENCES:
        warnings.append(f"{label}: licence '{licence}' not recognised; keep its text in the repo")
    if licence.startswith(ATTRIBUTION) and not row["author"]:
        problems.append(f"{label}: {licence} requires attribution; fill author")
    if commercial and any(tag in licence for tag in NON_COMMERCIAL):
        problems.append(f"{label}: {licence} forbids commercial use")
    if "-ND" in licence:
        warnings.append(f"{label}: {licence} forbids modified versions")
    return problems, warnings


def check_row(row: dict, seen: set, commercial: bool) -> tuple[list[str], list[str]]:
    label = row["id"] or row["name"] or "row"
    problems = []
    if not row["id"] or row["id"] in seen:
        problems.append(f"{label}: id missing or duplicated")
    seen.add(row["id"])
    for column, allowed in (("type", TYPES), ("state", set(STATES) | {CUT}),
                            ("source", SOURCES), ("milestone", set(MILESTONES))):
        if row[column] not in allowed:
            problems.append(f"{label}: {column} '{row[column]}' not in {sorted(allowed)}")
    if not row["name"]:
        problems.append(f"{label}: name missing")
    more, warnings = check_licence(row, label, commercial)
    return problems + more, warnings


def due_problems(rows: list[dict], milestone: str) -> list[str]:
    limit = MILESTONES.index(milestone)
    return [f"{r['id']}: due by {r['milestone']} but state is {r['state']}" for r in rows
            if r["milestone"] in MILESTONES and MILESTONES.index(r["milestone"]) <= limit
            and r["state"] not in ("verified", CUT)]


def file_problems(rows: list[dict], root: Path) -> list[str]:
    if not root.is_dir():
        raise ValueError(f"{root} is not a folder")
    stems = {p.stem.lower() for p in root.rglob("*") if p.is_file()}
    return [f"{r['id']}: {r['state']} but no file named {r['name']} under {root}" for r in rows
            if r["state"] in ("integrated", "verified") and r["name"].lower() not in stems]


def notice_problems(rows: list[dict], notices: Path) -> list[str]:
    text = notices.read_text(encoding="utf-8").lower()
    return [f"{r['id']}: author '{r['author']}' not credited in {notices.name}" for r in rows
            if r["licence"].startswith(ATTRIBUTION) and r["state"] != CUT
            and r["author"] and r["author"].lower() not in text]


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("assets", help="asset list CSV, usually docs/assets.csv")
    parser.add_argument("--milestone", choices=MILESTONES, help="fail on assets due by it")
    parser.add_argument("--files", help="engine or export folder holding integrated assets")
    parser.add_argument("--notices", help="credits / third-party notices file to check")
    parser.add_argument("--commercial", action="store_true", help="the game will be sold")
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        rows = load_rows(Path(args.assets))
        problems, warnings, seen = [], [], set()
        for row in rows:
            found, warned = check_row(row, seen, args.commercial)
            problems, warnings = problems + found, warnings + warned
        if args.milestone:
            problems += due_problems(rows, args.milestone)
        if args.files:
            problems += file_problems(rows, Path(args.files))
        if args.notices:
            problems += notice_problems(rows, Path(args.notices))
    except (OSError, ValueError, csv.Error) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    states = {s: sum(1 for r in rows if r["state"] == s) for s in (*STATES, CUT)}
    if args.json:
        print(json.dumps({"ok": not problems, "assets": len(rows), "by_state": states,
                          "problems": problems, "warnings": warnings}, indent=2))
    else:
        for line in problems:
            print(f"problem: {line}")
        for line in warnings:
            print(f"warning: {line}")
        print(f"{len(rows)} asset(s): " + ", ".join(f"{v} {k}" for k, v in states.items()))
    return 1 if problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
