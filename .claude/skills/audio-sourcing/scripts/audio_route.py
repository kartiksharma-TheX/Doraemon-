#!/usr/bin/env python3
"""Choose what makes each kind of sound in a game, from its look, its size and the computer.

  python audio_route.py --brief .forjia/brief.json --env .forjia/env.json
  python audio_route.py --style-family pixel-art --scope jam
  python audio_route.py --style-family realistic --scope aa --ram-gb 32 --vram-gb 12 --ai yes

A tiny pixel game and a photorealistic open world do not want the same tools: the first sounds
right with a chip synthesiser that needs nothing, the second needs recordings at every size,
layered ambience and, when the person agrees, open AI models. The answer has, for effects,
ambience, music and voice, the sources in the order to try, each with its command and why. The
first source that works wins; the last one in every list needs nothing installed, so no game stays
silent.

AI models are only an extra. They enter the order when the brief has `"allowed": {"ai_audio":
true}` (or --ai yes) and this computer can run them. When they would help and the person has not
answered, they are listed under `offer` with the size of computer, licence and store disclosure,
for one kickoff card. They are never offered for chip and retro games, which they do not improve.

Host data comes from a saved `forjia env detect` envelope (--env) or --ram-gb and --vram-gb; the
flags win. Without either, models that need a graphics card are left out.
Prints one JSON object. Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SCOPES = ("jam", "indie", "aa", "aaa")
PARTS = ("sfx", "ambience", "music", "voice")
KIT = "python <skills>/audio-sfx/scripts/sfx_kit.py build"
SONG = "python <skills>/music-production/scripts/midi_song.py"
AI = "python <skills>/audio-sourcing/scripts/ai_audio.py"
BABBLE = "python <skills>/voice-and-dialogue-audio/scripts/voice_babble.py lines"


class InputError(Exception):
    pass


def read_json(path: str | Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path} must be a JSON object")
    return data


def host_of(args) -> dict:
    ram = vram = None
    if args.env:
        env = read_json(args.env)
        host = env.get("data", env).get("host", {})
        ram = host.get("ram_gb")
        sizes = [g.get("vram_gb") for g in host.get("gpus", []) if g.get("vram_gb")]
        vram = max(sizes, default=None)
        if vram is None and any(g.get("vendor") == "apple" for g in host.get("gpus", [])) and ram:
            vram = round(ram / 2, 1)  # shared memory; half is a safe share (common practice)
    ram = args.ram_gb if args.ram_gb is not None else ram
    vram = args.vram_gb if args.vram_gb is not None else vram
    return {"ram_gb": ram, "vram_gb": vram}


def fits(model: dict, host: dict) -> bool:
    if model["min_vram_gb"] and (host["vram_gb"] or 0) < model["min_vram_gb"]:
        return False
    return host["ram_gb"] is None or host["ram_gb"] >= model["min_ram_gb"]


def usable_models(host: dict) -> dict[str, list[str]]:
    """The models this computer can run, the better one of each part first."""
    models = {k: v for k, v in read_json(ASSETS / "ai-models.json").items() if k != "_about"}
    order = {"sfx": ["stable-audio-sfx"], "music": ["ace-step", "stable-audio-music"],
             "voice": ["qwen3-tts", "kokoro"]}
    return {part: [m for m in names if fits(models[m], host)] for part, names in order.items()}


def source(name: str, why: str, command: str, needs: str = "nothing") -> dict:
    return {"source": name, "why": why, "command": command, "needs": needs}


def cc0(what: str) -> dict:
    return source("cc0", f"real recordings of {what}, free for any use; rework them to the sound "
                  "world", "python <skills>/free-assets/scripts/fetch_free_assets.py search "
                  'freesound "<thing>"', "network; FREESOUND_API_KEY for Freesound, none for "
                  "Kenney packs")


def ai_sources(part: str, models: list[str]) -> list[dict]:
    kind = {"sfx": "sfx", "ambience": "sfx", "music": "music", "voice": "voice"}[part]
    why = {"sfx": "a specific realistic sound that no recording gives",
           "ambience": "a place that no recording gives",
           "music": "produced sound with real instruments; not for layers that must line up",
           "voice": "understandable speech without an actor"}[part]
    return [source(f"ai:{m}", why, f"{AI} {kind} --model {m} ...",
                   f"{AI} setup {m}") for m in models]


def sources(world: str, scope: str, network: bool, models: dict[str, list[str]]) -> dict:
    kit = source("kit", f"layered recipes in the {world} finish",
                 f"{KIT} <recipe> --finish {world}")
    free = [cc0("the thing")] if network else []
    chip_song = source("composed", "the pulse, triangle and noise of the console",
                       f"{SONG} SONG.json --sound chip ...")
    studio = source("composed", "written for this game with its motif; layers and loops line up",
                    f"{SONG} SONG.json --sound studio ...",
                    "nothing; uses FluidSynth and a SoundFont when installed")
    library = source("library", "ForjIA's own real recordings, mixed and placed; start here and "
                     "search only for what it lacks (`sfx_kit.py list --takes`)",
                     f"{KIT} <recipe> --finish realistic --dry", "ffmpeg")
    babble = source("babble", "invented syllables with the character's own voice",
                    f"{BABBLE} docs/vo-lines.csv ...")
    actor = source("actor", "the best acting; the person records or hires", "voice-and-dialogue-"
                   "audio, recording and cleanup", "a person")
    piper = source("tts:piper", "understandable speech on any computer; check the voice's licence",
                   "voice-and-dialogue-audio, TTS and consent", "piper")
    ai = {part: ai_sources(part, models["sfx" if part == "ambience" else part])
          for part in PARTS}
    if world == "chip":
        synth = source("chip-synth", "jumps, coins, hits and blips as the consoles made them",
                       "python <skills>/audio-sfx/scripts/sfx_synth.py PRESET ...")
        return {"sfx": [synth, kit], "ambience": [kit], "music": [chip_song], "voice": [babble]}
    if world == "retro":
        return {"sfx": [kit, *free], "ambience": [kit, *free], "music": [studio, chip_song],
                "voice": [babble, piper]}
    if world == "designed":
        speech = [*ai["voice"], piper, babble] if scope in ("aa", "aaa") else [babble, piper]
        return {"sfx": [kit, *free], "ambience": [kit, *free, *ai["ambience"]],
                "music": [studio, *ai["music"]], "voice": speech}
    return {"sfx": [library, *free, *ai["sfx"], kit],
            "ambience": [library, *free, *ai["ambience"], kit],
            "music": [*ai["music"], studio],
            "voice": [*([actor] if scope in ("aa", "aaa") else []), *ai["voice"], piper, babble]}


def offer(world: str, fit: dict[str, list[str]], wanted: list[str]) -> dict:
    models = read_json(ASSETS / "ai-models.json")
    chosen = [names[0] for part, names in fit.items() if names and part in wanted]
    return {
        "ask": "May I use free AI models on your computer for the sounds my own tools cannot make "
               "well? The game's store page must then say that it has AI-made audio.",
        "models": [{"id": m, **{k: models[m][k] for k in
                                ("part", "label", "min_ram_gb", "min_vram_gb", "licence", "terms",
                                 "account")}} for m in chosen],
        "without_it": "recordings that are free for any use, and ForjIA's own generators"
        if world == "realistic" else "ForjIA's own generators"}


def route(args) -> tuple[dict, list[str]]:
    data = read_json(ASSETS / "sound-worlds.json")
    brief = read_json(args.brief) if args.brief else {}
    family = args.style_family or brief.get("style_family")
    scope = args.scope or brief.get("scope") or "indie"
    if scope not in SCOPES:
        raise InputError(f"scope must be one of {', '.join(SCOPES)}")
    if not args.world and family not in data["families"]:
        raise InputError(f"style family must be one of {', '.join(data['families'])}; got "
                         f"{family!r} (or give --world)")
    world = args.world or data["families"][family]
    allowed = brief.get("allowed") if isinstance(brief.get("allowed"), dict) else {}
    answer = {"yes": True, "no": False}.get(args.ai, allowed.get("ai_audio"))
    network = allowed.get("network", True) is not False
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    parts = [p for p in PARTS if content.get("sfx" if p == "ambience" else p, p != "voice" or
                                             not brief) is not False]
    host, facts = host_of(args), data["worlds"][world]
    fit = usable_models(host)
    helps = facts["ai_from"] is not None and SCOPES.index(scope) >= SCOPES.index(facts["ai_from"])
    if world == "designed":
        fit["sfx"] = []  # the kit already makes clean, exaggerated effects
    use = fit if answer and helps else {part: [] for part in fit}
    warnings = []
    if answer and not helps:
        warnings.append(f"AI models are allowed but left out: they do not improve {world} audio "
                        f"at {scope} scope.")
    wanted = [p for p in parts if p != "ambience"]
    if answer and helps and not any(fit[p] for p in wanted):
        warnings.append("AI models are allowed but this computer cannot run them.")
    ordered = sources(world, scope, network, use)
    result = {"style_family": family, "scope": scope, "world": world, "finish": world,
              "traits": facts["traits"], "ambience_layers": facts["ambience"], "host": host,
              "parts": {part: ordered[part] for part in parts}, "offer": None}
    if helps and answer is None and any(fit[p] for p in wanted):
        result["offer"] = offer(world, fit, wanted)
    return result, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--brief", help=".forjia/brief.json")
    parser.add_argument("--style-family")
    parser.add_argument("--world", choices=("chip", "retro", "designed", "realistic"),
                        help="the bible's sound world, when it differs from the look's")
    parser.add_argument("--scope", choices=SCOPES)
    parser.add_argument("--env", help="a saved `forjia env detect` envelope")
    parser.add_argument("--ram-gb", type=float)
    parser.add_argument("--vram-gb", type=float)
    parser.add_argument("--ai", choices=("yes", "no"), help="the person's answer about AI models")
    args = parser.parse_args(argv)
    try:
        data, warnings = route(args)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    first = ", ".join(f"{part}: {items[0]['source']}" for part, items in data["parts"].items())
    print(json.dumps({"ok": True, "summary": f"{data['world']} sound world. First sources: "
                      f"{first}.", "data": data, "warnings": warnings,
                      "next": "ask the offer once, at the kickoff" if data["offer"] else None},
                     ensure_ascii=False))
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
