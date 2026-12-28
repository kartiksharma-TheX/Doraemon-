#!/usr/bin/env python3
"""Check a dialogue line table for subtitle fit and localisation safety.

Input: CSV (UTF-8) with columns id, speaker, text and optional context, duration_s.
See assets/line-table.csv.

Checks:
- ids unique and made of lowercase letters, digits, dots and underscores (stable string keys);
- every line has a speaker and text, and the text does not repeat the speaker as "NAME:";
- the text fits a subtitle of at most 2 lines of 40 characters (Xbox Accessibility Guideline
  104 and the Game Accessibility Guidelines); 3 lines is reported as a warning;
- when duration_s is given, reading speed stays at or under 180 words per minute (upper end of
  the BBC subtitle guideline of 160-180 wpm);
- placeholders are named ({player_name}), never positional ({}, %s, %d), so translators can
  reorder them;
- every bark set (ids bark.<who>.<situation>.<n>) has at least 3 variants, so repetition is not
  noticed (common practice).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import textwrap
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MAX_CHARS_PER_LINE = 40
MAX_LINES = 2
EXCEPTIONAL_LINES = 3
MAX_WPM = 180
MIN_BARK_VARIANTS = 3  # common practice
ID_RE = re.compile(r"^[a-z0-9_]+(?:\.[a-z0-9_]+)*$")
POSITIONAL_RE = re.compile(r"\{\}|\{\d+\}|%[sdif]")
SPEAKER_PREFIX_RE = re.compile(r"^[A-Z][A-Za-z .'-]{0,30}:\s")


class InputError(Exception):
    pass


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = {"id", "speaker", "text"} - set(reader.fieldnames or [])
        if missing:
            raise InputError(f"Missing column(s): {', '.join(sorted(missing))}")
        return list(reader)


def subtitle_lines(text: str, width: int) -> int:
    return len(textwrap.wrap(text, width=width, break_long_words=False)) or 1


def analyse(rows: list[dict], width: int, max_wpm: int) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    seen: set[str] = set()
    for number, row in enumerate(rows, 2):
        line_id = (row.get("id") or "").strip()
        where = line_id or f"row {number}"
        text = (row.get("text") or "").strip()
        if not line_id:
            problems.append(f"row {number}: missing id")
        elif not ID_RE.match(line_id):
            problems.append(f"{where}: id must be lowercase letters, digits, dots, underscores")
        elif line_id in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(line_id)
        if not (row.get("speaker") or "").strip():
            problems.append(f"{where}: missing speaker")
        if not text:
            problems.append(f"{where}: empty text")
            continue
        if SPEAKER_PREFIX_RE.match(text):
            problems.append(f"{where}: speaker name written inside the text; use the speaker "
                            "column")
        if POSITIONAL_RE.search(text):
            problems.append(f"{where}: positional placeholder; use a named one like "
                            "{player_name}")
        lines = subtitle_lines(text, width)
        if lines > EXCEPTIONAL_LINES:
            problems.append(f"{where}: needs {lines} subtitle lines of {width} chars "
                            f"(max {MAX_LINES}); split the line")
        elif lines > MAX_LINES:
            warnings.append(f"{where}: needs {lines} subtitle lines (3 only in exceptional "
                            "cases)")
        duration = (row.get("duration_s") or "").strip()
        if duration:
            try:
                seconds = float(duration)
            except ValueError:
                problems.append(f"{where}: duration_s '{duration}' is not a number")
                continue
            words = len(text.split())
            if seconds <= 0:
                problems.append(f"{where}: duration_s must be positive")
            elif words / seconds * 60 > max_wpm:
                problems.append(f"{where}: {words} words in {seconds:g}s is "
                                f"{words / seconds * 60:.0f} wpm (max {max_wpm})")
    sets: dict[str, int] = {}
    for row in rows:
        line_id = (row.get("id") or "").strip()
        if line_id.startswith("bark.") and line_id.count(".") >= 2:
            key = line_id.rsplit(".", 1)[0]
            sets[key] = sets.get(key, 0) + 1
    for key, count in sorted(sets.items()):
        if count < MIN_BARK_VARIANTS:
            problems.append(f"{key}: bark set has {count} variant(s); write at least "
                            f"{MIN_BARK_VARIANTS} so repetition is not noticed")
    return problems, warnings, {"lines": len(rows), "bark_sets": len(sets)}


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
    parser = argparse.ArgumentParser(
        description="Check dialogue lines for subtitle fit and localisation safety.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("table", help="CSV with id, speaker, text[, context, duration_s]")
    parser.add_argument("--width", type=int, default=MAX_CHARS_PER_LINE,
                        help=f"characters per subtitle line (default {MAX_CHARS_PER_LINE})")
    parser.add_argument("--max-wpm", type=int, default=MAX_WPM,
                        help=f"maximum reading speed in words per minute (default {MAX_WPM})")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, warnings, stats = analyse(load(Path(args.table)), args.width, args.max_wpm)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    ok = not problems
    summary = (f"{stats['lines']} line(s) fit subtitles and are safe to localise." if ok
               else f"{len(problems)} line problem(s).")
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
