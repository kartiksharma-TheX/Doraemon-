#!/usr/bin/env python3
"""Check a string table and print pseudo-localised text.

Reads a CSV string table (template: assets/strings.csv) with columns
key,context,max_chars,<source locale>,<other locales...>; the source locale is --source
(default en). Columns named notes or comment are ignored.

Checks:
- keys are present and unique; every row has source text;
- placeholders ({name}, {0}, %s, %d, %1$s) match between source and each translation;
- no sentence fragments: source text that starts or ends with a space, or ends with a
  joining word, is built by concatenation (a warning for joining words);
- translations fit max_chars; source text whose typical expansion (W3C/IBM table) would not
  fit max_chars is a warning;
- missing translations are warnings, or problems with --require-complete.

--pseudo prints a CSV (key,pseudo) instead: accented letters, about 30 % padding and
brackets, so untranslated, clipped or concatenated text shows up in a capture.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PLACEHOLDER_RE = re.compile(r"\{[A-Za-z0-9_]*\}|%(?:\d+\$)?[sdif]")
JOINERS = {"and", "or", "of", "the", "a", "an", "to", "with", "for", "in", "on", "your", "de",
           "la", "el", "y"}
IGNORED = {"key", "context", "max_chars", "notes", "comment"}
ACCENTS = str.maketrans("AEIOUaeiouCcNnYy", "ÅÉÎÖÛåéîöûÇçÑñÝý")


class InputError(Exception):
    pass


def expansion(length: int) -> float:
    """Typical English-to-European expansion by source length (W3C, from IBM guidelines)."""
    if length <= 10:
        return 3.0
    if length <= 20:
        return 2.0
    if length <= 30:
        return 1.8
    if length <= 50:
        return 1.6
    if length <= 70:
        return 1.7
    return 1.3


def pseudo(text: str) -> str:
    parts = PLACEHOLDER_RE.split(text)
    holders = PLACEHOLDER_RE.findall(text)
    out = parts[0].translate(ACCENTS)
    for holder, part in zip(holders, parts[1:]):
        out += holder + part.translate(ACCENTS)
    pad = "~" * math.ceil(len(text) * 0.3)
    return f"[{out}{pad}]"


def read(path: Path, source: str) -> tuple[list[dict], list[str]]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = [f.strip() for f in reader.fieldnames or []]
        rows = [{k.strip(): (v or "") for k, v in row.items() if k} for row in reader]
    if "key" not in fields or source not in fields:
        raise InputError(f"{path.name} needs a 'key' column and a '{source}' column")
    locales = [f for f in fields if f not in IGNORED and f != source]
    return rows, locales


def check(rows: list[dict], locales: list[str], source: str,
          complete: bool) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    seen: set[str] = set()
    missing = dict.fromkeys(locales, 0)
    for number, row in enumerate(rows, 2):
        key = row.get("key", "").strip()
        text = row.get(source, "")
        label = key or f"row {number}"
        if not key:
            problems.append(f"row {number}: empty key")
        elif key in seen:
            problems.append(f"{key}: duplicate key")
        seen.add(key)
        if not text.strip():
            problems.append(f"{label}: no {source} text")
            continue
        if text != text.strip():
            problems.append(f"{label}: text starts or ends with a space; it is a fragment "
                            "joined to other strings, write the whole sentence with placeholders")
        elif text.split()[-1].lower() in JOINERS:
            warnings.append(f"{label}: ends with '{text.split()[-1]}'; looks like a fragment")
        holders = sorted(PLACEHOLDER_RE.findall(text))
        limit = row.get("max_chars", "").strip()
        limit_n = int(limit) if limit.isdigit() else None
        if limit_n and len(text) * expansion(len(text)) > limit_n:
            warnings.append(f"{label}: {len(text)} chars may grow to "
                            f"{math.ceil(len(text) * expansion(len(text)))} in translation; "
                            f"max_chars is {limit_n}")
        for locale in locales:
            value = row.get(locale, "")
            if not value.strip():
                missing[locale] += 1
                continue
            if sorted(PLACEHOLDER_RE.findall(value)) != holders:
                problems.append(f"{label} [{locale}]: placeholders differ from {source} "
                                f"({', '.join(holders) or 'none'})")
            if limit_n and len(value) > limit_n:
                problems.append(f"{label} [{locale}]: {len(value)} chars, max_chars {limit_n}")
    for locale, count in missing.items():
        if count:
            message = f"{locale}: {count} string(s) not translated"
            (problems if complete else warnings).append(message)
    return problems, warnings, {"strings": len(rows), "locales": locales, "missing": missing}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="string table CSV")
    parser.add_argument("--source", default="en", help="source locale column (default en)")
    parser.add_argument("--require-complete", action="store_true",
                        help="missing translations are problems")
    parser.add_argument("--pseudo", action="store_true",
                        help="print key,pseudo CSV to stdout instead of checking")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        rows, locales = read(Path(args.path), args.source)
        if args.pseudo:
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["key", "pseudo"])
            for row in rows:
                writer.writerow([row.get("key", ""), pseudo(row.get(args.source, ""))])
            return 0
        problems, warnings, data = check(rows, locales, args.source, args.require_complete)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"String table passes: {data['strings']} strings, {len(locales)} locale(s)."
               if ok else f"{len(problems)} string-table problem(s).")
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
