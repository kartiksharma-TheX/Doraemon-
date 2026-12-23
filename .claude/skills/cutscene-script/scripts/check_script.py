#!/usr/bin/env python3
"""Check a game cutscene script written in Fountain with ForjIA notes.

Input: a .fountain file (plain-text screenplay, https://fountain.io). ForjIA reads this subset:
  scene heading    a line starting with INT. EXT. INT./EXT. I/E or a forced heading ".NAME"
  character cue    an upper-case line after a blank line, followed by dialogue; extensions
                   (V.O.) (O.S.) (CONT'D) are allowed
  parenthetical    a line in (brackets) inside a dialogue block
  notes            [[key: value]] on their own line, or at the end of a dialogue line:
                     [[goal: what each speaker wants]]   once per scene
                     [[skip: yes]] or [[skip: no - reason]]   once per scene
                     [[control: none|walk|full]]   player control from here on (default full)
                     [[interactive: what the player does]]   a playable beat inside a scene
                     [[hold: 4s]]   an action beat that takes this long
                     [[line: scene.part.001]]   the line id of a dialogue line

Checks:
- every scene has a goal note and a skip note;
- every dialogue line has a unique line id;
- with --lines, every id exists in the dialogue line table with the same speaker and text;
- the longest stretch without player control (control: none, timed from dialogue at --wpm and
  hold notes) stays under --max-no-control seconds; an interactive beat or control walk/full
  ends the stretch;
- the script gives control back (control walk or full) before it ends.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import traceback
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

WPM = 150  # spoken dialogue pace; common practice for voice-over scripts
ACTION_S = 2.0  # an action paragraph with no hold note; common practice estimate
MAX_NO_CONTROL_S = 120.0  # same limit as narrative-review play; common practice
MAX_BYTES = 5_000_000
HEADING_RE = re.compile(r"^(?:INT\.?/EXT\.?|INT\.|EXT\.|EST\.|I/E\.?)\s|^\.(?!\.)\S")
CUE_RE = re.compile(r"^[A-Z0-9][A-Z0-9 .'\-]*[A-Z0-9.](?:\s*\((?:V\.O\.|O\.S\.|O\.C\.|CONT'D)\))*"
                    r"\s*\^?$")
NOTE_RE = re.compile(r"\[\[\s*([a-z]+)\s*:\s*(.*?)\s*\]\]")
HOLD_RE = re.compile(r"^(\d+(?:\.\d+)?)\s*s$")
ID_RE = re.compile(r"^[a-z0-9_]+(?:\.[a-z0-9_]+)*$")
CONTROLS = ("none", "walk", "full")


class InputError(Exception):
    pass


def speaker_key(cue: str) -> str:
    cue = re.sub(r"\s*\((?:V\.O\.|O\.S\.|O\.C\.|CONT'D)\)", "", cue).rstrip("^ ").strip()
    return re.sub(r"[^a-z0-9]+", "_", cue.lower()).strip("_")


def normal(text: str) -> str:
    return " ".join(text.split()).strip().lower()


def note(scene: dict, key: str, value: str, problems: list[str], beats: list[dict]) -> None:
    """Apply one [[key: value]] note: scene notes go on the scene, play notes onto beats."""
    if key in ("goal", "skip"):
        scene["notes"][key] = value
    elif key == "control":
        if value not in CONTROLS:
            problems.append(f"{scene['heading']}: control must be one of "
                            f"{', '.join(CONTROLS)}, got '{value}'")
        else:
            beats.append({"kind": "control", "value": value})
    elif key == "interactive":
        beats.append({"kind": "interactive", "value": value})
    elif key == "hold":
        match = HOLD_RE.match(value)
        if not match:
            problems.append(f"{scene['heading']}: hold must look like 4s, got '{value}'")
        else:
            beats.append({"kind": "hold", "seconds": float(match.group(1))})


def parse(text: str) -> tuple[list[dict], list[str]]:
    """Return scenes (each a dict of notes and beats) and parse problems."""
    scenes: list[dict] = []
    problems: list[str] = []
    lines = text.replace("\r\n", "\n").split("\n")
    scene: dict | None = None
    index = 0
    while index < len(lines):
        raw = lines[index].rstrip()
        stripped = raw.strip()
        blank_before = index == 0 or not lines[index - 1].strip()
        if HEADING_RE.match(stripped) and blank_before:
            scene = {"heading": stripped.lstrip("."), "notes": {}, "beats": []}
            scenes.append(scene)
            index += 1
            continue
        if scene is None:
            index += 1
            continue
        only_note = NOTE_RE.fullmatch(stripped)
        if only_note:
            note(scene, only_note.group(1), only_note.group(2), problems, scene["beats"])
            index += 1
            continue
        next_line = lines[index + 1].strip() if index + 1 < len(lines) else ""
        if stripped and blank_before and CUE_RE.match(stripped) and next_line:
            speaker = speaker_key(stripped)
            index += 1
            spoken: list[str] = []
            line_id = ""
            after: list[dict] = []  # notes inside the block take effect after the line
            while index < len(lines) and lines[index].strip():
                body = lines[index].strip()
                index += 1
                if body.startswith("(") and body.endswith(")"):
                    continue
                for key, value in NOTE_RE.findall(body):
                    if key == "line":
                        line_id = value
                    else:
                        note(scene, key, value, problems, after)
                text_part = NOTE_RE.sub("", body).strip()
                if text_part:
                    spoken.append(text_part)
            if spoken:
                scene["beats"].append({"kind": "line", "speaker": speaker,
                                       "text": " ".join(spoken), "id": line_id})
            scene["beats"] += after
            continue
        if stripped and not NOTE_RE.fullmatch(stripped):
            scene["beats"].append({"kind": "action", "text": stripped})
        index += 1
    return scenes, problems


def check(scenes: list[dict], table: dict[str, dict] | None, wpm: float,
          max_no_control: float) -> tuple[list[str], dict]:
    problems: list[str] = []
    seen: set[str] = set()
    control = "full"
    stretch, longest, where = 0.0, 0.0, ""
    total = 0.0
    line_count = 0
    for scene in scenes:
        name = scene["heading"]
        if not scene["notes"].get("goal"):
            problems.append(f"{name}: no [[goal: ...]] note saying what each speaker wants")
        skip = scene["notes"].get("skip", "")
        if not skip:
            problems.append(f"{name}: no [[skip: yes]] or [[skip: no - reason]] note")
        elif skip.lower().startswith("no") and len(skip.split()) < 3:
            problems.append(f"{name}: skip: no needs a reason")
        for beat in scene["beats"]:
            seconds = 0.0
            if beat["kind"] == "line":
                line_count += 1
                seconds = len(beat["text"].split()) / wpm * 60
                line_id = beat["id"]
                if not line_id:
                    problems.append(f"{name}: line by {beat['speaker']} has no [[line: id]]: "
                                    f"'{beat['text'][:40]}'")
                elif not ID_RE.match(line_id):
                    problems.append(f"{name}: line id '{line_id}' must be lowercase letters, "
                                    "digits, dots, underscores")
                elif line_id in seen:
                    problems.append(f"{name}: duplicate line id {line_id}")
                else:
                    seen.add(line_id)
                    if table is not None:
                        row = table.get(line_id)
                        if row is None:
                            problems.append(f"{name}: line id {line_id} is not in the line table")
                        else:
                            if speaker_key(row.get("speaker", "")) != beat["speaker"]:
                                problems.append(f"{name}: {line_id} speaker is "
                                                f"'{row.get('speaker')}' in the table and "
                                                f"'{beat['speaker']}' in the script")
                            if normal(row.get("text", "")) != normal(beat["text"]):
                                problems.append(f"{name}: {line_id} text differs from the line "
                                                "table")
            elif beat["kind"] == "hold":
                seconds = beat["seconds"]
            elif beat["kind"] == "action":
                seconds = ACTION_S
            elif beat["kind"] == "control":
                control = beat["value"]
            if control != "none" or beat["kind"] == "interactive":
                stretch = 0.0
                continue
            stretch += seconds
            total += seconds
            if stretch > longest:
                longest, where = stretch, name
    if longest > max_no_control:
        problems.append(f"{where}: {longest:.0f}s without player control (max "
                        f"{max_no_control:g}s); add an [[interactive: ...]] beat or cut lines")
    if control == "none":
        problems.append("the script ends with control: none; give control back with "
                        "[[control: full]] or [[control: walk]]")
    return problems, {"scenes": len(scenes), "lines": line_count,
                      "longest_no_control_s": round(longest, 1),
                      "no_control_s": round(total, 1)}


def load_table(path: Path) -> dict[str, dict]:
    if not path.is_file():
        raise InputError(f"line table not found: {path}")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not {"id", "speaker", "text"} <= set(reader.fieldnames or []):
                raise InputError(f"{path}: needs the columns id, speaker, text")
            return {(row.get("id") or "").strip(): row for row in reader}
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not UTF-8 text") from exc


def emit(as_json: bool, ok: bool, summary: str, data: dict, code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []):
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check a Fountain cutscene script: scene goals, skip notes, line ids, "
                    "time without player control.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("script", help=".fountain file")
    parser.add_argument("--lines", help="dialogue line table (dialogue-writing format)")
    parser.add_argument("--wpm", type=float, default=WPM,
                        help=f"spoken words per minute used to time lines (default {WPM})")
    parser.add_argument("--max-no-control", type=float, default=MAX_NO_CONTROL_S,
                        help=f"longest stretch without control in seconds "
                             f"(default {MAX_NO_CONTROL_S:g})")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        path = Path(args.script)
        if not path.is_file():
            raise InputError(f"file not found: {path}")
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 5 MB")
        if args.wpm <= 0:
            raise InputError("--wpm must be positive")
        try:
            source = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        scenes, problems = parse(source)
        if not scenes:
            raise InputError(f"{path}: no scene heading (INT. / EXT. / .NAME) found")
        table = load_table(Path(args.lines)) if args.lines else None
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, 2)
    more, stats = check(scenes, table, args.wpm, args.max_no_control)
    problems += more
    ok = not problems
    summary = (f"{stats['scenes']} scene(s), {stats['lines']} line(s); longest stretch without "
               f"control {stats['longest_no_control_s']:g}s" if ok
               else f"{len(problems)} script problem(s)")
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
