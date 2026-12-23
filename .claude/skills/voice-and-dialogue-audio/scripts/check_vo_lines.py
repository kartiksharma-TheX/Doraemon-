#!/usr/bin/env python3
"""Check a voice-over line list and, optionally, the WAV files recorded or generated for it.

Input: a line list as CSV or JSON (format: assets/vo-lines-format.md, example:
assets/vo-lines.csv). Checks that:
- line ids are unique and match the id pattern (default: lowercase letters, digits, dots and
  underscores, the same keys as the subtitle and string tables);
- every line has a speaker, text and a voice kind (none, actor, tts or babble);
- a voiced line's file name, when given, is "<id>.wav";
- a tts line names its voice licence, and a cloned voice names its written consent;
- tts lines that are not placeholders are listed for store AI-content disclosure.

With --audio-dir DIR (one language folder), also checks that every voiced line has DIR/<id>.wav,
no WAV in DIR is an orphan, and each WAV is readable PCM, mono, at an allowed sample rate, not
silent, not clipped, and long enough to read its subtitle at --cps characters per second
(babble lines are exempt: the text box holds the words until the player moves on).
--write-cues OUT.json writes one subtitle cue per readable WAV (id, start 0, end = duration).

Usage: check_vo_lines.py LINES.csv|LINES.json [--audio-dir DIR] [--cps N] [--rates 48000,44100]
       [--id-pattern REGEX] [--write-cues OUT.json] [--dry-run] [--json]
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
import traceback
import wave
from array import array
from pathlib import Path

# Windows consoles default to a legacy code page; lines and speakers may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

ID_PATTERN = r"^[a-z0-9_]+(?:\.[a-z0-9_]+)*$"  # same keys as dialogue-writing's line table
VOICE_KINDS = {"none", "actor", "tts", "babble"}
VOICED = VOICE_KINDS - {"none"}  # babble: invented syllables from voice_babble.py
REQUIRED = ("id", "speaker", "text", "voice")
OPTIONAL = ("file", "voice_licence", "placeholder", "cloned_from", "consent_ref", "context",
            "emotion", "intensity", "pronunciation", "notes", "language")
# Netflix's limit for children's programmes (adults: 20); a cautious default for games.
DEFAULT_CPS = 17.0
DEFAULT_RATES = (48000, 44100)  # 48 kHz project standard, 44.1 kHz accepted (audio-to-engine)
SILENT_DBFS = -60.0  # common practice: a peak below this is an empty or failed take
HOT_DBFS = -1.0  # sample peak above this leaves no room for the -1 dBTP ceiling (audio-mix)
TRUE_VALUES = {"yes", "true", "1", "y"}
FALSE_VALUES = {"no", "false", "0", "n", ""}
CHUNK_FRAMES = 1 << 16


class InputError(Exception):
    pass


def as_text(value, where: str, field: str) -> str:
    if value is None:
        return ""
    if isinstance(value, bool) and field == "placeholder":
        return "yes" if value else "no"
    if not isinstance(value, str):
        raise InputError(f"{where}: '{field}' must be a string, got {type(value).__name__}")
    return value.strip()


def load(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"File not found: {path}")
    suffix = path.suffix.lower()
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"Cannot read {path} as UTF-8: {exc}") from exc
    if suffix == ".json":
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise InputError(f"Invalid JSON in {path}: line {exc.lineno}: {exc.msg}") from exc
        except (ValueError, RecursionError) as exc:  # too deep, or integers too long
            raise InputError(f"Cannot parse {path}: {exc}") from exc
        if isinstance(data, dict):
            data = data.get("lines")
        if not isinstance(data, list):
            raise InputError("JSON must be a list of line objects or {\"lines\": [...]}.")
        rows = data
    elif suffix == ".csv":
        try:
            reader = csv.DictReader(io.StringIO(raw, newline=""))
            missing = set(REQUIRED) - set(reader.fieldnames or [])
            if missing:
                raise InputError(f"Missing column(s): {', '.join(sorted(missing))}")
            rows = list(reader)
        except csv.Error as exc:
            raise InputError(f"Bad CSV in {path}: {exc}") from exc
    else:
        raise InputError("The line list must be a .csv or .json file.")
    if not rows:
        raise InputError("The line list is empty.")
    lines = []
    for index, row in enumerate(rows):
        where = f"line {index + 1}"
        if not isinstance(row, dict):
            raise InputError(f"{where}: must be an object with id, speaker, text and voice")
        lines.append({key: as_text(row.get(key), where, key) for key in REQUIRED + OPTIONAL})
    return lines


def flag(value: str) -> bool | None:
    low = value.lower()
    if low in TRUE_VALUES:
        return True
    if low in FALSE_VALUES:
        return False
    return None


def read_wav(path: Path) -> dict:
    """Format, duration and sample peak of a PCM WAV, read in chunks."""
    with wave.open(str(path), "rb") as wav:
        channels, width = wav.getnchannels(), wav.getsampwidth()
        rate, frames = wav.getframerate(), wav.getnframes()
        if width not in (1, 2, 3, 4) or rate <= 0:
            raise wave.Error(f"unsupported sample width {width} or rate {rate}")
        full = 1 << (8 * width - 1)
        low, high = 0, 0
        while True:
            chunk = wav.readframes(CHUNK_FRAMES)
            if not chunk:
                break
            if width == 1:  # 8-bit WAV is unsigned
                values = [b - 128 for b in chunk]
            elif width == 3:  # widen 24-bit to 32-bit, then shift back
                count = len(chunk) // 3
                wide = bytearray(count * 4)
                wide[1::4], wide[2::4], wide[3::4] = (chunk[0:count * 3:3], chunk[1:count * 3:3],
                                                      chunk[2:count * 3:3])
                values = array("i", bytes(wide))
                if sys.byteorder == "big":
                    values.byteswap()
                values = [v >> 8 for v in values]
            else:
                values = array("h" if width == 2 else "i")
                values.frombytes(chunk[:len(chunk) - len(chunk) % width])
                if sys.byteorder == "big":
                    values.byteswap()
            if len(values):
                low, high = min(low, min(values)), max(high, max(values))
    peak = max(high, -low)
    return {"channels": channels, "rate": rate, "bits": 8 * width,
            "duration": frames / rate,
            "peak_dbfs": round(20 * math.log10(peak / full), 2) if peak else None,
            "clipped": high >= full - 1 or low <= -full}


def check_lines(lines: list[dict], id_re: re.Pattern) -> tuple[list[str], list[str], dict]:
    problems: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()
    disclosure: list[str] = []
    placeholders: list[str] = []
    for number, line in enumerate(lines, 1):
        line_id = line["id"]
        where = line_id or f"line {number}"
        if not line_id:
            problems.append(f"line {number}: missing id")
        elif not id_re.fullmatch(line_id):
            problems.append(f"{where}: id does not match the pattern {id_re.pattern}")
        elif line_id in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(line_id)
        if not line["speaker"]:
            problems.append(f"{where}: missing speaker")
        if not line["text"]:
            problems.append(f"{where}: missing text")
        voice = line["voice"].lower()
        if voice not in VOICE_KINDS:
            problems.append(f"{where}: voice must be one of {', '.join(sorted(VOICE_KINDS))}, "
                            f"got '{line['voice']}'")
            continue
        placeholder = flag(line["placeholder"])
        if placeholder is None:
            problems.append(f"{where}: placeholder must be yes or no, got "
                            f"'{line['placeholder']}'")
        if voice == "none":
            if line["file"]:
                warnings.append(f"{where}: has a file but voice is 'none'")
            continue
        if line["file"] and line["file"] != f"{line_id}.wav":
            problems.append(f"{where}: file '{line['file']}' must be '{line_id}.wav' so audio, "
                            "subtitles and translations share one key")
        if placeholder:
            placeholders.append(line_id)
        if voice == "tts":
            if not line["voice_licence"]:
                problems.append(f"{where}: tts line has no voice_licence (name the model or "
                                "service and its licence or terms)")
            if not placeholder:
                disclosure.append(line_id)
        if line["cloned_from"] and not line["consent_ref"]:
            problems.append(f"{where}: voice cloned from '{line['cloned_from']}' without a "
                            "consent_ref (written consent from that person)")
    if placeholders:
        warnings.append(f"{len(placeholders)} placeholder line(s) to replace before release: "
                        + ", ".join(placeholders[:10]) + (" ..." if len(placeholders) > 10 else ""))
    if disclosure:
        warnings.append(f"{len(disclosure)} AI-voiced line(s) ship in the game: disclose them "
                        "where the store asks (Steam content survey)")
    data = {"lines": len(lines),
            "voiced": sum(1 for x in lines if x["voice"].lower() in VOICED),
            "placeholders": placeholders, "ai_disclosure": disclosure}
    return problems, warnings, data


def check_audio(lines: list[dict], folder: Path, cps: float, rates: set[int]
                ) -> tuple[list[str], list[str], list[dict]]:
    problems: list[str] = []
    warnings: list[str] = []
    cues: list[dict] = []
    voiced = {x["id"]: x for x in lines
              if x["id"] and x["voice"].lower() in VOICED}
    wavs = {p.name: p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".wav"}
    for name in sorted(set(wavs) - {f"{i}.wav" for i in voiced}):
        problems.append(f"{name}: orphan WAV, no voiced line has this id")
    for line_id, line in voiced.items():
        path = wavs.get(f"{line_id}.wav")
        if path is None:
            problems.append(f"{line_id}: missing {line_id}.wav in {folder}")
            continue
        try:
            info = read_wav(path)
        except (wave.Error, EOFError, OSError, ValueError) as exc:
            problems.append(f"{path.name}: unreadable as PCM WAV ({exc}); export plain 16- or "
                            "24-bit integer PCM (not float; on Python below 3.12 not "
                            "WAVE_FORMAT_EXTENSIBLE either)")
            continue
        if info["bits"] == 8:
            warnings.append(f"{path.name}: 8-bit audio is audibly noisy; deliver 16- or 24-bit")
        if info["channels"] != 1:
            problems.append(f"{path.name}: {info['channels']} channels; dialogue must be mono")
        if info["rate"] not in rates:
            problems.append(f"{path.name}: {info['rate']} Hz, allowed "
                            + ", ".join(str(r) for r in sorted(rates)))
        peak = info["peak_dbfs"]
        if peak is None or peak < SILENT_DBFS:
            problems.append(f"{path.name}: silent (peak below {SILENT_DBFS:g} dBFS)")
        elif info["clipped"]:
            problems.append(f"{path.name}: clipped (samples at full scale); re-record or "
                            "re-render lower")
        elif peak > HOT_DBFS:
            warnings.append(f"{path.name}: peak {peak} dBFS is above {HOT_DBFS:g} dBFS")
        need = len(line["text"]) / cps
        if line["voice"].lower() != "babble" and info["duration"] < need:
            problems.append(f"{path.name}: {info['duration']:.2f} s is too short to read "
                            f"{len(line['text'])} characters at {cps:g} cps (needs "
                            f"{need:.2f} s); shorten the text or hold the subtitle longer")
        cues.append({"id": line_id, "speaker": line["speaker"], "start": 0.0,
                     "end": round(info["duration"], 3)})
    return problems, warnings, cues


def parse_rates(text: str) -> set[int]:
    try:
        rates = {int(part) for part in text.split(",") if part.strip()}
    except ValueError as exc:
        raise InputError(f"--rates must be whole numbers separated by commas: {text}") from exc
    if not rates or any(r <= 0 or r > 768000 for r in rates):
        raise InputError("--rates must list sample rates between 1 and 768000 Hz.")
    return rates


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="line list (.csv or .json)")
    parser.add_argument("--audio-dir", help="folder with one language's <id>.wav files")
    parser.add_argument("--cps", type=float, default=DEFAULT_CPS,
                        help=f"subtitle reading speed in characters per second "
                             f"(default {DEFAULT_CPS:g})")
    parser.add_argument("--rates", default=",".join(str(r) for r in DEFAULT_RATES),
                        help="allowed sample rates in Hz, comma separated")
    parser.add_argument("--id-pattern", default=ID_PATTERN, help="regular expression for ids")
    parser.add_argument("--write-cues", help="write subtitle cues to this JSON file")
    parser.add_argument("--dry-run", action="store_true",
                        help="with --write-cues, report the cues without writing them")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)

    def fail(message: str) -> int:
        print(json.dumps({"ok": False, "summary": message, "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {message}")
        return 2

    try:
        if not math.isfinite(args.cps) or args.cps <= 0:
            raise InputError("--cps must be a positive number.")
        rates = parse_rates(args.rates)
        try:
            id_re = re.compile(args.id_pattern)
        except re.error as exc:
            raise InputError(f"--id-pattern is not a valid regular expression: {exc}") from exc
        source = Path(args.path)
        lines = load(source)
        folder = Path(args.audio_dir) if args.audio_dir else None
        if folder is not None and not folder.is_dir():
            raise InputError(f"--audio-dir is not a folder: {folder}")
        out = Path(args.write_cues) if args.write_cues else None
        if out is not None:
            if folder is None:
                raise InputError("--write-cues needs --audio-dir to measure durations.")
            if out.suffix.lower() != ".json":
                raise InputError("--write-cues must name a .json file (never a WAV).")
            if out.resolve() == source.resolve():
                raise InputError("--write-cues would overwrite the line list; choose another "
                                 "file.")
            if out.is_dir():
                raise InputError(f"--write-cues names a folder: {out}")
    except InputError as exc:
        return fail(str(exc))

    problems, warnings, data = check_lines(lines, id_re)
    cues: list[dict] = []
    if folder is not None:
        audio_problems, audio_warnings, cues = check_audio(lines, folder, args.cps, rates)
        problems += audio_problems
        warnings += audio_warnings
        data["wavs_checked"] = len(cues)
    data["cps"] = args.cps
    if out is not None:
        data["cues_file"] = str(out)
        data["cues"] = len(cues)
        if not args.dry_run:
            try:
                out.write_text(json.dumps({"cues": cues}, indent=2, ensure_ascii=False) + "\n",
                               encoding="utf-8")
            except OSError as exc:
                return fail(f"Cannot write {out}: {exc}")
        data["cues_written"] = not args.dry_run
    ok = not problems
    summary = (f"VO lines pass: {data['lines']} lines, {data['voiced']} voiced."
               if ok else f"{len(problems)} voice-line problem(s).")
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
        if out is not None:
            verb = "would write" if args.dry_run else "wrote"
            print(f"  {verb} {len(cues)} cue(s) to {out}")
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
