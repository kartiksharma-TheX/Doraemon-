#!/usr/bin/env python3
"""Check a story bible against the sections its scope requires and its ludonarrative map.

Reads a Markdown story bible written from assets/story-bible.md. Checks:
- every section the scope requires exists as a `## Heading` and has content;
- no TODO, TBD or `<placeholder>` text is left in a required section (HTML comments are
  ignored, so template hints can stay);
- the `## Ludonarrative map` table has at least one row per theme listed under `## Theme`
  bullets, every row names the mechanic that expresses the claim, and every row whose risk is
  not "none" has a resolution.

Scope comes from --scope, else from `scope:` in the nearest game.yaml, else indie.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SECTIONS = {
    "jam": ["Premise", "Theme", "Ludonarrative map"],
    "indie": ["Premise", "Theme", "Ludonarrative map", "Protagonist", "World rules",
              "Structure", "Characters"],
    "aa": ["Premise", "Theme", "Ludonarrative map", "Protagonist", "World rules", "Structure",
           "Characters", "Factions", "Locations", "Timeline", "Tone and style"],
    "aaa": ["Premise", "Theme", "Ludonarrative map", "Protagonist", "World rules", "Structure",
            "Characters", "Factions", "Locations", "Timeline", "Tone and style", "Glossary",
            "Canon rules", "Continuity log"],
}
PLACEHOLDER_RE = re.compile(r"\bTODO\b|\bTBD\b|<[^>\n]+>")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
SCOPE_RE = re.compile(r"^\s*scope:\s*([a-z]+)", re.MULTILINE)
NONE_WORDS = {"", "none", "no", "-", "n/a"}




def find_scope(start: Path) -> str:
    for folder in [start, *start.parents]:
        game = folder / "game.yaml"
        if game.is_file():
            match = SCOPE_RE.search(game.read_text(encoding="utf-8"))
            if match and match.group(1) in SECTIONS:
                return match.group(1)
    return "indie"


def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {}
    current = None
    for line in COMMENT_RE.sub("", text).splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip()
            sections[current] = ""
        elif current is not None:
            sections[current] += line + "\n"
    return sections


def table_rows(body: str) -> list[list[str]]:
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows[1:]


def analyse(text: str, scope: str) -> tuple[list[str], dict]:
    sections = split_sections(text)
    lower = {name.lower(): name for name in sections}
    problems = []
    for required in SECTIONS[scope]:
        name = lower.get(required.lower())
        if name is None:
            problems.append(f"missing section '## {required}' (required at {scope} scope)")
            continue
        body = sections[name].strip()
        if not body:
            problems.append(f"section '{required}' is empty")
        elif PLACEHOLDER_RE.search(body):
            problems.append(f"section '{required}' still has TODO/TBD/<placeholder> text")
    themes = [line.strip()[2:].strip() for line in sections.get(lower.get("theme", ""), "")
              .splitlines() if line.strip().startswith(("- ", "* "))]
    rows = table_rows(sections.get(lower.get("ludonarrative map", ""), ""))
    if "ludonarrative map" in lower:
        if len(rows) < max(1, len(themes)):
            problems.append(f"ludonarrative map has {len(rows)} row(s); write at least one per "
                            f"theme ({len(themes)})")
        for index, row in enumerate(rows, 1):
            cells = row + [""] * (4 - len(row))
            if not cells[1]:
                problems.append(f"ludonarrative row {index}: no mechanic expresses "
                                f"'{cells[0]}'")
            if cells[2].lower() not in NONE_WORDS and not cells[3]:
                problems.append(f"ludonarrative row {index}: risk '{cells[2]}' has no "
                                "resolution")
    return problems, {"scope": scope, "sections": len(sections), "themes": len(themes),
                      "ludonarrative_rows": len(rows)}


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []):
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a story bible (Markdown).",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("bible", help="story bible Markdown file")
    parser.add_argument("--scope", choices=sorted(SECTIONS),
                        help="jam, indie, aa or aaa (default: game.yaml, else indie)")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    path = Path(args.bible)
    if not path.is_file():
        return emit(args.json, False, f"File not found: {path}", {}, 2)
    scope = args.scope or find_scope(path.resolve().parent)
    problems, stats = analyse(path.read_text(encoding="utf-8"), scope)
    ok = not problems
    summary = (f"Story bible complete for {scope} scope." if ok
               else f"{len(problems)} story-bible problem(s) at {scope} scope.")
    return emit(args.json, ok, summary, {**stats, "problems": problems}, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
