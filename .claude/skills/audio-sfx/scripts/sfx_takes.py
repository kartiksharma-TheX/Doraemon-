"""Real recordings for sfx_kit.py: ForjIA's own CC0 library, and any audio file of the game.

The library is assets/recordings/: short dry takes in Ogg Vorbis, with index.json giving what each
one is, who recorded it and where it came from. They are read with ffmpeg. No command line here;
`sfx_kit.py list` shows the takes.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from array import array
from functools import cache
from pathlib import Path

import sfx_dsp as dsp

FOLDER = Path(__file__).resolve().parents[1] / "assets" / "recordings"


class MissingTool(Exception):
    pass


@cache
def index() -> dict:
    return json.loads((FOLDER / "index.json").read_text(encoding="utf-8"))["takes"]


def files(take: str) -> list[Path]:
    """The files of a library take, or the one file a path names. Empty when there is none."""
    if take in index():
        return [FOLDER / entry["file"] for entry in index()[take]["files"]]
    path = Path(take)
    return [path] if path.suffix and path.is_file() else []


def available() -> bool:
    return shutil.which("ffmpeg") is not None


@cache
def read(path: Path) -> list[float]:
    """The recording as mono samples at the kit's rate."""
    if not available():
        raise MissingTool("ffmpeg is needed to read recordings; `forjia setup` installs it")
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-ac", "1", "-ar", str(dsp.RATE),
         "-f", "s16le", "-"], capture_output=True, check=False, timeout=120)
    if result.returncode or not result.stdout:
        reason = result.stderr.decode("utf-8", "replace").strip()[-200:]
        raise OSError(f"ffmpeg cannot read {path}: {reason}")
    values = array("h")
    values.frombytes(result.stdout[:len(result.stdout) // 2 * 2])
    return [v / 32768 for v in values]


def played(signal: list[float], speed: float) -> list[float]:
    """Play faster and higher (speed over 1) or slower and lower, as tape does."""
    if abs(speed - 1) < 1e-4:
        return signal[:]
    if speed > 1:
        signal = dsp.filtered(signal, "low", dsp.RATE * 0.47 / speed)
    out, last = [], len(signal) - 1
    for i in range(int(last / speed)):
        spot = i * speed
        k = int(spot)
        t, b, c = spot - k, signal[k], signal[k + 1]
        a, d = signal[k - 1] if k else b, signal[k + 2] if k + 2 <= last else c
        out.append(b + 0.5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d
                                               + t * (3 * (b - c) + d - a))))
    return out


def recording(layer: dict, size: float, rng, last: dict) -> list[float]:
    """One take of a `recording` layer: never the same take twice in a row."""
    choices = files(layer["take"])
    fresh = [f for f in choices if f != last.get(layer["take"])] or choices
    chosen = last[layer["take"]] = rng.choice(fresh)
    signal = read(chosen)
    if "part" in layer:
        start, end = (dsp.seconds(v) for v in layer["part"])
        signal = signal[start:end]
    vary = layer.get("vary", 0.6)
    semitones = layer.get("pitch", 0) + rng.uniform(-vary, vary)
    signal = played(signal, 2 ** (semitones / 12) * size ** -0.35)
    if layer.get("reverse"):
        signal.reverse()
    if "band" in layer:
        signal = dsp.banded(signal, layer["band"], layer.get("band_end"))
    if "env" in layer:
        shape = dsp.envelope(len(signal), *layer["env"])
        signal = [a * b for a, b in zip(signal, shape)]
    edge = min(144, len(signal) // 4)  # 3 ms, so a cut inside a recording does not click
    for i in range(edge):
        signal[i] *= i / edge
        signal[-1 - i] *= i / edge
    return signal
