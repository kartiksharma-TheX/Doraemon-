#!/usr/bin/env python3
"""Check an animatic panel list and, optionally, write an ffmpeg concat file to play it.

Input: CSV (UTF-8) with columns
    scene, panel, shot, duration_s, image, dialogue, transition
(optional: audio, cut_reason, notes)
- shot: the shot id from the cinematics shot list (`cinematics-and-camera`); several panels can
  share a shot (a move drawn as key panels);
- dialogue: the spoken line during the panel, blank when silent;
- transition: how the panel leaves: cut, match-cut, smash-cut, j-cut, l-cut, dissolve, fade,
  wipe, whip, or hold (the next panel is the same shot);
- cut_reason: why the cut happens here (a look, a sound, an action, a beat); a cut without a
  reason is a candidate to remove.

Checks:
- every duration is at least --min-panel seconds (default 0.5, about 12 frames at 24 fps;
  common practice for a readable panel);
- a panel with dialogue lasts at least words / --wps seconds (default 2.5 words per second,
  about 150 words per minute, a common conversational rate) so the line fits;
- transitions are from the list above; every cut-type transition into a new shot has a
  cut_reason when the column exists;
- with --target-s, the total is within --tolerance (default 10 %) of the target length;
- with --shots shot-list.csv, every shot in the animatic exists in the shot list and every shot
  in the list for these scenes appears in the animatic.

--ffconcat OUT.txt writes an ffmpeg concat-demuxer file (`ffmpeg -f concat -safe 0 -i OUT.txt
-vf fps=24 -pix_fmt yuv420p animatic.mp4`). Image paths are written relative to the CSV.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COLUMNS = {"scene", "panel", "shot", "duration_s", "image", "dialogue", "transition"}
TRANSITIONS = {"cut", "match-cut", "smash-cut", "j-cut", "l-cut", "dissolve", "fade", "wipe",
               "whip", "hold"}
CUTS = {"cut", "match-cut", "smash-cut", "j-cut", "l-cut", "whip"}


class InputError(Exception):
    pass


def read_csv(path: Path, required: set[str]) -> tuple[list[dict], list[str]]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        missing = required - set(fields)
        if missing:
            raise InputError(f"{path.name}: missing column(s): {', '.join(sorted(missing))}")
        return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader], fields


def analyse(rows: list[dict], has_reason: bool, args: argparse.Namespace
            ) -> tuple[dict, list[str]]:
    if not rows:
        raise InputError("animatic has no panels")
    problems: list[str] = []
    total = 0.0
    per_scene: dict[str, float] = {}
    for index, row in enumerate(rows):
        name = f"{row['scene']}/{row['panel'] or index + 1}"
        try:
            duration = float(row["duration_s"])
            if duration <= 0:
                raise ValueError
        except ValueError:
            problems.append(f"{name}: duration_s must be a positive number")
            continue
        total += duration
        per_scene[row["scene"]] = per_scene.get(row["scene"], 0.0) + duration
        if duration < args.min_panel:
            problems.append(f"{name}: {duration}s is shorter than {args.min_panel}s; the "
                            "viewer cannot read it")
        words = len(row["dialogue"].split())
        if words and duration < words / args.wps:
            problems.append(f"{name}: {words} words need about {words / args.wps:.1f}s, the "
                            f"panel has {duration}s")
        transition = row["transition"].lower()
        if transition not in TRANSITIONS:
            problems.append(f"{name}: transition must be one of "
                            f"{', '.join(sorted(TRANSITIONS))}")
        nxt = rows[index + 1] if index + 1 < len(rows) else None
        new_shot = nxt is not None and nxt["shot"] != row["shot"]
        if transition == "hold" and new_shot:
            problems.append(f"{name}: 'hold' but the next panel is a different shot")
        if (has_reason and transition in CUTS and new_shot
                and not row.get("cut_reason", "")):
            problems.append(f"{name}: cut with no cut_reason; say what motivates it")
    report = {"panels": len(rows), "total_s": round(total, 2),
              "scenes": {k: round(v, 2) for k, v in per_scene.items()}}
    if args.target_s:
        low, high = args.target_s * (1 - args.tolerance), args.target_s * (1 + args.tolerance)
        if not low <= total <= high:
            problems.append(f"total {total:.1f}s is outside {low:.1f}-{high:.1f}s for a "
                            f"{args.target_s}s target")
    return report, problems


def compare_shots(rows: list[dict], shots_path: Path) -> list[str]:
    shot_rows, _ = read_csv(shots_path, {"scene", "shot"})
    scenes = {r["scene"] for r in rows}
    listed = {(r["scene"], r["shot"]) for r in shot_rows if r["scene"] in scenes}
    used = {(r["scene"], r["shot"]) for r in rows}
    problems = [f"{s}/{h}: in the animatic but not in the shot list" for s, h in
                sorted(used - listed)]
    problems += [f"{s}/{h}: in the shot list but has no panel" for s, h in sorted(listed - used)]
    return problems


def write_concat(rows: list[dict], out: Path, base: Path) -> None:
    lines = ["ffconcat version 1.0"]
    last = None
    for row in rows:
        image = (base / row["image"]).resolve().as_posix().replace("'", r"'\''")
        lines += [f"file '{image}'", f"duration {float(row['duration_s']):.3f}"]
        last = image
    lines.append(f"file '{last}'")  # the concat demuxer drops the last duration otherwise
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an animatic panel list.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("csv", help="animatic panel CSV (see assets/animatic.csv)")
    parser.add_argument("--min-panel", type=float, default=0.5)
    parser.add_argument("--wps", type=float, default=2.5, help="spoken words per second")
    parser.add_argument("--target-s", type=float, help="target total length in seconds")
    parser.add_argument("--tolerance", type=float, default=0.10)
    parser.add_argument("--shots", help="shot-list.csv from cinematics-and-camera")
    parser.add_argument("--ffconcat", help="write an ffmpeg concat file here")
    parser.add_argument("--dry-run", action="store_true", help="check only, write nothing")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        if args.wps <= 0 or args.min_panel < 0:
            raise InputError("--wps must be positive and --min-panel not negative")
        path = Path(args.csv)
        rows, fields = read_csv(path, COLUMNS)
        report, problems = analyse(rows, "cut_reason" in fields, args)
        if args.shots:
            problems += compare_shots(rows, Path(args.shots))
        if args.ffconcat and not problems:
            missing = [r["image"] for r in rows if not (path.parent / r["image"]).is_file()]
            if missing:
                problems.append(f"{len(missing)} panel image(s) not found, first "
                                f"{missing[0]!r}")
            elif not args.dry_run:
                write_concat(rows, Path(args.ffconcat), path.parent)
                report["ffconcat"] = args.ffconcat
    except InputError as exc:
        ok, summary, report, problems, code = False, str(exc), {}, [], 2
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"Animatic of {report['panels']} panels, {report['total_s']}s, reads." if ok
                   else f"{len(problems)} animatic problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**report, "problems": problems},
                          "warnings": [], "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
