#!/usr/bin/env python3
"""Prepare game sound effects with ffmpeg: trim silence, peak-normalise, make pitch/volume
variations and write WAV or OGG with consistent names.

Usage:
  python sfx_batch.py IN.wav [IN2.wav ...] --out DIR [--variations 4] [--pitch-cents 150]
                      [--volume-db 2] [--peak -1] [--format wav|ogg] [--rate 48000]
                      [--seed 1] [--no-trim] [--dry-run]

Each input becomes <stem>_01.<ext> ... <stem>_NN.<ext> (variation 01 is the unaltered take
when --variations > 1). Pitch changes resample (pitch and length change together, like a tape),
which sounds natural for impacts, footsteps and UI clicks. Peak normalisation suits short
effects, where integrated loudness (LUFS) is unreliable; use `forjia audio normalize` for
longer files. Seeded, so reruns give identical files. Prints one JSON object.
Exit codes: 0 ok, 1 ffmpeg failed, 2 bad input, 3 ffmpeg not found.
Python 3.10+, standard library only (needs ffmpeg on PATH).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TRIM = ("silenceremove=start_periods=1:start_threshold=-60dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-60dB,areverse")
CODECS = {"wav": ["-c:a", "pcm_s16le"], "ogg": ["-c:a", "libvorbis", "-q:a", "5"]}
PEAK_RE = re.compile(r"max_volume:\s*(-?[\d.]+) dB")
TIMEOUT_S = 120


def emit(ok: bool, summary: str, data: dict, code: int) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                      "next": data.pop("next", None)}, indent=2))
    return code


def measure_peak(ffmpeg: str, source: Path, trim: bool) -> float:
    filters = f"{TRIM},volumedetect" if trim else "volumedetect"
    result = subprocess.run([ffmpeg, "-hide_banner", "-nostats", "-i", str(source), "-af",
                             filters, "-f", "null", "-"], capture_output=True, text=True,
                            timeout=TIMEOUT_S)
    match = PEAK_RE.search(result.stderr)
    if result.returncode != 0 or not match:
        raise RuntimeError(f"could not measure {source.name}: {result.stderr[-200:]}")
    return float(match.group(1))


def variation_plan(count: int, cents: float, volume_db: float, seed: int) -> list[dict]:
    rng = random.Random(seed)
    plan = [{"cents": 0.0, "gain_db": 0.0}] if count > 1 else []
    while len(plan) < count:
        plan.append({"cents": round(rng.uniform(-cents, cents), 1),
                     "gain_db": round(rng.uniform(-volume_db, 0.0), 2)})
    return plan


def filter_chain(trim: bool, base_gain: float, cents: float, gain: float, rate: int) -> str:
    parts = [TRIM] if trim else []
    if cents:
        ratio = 2 ** (cents / 1200)
        parts += [f"asetrate={rate}*{ratio:.6f}", f"aresample={rate}"]
    total = base_gain + gain
    if total:
        parts.append(f"volume={total:.2f}dB")
    return ",".join(parts) or "anull"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--variations", type=int, default=1, help="files per input (default 1)")
    parser.add_argument("--pitch-cents", type=float, default=150.0,
                        help="random pitch range ± in cents (100 = 1 semitone)")
    parser.add_argument("--volume-db", type=float, default=2.0, help="random cut up to this dB")
    parser.add_argument("--peak", type=float, default=-1.0,
                        help="peak target in dBFS before variation (default -1)")
    parser.add_argument("--no-peak", action="store_true", help="keep the original level")
    parser.add_argument("--format", choices=sorted(CODECS), default="wav")
    parser.add_argument("--rate", type=int, default=48000, help="output sample rate")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--no-trim", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    sources = [Path(s) for s in args.inputs]
    if any(not s.is_file() for s in sources) or args.variations < 1:
        return emit(False, "Give existing audio files and --variations >= 1.", {}, 2)
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return emit(False, "ffmpeg was not found.", {"missing_tool": "ffmpeg",
                                                      "install": "https://ffmpeg.org/download.html"},
                    3)
    out = Path(args.out)
    trim = not args.no_trim
    files, commands = [], []
    try:
        for index, source in enumerate(sources):
            base_gain = 0.0 if args.no_peak else args.peak - measure_peak(ffmpeg, source, trim)
            plan = variation_plan(args.variations, args.pitch_cents, args.volume_db,
                                  args.seed + index)
            for number, step in enumerate(plan or [{"cents": 0.0, "gain_db": 0.0}], start=1):
                target = out / f"{source.stem}_{number:02d}.{args.format}"
                chain = filter_chain(trim, base_gain, step["cents"], step["gain_db"], args.rate)
                commands.append([ffmpeg, "-hide_banner", "-nostats", "-y", "-i", str(source),
                                 "-af", chain, "-ar", str(args.rate), *CODECS[args.format],
                                 str(target)])
                files.append({"file": str(target), **step, "base_gain_db": round(base_gain, 2)})
    except RuntimeError as exc:
        return emit(False, str(exc), {}, 1)
    if args.dry_run:
        return emit(True, f"Would write {len(files)} file(s).", {"files": files,
                                                                  "commands": commands}, 0)
    out.mkdir(parents=True, exist_ok=True)
    for command in commands:
        result = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_S)
        if result.returncode != 0:
            return emit(False, f"ffmpeg failed on {command[-1]}",
                        {"stderr": result.stderr[-400:]}, 1)
    return emit(True, f"Wrote {len(files)} sound file(s) to {out}.",
                {"files": files, "next": f"forjia asset check {out}"}, 0)


if __name__ == "__main__":
    sys.exit(main())
