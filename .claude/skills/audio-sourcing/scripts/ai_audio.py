#!/usr/bin/env python3
"""Make realistic effects, produced music or speech with open AI models on this computer.

  python ai_audio.py models                                 models, licences, what is installed
  python ai_audio.py setup ace-step [--dry-run]             download one into its own folder
  python ai_audio.py sfx --prompt "heavy steel door sliding shut in a concrete garage" \
      --seconds 3 --name sfx_door_garage --variations 3 --out audio/source/doors
  python ai_audio.py sfx --prompt "neon street at night, distant traffic, light rain" \
      --seconds 30 --loop --name amb_street --out audio/source/ambience
  python ai_audio.py music --prompt "dark synthwave, analog bass, slow drums" --bpm 90 --bars 16 \
      --key "D minor" --name mus_district --out music/render
  python ai_audio.py voice docs/vo-lines.csv --voices docs/tts-voices.json --out audio/vo/es
  python ai_audio.py disclosure audio music                 what the store page must declare

Only with the person's yes (`allowed.ai_audio` in the brief; audio_route.py says when it is worth
asking). Each model runs in its own environment, made by uv under FORJIA_MODELS (default
~/.forjia/models), so nothing is added to the game or to ForjIA.

Results are 48 kHz 16-bit WAV with silence cut at the start. --loop (effects) and music fold the
end into the start; music is asked for two bars longer than needed, the first bar is dropped, and
the loop is cut at whole bars of --bpm. The model decides the real tempo: check every cue with
loop_check.py and by ear, and compose cues whose layers must line up (midi_song.py) instead.
Beside each file, FILE.ai.json keeps the model, version, licence, prompt and seed.

tts-voices.json maps speakers to {"preset": "ef_dora"} (Kokoro; "speed" optional) or {"describe":
"old sailor, hoarse, slow", "language": "Spanish"} (Qwen3-TTS). Describe a voice, never a real
person. Lines with `voice` = `tts` in the list are made.

--dry-run shows the commands and runs nothing. Prints one JSON object. Exit codes: 0 ok, 1 the
model failed, 2 bad input, 3 uv, git, ffmpeg or the model is missing. Python 3.10+, standard
library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
import wave
from array import array
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MODELS = Path(__file__).resolve().parents[1] / "assets" / "ai-models.json"
WORKER = Path(__file__).with_name("ai_voice_worker.py")
RATE = 48000
PEAK_DBFS = -1.0
LOOP_OVERLAP_S = 1.0
TIMEOUT_S = 3600  # the first run downloads the weights
NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*")
DEFAULTS = {"sfx": "stable-audio-sfx", "music": "ace-step", "voice": "kokoro"}


class Stop(Exception):
    def __init__(self, message: str, code: int = 2) -> None:
        super().__init__(message)
        self.code = code


def models() -> dict:
    data = json.loads(MODELS.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if k != "_about"}


def home() -> Path:
    return Path(os.environ.get("FORJIA_MODELS") or Path.home() / ".forjia" / "models")


def folder(model: dict) -> Path:
    return home() / Path(model["repository"]).stem


def installed(model: dict) -> bool | None:
    """True or False for a repository; None for packages, which uv fetches at the first run."""
    return folder(model).joinpath("pyproject.toml").is_file() if "repository" in model else None


def run(command: list[str], cwd: Path | None = None) -> None:
    try:
        result = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT_S,
                                check=False)
    except subprocess.TimeoutExpired as exc:
        raise Stop(f"{command[0]} took over {TIMEOUT_S // 60} minutes", 1) from exc
    if result.returncode:
        text = (result.stderr or "") + (result.stdout or "")
        if re.search(r"gated repo|GatedRepoError|401 Client Error|403 Client Error", text):
            raise Stop("Hugging Face refused the download: the person must accept the model's "
                       "terms on its page with a free account and set HF_TOKEN", 3)
        raise Stop(f"{Path(command[0]).name} failed: {text.strip()[-600:]}", 1)


def tools(*names: str) -> None:
    missing = [n for n in names if not shutil.which(n)]
    if missing:
        raise Stop(f"needs {', '.join(missing)} on PATH (tool-setup installs them)", 3)


def model_for(part: str, chosen: str | None) -> tuple[str, dict]:
    name = chosen or DEFAULTS[part]
    model = models().get(name)
    if not model or model["part"] != part:
        fit = ", ".join(k for k, v in models().items() if v["part"] == part)
        raise Stop(f"--model for {part} must be one of {fit}")
    return name, model


def to_pcm(source: Path) -> list[list[float]]:
    """Any audio file as 48 kHz channels."""
    with tempfile.TemporaryDirectory() as temp:
        plain = Path(temp) / "plain.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-ar", str(RATE), "-c:a",
             "pcm_s16le", str(plain)])
        with wave.open(str(plain), "rb") as clip:
            count, values = clip.getnchannels(), array("h", clip.readframes(clip.getnframes()))
    if sys.byteorder == "big":
        values.byteswap()
    return [[v / 32768 for v in values[side::count]] for side in range(count)]


def fold(channels: list[list[float]], start: int, length: int, overlap: int) -> list[list[float]]:
    """`length` samples from `start`, with what follows them blended into their beginning."""
    if min(map(len, channels)) < start + length + overlap:
        raise Stop("the model returned less audio than asked; ask for a shorter loop", 1)
    out = []
    for signal in channels:
        body = signal[start:start + length]
        for i in range(overlap):
            t = i / overlap * math.pi / 2
            body[i] = body[i] * math.sin(t) + signal[start + length + i] * math.cos(t)
        out.append(body)
    return out


def trimmed(channels: list[list[float]]) -> list[list[float]]:
    peak = max((max(map(abs, c), default=0.0) for c in channels), default=0.0)
    if peak < 0.001:
        raise Stop("the model returned silence; change the prompt or the seed", 1)
    loud = [i for i, frame in enumerate(zip(*channels)) if max(map(abs, frame)) > peak * 0.001]
    return [c[loud[0]:loud[-1] + 1] for c in channels]


def save(channels: list[list[float]], path: Path, mono: bool) -> float:
    if mono and len(channels) > 1:
        channels = [[sum(frame) / len(frame) for frame in zip(*channels)]]
    peak = max((max(map(abs, c), default=0.0) for c in channels), default=0.0) or 1.0
    scale = 10 ** (PEAK_DBFS / 20) / peak * 32767
    pcm = array("h", [int(v * scale) for frame in zip(*channels) for v in frame])
    if sys.byteorder == "big":
        pcm.byteswap()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(len(channels))
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())
    return round(len(channels[0]) / RATE, 3)


def record(path: Path, name: str, model: dict, details: dict) -> None:
    version = ", ".join(model.get("packages", [])) or "unknown"
    if "repository" in model:
        found = subprocess.run(["git", "-C", str(folder(model)), "rev-parse", "HEAD"],
                               capture_output=True, text=True, check=False)
        version = found.stdout.strip() or version
    note = {"ai_generated": True, "model": name, "label": model["label"],
            "weights": model["model"], "version": version, "licence": model["licence"],
            "licence_url": model["licence_url"], **details}
    Path(f"{path}.ai.json").write_text(json.dumps(note, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")


def need_model(name: str, model: dict) -> None:
    if installed(model) is False:
        raise Stop(f"{model['label']} is not installed: run `ai_audio.py setup {name}`", 3)


def stable_audio(model: dict, prompt: str, seconds: float, seed: int, out: Path) -> list[str]:
    return ["uv", "run", "--project", str(folder(model)), "stable-audio", "--model",
            model["model"], "-p", prompt, "--duration", f"{seconds:g}", "--seed", str(seed), "-o",
            str(out)]


def ace_config(model: dict, args, seconds: float, seed: int, out: Path) -> str:
    """ACE-Step reads a TOML file; a JSON string is also a valid TOML string."""
    values = {"task_type": "text2music", "config_path": model["model"], "caption": args.prompt,
              "instrumental": True, "lyrics": "[Instrumental]", "bpm": args.bpm,
              "keyscale": args.key or "", "timesignature": str(args.beats),
              "duration": round(seconds, 3), "seeds": [seed], "batch_size": 1,
              "thinking": False, "use_cot_metas": False, "use_cot_caption": False,
              "use_cot_language": False, "audio_format": "wav", "save_dir": str(out)}
    return "".join(f"{k} = {json.dumps(v)}\n" for k, v in values.items())


def make_sfx(args) -> dict:
    name, model = model_for("sfx", args.model)
    asked = args.seconds + (LOOP_OVERLAP_S if args.loop else 0)
    if args.seconds < 0.2 or asked > model["max_seconds"]:
        raise Stop(f"--seconds must be 0.2 to {model['max_seconds'] - 1}")
    return generate(args, name, model, asked, lambda sound: fold(
        sound, 0, int(args.seconds * RATE), int(LOOP_OVERLAP_S * RATE)) if args.loop
        else trimmed(sound), mono=not args.loop and not args.stereo)


def make_music(args) -> dict:
    name, model = model_for("music", args.model)
    if not 30 <= args.bpm <= 300 or not 1 <= args.bars <= 256 or args.beats not in (2, 3, 4, 6):
        raise Stop("--bpm 30 to 300, --bars 1 to 256, --beats 2, 3, 4 or 6")
    bar = args.beats * 60 / args.bpm
    asked = max(10.0, bar * (args.bars + 2))
    if asked > model["max_seconds"]:
        raise Stop(f"{asked:.0f} s with the spare bars is over the model's "
                   f"{model['max_seconds']} s; use fewer bars")
    return generate(args, name, model, asked, lambda sound: fold(
        sound, round(bar * RATE), round(bar * args.bars * RATE), round(bar / args.beats * RATE)),
        mono=False)


def generate(args, name: str, model: dict, seconds: float, shape, mono: bool) -> dict:
    if not args.prompt.strip():
        raise Stop("--prompt is empty")
    if not NAME.fullmatch(args.name) or not 1 <= args.variations <= 16:
        raise Stop("--name takes letters, digits, '_', '-' and '.'; --variations 1 to 16")
    files, commands = [], []
    if not args.dry_run:
        tools("uv", "ffmpeg", "git")
        need_model(name, model)
    for index in range(1, args.variations + 1):
        seed, path = args.seed + index - 1, Path(args.out) / f"{args.name}_{index:02d}.wav"
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            if name == "ace-step":
                config = work / "song.toml"
                config.write_text(ace_config(model, args, seconds, seed, work / "out"),
                                  encoding="utf-8")
                command = ["uv", "run", "--project", str(folder(model)), "python",
                           str(folder(model) / "cli.py"), "--config", str(config)]
            else:
                prompt = args.prompt
                if args.command == "music":
                    prompt += f", {args.key + ', ' if args.key else ''}{args.bpm} BPM, instrumental"
                command = stable_audio(model, prompt, seconds, seed, work / "out" / "sound.wav")
            commands.append(" ".join(command))
            if args.dry_run:
                files.append({"file": str(path)})
                continue
            (work / "out").mkdir()
            run(command, folder(model))
            made = sorted((work / "out").rglob("*.wav"))
            if not made:
                raise Stop(f"{model['label']} finished without writing a WAV", 1)
            length = save(shape(to_pcm(made[0])), path, mono)
            record(path, name, model, {"prompt": args.prompt, "seed": seed})
            files.append({"file": str(path), "seconds": length})
    return {"files": files, "model": name, "licence": model["licence"],
            **({"commands": commands} if args.dry_run else {})}


def make_voice(args) -> dict:
    try:
        with open(args.lines, encoding="utf-8-sig", newline="") as handle:
            rows = [r for r in csv.DictReader(handle)
                    if (r.get("voice") or "").strip().lower() == "tts"]
        voices = json.loads(Path(args.voices).read_text(encoding="utf-8"))
    except (OSError, ValueError, csv.Error) as exc:
        raise Stop(f"cannot read the lines or voices: {exc}") from exc
    if not rows or not isinstance(voices, dict):
        raise Stop("no line has voice 'tts', or the voices file is not an object")
    name, model = model_for("voice", args.model)
    field = "preset" if name == "kokoro" else "describe"
    lines = []
    for row in rows:
        key, speaker = (row.get("id") or "").strip(), (row.get("speaker") or "").strip()
        voice = voices.get(speaker)
        if not NAME.fullmatch(key) or not (row.get("text") or "").strip():
            raise Stop(f"line {key!r} needs a plain id and a text")
        if not isinstance(voice, dict) or not voice.get(field) or (
                name == "qwen3-tts" and not voice.get("language")):
            raise Stop(f"speaker {speaker!r} needs '{field}'"
                       + (" and 'language'" if name == "qwen3-tts" else "") + f" in {args.voices}")
        lines.append({"id": key, "text": row["text"].strip(), "voice": voice})
    command = ["uv", "run", "--no-project", "--python", model["python"],
               *[part for p in model["packages"] for part in ("--with", p)], "python", str(WORKER)]
    files = [{"file": str(Path(args.out) / f"{line['id']}.wav")} for line in lines]
    result = {"files": files, "model": name, "licence": model["licence"]}
    if args.dry_run:
        return {**result, "commands": [" ".join(command) + " JOB.json"]}
    tools("uv", "ffmpeg", *(["espeak-ng"] if name == "kokoro" else []))
    with tempfile.TemporaryDirectory() as temp:
        for index, line in enumerate(lines):
            line["out"] = str(Path(temp) / f"{index}.wav")
        job = Path(temp) / "job.json"
        job.write_text(json.dumps({"model": name, "lines": lines}), encoding="utf-8")
        run([*command, str(job)])
        for line, entry in zip(lines, files):
            entry["seconds"] = save(trimmed(to_pcm(Path(line["out"]))), Path(entry["file"]), True)
            record(Path(entry["file"]), name, model, {"text": line["text"], "voice": line["voice"]})
    return result


def setup(args) -> dict:
    model = models().get(args.name)
    if not model:
        raise Stop(f"model must be one of {', '.join(models())}")
    data = {"model": args.name, "licence": model["licence"], "terms": model["terms"],
            "account": model["account"]}
    if "repository" not in model:
        return {**data, "commands": [], "note": "uv fetches the packages and weights at first use"}
    place = folder(model)
    commands = [] if installed(model) else [["git", "clone", "--depth", "1", model["repository"],
                                             str(place)]]
    commands.append(["uv", "sync", "--project", str(place)])
    if not args.dry_run:
        tools("git", "uv")
        place.parent.mkdir(parents=True, exist_ok=True)
        for command in commands:
            run(command)
    return {**data, "folder": str(place), "commands": [" ".join(c) for c in commands]}


def disclosure(args) -> dict:
    found: dict[str, dict] = {}
    for place in args.folders:
        if not Path(place).is_dir():
            raise Stop(f"not a folder: {place}")
        for note in sorted(Path(place).rglob("*.ai.json")):
            try:
                data = json.loads(note.read_text(encoding="utf-8"))
                entry = found.setdefault(data["label"], {
                    "licence": data["licence"], "licence_url": data["licence_url"], "files": []})
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise Stop(f"cannot read {note}: {exc}") from exc
            entry["files"].append(str(note)[:-len(".ai.json")])
    text = "" if not found else (
        "Some audio in this game was generated with AI tools during development and reviewed by "
        "the developer: " + "; ".join(f"{len(v['files'])} file(s) with {k}"
                                      for k, v in found.items()) + ".")
    return {"models": found, "store_text": text}


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = top.add_subparsers(dest="command", required=True)
    commands.add_parser("models")
    commands.add_parser("disclosure").add_argument("folders", nargs="+")
    get = commands.add_parser("setup")
    get.add_argument("name")
    for name in ("sfx", "music"):
        sub = commands.add_parser(name)
        sub.add_argument("--prompt", required=True)
        sub.add_argument("--name", required=True)
        sub.add_argument("--variations", type=int, default=1 if name == "music" else 3)
        sub.add_argument("--seed", type=int, default=1)
        if name == "sfx":
            sub.add_argument("--seconds", type=float, required=True)
            sub.add_argument("--loop", action="store_true")
            sub.add_argument("--stereo", action="store_true", help="default: mono one-shots")
        else:
            sub.add_argument("--bpm", type=int, required=True)
            sub.add_argument("--bars", type=int, required=True)
            sub.add_argument("--beats", type=int, default=4, help="beats per bar")
            sub.add_argument("--key", help='for example "D minor"')
    voice = commands.add_parser("voice")
    voice.add_argument("lines")
    voice.add_argument("--voices", required=True)
    for name in ("sfx", "music", "voice"):
        commands.choices[name].add_argument("--model")
        commands.choices[name].add_argument("--out", required=True)
    for name in ("setup", "sfx", "music", "voice"):
        commands.choices[name].add_argument("--dry-run", action="store_true")
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "models":
            data = {"folder": str(home()), "models": {
                k: {**v, "installed": installed(v)} for k, v in models().items()}}
            summary = f"{len(data['models'])} models."
        elif args.command == "setup":
            data = setup(args)
            summary = f"{'Would install' if args.dry_run else 'Installed'} {args.name}."
        elif args.command == "disclosure":
            data = disclosure(args)
            count = sum(len(v["files"]) for v in data["models"].values())
            summary = f"{count} AI-made file(s) to declare."
        else:
            data = {"sfx": make_sfx, "music": make_music, "voice": make_voice}[args.command](args)
            data["dry_run"] = args.dry_run
            summary = (f"{'Would make' if args.dry_run else 'Made'} {len(data['files'])} file(s) "
                       f"with {data['model']}.")
    except Stop as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return exc.code
    except OSError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "summary": summary, "data": data, "warnings": [],
                      "next": None}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
