#!/usr/bin/env python3
"""Check a filled accessibility checklist up to a tier (basic, intermediate, advanced).

Reads the Markdown written from assets/accessibility-checklist.md. Each item is a line like
`- [x] [basic] Controls can be remapped (XAG 107) evidence: captures/controls.png`.

An item at or below the requested tier passes only when it is:
- `[x]` with an `evidence:` note naming an artifact (a path or URL), and the path exists when
  it is relative and --root is given; or
- `[n/a]` with a `reason:` note.
`[ ]` items at or below the tier fail. Items above the tier are counted, not checked.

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

TIERS = ("basic", "intermediate", "advanced")
ITEM_RE = re.compile(r"^\s*[-*]\s+\[(x|X| |n/a|N/A)\]\s+\[(\w+)\]\s+(.*)$")
EVIDENCE_RE = re.compile(r"evidence:\s*(\S+)", re.IGNORECASE)
REASON_RE = re.compile(r"reason:\s*\S+", re.IGNORECASE)


class InputError(Exception):
    pass


def check(text: str, tier: str, root: Path | None) -> tuple[list[str], list[str], dict]:
    problems, warnings = [], []
    limit = TIERS.index(tier)
    counts = {t: {"done": 0, "n/a": 0, "open": 0} for t in TIERS}
    items = 0
    for number, line in enumerate(text.splitlines(), 1):
        match = ITEM_RE.match(line)
        if not match:
            continue
        mark, item_tier, body = match.group(1).lower(), match.group(2).lower(), match.group(3)
        if item_tier not in TIERS:
            problems.append(f"line {number}: unknown tier '{item_tier}'")
            continue
        items += 1
        state = "done" if mark == "x" else "n/a" if mark == "n/a" else "open"
        counts[item_tier][state] += 1
        if TIERS.index(item_tier) > limit:
            continue
        title = re.split(r"\s+(?:evidence|reason):", body, maxsplit=1)[0].strip()
        if state == "open":
            problems.append(f"line {number}: [{item_tier}] not done: {title}")
        elif state == "n/a" and not REASON_RE.search(body):
            problems.append(f"line {number}: [{item_tier}] marked n/a without reason: {title}")
        elif state == "done":
            evidence = EVIDENCE_RE.search(body)
            if not evidence:
                problems.append(f"line {number}: [{item_tier}] marked done without evidence: "
                                f"{title}")
            elif root is not None and "://" not in evidence.group(1):
                target = root / evidence.group(1)
                if not target.exists():
                    problems.append(f"line {number}: evidence file not found: {evidence.group(1)}")
    if items == 0:
        raise InputError("No checklist items found; use the format in "
                         "assets/accessibility-checklist.md.")
    return problems, warnings, {"tier": tier, "items": items, "counts": counts}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="filled checklist (Markdown)")
    parser.add_argument("--tier", choices=TIERS, default="basic",
                        help="highest tier that must pass (default basic)")
    parser.add_argument("--root", help="folder that relative evidence paths start from")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        path = Path(args.path)
        if not path.is_file():
            raise InputError(f"File not found: {path}")
        root = Path(args.root) if args.root else None
        problems, warnings, data = check(path.read_text(encoding="utf-8"), args.tier, root)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": []})
              if args.json else f"error: {exc}")
        return 2
    ok = not problems
    summary = (f"Accessibility checklist passes up to the {args.tier} tier."
               if ok else f"{len(problems)} accessibility item(s) open up to the {args.tier} tier.")
    data["problems"] = problems
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, indent=2))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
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
