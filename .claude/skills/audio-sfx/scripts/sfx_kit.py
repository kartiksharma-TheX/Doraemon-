#!/usr/bin/env python3
"""Build almost any game sound or ambience loop from a JSON list of layers, with nothing installed.

  python sfx_kit.py list                                     recipes by group, finishes, spaces
  python sfx_kit.py recipe footstep_metal --out art-source/audio/step_metal.json
  python sfx_kit.py build footstep_metal --out audio/sfx/footsteps --variations 6 --finish realistic
  python sfx_kit.py build art-source/audio/step_metal.json --out audio/sfx/footsteps
  python sfx_kit.py build --all --out audio/preview --variations 1

A recipe name or a spec file works in `build`. Start from the nearest recipe, change its layers
to the game's own sound, build, measure, repeat. The layer types and fields are in
references/sfx-kit-spec.md. The same spec gives four finishes:
  chip       few volume levels at a low rate, dry and mono: small pixel art and old consoles
  retro      the first sample hardware, darker and grainy: 16-bit and early 3D looks
  designed   clean and a little exaggerated: cartoon, low poly, toon, illustrated (default)
  realistic  full band with the recipe's room: realistic and near-realistic looks
--size makes the thing bigger and lower (2) or smaller and higher (0.5); --distance 0 to 1 moves
it away; --space changes the room. Each variation redraws the small differences with the seed, so
the same command always gives the same files.

The realistic finish starts from real recordings: `list` names the recipes that have them under
"recorded", and `list --takes` shows the library (CC0, assets/recordings/), which any spec can use
with a "recording" layer. They need ffmpeg; without it the kit synthesises and says so.

  python sfx_kit.py build horror_scare door_creak --finish realistic --dry --out public/audio

--dry leaves the echo out, for a game that adds it to every sound at once (sfx_room.py).

Writes 48 kHz 16-bit WAV, mono for sounds placed in the world and stereo for wide ambiences,
peak at -1 dBFS (ambiences at -6), no leading silence, loops that meet their own start. Prints
one JSON object; for each file: seconds, channels, whether it loops, and the seam jump of a loop.
Exit codes: 0 ok, 2 bad input, 3 ffmpeg missing for a spec that needs it. Python 3.10+, standard
library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
import traceback
import wave
from functools import cache
from itertools import pairwise
from pathlib import Path

import sfx_dsp as dsp
import sfx_room
import sfx_takes

RECORDED = Path(__file__).resolve().parents[1] / "assets" / "recorded-recipes.json"
RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes.json"
FINISHES = ("chip", "retro", "designed", "realistic")
ONE_SHOT_PEAK, LOOP_PEAK = -1.0, -6.0  # dBFS; common practice, levels are set in the mix
LOOP_OVERLAP_S = 0.5
MAX_SECONDS, MAX_VARIATIONS, MAX_LAYERS = 60, 32, 24
FIELDS = {
    "strike": {"material", "size", "hardness", "damp"},
    "noise": {"color", "band", "band_end", "q", "env"},
    "tone": {"wave", "freq", "vibrato", "fm", "voices", "detune", "env"},
    "grains": {"rate", "grain_ms", "band", "thin_out", "env"},
    "bubbles": {"rate", "band", "env"},
    "pulses": {"freq", "rough", "band", "env"},
    "recording": {"take", "pitch", "vary", "part", "reverse", "band", "band_end", "env",
                  "per_minute"},
}
NEEDS = {"strike": {"material"}, "noise": {"band", "env"}, "tone": {"freq", "env"},
         "grains": {"rate", "band", "env"}, "bubbles": {"rate", "band", "env"},
         "pulses": {"freq", "band", "env"}, "recording": {"take"}}
SHARED = {"type", "at", "gain", "swell", "tremolo"}
TOP = {"group", "about", "layers", "length", "loop", "stereo", "space", "space_mix", "drive"}


class InputError(Exception):
    pass


def numbers(value, size: int, where: str, low: float = 0.0, high: float = 24000.0) -> None:
    ok = isinstance(value, list) and len(value) == size and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and low <= v <= high
        for v in value)
    if not ok:
        raise InputError(f"{where} must be {size} numbers from {low:g} to {high:g}")


def number(value, where: str, low: float, high: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise InputError(f"{where} must be a number from {low:g} to {high:g}; got {value!r}")


def check_spec(spec: dict, name: str) -> None:
    if not isinstance(spec, dict) or not isinstance(spec.get("layers"), list) or not (
            0 < len(spec["layers"]) <= MAX_LAYERS):
        raise InputError(f"{name}: needs 'layers', a list of 1 to {MAX_LAYERS} layers")
    if unknown := set(spec) - TOP:
        raise InputError(f"{name}: unknown field(s) {', '.join(sorted(unknown))}")
    number(spec.get("length", 1), f"{name}: length", 0.01, MAX_SECONDS)
    number(spec.get("space_mix", 0), f"{name}: space_mix", 0, 1)
    number(spec.get("drive", 0), f"{name}: drive", 0, 1)
    if spec.get("space") is not None and spec["space"] not in dsp.SPACES:
        raise InputError(f"{name}: space must be one of {', '.join(dsp.SPACES)}")
    if spec.get("loop") and "length" not in spec:
        raise InputError(f"{name}: a loop needs 'length' in seconds")
    for index, layer in enumerate(spec["layers"], 1):
        where = f"{name}: layer {index}"
        kind = layer.get("type") if isinstance(layer, dict) else None
        if kind not in FIELDS:
            raise InputError(f"{where}: type must be one of {', '.join(FIELDS)}")
        if unknown := set(layer) - FIELDS[kind] - SHARED:
            raise InputError(f"{where} ({kind}): unknown field(s) {', '.join(sorted(unknown))}")
        if missing := NEEDS[kind] - set(layer):
            raise InputError(f"{where} ({kind}): needs {', '.join(sorted(missing))}")
        number(layer.get("at", 0), f"{where}: at", 0, MAX_SECONDS)
        number(layer.get("gain", 1), f"{where}: gain", 0, 10)
        for key, low, high in (("size", 0.05, 20), ("hardness", 0, 1), ("damp", 0, 0.99),
                               ("q", 0.3, 20), ("rate", 0.05, 3000), ("rough", 0, 1),
                               ("detune", 0, 0.2), ("voices", 1, 9), ("pitch", -36, 24),
                               ("vary", 0, 12), ("per_minute", 1, 240)):
            if key in layer:
                number(layer[key], f"{where}: {key}", low, high)
        for key, size, low, high in (("band", 2, 10, 24000), ("band_end", 2, 10, 24000),
                                     ("freq", 2, 5, 20000), ("env", 3, 0, 120),
                                     ("grain_ms", 2, 0.5, 500), ("vibrato", 2, 0, 100),
                                     ("fm", 2, 0, 50), ("swell", 2, 0, 60), ("part", 2, 0, 600),
                                     ("tremolo", 2, 0, 100)):
            if key in layer:
                numbers(layer[key], size, f"{where}: {key}", low, high)
        if kind == "recording":
            if not isinstance(layer["take"], str) or not sfx_takes.files(layer["take"]):
                raise InputError(f"{where}: take {layer['take']!r} is not in the library (`list "
                                 "--takes`) and is not an audio file")
            if "part" in layer and layer["part"][0] >= layer["part"][1]:
                raise InputError(f"{where}: part must be [start, end] in seconds, end after start")
            if "per_minute" in layer and not spec.get("loop"):
                raise InputError(f"{where}: per_minute only works in a loop")
        if kind == "strike" and layer["material"] not in dsp.MATERIALS:
            raise InputError(f"{where}: material must be one of {', '.join(dsp.MATERIALS)}")
        if layer.get("color", "white") not in ("white", "pink", "brown"):
            raise InputError(f"{where}: color must be white, pink or brown")
        if layer.get("wave", "sine") not in ("sine", "triangle", "saw", "square"):
            raise InputError(f"{where}: wave must be sine, triangle, saw or square")


def layer_seconds(layer: dict, size: float) -> float:
    if layer["type"] == "strike":
        ring = dsp.MATERIALS[layer["material"]][1]
        big = layer.get("size", 1) * size
        return ring * big ** 0.5 * (1 - layer.get("damp", 0)) * 1.3 + 0.03
    attack, hold, decay = layer["env"]
    return attack + hold + decay * size ** 0.4


def render_layer(layer: dict, count: int, size: float, loop_s: float,
                 rng: random.Random) -> list[float]:
    kind, small = layer["type"], size ** -0.35
    bend = rng.uniform(0.96, 1.04)  # each variation is a slightly different take

    def scaled(pair):
        return [v * small * bend for v in pair]

    if kind == "strike":
        return dsp.strike(count, layer["material"], layer.get("size", 1) * size / bend,
                          layer.get("hardness", 0.5), layer.get("damp", 0), rng)
    if kind == "tone":
        start, end = (v * size ** -0.6 * (1 if loop_s else bend) for v in layer["freq"])
        vibrato, ratio_index = layer.get("vibrato", [0, 0]), layer.get("fm", [1, 0])
        voices, detune = int(layer.get("voices", 1)), layer.get("detune", 0.008)
        if not loop_s:
            return dsp.tone(count, layer.get("wave", "sine"), start, end, vibrato, ratio_index,
                            voices, detune, rng)
        out = [0.0] * count  # whole cycles per loop, so the end meets the start exactly
        ratio = max(1, round(start * ratio_index[0] * loop_s)) / max(1, round(start * loop_s))
        for voice in range(voices):
            spread = 0 if voices == 1 else detune * (2 * voice / (voices - 1) - 1)
            freq = max(1, round(start * (1 + spread) * loop_s)) / loop_s
            speed = round(vibrato[1] * loop_s) / loop_s
            part = dsp.tone(count, layer.get("wave", "sine"), freq, freq, [vibrato[0], speed],
                            [ratio, 0], 1, 0, rng)
            out = [a + b / voices ** 0.5 for a, b in zip(out, part)]
        return out
    if kind == "noise":
        return dsp.banded(dsp.noise(count, layer.get("color", "white"), rng),
                          scaled(layer["band"]),
                          scaled(layer["band_end"]) if "band_end" in layer else None,
                          layer.get("q", 0.707))
    if kind == "grains":
        return dsp.grains(count, layer["rate"], layer.get("grain_ms", [2, 10]),
                          scaled(layer["band"]), rng, bool(layer.get("thin_out")))
    if kind == "bubbles":
        return dsp.bubbles(count, layer["rate"], scaled(layer["band"]), rng)
    start, end = (v * small * bend for v in layer["freq"])
    return dsp.pulses(count, start, end, layer.get("rough", 0.3), layer["band"], rng)


def recorded_layer(layer: dict, count: int, loop_s: float, overlap: int, size: float,
                   rng: random.Random, last: dict) -> list[float]:
    """A recording for a one-shot, scattered over a loop, or repeated to fill it."""
    part = sfx_takes.recording(layer, size, rng, last)
    if not loop_s:
        return part
    if "per_minute" not in layer:
        start = rng.randrange(len(part))
        need = count + overlap
        return dsp.seamless((part[start:] + part * (need // len(part) + 1))[:need], overlap)
    out, times = [0.0] * count, max(1, round(layer["per_minute"] * loop_s / 60))
    for turn in range(times):  # one in each equal share of the loop, anywhere inside it
        spot = int((turn + rng.random()) * count / times)
        level = rng.uniform(0.35, 1)
        for i, value in enumerate(sfx_takes.recording(layer, size, rng, last)):
            out[(spot + i) % count] += value * level
    return out


def mix_layers(spec: dict, size: float, finish: str, rng: random.Random,
               last: dict) -> list[float]:
    loop_s = float(spec["length"]) if spec.get("loop") else 0.0
    overlap = dsp.seconds(LOOP_OVERLAP_S) if loop_s else 0
    recorded = {index: recorded_layer(layer, dsp.seconds(loop_s), loop_s, overlap, size, rng, last)
                for index, layer in enumerate(spec["layers"]) if layer["type"] == "recording"}
    total = loop_s or spec.get("length") or max(
        layer.get("at", 0) * 1.06 + (len(recorded[index]) / dsp.RATE if index in recorded
                                     else layer_seconds(layer, size))
        for index, layer in enumerate(spec["layers"]))
    count = dsp.seconds(min(total, MAX_SECONDS))
    out = [0.0] * count
    for index, layer in enumerate(spec["layers"]):
        gain = layer.get("gain", 1)
        if finish in ("chip", "retro") and layer["type"] == "noise":
            gain *= 0.8  # low volume resolution turns quiet noise into a buzz
        start = 0 if loop_s else int(layer.get("at", 0) * dsp.RATE * rng.uniform(0.94, 1.06))
        if start >= count:
            continue
        coherent = loop_s and layer["type"] == "tone"
        if index in recorded:
            length = min(count - start, len(recorded[index]))
        elif loop_s:
            length = count if coherent else count + overlap
        else:
            length = min(count - start, dsp.seconds(layer_seconds(layer, size)))
        if index in recorded:
            part = recorded[index][:length]
        else:
            part = render_layer(layer, length, size, loop_s, rng)
            if loop_s and not coherent:
                part = dsp.seamless(part, overlap)
        if layer["type"] not in ("strike", "recording") and not loop_s:
            attack, hold, decay = layer["env"]
            decay *= size ** 0.4 * (0.8 if finish == "chip" else 1)
            part = [a * b for a, b in zip(part, dsp.envelope(length, attack, hold, decay))]
        if finish == "designed" and layer["type"] == "noise" and not loop_s:
            gain *= 0.85
        level = level_normal(part, layer, bool(loop_s)) * gain * rng.uniform(0.9, 1.1)
        depth, period = layer.get("swell", [0, 1])
        pulse, speed = layer.get("tremolo", [0, 0])
        if depth and loop_s and period:
            period = loop_s / max(1, round(loop_s / period))
        if loop_s:
            speed = round(speed * loop_s) / loop_s
        lag = rng.random() * dsp.TAU
        for i, value in enumerate(part):
            if depth and period:
                value *= 1 - depth * (0.5 + 0.5 * math.cos(dsp.TAU * i / dsp.RATE / period + lag))
            if pulse:
                value *= 1 - pulse * (0.5 + 0.5 * math.cos(dsp.TAU * speed * i / dsp.RATE))
            out[start + i] += value * level
    return out


def level_normal(part: list[float], layer: dict, loop: bool) -> float:
    """Bring every layer to the same level before its gain, so gains mean the same everywhere:
    peak for short sounds and sparse grains, average level for steady beds."""
    steady = layer["type"] in ("noise", "tone", "pulses") or (
        layer["type"] == "recording" and "per_minute" not in layer)
    if loop and steady:
        power = math.sqrt(sum(v * v for v in part) / max(1, len(part)))
        return 0.25 / power if power else 0.0
    peak = max(map(abs, part), default=0.0)
    return (0.6 if loop else 1.0) / peak if peak else 0.0


@cache
def echo_of(name: str) -> list[list[float]]:
    return sfx_room.impulse(*sfx_room.PLACES[name])


def in_place(signal: list[float], name: str, mix: float, side: int, loop: bool) -> list[float]:
    """The sound with the true echo of a place; a mix of 0.25 is the source at one metre."""
    wet = sfx_room.convolve(signal, echo_of(name)[side])
    if loop:  # the echo of the end is heard over the start
        for i in range(len(signal), len(wet)):
            wet[i % len(signal)] += wet[i]
        wet = wet[:len(signal)]
    dry = signal + [0.0] * (len(wet) - len(signal))
    return [a + 4 * mix * b for a, b in zip(dry, wet)]


def finish_sound(signal: list[float], spec: dict, finish: str, distance: float, room: str | None,
                 side: int) -> list[float]:
    loop = bool(spec.get("loop"))
    if distance:
        signal = dsp.filtered(signal * 2 if loop else signal, "low",
                              18000 * (1 - distance) ** 2 + 350)
        signal = signal[len(signal) // 2:] if loop else signal
    heat = spec.get("drive", 0) + (0.12 if finish == "designed" and not loop else 0)
    if heat:
        signal = dsp.drive(signal, min(1.0, heat))
    mix = {"chip": 0, "retro": 0.5, "designed": 0.7, "realistic": 1}[finish] * spec.get(
        "space_mix", 0.25 if room else 0)
    mix = min(1.0, mix + 0.5 * distance) if finish != "chip" else 0
    name = room or spec.get("space") or ("outdoors" if distance else None)
    if name and mix > 0.01 and finish == "realistic":
        signal = in_place(signal, name, mix, side, loop)
    elif name and mix > 0.01:
        if loop:  # the tail of one pass rings into the next
            count = len(signal)
            signal = dsp.space(signal * 2, name, mix, side)[count:2 * count]
        else:
            signal = dsp.space(signal, name, mix, side)
    if finish == "chip":
        signal = dsp.crush(signal, 12000, 15)
    elif finish == "retro":
        signal = dsp.crush(signal, 22050, 255)
    return signal


def make(spec: dict, seed: str, size: float, finish: str, distance: float,
         room: str | None, last: dict) -> list[list[float]]:
    wide = bool(spec.get("stereo")) and finish in ("designed", "realistic")
    channels = [finish_sound(mix_layers(spec, size, finish, random.Random(f"{seed}:{side}"), last),
                             spec, finish, distance, room, side)
                for side in range(2 if wide else 1)]
    if wide:  # keep some of each side in the other, so the ambience holds together in mono
        left, right = channels
        channels = [[a + 0.35 * b for a, b in zip(left, right)],
                    [b + 0.35 * a for a, b in zip(left, right)]]
    return channels if spec.get("loop") else [dsp.trim(c) for c in channels]


def seam_jump(channels: list[list[float]]) -> float:
    """How far the loop point jumps, against the largest step inside the sound (1 = the same)."""
    worst = 0.0
    for signal in channels:
        steps = max((abs(b - a) for a, b in pairwise(signal)), default=0.0) or 1.0
        worst = max(worst, abs(signal[0] - signal[-1]) / steps)
    return round(worst, 2)


def with_recordings(recipes: dict, args) -> tuple[dict, list[str]]:
    """The realistic finish is made from recordings wherever there is a recipe for it."""
    recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
    if args.finish != "realistic" and not any(s in recorded and s not in recipes
                                              for s in args.sources):
        return recipes, []
    if args.synthetic:
        return recipes, []
    if not sfx_takes.available():
        if only := [s for s in args.sources if s in recorded and s not in recipes]:
            raise sfx_takes.MissingTool(f"ffmpeg is needed for {', '.join(only)}, which exist "
                                        "only as recordings; `forjia setup` installs it")
        return recipes, ["ffmpeg is not installed, so no recording was used: these sounds are "
                         "synthesised and will not pass for real. `forjia setup` installs it."]
    return {**recipes, **recorded}, []


def load(source: str, recipes: dict) -> tuple[str, dict]:
    if source in recipes:
        return source, recipes[source]
    path = Path(source)
    if path.suffix != ".json":
        raise InputError(f"no recipe called '{source}'; `list` shows them, or give a .json spec")
    try:
        return path.stem, json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {source}: {exc}") from exc


def build(args, recipes: dict) -> tuple[dict, list[str]]:
    if bool(args.all) == bool(args.sources):
        raise InputError("give recipe names or spec files, or --all")
    if not 1 <= args.variations <= MAX_VARIATIONS or not 0.1 <= args.size <= 10 or not (
            0 <= args.distance <= 1):
        raise InputError(f"--variations 1 to {MAX_VARIATIONS}, --size 0.1 to 10, --distance 0 to 1")
    if args.name and (args.all or len(args.sources) != 1):
        raise InputError("--name works with one source")
    if args.name and not re.fullmatch(r"[A-Za-z0-9_.-]+", args.name):
        raise InputError("--name takes letters, digits, '_', '-' and '.'")
    recipes, warnings = with_recordings(recipes, args)
    specs = [load(s, recipes) for s in (list(recipes) if args.all else args.sources)]
    for name, spec in specs:
        check_spec(spec, name)
    files = []
    for name, spec in specs:
        loop, last = bool(spec.get("loop")), {}
        if args.dry:
            spec = {k: v for k, v in spec.items() if k not in ("space", "space_mix")}
        for index in range(1, (1 if loop else args.variations) + 1):
            path = Path(args.out) / (f"{args.name or name}_{index:02d}.wav" if not loop else
                                     f"{args.name or name}_loop.wav")
            entry = {"file": str(path), "loop": loop, "recorded": any(
                layer["type"] == "recording" for layer in spec["layers"])}
            if not args.dry_run:
                channels = make(spec, f"{name}:{args.seed}:{index}", args.size, args.finish,
                                args.distance, args.space, last)
                path.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(path), "wb") as out:
                    out.setnchannels(len(channels))
                    out.setsampwidth(2)
                    out.setframerate(dsp.RATE)
                    out.writeframes(dsp.pcm16(channels, LOOP_PEAK if loop else ONE_SHOT_PEAK))
                entry.update(seconds=round(len(channels[0]) / dsp.RATE, 3),
                             channels=len(channels))
                if loop:
                    entry["seam_jump"] = seam_jump(channels)
            files.append(entry)
    return {"files": files, "finish": args.finish, "seed": args.seed,
            "dry_run": args.dry_run}, warnings


def parser() -> argparse.ArgumentParser:
    main_parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    main_parser.add_argument("--json", action="store_true", help="output is always JSON")
    commands = main_parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list")
    listing.add_argument("--takes", action="store_true", help="the recordings of the library")
    recipe = commands.add_parser("recipe")
    recipe.add_argument("name")
    recipe.add_argument("--recorded", action="store_true", help="the one made from recordings")
    recipe.add_argument("--out", required=True)
    recipe.add_argument("--dry-run", action="store_true")
    make_it = commands.add_parser("build")
    make_it.add_argument("sources", nargs="*")
    make_it.add_argument("--all", action="store_true")
    make_it.add_argument("--out", required=True)
    make_it.add_argument("--variations", type=int, default=4)
    make_it.add_argument("--finish", choices=FINISHES, default="designed")
    make_it.add_argument("--space", choices=sorted(dsp.SPACES))
    make_it.add_argument("--size", type=float, default=1.0)
    make_it.add_argument("--distance", type=float, default=0.0)
    make_it.add_argument("--dry", action="store_true",
                         help="no echo: the game adds it (sfx_room.py)")
    make_it.add_argument("--synthetic", action="store_true", help="use no recording")
    make_it.add_argument("--seed", type=int, default=1)
    make_it.add_argument("--name")
    make_it.add_argument("--dry-run", action="store_true")
    return main_parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    recipes, warnings = json.loads(RECIPES.read_text(encoding="utf-8")), []
    recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
    try:
        if args.command == "list" and args.takes:
            takes: dict[str, dict] = {}
            for name, entry in sfx_takes.index().items():
                takes.setdefault(entry["group"], {})[name] = (
                    f"{entry['about']} ({len(entry['files'])})")
            data, summary = {"takes": takes}, f"{len(sfx_takes.index())} recorded sounds, CC0."
        elif args.command == "list":
            groups: dict[str, dict] = {}
            for name, spec in {**recorded, **recipes}.items():
                groups.setdefault(spec["group"], {})[name] = spec["about"]
            data, summary = {"recipes": groups, "finishes": list(FINISHES),
                             "spaces": sorted(dsp.SPACES),
                             "materials": sorted(dsp.MATERIALS), "recorded": sorted(recorded)}, (
                f"{len({**recorded, **recipes})} recipes; {len(recorded)} made from recordings.")
        elif args.command == "recipe":
            name, spec = load(args.name, {**recipes, **recorded} if args.recorded
                              else {**recorded, **recipes})
            data, summary = {"file": args.out, "dry_run": args.dry_run}, (
                f"{'Would write' if args.dry_run else 'Wrote'} the {name} recipe to {args.out}.")
            if not args.dry_run:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
        else:
            data, warnings = build(args, recipes)
            summary = (f"{'Would write' if args.dry_run else 'Wrote'} {len(data['files'])} "
                       f"file(s), {args.finish} finish.")
    except sfx_takes.MissingTool as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 3
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "summary": summary, "data": data, "warnings": warnings,
                      "next": "forjia audio report on the files" if args.command == "build"
                      else None}, ensure_ascii=False))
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
