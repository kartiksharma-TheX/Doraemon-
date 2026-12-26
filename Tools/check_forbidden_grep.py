#!/usr/bin/env python3
"""Run the CI fixed-string grep while exempting exact repository identifiers.

The underlying scan is still GNU grep with -F and the same denylist.  Each
match is checked against the original source line so an allowed URL cannot
hide a different denied term on that line.
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
DENYLIST = ROOT / "forbidden_terms.txt"
ALLOWLIST_FILE = ROOT / "Tools" / "forbidden_terms_allowlist.txt"


def read_allowlist():
    if not ALLOWLIST_FILE.exists():
        return []
    return [
        line.strip()
        for line in ALLOWLIST_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]


def file_lines(path, cache):
    if path not in cache:
        data = path.read_bytes()
        lines = data.splitlines(keepends=True)
        starts = []
        offset = 0
        for line in lines:
            starts.append(offset)
            offset += len(line)
        cache[path] = (lines, starts)
    return cache[path]


def allowed_spans(line, allowlist):
    spans = []
    for allowed in allowlist:
        needle = allowed.encode("utf-8")
        if not needle:
            continue
        start = 0
        while True:
            position = line.find(needle, start)
            if position < 0:
                break
            spans.append((position, position + len(needle)))
            start = position + 1
    return spans


def main():
    directories = sys.argv[1:] or ["Assets", "Docs", "StreamingAssets", "ProjectSettings"]
    allowlist = read_allowlist()
    hits = []
    cache = {}
    for directory in directories:
        if not (ROOT / directory).exists():
            continue
        result = subprocess.run(
            ["grep", "-RInI", "-F", "-o", "-b", "-f", str(DENYLIST), "--", directory],
            cwd=ROOT,
            text=True,
            errors="replace",
            capture_output=True,
        )
        if result.returncode not in (0, 1):
            print(result.stderr, file=sys.stderr, end="")
            return result.returncode
        for output_line in result.stdout.splitlines():
            try:
                name, line_number, byte_offset, term = output_line.rsplit(":", 3)
                line_number = int(line_number)
                byte_offset = int(byte_offset)
            except (ValueError, TypeError):
                # Unknown grep output must fail closed rather than be discarded.
                hits.append(f"{directory}: could not parse grep result {output_line!r}")
                continue
            path = Path(name)
            if not path.is_absolute():
                path = ROOT / path
            try:
                lines, starts = file_lines(path, cache)
                line = lines[line_number - 1]
                line_start = starts[line_number - 1]
                relative_offset = byte_offset - line_start
                match_start = relative_offset
                match_end = match_start + len(term.encode("utf-8"))
                if match_start < 0 or match_end > len(line):
                    raise ValueError("match offset is outside the source line")
            except (OSError, IndexError, ValueError) as error:
                hits.append(f"{name}:{line_number}: could not validate grep result: {error}")
                continue
            if any(
                allowed_start <= match_start and match_end <= allowed_end
                for allowed_start, allowed_end in allowed_spans(line, allowlist)
            ):
                continue
            hits.append(f"{name}:{line_number}: contains {term!r}")
    if hits:
        print("NAME MIGRATION GREP FAILED: denied legacy terms remain", file=sys.stderr)
        for hit in hits:
            print(hit, file=sys.stderr)
        return 1
    print("NAME MIGRATION GREP OK: no denied terms after exact-identifier allowlist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
