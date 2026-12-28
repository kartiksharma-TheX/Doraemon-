#!/usr/bin/env python3
"""Review game writing: measure the line tables, check the reviewer's scores, check play logs.

Subcommands (each prints one JSON object with --json):
  prepare TABLE... [--out F]   measure dialogue line tables (dialogue-writing format: id,
                               speaker, text[, context, kind, duration_s]) and game-text tables
                               (game-text format: id, kind, text[, context]); write review.json
                               with the measures, the flags, the score caps they imply and an
                               empty score per rubric dimension. Scores already written for the
                               same dimensions are kept.
  verdict REVIEW [--floor N]   the reviewer's review.json is complete and honest: every
                               dimension scored 0-4 (or "n/a" with a reason, at most 3), every
                               score has evidence, every score under 4 names its gap, no score
                               above the cap a measure set, and none below the floor
  play LOG... [options]        bot logs (JSONL from the playtest harness) show the writing
                               works in play: no line repeated inside the repeat window, no
                               stretch without player control longer than the limit, an active
                               objective whenever the player has control, objective text short

Bot log events read by play (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "run_start"}
  {"run": "r1", "t": 2.0, "event": "line", "id": "bark.guard.alert.01", "speaker": "guard"}
  {"run": "r1", "t": 5.0, "event": "control", "player": false}
  {"run": "r1", "t": 9.0, "event": "objective", "id": "find_guide",
   "state": "active", "text": "Find the guide"}
  {"run": "r1", "t": 80.0, "event": "objective", "id": "find_guide", "state": "done"}
  {"run": "r1", "t": 95.0, "event": "run_end", "result": "win"}

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DIMENSIONS = ("voice", "subtext", "exposition", "brevity", "flow", "barks", "choices",
              "ludonarrative", "environment", "systems_text", "tone")
MAX_NA = 3
FLOOR = 2  # 2 is "competent"; below it the writing reads as a prototype (rubric scale)
CAP = 2  # a dimension with a measured flag scores at most "competent" until it is fixed
LONG_LINE_WORDS = 25  # a spoken line longer than this is a speech; common practice
LONG_SHARE = 0.10  # more than this share of long lines caps brevity; common practice
EXPOSITION_SHARE = 0.02  # common practice
ON_THE_NOSE_SHARE = 0.05  # common practice
MONOLOGUE_RUN = 4  # this many lines in a row by one speaker is a wall of text; common practice
MIN_BARK_VARIANTS = 3  # dialogue-writing default (common practice)
VOICE_MIN_LINES = 5  # a speaker needs this many lines to be measured
VOICE_SPREAD = 0.15  # mean words per line of speakers within 15% of each other; common practice
CHOICE_RATIO = 2.0  # longest choice more than twice the shortest reads as the "right" one
REPEAT_WINDOW_S = 60.0  # the same line twice inside a minute is noticed; common practice
MAX_NO_CONTROL_S = 120.0  # common practice; long cutscenes are split by a playable beat
MAX_NO_CONTROL_SHARE = 0.25  # common practice: story scenes take at most a quarter of play
MAX_NO_OBJECTIVE_S = 60.0  # common practice: a player in control always knows what to do next
MAX_OBJECTIVE_CHARS = 80  # same limit as quest-design: one HUD line; common practice
MAX_BYTES = 50_000_000

EXPOSITION_RE = re.compile(
    r"\bas you (?:know|remember|recall|may know|are aware)\b|\bas we both know\b|"
    r"\bremember when we\b|\byou know (?:that )?(?:our|my|your) (?:father|mother|brother|"
    r"sister|king|queen)\b|\blet me explain\b|\bas i (?:said|told you)\b", re.IGNORECASE)
ON_THE_NOSE_RE = re.compile(
    r"\bi (?:feel|am feeling|am so|am really|am very) (?:so |really |very )?(?:sad|angry|happy|"
    r"afraid|scared|lonely|guilty|jealous|hurt|betrayed|furious|nervous)\b|"
    r"\bi(?:'m| am) (?:sad|angry|happy|afraid|scared|lonely|guilty|jealous|hurt|betrayed|"
    r"furious|nervous)\b|\bthis makes me feel\b", re.IGNORECASE)
WORD_RE = re.compile(r"[\w']+")


class InputError(Exception):
    pass


def read_table(path: Path) -> list[dict]:
    if not path.is_file():
        raise InputError(f"file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 50 MB")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = set(reader.fieldnames or [])
            if not {"id", "text"} <= fields:
                raise InputError(f"{path}: needs at least the columns id and text")
            rows = []
            for row in reader:
                row = {k: (v or "").strip() for k, v in row.items()
                       if isinstance(k, str) and isinstance(v, str | None)}
                row.setdefault("id", "")
                row.setdefault("text", "")
                rows.append(row)
            return rows
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not UTF-8 text") from exc


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def bark_set(row: dict) -> str | None:
    """bark.<who>.<situation>.<n> or kind=bark; the set is everything before the last part."""
    line_id = row.get("id", "")
    if row.get("kind", "").lower() == "bark" or line_id.startswith("bark."):
        return line_id.rsplit(".", 1)[0] if "." in line_id else line_id
    return None


def measure(rows: list[dict]) -> tuple[dict, dict[str, list[str]]]:
    spoken = [r for r in rows if r.get("speaker")]
    flags: dict[str, list[str]] = defaultdict(list)
    long_lines = [r["id"] for r in spoken if len(words(r["text"])) > LONG_LINE_WORDS]
    exposition = [r["id"] for r in spoken if EXPOSITION_RE.search(r["text"])]
    on_the_nose = [r["id"] for r in spoken if ON_THE_NOSE_RE.search(r["text"])]
    count = max(len(spoken), 1)
    if spoken and len(long_lines) / count > LONG_SHARE:
        flags["brevity"].append(f"{len(long_lines)} of {len(spoken)} spoken lines have more "
                                f"than {LONG_LINE_WORDS} words: {', '.join(long_lines[:5])}")
    if spoken and len(exposition) / count > EXPOSITION_SHARE:
        flags["exposition"].append(f"'as you know' exposition in: {', '.join(exposition[:5])}")
    if spoken and len(on_the_nose) / count > ON_THE_NOSE_SHARE:
        flags["subtext"].append(f"feelings stated outright in: {', '.join(on_the_nose[:5])}")

    walls, run_speaker, run_ids = [], None, []
    for row in [*spoken, {"speaker": None, "id": ""}]:
        if row["speaker"] == run_speaker and bark_set(row) is None:
            run_ids.append(row["id"])
            continue
        if len(run_ids) >= MONOLOGUE_RUN:
            walls.append(f"{run_ids[0]}..{run_ids[-1]} ({len(run_ids)} lines by {run_speaker})")
        run_speaker, run_ids = row["speaker"], [row["id"]]
    if walls:
        flags["flow"].append("walls of text: " + "; ".join(walls[:5]))

    sets = Counter(s for s in (bark_set(r) for r in rows) if s)
    thin = sorted(s for s, n in sets.items() if n < MIN_BARK_VARIANTS)
    if thin:
        flags["barks"].append(f"bark sets with fewer than {MIN_BARK_VARIANTS} variants: "
                              + ", ".join(thin[:8]))
    texts = Counter(" ".join(words(r["text"].lower())) for r in rows if bark_set(r))
    repeated = [t for t, n in texts.items() if n > 1 and t]
    if repeated:
        flags["barks"].append(f"{len(repeated)} bark text(s) used under more than one id")

    per_speaker: dict[str, list[int]] = defaultdict(list)
    for row in spoken:
        if row["speaker"].lower() != "player" and bark_set(row) is None:
            per_speaker[row["speaker"]].append(len(words(row["text"])))
    means = {s: statistics.mean(v) for s, v in per_speaker.items() if len(v) >= VOICE_MIN_LINES}
    spread = None
    if len(means) >= 2:
        values = list(means.values())
        spread = (max(values) - min(values)) / max(statistics.mean(values), 1)
        if spread < VOICE_SPREAD:
            flags["voice"].append(f"speakers {', '.join(sorted(means))} use the same sentence "
                                  f"length (spread {spread:.2f} < {VOICE_SPREAD})")

    choices: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        if row.get("kind", "").lower() == "choice" and "." in row["id"]:
            choices[row["id"].rsplit(".", 1)[0]].append(len(row["text"]))
    lopsided = [g for g, lengths in choices.items()
                if len(lengths) > 1 and max(lengths) > CHOICE_RATIO * max(min(lengths), 1)]
    if lopsided:
        flags["choices"].append("choice options of very different length (the long one reads "
                                "as the right one): " + ", ".join(sorted(lopsided)[:5]))

    measures = {"lines": len(rows), "spoken_lines": len(spoken),
                "speakers": len({r["speaker"] for r in spoken}),
                "long_line_share": round(len(long_lines) / count, 3) if spoken else 0.0,
                "exposition_lines": len(exposition), "on_the_nose_lines": len(on_the_nose),
                "walls_of_text": len(walls), "bark_sets": len(sets),
                "thin_bark_sets": len(thin),
                "voice_spread": None if spread is None else round(spread, 3),
                "mean_words_per_speaker": {s: round(m, 1) for s, m in sorted(means.items())},
                "choice_groups": len(choices)}
    return measures, dict(flags)


def prepare(args) -> tuple[bool, str, dict, list[str]]:
    rows: list[dict] = []
    for name in args.tables:
        rows += read_table(Path(name))
    measures, flags = measure(rows)
    out = Path(args.out)
    old_scores = {}
    if out.is_file():
        try:
            old_scores = json.loads(out.read_text(encoding="utf-8")).get("scores", {})
        except (json.JSONDecodeError, AttributeError):
            old_scores = {}
    blank = {"score": None, "evidence": "", "gap": ""}
    scores = {d: old_scores.get(d, dict(blank)) if isinstance(old_scores.get(d), dict)
              else dict(blank) for d in DIMENSIONS}
    review = {"tables": [str(t) for t in args.tables], "measures": measures, "flags": flags,
              "caps": {d: CAP for d in flags}, "scores": scores}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    warnings = [f"{d}: {msg}" for d, msgs in flags.items() for msg in msgs]
    return True, f"measured {measures['lines']} line(s); {len(flags)} dimension(s) capped; " \
                 f"wrote {out}", {"review": str(out), "measures": measures, "flags": flags}, \
        warnings


def verdict(args) -> tuple[bool, str, dict, list[str]]:
    path = Path(args.review)
    if not path.is_file():
        raise InputError(f"file not found: {path}")
    try:
        review = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InputError(f"{path}: not JSON ({exc})") from exc
    scores = review.get("scores") if isinstance(review, dict) else None
    if not isinstance(scores, dict):
        raise InputError(f"{path}: no scores object; run prepare first")
    # Caps come from the measured flags, never from a value the reviewer could edit.
    flags = review.get("flags") if isinstance(review.get("flags"), dict) else {}
    caps = {dim: CAP for dim in flags if dim in DIMENSIONS}
    problems, gaps, total, reached, not_applicable = [], [], 0, 0, 0
    for dim in DIMENSIONS:
        entry = scores.get(dim)
        if not isinstance(entry, dict):
            problems.append(f"{dim}: not scored")
            continue
        score, evidence, gap = entry.get("score"), str(entry.get("evidence") or "").strip(), \
            str(entry.get("gap") or "").strip()
        if score == "n/a":
            not_applicable += 1
            if not evidence:
                problems.append(f"{dim}: n/a needs the reason in evidence")
            continue
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            problems.append(f"{dim}: score must be 0-4 or \"n/a\", got {score!r}")
            continue
        if not evidence:
            problems.append(f"{dim}: score {score} has no evidence (quote a line id or a file)")
        if score < 4 and not gap:
            problems.append(f"{dim}: score {score} must name what is missing in gap")
        if dim in caps and score > caps[dim]:
            problems.append(f"{dim}: score {score} is above the cap {caps[dim]} set by a "
                            f"measured flag; fix the flag or lower the score")
        if score < args.floor:
            problems.append(f"{dim}: score {score} is under the floor {args.floor}: "
                            f"{gap or 'rewrite this dimension'}")
        total += 4
        reached += score
        gaps.append((score, dim, gap))
    if not_applicable > MAX_NA:
        problems.append(f"{not_applicable} dimensions are n/a; at most {MAX_NA}")
    percent = round(100 * reached / total) if total else 0
    widest = [{"dimension": d, "score": s, "gap": g} for s, d, g in sorted(gaps)[:3] if s < 4]
    ok = not problems
    summary = (f"writing reaches {percent}% of the target" if ok
               else f"{len(problems)} problem(s) in the narrative review")
    return ok, summary, {"percent": percent, "widest_gaps": widest, "problems": problems}, []


def read_events(paths: list[str]) -> dict[str, list[dict]]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            found.append(path)
        else:
            raise InputError(f"not found: {path}")
    if not found:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = defaultdict(list)
    for path in found:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 50 MB")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{number}: not JSON ({exc})") from exc
            t = event.get("t") if isinstance(event, dict) else None
            if isinstance(t, bool) or not isinstance(t, int | float):
                raise InputError(f"{path}:{number}: event needs a numeric t")
            runs[f"{path}:{event.get('run', '?')}"].append(event)
    for events in runs.values():
        events.sort(key=lambda e: e["t"])
    return runs


def play_run(name: str, events: list[dict], args) -> tuple[list[str], dict]:
    problems = []
    last_heard: dict[str, float] = {}
    repeats = 0
    for event in events:
        if event.get("event") != "line" or not event.get("id"):
            continue
        line_id, t = str(event["id"]), float(event["t"])
        if line_id in last_heard and t - last_heard[line_id] < args.repeat_window:
            repeats += 1
            if repeats <= 5:
                problems.append(f"{name}: line {line_id} repeated after "
                                f"{t - last_heard[line_id]:.0f}s (window "
                                f"{args.repeat_window:g}s)")
        last_heard[line_id] = t
    start, end = float(events[0]["t"]), float(events[-1]["t"])
    control, since, longest, without = True, start, 0.0, 0.0
    active: set[str] = set()
    idle_since: float | None = start  # in control with no active objective since this time
    longest_idle = 0.0
    for event in events:
        t, kind = float(event["t"]), event.get("event")
        if kind == "control":
            player = bool(event.get("player"))
            if not control and player:
                without += t - since
                longest = max(longest, t - since)
            if control and not player:
                since = t
            control = player
        elif kind == "objective":
            objective = str(event.get("id"))
            text = str(event.get("text") or "")
            if event.get("state") == "active":
                active.add(objective)
                if not text:
                    problems.append(f"{name}: objective {objective} shown with no text")
                elif len(text) > args.max_objective_chars:
                    problems.append(f"{name}: objective {objective} text has {len(text)} "
                                    f"characters (max {args.max_objective_chars})")
            elif event.get("state") in ("done", "failed", "removed"):
                active.discard(objective)
        idle = control and not active
        if idle and idle_since is None:
            idle_since = t
        elif not idle and idle_since is not None:
            longest_idle = max(longest_idle, t - idle_since)
            idle_since = None
    if not control:
        without += end - since
        longest = max(longest, end - since)
    if idle_since is not None:
        longest_idle = max(longest_idle, end - idle_since)
    duration = max(end - start, 1e-9)
    if longest > args.max_no_control:
        problems.append(f"{name}: {longest:.0f}s without player control (max "
                        f"{args.max_no_control:g}s); split the scene with a playable beat")
    if without / duration > args.max_no_control_share:
        problems.append(f"{name}: {100 * without / duration:.0f}% of the run without control "
                        f"(max {100 * args.max_no_control_share:.0f}%)")
    if longest_idle > args.max_no_objective:
        problems.append(f"{name}: {longest_idle:.0f}s in control with no active objective (max "
                        f"{args.max_no_objective:g}s)")
    lines = sum(1 for e in events if e.get("event") == "line")
    return problems, {"lines_heard": lines, "repeats": repeats,
                      "longest_no_control_s": round(longest, 1),
                      "no_control_share": round(without / duration, 3),
                      "longest_no_objective_s": round(longest_idle, 1)}


def play(args) -> tuple[bool, str, dict, list[str]]:
    runs = read_events(args.logs)
    problems, per_run = [], {}
    for name, events in sorted(runs.items()):
        run_problems, stats = play_run(name, events, args)
        problems += run_problems
        per_run[name] = stats
    if not any(s["lines_heard"] for s in per_run.values()):
        problems.append("no line events in the logs; the harness must log every line it plays "
                        "(playthrough-bot bridge)")
    ok = not problems
    summary = (f"{len(runs)} run(s): no repeated lines, control and objectives within limits"
               if ok else f"{len(problems)} problem(s) in play")
    return ok, summary, {"runs": per_run, "problems": problems}, []


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Measure game writing, check the narrative reviewer's scores, check play "
                    "logs.", epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare", help="measure line tables and write review.json")
    p.add_argument("tables", nargs="+", help="CSV line tables (dialogue or game text)")
    p.add_argument("--out", default=".forjia/narrative/review.json")
    p.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    v = sub.add_parser("verdict", help="check the reviewer's scores")
    v.add_argument("review")
    v.add_argument("--floor", type=int, default=FLOOR,
                   help=f"lowest score accepted on any dimension (default {FLOOR})")
    v.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    g = sub.add_parser("play", help="check bot logs for repeats, control and objectives")
    g.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    g.add_argument("--repeat-window", type=float, default=REPEAT_WINDOW_S)
    g.add_argument("--max-no-control", type=float, default=MAX_NO_CONTROL_S)
    g.add_argument("--max-no-control-share", type=float, default=MAX_NO_CONTROL_SHARE)
    g.add_argument("--max-no-objective", type=float, default=MAX_NO_OBJECTIVE_S)
    g.add_argument("--max-objective-chars", type=int, default=MAX_OBJECTIVE_CHARS)
    g.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    handler = {"prepare": prepare, "verdict": verdict, "play": play}[args.command]
    try:
        ok, summary, data, warnings = handler(args)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    return emit(args.json, ok, summary, data, warnings, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
