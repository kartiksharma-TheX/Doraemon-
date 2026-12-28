#!/usr/bin/env python3
"""Plan engine import settings for audio files and flag files that will import badly.

Usage:
  python audio_import_plan.py FILES_OR_DIRS... --engine godot|unity|unreal|o3de
                              [--spatial-prefixes sfx_,vo_] [--json]

For each file: duration, channels, sample rate and bit depth (WAV read with the standard
library; OGG, MP3, FLAC through ffprobe when installed); a class (short < 2 s, medium < 10 s,
long); whether it plays in 3D (from the name prefix, `sfx_` and `vo_` by default, see
audio-sfx naming); and the engine's import settings for that class from
../assets/audio-import-settings.json. Problems: stereo files that play in 3D (they do not pan
or attenuate correctly), sample rates other than 44.1/48 kHz, 24/32-bit WAV for Unreal
(16-bit recommended), formats the engine does not import, MP3 for looping music.
Exit codes: 0 no problems, 1 problems, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import traceback
import wave
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SETTINGS = Path(__file__).resolve().parent.parent / "assets" / "audio-import-settings.json"
AUDIO_SUFFIXES = (".wav", ".ogg", ".mp3", ".flac", ".aif", ".aiff", ".opus")
SUPPORTED = {"godot": (".wav", ".ogg", ".mp3"),
             "unity": (".wav", ".ogg", ".mp3", ".aif", ".aiff", ".flac"),
             "unreal": (".wav", ".ogg", ".flac", ".aif", ".opus", ".mp3"),
             "o3de": (".wav", ".ogg")}
SHORT_S, MEDIUM_S = 2.0, 10.0
RATES = (44100, 48000)


def probe(path: Path) -> dict:
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path)) as clip:
                return {"seconds": clip.getnframes() / clip.getframerate(),
                        "channels": clip.getnchannels(), "rate": clip.getframerate(),
                        "bits": clip.getsampwidth() * 8}
        except (wave.Error, EOFError):
            pass  # float or extensible WAV: fall through to ffprobe
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {}
    result = subprocess.run([ffprobe, "-v", "error", "-select_streams", "a:0", "-show_entries",
                             "stream=channels,sample_rate,bits_per_sample:format=duration",
                             "-of", "json", str(path)], capture_output=True, text=True,
                            timeout=60)
    try:
        data = json.loads(result.stdout)
        stream = data["streams"][0]
        return {"seconds": float(data["format"]["duration"]),
                "channels": int(stream["channels"]), "rate": int(stream["sample_rate"]),
                "bits": int(stream.get("bits_per_sample") or 0) or None}
    except (KeyError, IndexError, ValueError):
        return {}


def classify(seconds: float) -> str:
    return "short" if seconds < SHORT_S else "medium" if seconds < MEDIUM_S else "long"


def plan_file(path: Path, engine: str, spatial_prefixes: tuple, table: dict) -> dict:
    info = probe(path)
    name = path.stem.lower()
    spatial = name.startswith(spatial_prefixes)
    looping = "loop" in name
    problems = []
    if path.suffix.lower() not in SUPPORTED[engine]:
        problems.append(f"{engine} does not import {path.suffix} files; convert to WAV or OGG")
    if not info:
        return {"file": str(path), "problems": [*problems, "could not read the file (install "
                                                             "ffmpeg for non-WAV formats)"]}
    kind = classify(info["seconds"])
    if spatial and info["channels"] > 1:
        problems.append("stereo file plays in 3D: make it mono (ffmpeg -ac 1) or name it as 2D")
    if info["rate"] not in RATES:
        problems.append(f"{info['rate']} Hz; use 48000 (or 44100)")
    if engine == "unreal" and (info.get("bits") or 16) > 16 and path.suffix.lower() == ".wav":
        problems.append(f"{info['bits']}-bit WAV; Unreal recommends 16-bit imports")
    if looping and path.suffix.lower() == ".mp3":
        problems.append("MP3 adds silence at the start; loops will gap. Use OGG or WAV")
    suggestion = table[engine][kind]
    if engine == "godot" and path.suffix.lower() != f".{suggestion['format']}" and kind != "short":
        problems.append(f"Godot: prefer .{suggestion['format']} for {kind} sounds "
                        "(WAV for short effects, Ogg Vorbis for music and long sounds)")
    return {"file": str(path), **{k: round(v, 3) if isinstance(v, float) else v
                                  for k, v in info.items()},
            "class": kind, "spatial": spatial, "loop": looping,
            "settings": suggestion["settings"], "problems": problems}


def main(argv: list[str] | None = None) -> int:
    table = {k: v for k, v in json.loads(SETTINGS.read_text()).items() if not k.startswith("_")}
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--engine", choices=sorted(table), required=True)
    parser.add_argument("--spatial-prefixes", default="sfx_,vo_",
                        help="name prefixes of sounds that play in 3D (default sfx_,vo_)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    files: list[Path] = []
    for item in map(Path, args.paths):
        if item.is_dir():
            files += sorted(p for p in item.rglob("*") if p.suffix.lower() in AUDIO_SUFFIXES)
        elif item.is_file():
            files.append(item)
    if not files:
        print("No audio files found.", file=sys.stderr)
        return 2
    prefixes = tuple(p.strip().lower() for p in args.spatial_prefixes.split(",") if p.strip())
    plans = [plan_file(f, args.engine, prefixes, table) for f in files]
    problems = sum(len(p["problems"]) for p in plans)
    if args.json:
        print(json.dumps({"ok": problems == 0, "engine": args.engine, "files": plans},
                         indent=2))
    else:
        for p in plans:
            print(("FAIL " if p["problems"] else "OK   ") + p["file"] + "  " +
                  p.get("class", "?") + ("  3D" if p.get("spatial") else ""))
            if p.get("settings"):
                print(f"     {p['settings']}")
            for problem in p["problems"]:
                print(f"     - {problem}")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
