#!/usr/bin/env python3
"""Check that a realistic game plays recordings, not tones its code makes while it runs.

  python check_sound_sources.py [PROJECT] [--world realistic]

The world comes from --world, else from the style family in .forjia/brief.json or game.yaml. In
the other worlds synthesis is part of the style, so they pass. In a realistic game it fails when:
  - code makes sound with an oscillator or with random noise in a buffer (Web Audio, a Godot
    AudioStreamGenerator, Unity's OnAudioFilterRead);
  - there is no audio file at all.
A sound that is electronic in the story (a radar, a phone) is allowed when its line says why in a
comment: `// synth: the radar beeps`.

Prints one JSON object. Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import traceback
from pathlib import Path

from audio_route import ASSETS, InputError, read_json

CODE = {".js", ".mjs", ".jsx", ".ts", ".tsx", ".gd", ".cs", ".html"}
AUDIO = {".wav", ".ogg", ".mp3", ".flac", ".m4a", ".opus", ".aac"}
SKIP = {"node_modules", "dist", "build", "library", "temp", "tests", "test", "tools", "addons"}
MAKES = re.compile(r"createOscillator\(|\bOscillatorNode\(|createPeriodicWave\(|\bPeriodicWave\(|"
                   r"\bAudioStreamGenerator\.new\(|\bOnAudioFilterRead\(")
NOISE = re.compile(r"random\(\)\s*\*\s*2\s*-\s*1")
BUFFER = re.compile(r"createBuffer\(|\bAudioBuffer\(")
REASON = re.compile(r"(?://|#|/\*)\s*synth:\s*\w")


def world_of(project: Path) -> str:
    brief, game = project / ".forjia/brief.json", project / "game.yaml"
    family = read_json(brief).get("style_family") if brief.is_file() else None
    if not family and game.is_file():
        line = re.search(r"^\s*style_family\s*:\s*[\"']?([\w-]+)",
                         game.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
        family = line and line[1]
    worlds = read_json(ASSETS / "sound-worlds.json")["families"]
    if family not in worlds:
        raise InputError("no known style_family in .forjia/brief.json or game.yaml; give --world")
    return worlds[family]


def project_files(project: Path) -> list[Path]:
    found = []
    for folder, folders, names in os.walk(project):
        folders[:] = sorted(f for f in folders if f.lower() not in SKIP and f[0] != ".")
        found += [Path(folder) / name for name in sorted(names)]
    return found


def made_by_code(path: Path) -> list[int]:
    text = path.read_text(encoding="utf-8", errors="replace")
    noise = BUFFER.search(text) is not None
    return [number for number, line in enumerate(text.splitlines(), 1)
            if (MAKES.search(line) or (noise and NOISE.search(line))) and not REASON.search(line)]


def check(project: Path) -> tuple[list[str], int]:
    files = project_files(project)
    recorded = sum(f.suffix.lower() in AUDIO for f in files)
    problems = [f"{f.relative_to(project).as_posix()}:{line}: the code makes this sound; play a "
                "recording (audio-sfx: sfx_kit.py --finish realistic)"
                for f in files if f.suffix.lower() in CODE for line in made_by_code(f)]
    if not recorded:
        problems.append("the project has no audio file: a realistic game is heard through "
                        "recordings")
    return problems, recorded


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", nargs="?", default=".")
    parser.add_argument("--world", choices=("chip", "retro", "designed", "realistic"),
                        help="the bible's sound world, when it differs from the look's")
    args = parser.parse_args(argv)
    project = Path(args.project)
    try:
        if not project.is_dir():
            raise InputError(f"no such folder: {project}")
        world = args.world or world_of(project)
        problems, recorded = check(project) if world == "realistic" else ([], 0)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    summary = (f"{len(problems)} problem(s)" if problems else f"{recorded} audio file(s) and no "
               "sound made by code" if world == "realistic" else
               f"a {world} game may make its sounds with code")
    print(json.dumps({"ok": not problems, "summary": summary, "data": {
        "world": world, "problems": problems}, "warnings": [], "next": "audio-sfx: build the "
        "sounds from recordings" if problems else None}, ensure_ascii=False))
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
