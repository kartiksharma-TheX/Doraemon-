#!/usr/bin/env python3
"""Check that a music or ambience loop is seamless and has the length its tempo implies.

Usage:
  python loop_check.py LOOP.wav [--bpm 120 --bars 8 --beats-per-bar 4] [--json]
  python loop_check.py LOOP.ogg ...      (non-WAV files are decoded with ffmpeg if installed)

Checks: the jump between the last and first sample (a click at the seam), the length against
bars x beats x 60 / bpm (one sample of rounding allowed, then reported in ms), trailing
silence (a render tail that will leave a gap), and clipping. Reports the loop length in
samples for engine loop points. Exit codes: 0 pass, 1 problems, 2 bad input, 3 ffmpeg needed
but missing. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
import wave
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SEAM_JUMP_LIMIT = 0.05     # fraction of full scale; bigger steps are audible clicks
LENGTH_TOLERANCE_MS = 2.0
TAIL_SILENCE_MS = 50.0
SILENCE_LEVEL = 0.001      # about -60 dBFS
CLIP_LEVEL = 0.999


def decode(path: Path) -> Path:
    if path.suffix.lower() == ".wav":
        return path
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise FileNotFoundError("ffmpeg")
    target = Path(tempfile.mkdtemp()) / f"{path.stem}.wav"
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
                    "-c:a", "pcm_s16le", str(target)], check=True, timeout=300)
    return target


def read_samples(path: Path) -> tuple[list[list[float]], int]:
    with wave.open(str(path)) as clip:
        channels, width, rate = clip.getnchannels(), clip.getsampwidth(), clip.getframerate()
        raw = clip.readframes(clip.getnframes())
    if width not in (1, 2, 3, 4):
        raise ValueError(f"unsupported sample width {width}")
    scale = float(2 ** (8 * width - 1))
    frames = []
    step = width * channels
    for offset in range(0, len(raw) - step + 1, step):
        frame = []
        for c in range(channels):
            chunk = raw[offset + c * width:offset + (c + 1) * width]
            value = (chunk[0] - 128) * 256 if width == 1 else int.from_bytes(chunk, "little",
                                                                              signed=True)
            frame.append(value / (scale if width > 1 else 32768.0))
        frames.append(frame)
    return frames, rate


def analyse(frames: list[list[float]], rate: int, bpm: float | None, bars: float | None,
            beats_per_bar: float) -> dict:
    problems = []
    seam = max(abs(a - b) for a, b in zip(frames[-1], frames[0]))
    if seam > SEAM_JUMP_LIMIT:
        problems.append(f"seam jump {seam:.3f} of full scale: audible click; cut at a zero "
                        "crossing or crossfade the end into the start")
    tail = 0
    for frame in reversed(frames):
        if max(abs(v) for v in frame) > SILENCE_LEVEL:
            break
        tail += 1
    tail_ms = tail * 1000 / rate
    if tail_ms > TAIL_SILENCE_MS:
        problems.append(f"{tail_ms:.0f} ms of silence at the end: render with the loop option "
                        "(LMMS -l) or trim to the bar line")
    clipped = sum(1 for f in frames for v in f if abs(v) >= CLIP_LEVEL)
    if clipped:
        problems.append(f"{clipped} clipped samples")
    result = {"rate": rate, "channels": len(frames[0]), "samples": len(frames),
              "seconds": round(len(frames) / rate, 4), "seam_jump": round(seam, 4),
              "tail_silence_ms": round(tail_ms, 1), "clipped_samples": clipped}
    if bpm and bars:
        expected = bars * beats_per_bar * 60.0 / bpm * rate
        error_ms = (len(frames) - expected) * 1000 / rate
        result.update(expected_samples=round(expected), length_error_ms=round(error_ms, 2))
        if abs(len(frames) - expected) > 1 and abs(error_ms) > LENGTH_TOLERANCE_MS:
            problems.append(f"length is {error_ms:+.1f} ms off {bars:g} bars at {bpm:g} BPM: the "
                            "loop will drift against the beat")
    result["problems"] = problems
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--bpm", type=float)
    parser.add_argument("--bars", type=float)
    parser.add_argument("--beats-per-bar", type=float, default=4.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    source = Path(args.file)
    if not source.is_file():
        print(f"Not found: {source}", file=sys.stderr)
        return 2
    try:
        frames, rate = read_samples(decode(source))
    except FileNotFoundError:
        print("ffmpeg is needed to read non-WAV files.", file=sys.stderr)
        return 3
    except (wave.Error, ValueError, EOFError, subprocess.CalledProcessError) as exc:
        print(f"Could not read {source.name}: {exc}", file=sys.stderr)
        return 2
    if not frames:
        print("The file has no audio.", file=sys.stderr)
        return 2
    report = {"file": str(source), **analyse(frames, rate, args.bpm, args.bars,
                                             args.beats_per_bar)}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(("PASS " if not report["problems"] else "FAIL ") + json.dumps(
            {k: v for k, v in report.items() if k != "problems"}))
        for problem in report["problems"]:
            print(f"- {problem}")
    return 0 if not report["problems"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
