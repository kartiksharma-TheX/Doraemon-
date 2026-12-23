#!/usr/bin/env python3
"""Write a song the agent composed as a Standard MIDI File and render it to WAV, no window.

Usage:
  python midi_song.py SONG.json --out song.mid [--render song.wav] [--soundfont FILE.sf2]
                      [--synth auto|fluidsynth|builtin] [--sound studio|chip]
                      [--stems DIR] [--dry-run]

SONG.json:
  {"bpm": 110, "time_signature": [4, 4], "bars": 8,
   "tracks": [{"name": "lead", "program": 80, "channel": 0,
               "notes": [[0, 1, "E4", 96], [1, 0.5, "G4"], ...]},     # beat, beats, pitch, vel
              {"name": "drums", "channel": 9, "notes": [[0, 0.25, 36], ...]}]}
Pitches are note names (C4 = 60) or MIDI numbers; channel 9 is General MIDI drums; program is
the General MIDI instrument number 0-127. Checks: notes inside the loop of `bars`, velocities
1-127, at most 16 channels, no overlapping notes of the same pitch on a track (they cut each
other off). For the built-in instruments a song may add "sound" (studio or chip) and "room" (none,
room, hall, cathedral), and a track "instrument" (a voice of synth_voices.py, such as pad,
strings, epiano, synthbass), "pan" -1 to 1, "gain", "reverb" 0 to 1 and "echo" 0 to 0.9.
--render runs `fluidsynth -ni -F WAV -r 44100 SOUNDFONT MIDI`; without
--soundfont it looks for FORJIA_SOUNDFONT and the usual system SoundFont paths. --synth builtin
renders with the instruments of synth_voices.py: a stereo studio set, or with --sound chip (or
"sound": "chip" in the song) the pulse, triangle and noise of an 8-bit console. A run never ends
without music because FluidSynth or a SoundFont is missing: `auto` (the default) uses FluidSynth
when both are found and the built-in instruments otherwise, and says so in `warnings`; chip music
always uses the built-in ones, because no SoundFont sounds like the hardware. --stems also
renders each track alone to DIR/<track>.wav; with `bars` set, every track ends on the loop end, so
stems and the mix have the same length. Prints one JSON object.
Exit codes: 0 ok, 1 a check or the render failed, 2 bad input, 3 `--synth fluidsynth` and
fluidsynth or the soundfont not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import array
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import traceback
import wave
from pathlib import Path

import synth_voices

TICKS = 480  # ticks per quarter note, common practice
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE_RE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d)$")
RENDER_TIMEOUT_S = 600
RATE = 44100  # Hz, the same rate as the FluidSynth render
PEAK = 0.89  # about -1 dBFS sample peak after the built-in render; common practice
SOUNDFONTS = ("/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/soundfonts/FluidR3_GM.sf2",
              "/usr/share/sounds/sf2/default-GM.sf2", "/usr/share/soundfonts/default.sf2",
              "/opt/homebrew/share/soundfonts/default.sf2",
              "/usr/local/share/soundfonts/default.sf2")


def pitch(value) -> int:
    if isinstance(value, int) and 0 <= value <= 127:
        return value
    match = NOTE_RE.match(str(value))
    if not match:
        raise ValueError(f"pitch {value!r} is not a note name like C4 or a number 0-127")
    letter, accidental, octave = match.groups()
    number = 12 * (int(octave) + 1) + NAMES[letter.upper()] + {"#": 1, "b": -1, "": 0}[accidental]
    if not 0 <= number <= 127:
        raise ValueError(f"pitch {value!r} is outside MIDI range")
    return number


def varlen(value: int) -> bytes:
    out = [value & 0x7F]
    while value > 0x7F:
        value >>= 7
        out.insert(0, (value & 0x7F) | 0x80)
    return bytes(out)


def track_chunk(events: list[tuple[int, bytes]], end: int = 0) -> bytes:
    body, last = b"", 0
    for tick, data in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80)):
        body += varlen(tick - last) + data
        last = tick
    body += varlen(max(0, end - last)) + b"\xff\x2f\x00"  # end of track on the loop end
    return b"MTrk" + struct.pack(">I", len(body)) + body


def build(song: dict) -> tuple[bytes, list[str], dict]:
    bpm = float(song.get("bpm", 120))
    numerator, denominator = song.get("time_signature", [4, 4])
    if not 20 <= bpm <= 300 or denominator not in (2, 4, 8, 16):
        raise ValueError("bpm must be 20-300 and the time signature denominator 2, 4, 8 or 16")
    beats_per_bar = numerator * 4 / denominator
    loop_beats = song.get("bars", 0) * beats_per_bar
    tempo = int(60_000_000 / bpm)
    meta = [(0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")),
            (0, b"\xff\x58\x04" + bytes([numerator, denominator.bit_length() - 1, 24, 8]))]
    end = int(loop_beats * TICKS)
    chunks, problems, channels = [track_chunk(meta, end)], [], set()
    for index, track in enumerate(song.get("tracks", [])):
        label = track.get("name", f"track {index + 1}")
        channel = int(track.get("channel", index if index < 9 else index + 1))
        if not 0 <= channel <= 15:
            raise ValueError(f"{label}: channel must be 0-15")
        channels.add(channel)
        events = [(0, b"\xff\x03" + varlen(len(label.encode())) + label.encode())]
        if channel != 9:
            events.append((0, bytes([0xC0 | channel, int(track.get("program", 0)) & 0x7F])))
        sounding: dict[int, float] = {}
        for note in sorted(track.get("notes", []), key=lambda n: n[0]):
            start, length, value = float(note[0]), float(note[1]), pitch(note[2])
            velocity = int(note[3]) if len(note) > 3 else 90
            if not 1 <= velocity <= 127 or length <= 0 or start < 0:
                problems.append(f"{label}: note {note} needs start >= 0, length > 0, "
                                "velocity 1-127")
                continue
            if loop_beats and start + length > loop_beats + 1e-9:
                problems.append(f"{label}: note {note} ends after the {song['bars']}-bar loop")
            if sounding.get(value, -1) > start + 1e-9:
                problems.append(f"{label}: {note[2]} at beat {start} overlaps the same pitch")
            sounding[value] = start + length
            on, off = int(start * TICKS), int((start + length) * TICKS)
            events += [(on, bytes([0x90 | channel, value, velocity])),
                       (off, bytes([0x80 | channel, value, 0]))]
        chunks.append(track_chunk(events, end))
    if not song.get("tracks"):
        raise ValueError("the song has no tracks")
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TICKS)
    seconds = (loop_beats or max((float(n[0]) + float(n[1]) for t in song["tracks"]
                                  for n in t.get("notes", [])), default=0)) * 60 / bpm
    return header + b"".join(chunks), problems, {"seconds": round(seconds, 2),
                                                 "channels": sorted(channels)}


def render(synth: str, soundfont: str, midi: Path, wav: Path) -> str | None:
    result = subprocess.run([synth, "-ni", "-F", str(wav), "-r", "44100", soundfont, str(midi)],
                            capture_output=True, text=True, timeout=RENDER_TIMEOUT_S, check=False)
    if result.returncode or not wav.is_file() or wav.stat().st_size <= 44:
        return f"fluidsynth did not write {wav.name}: " + (result.stderr or result.stdout)[-300:]
    return None


def builtin_render(song: dict, wav: Path, scale: float | None = None,
                   sound: str = "studio") -> float:
    """Render the song to a 16-bit WAV with the built-in instruments, deterministically.
    The mix is scaled to a -1 dBFS peak; stems pass the mix's scale so their balance stays."""
    numerator, denominator = song.get("time_signature", [4, 4])
    loop_beats = song.get("bars", 0) * numerator * 4 / denominator
    last = max((float(n[0]) + float(n[1]) for t in song["tracks"] for n in t.get("notes", [])),
               default=0)
    count = round((loop_beats or last) * 60 / float(song.get("bpm", 120)) * RATE)
    channels = synth_voices.render(song, count, pitch, sound)
    if scale is None:
        peak = max((max(map(abs, c), default=0.0) for c in channels), default=0.0)
        scale = PEAK / peak if peak else 1.0
    pcm = array.array("h", (int(max(-1.0, min(1.0, v * scale)) * 32767)
                            for frame in zip(*channels) for v in frame))
    if sys.byteorder == "big":
        pcm.byteswap()
    wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav), "wb") as out:
        out.setnchannels(len(channels))
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(pcm.tobytes())
    return scale


def find_soundfont(given: str | None) -> str | None:
    for candidate in (given, os.environ.get("FORJIA_SOUNDFONT"), *([] if given else SOUNDFONTS)):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("song")
    parser.add_argument("--out", required=True)
    parser.add_argument("--render")
    parser.add_argument("--soundfont")
    parser.add_argument("--synth", choices=("auto", "fluidsynth", "builtin"), default="auto")
    parser.add_argument("--sound", choices=synth_voices.SOUNDS,
                        help="built-in instruments; default: the song's `sound`, else studio")
    parser.add_argument("--stems", help="also render each track alone into this folder")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    warnings: list[str] = []

    def emit(ok: bool, summary: str, data: dict, code: int) -> int:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
        return code

    try:
        song = json.loads(Path(args.song).read_text(encoding="utf-8"))
        synth_voices.check(song)
        midi, problems, info = build(song)
    except (OSError, ValueError, TypeError, IndexError, KeyError) as exc:
        return emit(False, f"bad input: {exc}", {}, 2)
    if problems:
        return emit(False, f"{len(problems)} problem(s) in the song.", {"problems": problems}, 1)
    data = {"midi": args.out, **info, "dry_run": args.dry_run}
    if args.dry_run:
        return emit(True, f"Would write {args.out} ({info['seconds']} s).", data, 0)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_bytes(midi)
    if args.stems and not song.get("bars"):
        return emit(False, "--stems needs `bars` in the song, so every stem has its length",
                    data, 2)
    if not args.render:
        return emit(True, f"Wrote {args.out} ({info['seconds']} s).", data, 0)
    sound = args.sound or song.get("sound", "studio")
    if sound == "chip" and args.synth == "auto":
        args.synth = "builtin"
    synth = shutil.which("fluidsynth") if args.synth != "builtin" else None
    soundfont = find_soundfont(args.soundfont) if args.synth != "builtin" else None
    if args.synth == "fluidsynth" and not (synth and soundfont):
        return emit(False, "rendering needs fluidsynth on PATH and a SoundFont (--soundfont "
                    "FILE.sf2 or FORJIA_SOUNDFONT; tool-setup installs both), or --synth builtin",
                    data, 3)
    use_builtin = not (synth and soundfont)
    if use_builtin and args.synth == "auto":
        warnings.append("fluidsynth or a SoundFont was not found: rendered with the built-in "
                        "synthesiser; install them (tool-setup) for recorded instruments")
    data.update(wav=args.render, synth="builtin" if use_builtin else "fluidsynth")
    if use_builtin:
        data["sound"] = sound

    mix_scale: list[float] = []

    def render_one(part: dict, midi_path: Path, wav_path: Path) -> str | None:
        if use_builtin:
            mix_scale.append(builtin_render(part, wav_path, mix_scale[0] if mix_scale else None,
                                            sound))
            return None
        return render(synth, soundfont, midi_path, wav_path)

    error = render_one(song, Path(args.out), Path(args.render))
    if not error and args.stems:
        stems, data["stems"] = Path(args.stems), []
        stems.mkdir(parents=True, exist_ok=True)
        for track in song["tracks"]:
            name = re.sub(r"[^A-Za-z0-9_-]+", "_", track.get("name", "track"))
            # each stem keeps the song's length, so layers stay in sync in the engine
            solo = dict(song, tracks=[track])
            (stems / f"{name}.mid").write_bytes(build(solo)[0])
            error = render_one(solo, stems / f"{name}.mid", stems / f"{name}.wav")
            data["stems"].append(str(stems / f"{name}.wav"))
            if error:
                break
    if error:
        return emit(False, error, data, 1)
    return emit(True, f"Wrote {args.out} and rendered {args.render} ({data['synth']}).", data, 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
