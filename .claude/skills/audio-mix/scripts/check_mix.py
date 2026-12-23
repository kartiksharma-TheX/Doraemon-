#!/usr/bin/env python3
"""Check a full-mix gameplay capture against the loudness spec, including range and length.

`forjia review loudness` checks integrated loudness and true peak. This script adds the two
parts of the published recommendation it does not cover: loudness range and capture length.

Reads the JSON printed by `forjia audio report CAPTURE` (a file, or `-` for stdin), then checks
each file against the PlayStation recommendation as published by Audiokinetic (Feb 2024):
- integrated loudness -24 LUFS +-2 LU (console/home) or -18 LUFS +-2 LU (mobile/portable);
- true peak at or below -1 dBTP;
- loudness range at most 20 LU;
- a capture of at least 30 minutes of representative gameplay.
Capture length is read from WAV headers; for other formats pass --minutes.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
import wave
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TARGETS = {"console": -24.0, "pc": -24.0, "mobile": -18.0}
TOLERANCE_LU = 2.0
MAX_TRUE_PEAK = -1.0
MAX_LRA = 20.0
MIN_MINUTES = 30.0


class InputError(Exception):
    pass


def load_report(source: str) -> list[dict]:
    try:
        text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    except OSError as exc:
        raise InputError(f"Cannot read {source}: {exc}") from exc
    try:
        envelope = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InputError(f"Not JSON from `forjia audio report`: {exc}") from exc
    files = (envelope.get("data") or {}).get("files") if isinstance(envelope, dict) else None
    if not files:
        raise InputError("The report has no data.files; run `forjia audio report CAPTURE`.")
    return files


def wav_minutes(path: Path) -> float | None:
    if path.suffix.lower() != ".wav" or not path.is_file():
        return None
    try:
        with wave.open(str(path), "rb") as handle:
            return handle.getnframes() / handle.getframerate() / 60
    except (wave.Error, EOFError):
        return None


def analyse(files: list[dict], platform: str, minutes: float | None) -> tuple[list[str], list]:
    target = TARGETS[platform]
    problems, rows = [], []
    for item in files:
        name = Path(str(item.get("path", "?"))).name
        lufs = item.get("integrated_lufs")
        peak = item.get("true_peak_dbtp")
        lra = item.get("loudness_range_lu")
        length = minutes if minutes is not None else wav_minutes(Path(str(item.get("path"))))
        if lufs is None:
            problems.append(f"{name}: no integrated loudness (silent?)")
        elif abs(lufs - target) > TOLERANCE_LU:
            problems.append(f"{name}: {lufs} LUFS, target {target} +-{TOLERANCE_LU} ({platform})")
        if peak is not None and peak > MAX_TRUE_PEAK:
            problems.append(f"{name}: true peak {peak} dBTP above {MAX_TRUE_PEAK}")
        if lra is None:
            problems.append(f"{name}: no loudness range in the report")
        elif lra > MAX_LRA:
            problems.append(f"{name}: loudness range {lra} LU above {MAX_LRA}")
        if length is None:
            problems.append(f"{name}: capture length unknown; pass --minutes")
        elif length < MIN_MINUTES:
            problems.append(f"{name}: capture is {length:.1f} min; measure at least "
                            f"{MIN_MINUTES:g} min of representative gameplay")
        rows.append({"file": name, "integrated_lufs": lufs, "true_peak_dbtp": peak,
                     "loudness_range_lu": lra,
                     "minutes": None if length is None else round(length, 1)})
    return problems, rows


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
    parser = argparse.ArgumentParser(
        description="Check a full-mix capture report: loudness, true peak, range and length.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("report", help="JSON from `forjia audio report`, or - for stdin")
    parser.add_argument("--platform", choices=sorted(TARGETS), default="console")
    parser.add_argument("--minutes", type=float, help="capture length when it is not a WAV")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        problems, rows = analyse(load_report(args.report), args.platform, args.minutes)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    ok = not problems
    summary = (f"Mix meets the {args.platform} spec." if ok
               else f"{len(problems)} mix problem(s).")
    return emit(args.json, ok, summary,
                {"platform": args.platform, "target_lufs": TARGETS[args.platform],
                 "files": rows, "problems": problems}, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
