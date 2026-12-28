#!/usr/bin/env python3
"""Fail the build when a denied legacy name occurs in a shipped path or file.

The denylist is data, not a second copy of the names in this program. Binary files are
scanned as UTF-8 with ignored decoding errors as well as by their paths; generated caches,
Git internals and the denylist itself are not shipped source and are excluded.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
DENYLIST = ROOT / "forbidden_terms.txt"
ALLOWLIST_FILE = ROOT / "Tools" / "forbidden_terms_allowlist.txt"
SKIPPED_FILES = {"forbidden_terms.txt", "Tools/forbidden_terms_allowlist.txt"}

SKIPPED_DIRS = {
    ".git", ".arena", ".cache", ".local", ".venv", "Library", "Temp", "obj", "bin",
    "node_modules", "__pycache__", "Builds", "build", "dist", "out", "coverage",
}


def read_allowlist():
    if not ALLOWLIST_FILE.exists():
        return []
    return [line.strip() for line in ALLOWLIST_FILE.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]


def mask_allowlisted(text, allowlist):
    for allowed in sorted(allowlist, key=len, reverse=True):
        text = text.replace(allowed, " " * len(allowed))
    return text


def main() -> int:
    terms = [line.strip() for line in DENYLIST.read_text(encoding="utf-8").splitlines() if line.strip()]
    allowlist = read_allowlist()
    if not terms:
        print("NAME MIGRATION FAILED: forbidden_terms.txt is empty", file=sys.stderr)
        return 1
    # Boundaries prevent a short name from matching inside an ordinary word. Case is
    # ignored because UI and asset names are not a case-sensitive copyright boundary.
    pattern = re.compile(
        r"(?<![\w])(" + "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True)) + r")(?![\w])",
        re.IGNORECASE,
    )
    hits = []
    files = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in SKIPPED_DIRS for part in relative.parts):
            continue
        if relative.as_posix() in SKIPPED_FILES:
            continue
        files += 1
        for match in pattern.finditer(mask_allowlisted(relative.as_posix(), allowlist)):
            hits.append(f"{relative}: path contains {match.group(0)!r}")
        data = path.read_bytes()
        # UTF-8 covers Unity YAML/JSON/C# and the ASCII metadata in FBX/audio files.
        text = data.decode("utf-8", errors="ignore")
        for match in pattern.finditer(mask_allowlisted(text, allowlist)):
            line = text.count("\n", 0, match.start()) + 1
            hits.append(f"{relative}:{line}: contains {match.group(0)!r}")
    if hits:
        print("NAME MIGRATION FAILED: denied legacy terms remain", file=sys.stderr)
        for hit in hits[:200]:
            print(hit, file=sys.stderr)
        if len(hits) > 200:
            print(f"... {len(hits) - 200} more hits", file=sys.stderr)
        return 1
    print(f"NAME MIGRATION OK: no denied terms in {files} files or their paths")
    return 0


if __name__ == "__main__":
    sys.exit(main())
