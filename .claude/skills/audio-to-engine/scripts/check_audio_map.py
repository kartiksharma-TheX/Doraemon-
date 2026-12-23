#!/usr/bin/env python3
"""Check that the game has music and sound everywhere it should, and that the player hears it.

The audio map (docs/audio-map.json, written by the audio direction) says which music plays in
each game state and which sound each game event makes:

  {"states": [
     {"state": "title", "kind": "title", "music": "audio/music/mus_title.ogg",
      "instruments": ["celesta", "nylon guitar"]},
     {"state": "level-01", "kind": "play", "music": "audio/music/mus_level_01.ogg",
      "instruments": ["nylon guitar", "fog horn"]},
     {"state": "ending", "kind": "ending", "silence": "the lamp goes out; the bible's silence"}],
   "events": [{"event": "jump", "sound": "audio/sfx/sfx_jump.wav"}]}

Subcommands (each prints one JSON object with --json):
  plan MAP [--bible F] [--levels F]   the map is complete: a title, play and ending state; every
                                      level of the progression has a state; music on title and
                                      play states (silence only with a reason, one state or a
                                      quarter at most); every event has a sound; with --bible, every
                                      instrument is on the style bible's "Instruments:" line
  files MAP [--root DIR] [--only K]   every music and sound file exists and is audio; WAV music
                                      lasts long enough and is not silent (K: music or sfx)
  play MAP LOG... [--only K]          bot logs (JSONL from the playtest harness) prove it is
                                      heard: every state was visited, each non-silent state
                                      started its music within a few seconds and never went
                                      quiet for long, and every event played its sound

Bot log events the harness writes (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "state", "state": "title"}
  {"run": "r1", "t": 0.4, "event": "audio", "kind": "music", "file": "mus_title.ogg",
   "playing": true}
  {"run": "r1", "t": 3.1, "event": "audio", "kind": "sfx", "file": "sfx_jump.wav",
   "trigger": "jump"}
Files compare by name without folder or extension, so an engine's imported path matches.
A state may list the menu screens it plays under ("screens": ["main_menu"]): release-checklist's
delivery gate needs a state with music for every title, main menu, pause (or a reasoned
silence), game over and results screen of docs/menu-flow.json.

A pause or results screen over a level usually leaves the level's music playing, lower or muffled:
give such a state `"music": "keep"`. It passes while any music goes on; title, play and ending
states name their own file.

A person may ask for a game with no music or no sound effects. `plan` reads that from the
project (--root): .forjia/brief.json with `content.music` or `content.sfx` false and a `settled`
entry that quotes the person, or, with no brief, game.yaml with `music: false` or `sfx: false`
and their words in `left_out_asked`. Then every state is silent with a reason, or `events` is
empty. Without the person's words, music and sound are required.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import array
import json
import re
import sys
import traceback
import wave
from pathlib import Path, PurePosixPath

KINDS = ("title", "play", "menu", "cutscene", "ending", "other")
REQUIRED_KINDS = ("title", "play", "ending")
NEVER_SILENT = ("title", "play")
MAX_SILENT_SHARE = 0.25  # silent on purpose: one state, or a quarter of them; common practice
MIN_MUSIC_S = 8.0  # a music file shorter than this is a jingle, not a cue; common practice
SILENT_PEAK = 0.01  # a WAV whose peak stays under this share of full scale is silence
START_WITHIN_S = 3.0  # music must start this soon after a state begins; common practice
GAP_S = 3.0  # music stopped this long inside a non-silent state is a gap; common practice
SOUND_PARTS = ("music", "sfx")
KEEP = "keep"  # as `music`: the music of the state before goes on
PERSON_SAID = ("said", "asked")  # leaving sound out is never inferred or delegated
AUDIO_MAGIC = {b"RIFF": "wav", b"OggS": "ogg", b"fLaC": "flac", b"ID3": "mp3"}
INSTRUMENTS_RE = re.compile(r"^\s*(?:[-*]\s+)?\**instruments\**\s*:\s*(.+)$", re.IGNORECASE)


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"{what} not found: {path}") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"{what} is not valid JSON: {path}: {exc}") from exc


def left_out(root: Path) -> frozenset[str]:
    """"music" and "sfx" when the person asked, in quoted words, for a game without them."""
    brief = root / ".forjia/brief.json"
    if brief.is_file():
        data = read_json(brief, "brief")
        data = data if isinstance(data, dict) else {}
        content, settled = (data.get(k) if isinstance(data.get(k), dict) else {}
                            for k in ("content", "settled"))
        found = set()
        for part in SOUND_PARTS:
            source = settled.get(part) if isinstance(settled.get(part), dict) else {}
            words = source.get("words")
            if content.get(part) is False and source.get("from") in PERSON_SAID \
                    and isinstance(words, str) and words.strip():
                found.add(part)
        return frozenset(found)
    game = root / "game.yaml"
    lines = game.read_text(encoding="utf-8", errors="replace") if game.is_file() else ""
    if not re.search(r"^\s+left_out_asked\s*:\s*['\"]?\w", lines, re.MULTILINE):
        return frozenset()
    return frozenset(p for p in SOUND_PARTS
                     if re.search(rf"^\s+{p}\s*:\s*false\s*(?:#.*)?$", lines, re.MULTILINE))


def stem(path: str) -> str:
    return PurePosixPath(str(path).replace("\\", "/")).stem.casefold()


def load_map(path: Path) -> dict:
    data = read_json(path, "audio map")
    if not isinstance(data, dict) or not isinstance(data.get("states"), list) \
            or not isinstance(data.get("events"), list):
        raise InputError("the audio map needs a 'states' list and an 'events' list")
    for index, entry in enumerate(data["states"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("state"), str):
            raise InputError(f"states[{index}] needs a 'state' name")
    for index, entry in enumerate(data["events"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("event"), str):
            raise InputError(f"events[{index}] needs an 'event' name")
    return data


def bible_instruments(path: Path) -> set[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"cannot read the style bible {path}: {exc}") from exc
    for line in lines:
        match = INSTRUMENTS_RE.match(line)
        if match:
            return {i.strip().strip("`*").casefold() for i in match.group(1).split(",")
                    if i.strip()}
    raise InputError(f"{path} has no 'Instruments:' line in its Music section")


def level_ids(path: Path) -> list[str]:
    data = read_json(path, "level progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list):
        raise InputError(f"{path} needs a 'levels' list")
    return [str(level.get("id")) for level in levels if isinstance(level, dict) and level.get("id")]


def plan_problems(data: dict, instruments: set[str] | None, levels: list[str],
                  without: frozenset[str] = frozenset()) -> list[str]:
    problems: list[str] = []
    states = data["states"]
    names = [s["state"] for s in states]
    for name in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"state {name}: listed twice")
    for entry in states:
        label, kind = f"state {entry['state']}", entry.get("kind")
        if kind not in KINDS:
            problems.append(f"{label}: kind must be one of {', '.join(KINDS)}")
        music, silence = entry.get("music"), entry.get("silence")
        if bool(music) == bool(silence):
            problems.append(f"{label}: give either 'music' (a file) or 'silence' (the reason), "
                            "not both and not neither")
        if music == KEEP and kind in (*NEVER_SILENT, "ending"):
            problems.append(f"{label}: a {kind} state names its own music, not '{KEEP}'")
        if music and "music" in without:
            problems.append(f"{label}: the person asked for no music; give 'silence' instead")
        if silence and kind in NEVER_SILENT and "music" not in without:
            problems.append(f"{label}: a {kind} state always has music")
        if music and instruments is not None:
            used = entry.get("instruments")
            if not isinstance(used, list) or not used:
                problems.append(f"{label}: list the 'instruments' the cue uses")
            else:
                strange = [i for i in used if str(i).strip().casefold() not in instruments]
                if strange:
                    problems.append(f"{label}: {', '.join(map(str, strange))} not in the style "
                                    "bible's instruments; the music would not sound like one game")
    kinds = {s.get("kind") for s in states}
    for kind in REQUIRED_KINDS:
        if kind not in kinds:
            problems.append(f"no {kind} state: the game has a title, play and an ending, and "
                            "each needs its music or a reasoned silence")
    silent = sum(bool(s.get("silence")) for s in states)
    if "music" not in without and silent > max(1, int(len(states) * MAX_SILENT_SHARE)):
        problems.append(f"{silent} of {len(states)} states are silent; at most one, or "
                        f"{int(MAX_SILENT_SHARE * 100)}% of the states, may be")
    for level in levels:
        if level not in names:
            problems.append(f"level {level} has no state in the audio map")
    if "sfx" in without:
        return problems + ["the person asked for no sound effects: leave 'events' empty"
                           for _ in data["events"][:1]]
    if not data["events"]:
        problems.append("no events: every player action, hit and UI event needs a sound")
    for entry in data["events"]:
        if not entry.get("sound"):
            problems.append(f"event {entry['event']}: needs a 'sound' file")
    return problems


def wav_facts(path: Path) -> tuple[float, float]:
    with wave.open(str(path), "rb") as audio:
        frames, rate, width = audio.getnframes(), audio.getframerate(), audio.getsampwidth()
        raw = audio.readframes(frames)
    if width != 2:
        return frames / rate, 1.0  # only 16-bit is scanned for silence
    samples = array.array("h", raw)
    if sys.byteorder == "big":
        samples.byteswap()
    return frames / rate, max((abs(v) for v in samples), default=0) / 32768


def file_problems(data: dict, root: Path, only: str | None) -> list[str]:
    problems: list[str] = []
    wanted = []
    if only in (None, "music"):
        wanted += [("music", s["state"], s["music"]) for s in data["states"]
                   if s.get("music") not in (None, "", KEEP)]
    if only in (None, "sfx"):
        wanted += [("sfx", e["event"], e["sound"]) for e in data["events"] if e.get("sound")]
    for kind, owner, name in wanted:
        path = root / name
        label = f"{kind} for {owner} ({name})"
        if not path.is_file() or path.stat().st_size == 0:
            problems.append(f"{label}: file missing or empty")
            continue
        with path.open("rb") as handle:
            head = handle.read(4)
        fmt = next((f for magic, f in AUDIO_MAGIC.items() if head.startswith(magic)), None)
        if fmt is None and head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
            fmt = "mp3"
        if fmt is None:
            problems.append(f"{label}: not a WAV, OGG, FLAC or MP3 file")
            continue
        if fmt == "wav":
            try:
                seconds, peak = wav_facts(path)
            except (wave.Error, EOFError) as exc:
                problems.append(f"{label}: unreadable WAV: {exc}")
                continue
            if peak < SILENT_PEAK:
                problems.append(f"{label}: the file is silent")
            if kind == "music" and seconds < MIN_MUSIC_S:
                problems.append(f"{label}: {seconds:.1f} s is too short for a music cue "
                                f"(at least {MIN_MUSIC_S:.0f} s)")
    return problems


def read_logs(paths: list[Path]) -> dict[str, list[dict]]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            files.append(path)
        else:
            raise InputError(f"bot log not found: {path}")
    if not files:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = {}
    for file in files:
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except ValueError as exc:
                raise InputError(f"{file}:{number}: not JSON: {exc}") from exc
            if isinstance(event, dict) and isinstance(event.get("t"), (int, float)):
                runs.setdefault(f"{file}:{event.get('run', '')}", []).append(event)
    return runs


def one_run(name: str, events: list[dict], by_state: dict[str, dict],
            only: str | None) -> tuple[list[str], set[str], set[str]]:
    """Problems, states visited and sounds heard in one bot run."""
    problems: list[str] = []
    visited: set[str] = set()
    fired: set[str] = set()
    now = {"state": None, "entered": 0.0, "playing": None, "quiet": None, "started": False}

    def cue() -> str | None:
        return None if only == "sfx" else by_state.get(now["state"], {}).get("music")

    def close(at: float) -> None:
        if not cue():
            return
        if not now["started"] and at - now["entered"] > START_WITHIN_S:
            problems.append(f"{name}: state {now['state']} had no music for "
                            f"{at - now['entered']:.1f} s after it began")
        elif now["started"] and now["quiet"] is not None and at - now["quiet"] > GAP_S:
            problems.append(f"{name}: music stopped in state {now['state']} for "
                            f"{at - now['quiet']:.1f} s")

    for event in sorted(events, key=lambda e: e["t"]):
        kind, t = event.get("event"), float(event["t"])
        if kind == "state":
            close(t)
            now["state"], now["entered"] = str(event.get("state")), t
            visited.add(now["state"])
            now["started"] = bool(cue() and now["playing"] and
                                  (cue() == KEEP or stem(now["playing"]) == stem(cue())))
            now["quiet"] = None if now["started"] else t
        elif kind == "audio" and event.get("kind") == "music":
            if not event.get("playing", True):
                if now["playing"] or now["quiet"] is None:  # told twice, it stopped once
                    now["quiet"] = t
                now["playing"] = None
                continue
            now["playing"] = str(event.get("file", ""))
            if not cue():
                continue
            if cue() != KEEP and stem(now["playing"]) != stem(cue()):
                problems.append(f"{name}: state {now['state']} played {now['playing']}, "
                                f"the map says {cue()}")
                continue
            close(t)
            now["started"], now["quiet"] = True, None
        elif kind == "audio" and event.get("kind") == "sfx":
            fired.add(stem(event.get("file", "")))
    if events:
        close(max(float(e["t"]) for e in events))
    return problems, visited, fired


def play_problems(data: dict, runs: dict[str, list[dict]], only: str | None) -> list[str]:
    by_state = {s["state"]: s for s in data["states"]}
    visited: set[str] = set()
    fired: set[str] = set()
    problems: list[str] = []
    for name, events in runs.items():
        found, seen, heard = one_run(name, events, by_state, only)
        problems += found
        visited |= seen
        fired |= heard
    if only != "sfx":
        problems += [f"state {name} was never visited by the bots; play the whole game "
                     "(title to ending) in the logs" for name in by_state if name not in visited]
    if only != "music":
        problems += [f"event {e['event']}: its sound {e['sound']} never played"
                     for e in data["events"] if e.get("sound") and stem(e["sound"]) not in fired]
    return problems


def emit(args, ok: bool, summary: str, data: dict) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for problem in data.get("problems", []):
            print(f"  - {problem}")
    return 0 if ok else 1


def run(args) -> int:
    data = load_map(Path(args.map))
    if args.command == "plan":
        instruments = bible_instruments(Path(args.bible)) if args.bible else None
        levels = level_ids(Path(args.levels)) if args.levels else []
        problems = plan_problems(data, instruments, levels, left_out(Path(args.root)))
        what = f"{len(data['states'])} state(s), {len(data['events'])} event(s)"
    elif args.command == "files":
        problems = file_problems(data, Path(args.root), args.only)
        what = "every file present and audible" if not problems else "file problems"
    else:
        runs = read_logs([Path(p) for p in args.logs])
        problems = play_problems(data, runs, args.only)
        what = f"{len(runs)} bot run(s)"
    summary = f"{what}: " + ("pass" if not problems else f"{len(problems)} problem(s)")
    return emit(args, not problems, summary, {"problems": problems})


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = root.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="check the audio map is complete")
    plan.add_argument("map")
    plan.add_argument("--bible", help="docs/style-bible.md: instruments must be on its list")
    plan.add_argument("--levels", help="docs/levels/progression.json: every level has a state")
    plan.add_argument("--root", default=".", help="project folder: its brief or game.yaml says "
                      "whether the person asked for no music or no sound effects")
    files = sub.add_parser("files", help="check every mapped file exists and is audio")
    files.add_argument("map")
    files.add_argument("--root", default=".", help="folder the map's paths are relative to")
    files.add_argument("--only", choices=("music", "sfx"))
    play = sub.add_parser("play", help="check bot logs prove the audio is heard")
    play.add_argument("map")
    play.add_argument("logs", nargs="+")
    play.add_argument("--only", choices=("music", "sfx"))
    for cmd in (plan, files, play):
        cmd.add_argument("--json", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except InputError as exc:
        if args.json:
            print(json.dumps({"ok": False, "summary": f"bad input: {exc}", "data": {},
                              "warnings": [], "next": None}))
        else:
            print(f"bad input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
