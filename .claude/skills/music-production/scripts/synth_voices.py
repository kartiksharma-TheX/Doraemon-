"""The built-in instruments of midi_song.py: a studio set and a chip set, with nothing installed.

studio  stereo. Each General MIDI family is a band-limited wavetable voice (its own overtones,
        body resonances, brightness that fades, detuned copies, vibrato) or a plucked string
        (Karplus-Strong), with a drum kit, an echo and a room. Every tail that passes the loop end
        rings into the loop start, so a loop has no gap and no cut reverb.
chip    mono. Pulse waves with four duty cycles, a stepped triangle for the bass, and shift-register
        noise for the drums, with 16 volume levels and no room, like an 8-bit console.

render() returns the channels; the same song always gives the same samples. Standard library only.
"""

from __future__ import annotations

import math
import random
from array import array

RATE = 44100
TAU = 2 * math.pi
SIZE = 2048  # wavetable length
SOUNDS = ("studio", "chip")
SOFT_START = 48  # samples (1 ms), so a loop that opens on a note does not click at the seam
ROOM = {"none": 0.0, "room": 0.7, "hall": 2.0, "cathedral": 3.6}  # ring to -60 dB in seconds
COMBS, ALLPASSES = (1557, 1617, 1491, 1422, 1277, 1356), (556, 441)  # as in Freeverb


def saw(h: int) -> float:
    return 1 / h


def odd(h: int) -> float:
    return 1 / h if h % 2 else 0.04 / h


def drawbars(h: int) -> float:
    return {1: 1, 2: 0.8, 3: 0.6, 4: 0.45, 6: 0.3, 8: 0.3}.get(h, 0)


def few(h: int) -> float:
    return 1 / h ** 2.2


# Voices: overtones, body resonances (Hz, gain, width), bright and dark overtone limits (Hz),
# seconds to fade from bright to dark, attack, decay (0 = held), release, copies, detune, vibrato
# (depth, Hz), breath noise, room send, gain. Values set by comparing spectra (common practice).
VOICES = {
    "piano": (saw, (), 5200, 900, 0.5, 0.002, 2.6, 0.18, 2, 0.0007, (0, 0), 0.02, 0.3, 1.0),
    "epiano": (few, ((1800, 1.5, 700),), 4200, 700, 0.35, 0.002, 2.2, 0.2, 2, 0.001,
               (0, 0), 0.0, 0.3, 1.0),
    "bell": (lambda h: {1: 1, 3: 0.5, 4: 0.6, 7: 0.35, 11: 0.2}.get(h, 0), (), 12000, 1500, 0.6,
             0.001, 1.9, 0.6, 2, 0.0012, (0, 0), 0.0, 0.45, 0.8),
    "organ": (drawbars, (), 9000, 9000, 1, 0.012, 0, 0.07, 2, 0.0015, (0.0025, 5.8), 0.0,
              0.35, 0.7),
    "strings": (saw, ((480, 1.2, 180), (1150, 0.9, 350), (2700, 0.8, 700)), 6500, 4200, 1.2, 0.11,
                0, 0.32, 5, 0.0055, (0.0028, 5.3), 0.012, 0.5, 0.7),
    "choir": (saw, ((620, 4, 110), (1080, 2.6, 130), (2650, 1.5, 200), (3300, 0.8, 250)), 4500,
              3600, 1.5, 0.16, 0, 0.4, 5, 0.007, (0.004, 5.0), 0.03, 0.6, 0.8),
    "brass": (saw, ((900, 1.4, 500),), 6000, 2600, 0.35, 0.035, 0, 0.09, 3, 0.0022, (0.002, 5.2),
              0.006, 0.4, 0.8),
    "reed": (odd, ((1300, 1.6, 400), (3000, 1.0, 600)), 6000, 4200, 0.5, 0.03, 0, 0.07, 1, 0,
             (0.0035, 5.2), 0.02, 0.4, 0.8),
    "flute": (few, (), 4000, 2600, 0.4, 0.05, 0, 0.09, 1, 0, (0.004, 5.0), 0.09, 0.45, 0.9),
    "lead": (saw, (), 9500, 3200, 0.45, 0.006, 0, 0.09, 5, 0.0065, (0.002, 5.5), 0.0, 0.3, 0.7),
    "pad": (saw, (), 2600, 1100, 2.4, 0.35, 0, 0.7, 5, 0.009, (0.001, 0.7), 0.004, 0.6, 0.7),
    "bass": (saw, (), 2600, 320, 0.28, 0.004, 0, 0.05, 1, 0, (0, 0), 0.0, 0.03, 1.15),
    "synthbass": (saw, ((160, 1.0, 90),), 3800, 420, 0.22, 0.003, 0, 0.045, 3, 0.004,
                  (0, 0), 0.0, 0.03, 1.1),
    "sfx": (few, ((900, 2, 300),), 7000, 1200, 1.5, 0.2, 0, 0.8, 5, 0.012, (0.003, 0.4), 0.05,
            0.7, 0.6),
}
# Plucked strings: seconds to -60 dB, brightness 0-1, room send, gain
PLUCKED = {"guitar": (2.2, 0.55, 0.3, 1.0), "steel": (2.8, 0.8, 0.3, 1.0),
           "muted": (0.35, 0.4, 0.15, 1.0), "harp": (2.6, 0.45, 0.5, 1.0),
           "pizzicato": (0.45, 0.35, 0.4, 1.0), "koto": (1.4, 0.9, 0.35, 1.0)}
FAMILIES = ("piano", "bell", "organ", "guitar", "bass", "strings", "strings", "brass", "reed",
            "flute", "lead", "pad", "sfx", "koto", "bell", "sfx")
PROGRAMS = {4: "epiano", 5: "epiano", 6: "harp", 7: "koto", 25: "steel", 26: "muted", 27: "steel",
            28: "muted", 38: "synthbass", 39: "synthbass", 45: "pizzicato", 46: "harp",
            52: "choir", 53: "choir", 54: "choir", 91: "choir"}
INSTRUMENTS = tuple(VOICES) + tuple(PLUCKED)


def instrument(track: dict) -> str:
    """The voice of a track: its own `instrument`, or the one for its General MIDI program."""
    named = track.get("instrument")
    if named:
        if named not in INSTRUMENTS:
            raise ValueError(f"instrument {named!r} is not one of {', '.join(INSTRUMENTS)}")
        return named
    program = int(track.get("program", 0)) & 0x7F
    return PROGRAMS.get(program, FAMILIES[program // 8])


def check(song: dict) -> None:
    """Refuse a bad instrument, room or mix value before anything is written."""
    if song.get("room", "room") not in ROOM:
        raise ValueError(f"room must be one of {', '.join(ROOM)}")
    if song.get("sound", "studio") not in SOUNDS:
        raise ValueError(f"sound must be one of {', '.join(SOUNDS)}")
    for track in song.get("tracks", []):
        instrument(track)
        for key, low, high in (("pan", -1, 1), ("gain", 0, 4), ("reverb", 0, 1), ("echo", 0, 0.9)):
            value = track.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not (
                    low <= value <= high):
                raise ValueError(f"track {track.get('name', '?')}: {key} must be {low} to {high}")


def frequency(note: int) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


class Kit:
    """Wavetables and finished notes, kept because songs repeat them."""

    def __init__(self) -> None:
        self.tables: dict = {}
        self.notes: dict = {}
        self.sine = [math.sin(TAU * i / SIZE) for i in range(SIZE)]

    def table(self, name: str, freq: float, limit: float) -> list[float]:
        shape, body = VOICES[name][0], VOICES[name][1]
        top = max(1, min(80, int(min(RATE * 0.45, limit * 2.5) / freq)))
        key = (name, round(freq, 2), round(limit))
        if key not in self.tables:
            out, total = [0.0] * SIZE, 0.0
            for h in range(1, top + 1):
                hz = freq * h
                gain = shape(h) / (1 + (hz / max(limit, freq * 1.2)) ** 4)
                if body:
                    gain *= 0.25 + sum(g * math.exp(-((hz - f) / w) ** 2 / 2) for f, g, w in body)
                if gain < 1e-4:
                    continue
                total += gain * gain
                sine, spot = self.sine, (h * h * 37) % SIZE  # spread phases: a lower peak
                for i in range(SIZE):
                    out[i] += gain * sine[(spot + i * h) % SIZE]
            scale = 1 / math.sqrt(total or 1)
            self.tables[key] = [v * scale for v in out]
        return self.tables[key]

    def note(self, name: str, pitch: int, length: int, level: int) -> tuple[list, list]:
        key = (name, pitch, length, level)
        if key not in self.notes:
            rng = random.Random(repr(key))
            self.notes[key] = (self.pluck(name, pitch, length, level, rng) if name in PLUCKED
                               else self.voice(name, pitch, length, level, rng))
        return self.notes[key]

    def voice(self, name: str, pitch: int, length: int, level: int, rng) -> tuple[list, list]:
        (_, _, bright, dark, fade, attack, decay, release, copies, detune, vibrato, breath, _,
         _) = VOICES[name]
        freq, force = frequency(pitch), level / 8
        count = length + int(release * RATE)
        first = self.table(name, freq, max(freq * 2, bright * (0.35 + 0.65 * force)))
        last = self.table(name, freq, max(freq * 1.5, dark * (0.5 + 0.5 * force)))
        depth, speed = vibrato
        left, right = [0.0] * count, [0.0] * count
        ring = decay * (220 / freq) ** 0.35 if decay else 0
        morph = [math.exp(-i * 64 / RATE / fade) for i in range(count // 64 + 1)]
        bend = [1 + depth * min(1, i * 64 / RATE / 0.4) * math.sin(TAU * speed * i * 64 / RATE)
                for i in range(count // 64 + 1)] if depth else None
        for copy in range(copies):
            place = 0 if copies == 1 else 2 * copy / (copies - 1) - 1
            step = freq * (1 + place * detune) / RATE * SIZE
            phase = rng.random() * SIZE
            side = place * (0.35 if copy % 2 else -0.35)  # sharp and flat copies on both sides
            to_left, to_right = 0.5 - side, 0.5 + side
            for block in range(0, count, 64):
                mix = morph[block // 64]
                rest, move = 1 - mix, step * bend[block // 64] if bend else step
                for i in range(block, min(block + 64, count)):
                    spot = int(phase) % SIZE
                    value = first[spot] * mix + last[spot] * rest
                    phase += move
                    left[i] += value * to_left
                    right[i] += value * to_right
        scale = (0.35 + 0.65 * force) * force / math.sqrt(copies)
        rise, fall = max(1, int(attack * RATE)), max(1, count - length)
        drop = 10 ** (-3 / (ring * RATE)) if ring else 1.0
        amp, air = scale, 0.0
        for i in range(count):
            env = amp
            if i < rise:
                env *= i / rise
            if i >= length:
                env *= (1 - (i - length) / fall) ** 2
            if breath:
                air += 0.25 * (rng.random() * 2 - 1 - air)
                hiss = breath * air * 3
                left[i] = (left[i] + hiss) * env
                right[i] = (right[i] + hiss) * env
            else:
                left[i] *= env
                right[i] *= env
            amp *= drop
        return left, right

    def pluck(self, name: str, pitch: int, length: int, level: int, rng) -> tuple[list, list]:
        ring, bright, _, _ = PLUCKED[name]
        freq, force = frequency(pitch), level / 8
        count = length + int(min(ring, 0.25) * RATE)
        period = RATE / freq - 0.5  # the averaging filter below adds half a sample
        size = max(2, int(period))
        frac = period - size
        tune = (1 - frac) / (1 + frac)
        smooth, held, line = 0.15 + 0.85 * bright * (0.5 + 0.5 * force), 0.0, []
        for _ in range(size):
            held += smooth * (rng.random() * 2 - 1 - held)
            line.append(held)
        mean = sum(line) / size
        pick = max(1, size // 5)  # where the finger meets the string
        line = [line[i] - mean - 0.7 * (line[i - pick] - mean) for i in range(size)]
        peak = max(map(abs, line)) or 1.0
        feed = 10 ** (-3 / (ring * (220 / freq) ** 0.3 * freq))
        out, spot, before, x1, y1 = [], 0, 0.0, 0.0, 0.0
        fall, gain = count - length, force / peak * 0.9
        for i in range(count):
            value = line[spot]
            average = 0.5 * (value + before) * feed
            before = value
            y1 = tune * average + x1 - tune * y1  # all-pass: the fraction of a sample in tune
            x1 = average
            line[spot] = y1
            spot = spot + 1 if spot + 1 < size else 0
            out.append(value * gain * min(1.0, i / SOFT_START)
                       * (1.0 if i < length else (1 - (i - length) / fall) ** 2))
        return out, out


def drum_hit(note: int, level: int) -> tuple[list[float], float]:
    """One hit of the drum kit and its place from left (-1) to right (1)."""
    rng, force = random.Random(note * 31 + level), level / 8
    kick, snare = note in (35, 36), note in (37, 38, 39, 40)
    hat, tom = note in (42, 44, 46), note in (41, 43, 45, 47, 48, 50)
    seconds = (0.42 if kick else 0.26 if snare else (0.3 if note == 46 else 0.07) if hat
               else 0.4 if tom else 1.3 if note in (49, 52, 55, 57) else 0.5 if note in (51, 53, 59)
               else 0.12)
    count, out = int(seconds * RATE), []
    phase, low, before, high = 0.0, 0.0, 0.0, 0.0
    base = 48 if kick else 185 if snare else 82 * 2 ** ((note - 41) / 12) if tom else 800
    ringing = [rng.uniform(3000, 11000) * TAU / RATE for _ in range(5)]
    for i in range(count):
        t, left = i / RATE, 1 - i / count
        white = rng.random() * 2 - 1
        if kick:
            phase += TAU * (base + 210 * math.exp(-t * 55) + 55 * math.exp(-t * 14)) / RATE
            low += 0.3 * (white - low)
            value = math.sin(phase) * left ** 2 + low * math.exp(-t * 350) * 0.7
        elif snare:
            phase += TAU * (base + 70 * math.exp(-t * 60)) / RATE
            high = 0.75 * (high + white - before)
            value = (0.55 * math.sin(phase) * math.exp(-t * 22)
                     + (0.45 * high + 0.25 * white) * math.exp(-t * 17))
        elif tom:
            phase += TAU * base * (1 + 0.5 * math.exp(-t * 18)) / RATE
            value = math.sin(phase) * left ** 2 + white * math.exp(-t * 120) * 0.2
        elif hat or seconds > 0.3:  # cymbals: filtered noise and a few ringing partials
            high = 0.45 * (high + white - before)
            ring = sum(math.sin(w * i) for w in ringing) * 0.07
            value = (high + ring) * math.exp(-t * (5 / seconds))
        else:
            phase += TAU * base / RATE
            value = (0.6 * math.sin(phase) + 0.4 * white) * math.exp(-t * 45)
        before = white
        out.append(value * force * (1.0 if kick else 0.75 if snare or tom else 0.42)
                   * min(1.0, i / SOFT_START, (count - i) / 200))
    place = 0 if kick or snare else 0.35 if hat else (note - 45) / 12 if tom else -0.4
    return out, place


def chip_note(program: int, pitch: int, length: int, level: int) -> list[float]:
    freq, volume = frequency(pitch), max(1, round(level * 15 / 8))
    bass, bell = 32 <= program < 40, program < 16 or program >= 112 or 24 <= program < 32
    duty = (0.5, 0.25, 0.125, 0.75)[program % 4]
    out, phase, step = [], 0.0, freq / RATE
    fall = max(1, int(0.004 * RATE))
    for i in range(length):
        if bass:  # 32-step triangle, always at full volume as on the hardware
            stair = int(phase * 32)
            value = ((stair if stair < 16 else 31 - stair) - 7.5) / 7.5 * 0.9
        else:
            now = volume
            if bell:
                now = volume * math.exp(-i / RATE * 5)
            elif i > length * 0.7:
                now = volume * 0.7
            value = (1 if phase < duty else -1) * round(now) / 15 * 0.5
        if length - i < fall:
            value *= (length - i) / fall
        out.append(value * min(1.0, i / SOFT_START))
        t = i / RATE
        phase += step * (1 + 0.006 * math.sin(TAU * 6 * t) if t > 0.25 and not bass else 1)
        phase -= int(phase)
    return out


def chip_drum(note: int, level: int) -> list[float]:
    kick, hat = note in (35, 36), note in (42, 44, 46)
    seconds, rate = (0.1, 0) if kick else (0.04, 22000) if hat else (0.14, 9000)
    if note in (46, 49, 51, 57):
        seconds, rate = 0.3, 16000
    register, held, due, phase, out = 1, 1.0, 0.0, 0.0, []
    count = int(seconds * RATE)
    for i in range(count):
        volume = round(level * 15 / 8 * (1 - i / count) ** 1.5) / 15
        if kick:
            phase += (50 + 190 * (1 - i / count) ** 3) / RATE
            stair = int(phase % 1 * 32)
            out.append(((stair if stair < 16 else 31 - stair) - 7.5) / 7.5 * (1 - i / count))
            continue
        if i >= due:
            bit = (register ^ (register >> 1)) & 1
            register = (register >> 1) | (bit << 14)
            held, due = (1.0 if register & 1 else -1.0), due + RATE / rate
        out.append(held * volume * (0.3 if hat else 0.5))
    for i in range(SOFT_START):
        out[i] *= i / SOFT_START
    return out


def add(target: array, part: list[float], start: int, gain: float, loop: bool) -> None:
    size = len(target)
    for i, value in enumerate(part, start):
        if i >= size:
            if not loop:
                break
            i %= size  # the tail rings into the start of the loop
        target[i] += value * gain


def echo(left: array, right: array, delay: int, mix: float, loop: bool) -> None:
    """Three repeats that swap sides."""
    size, dry_left, dry_right = len(left), left[:], right[:]
    for turn in range(1, 4):
        gain, shift = mix * 0.5 ** (turn - 1), delay * turn
        a, b = (dry_right, dry_left) if turn % 2 else (dry_left, dry_right)
        for i in range(size if loop else max(0, size - shift)):
            spot = (i + shift) % size
            left[spot] += a[i] * gain
            right[spot] += b[i] * gain


def room(signal: array, ring: float, side: int, loop: bool) -> list[float]:
    """The diffuse sound of a room. A loop is played twice and the second pass kept, so the tail
    of the end is already ringing at the start."""
    passes = 2 if loop else 1
    size = len(signal)
    warm = 0 if not loop else max(0, size - int(ring * 1.2 * RATE))  # only the tail matters
    source = [*signal[warm:], *signal] if passes == 2 else list(signal)
    out = [0.0] * len(source)
    for length in COMBS:
        length += side * 23
        feed, buffer, held, spot = 10 ** (-3 * length / (ring * RATE)), [0.0] * length, 0.0, 0
        for i, value in enumerate(source):
            y = buffer[spot]
            held = y * 0.65 + held * 0.35
            buffer[spot] = value + held * feed
            out[i] += y
            spot = spot + 1 if spot + 1 < length else 0
    for length in ALLPASSES:
        length += side * 23
        buffer, spot = [0.0] * length, 0
        for i, value in enumerate(out):
            y = buffer[spot]
            buffer[spot] = value + y * 0.5
            out[i] = y - value
            spot = spot + 1 if spot + 1 < length else 0
    return out[len(out) - size:]


def notes_of(song: dict, to_pitch) -> list[tuple]:
    bpm = float(song.get("bpm", 120))
    out = []
    for index, track in enumerate(song["tracks"]):
        channel = int(track.get("channel", index if index < 9 else index + 1))
        for note in track.get("notes", []):
            level = max(1, min(8, round((int(note[3]) if len(note) > 3 else 90) / 16)))
            out.append((index, channel == 9, int(float(note[0]) * 60 / bpm * RATE),
                        max(1, int(float(note[1]) * 60 / bpm * RATE)), to_pitch(note[2]), level))
    return out


def render(song: dict, count: int, to_pitch, sound: str) -> list[array]:
    """The song as one (chip) or two (studio) channels of `count` samples, not yet scaled."""
    loop, tracks = bool(song.get("bars")), song["tracks"]
    if sound == "chip":
        out, hits = array("d", bytes(8 * count)), {}
        for index, drums, start, length, pitch, level in notes_of(song, to_pitch):
            program = int(tracks[index].get("program", 0))
            key = (drums, program, pitch, length, level)
            if key not in hits:
                hits[key] = (chip_drum(pitch, level) if drums
                             else chip_note(program, pitch, length, level))
            add(out, hits[key], start, float(tracks[index].get("gain", 1)), loop)
        return [out]
    kit = Kit()
    main = [array("d", bytes(8 * count)) for _ in range(2)]
    wet = [array("d", bytes(8 * count)) for _ in range(2)]
    beds: dict[int, list[array]] = {}
    drums_made: dict = {}
    for index, drums, start, length, pitch, level in notes_of(song, to_pitch):
        track = tracks[index]
        gain = float(track.get("gain", 1))
        if drums:
            if (pitch, level) not in drums_made:
                drums_made[pitch, level] = drum_hit(pitch, level)
            hit, place = drums_made[pitch, level]
            left = right = hit
            send = 0.02 if pitch in (35, 36) else 0.16
        else:
            name = instrument(track)
            left, right = kit.note(name, pitch, length, level)
            place = max(-1.0, min(1.0, float(track.get("pan", 0))))
            send, own = (PLUCKED[name][2:] if name in PLUCKED else VOICES[name][12:])
            gain *= own * 0.5
        send = float(track.get("reverb", send))
        target = main
        if track.get("echo"):
            target = beds.setdefault(index, [array("d", bytes(8 * count)) for _ in range(2)])
        for side, part in enumerate((left, right)):
            level_side = gain * (1 - max(0.0, place if side == 0 else -place) * 0.8)
            add(target[side], part, start, level_side, loop)
            if send:
                add(wet[side], part, start, level_side * send, loop)
    beat = 60 / float(song.get("bpm", 120)) * RATE
    for index, bed in beds.items():
        echo(bed[0], bed[1], max(1, int(beat * 0.75)), float(tracks[index]["echo"]), loop)
        for side in range(2):
            for i, value in enumerate(bed[side]):
                main[side][i] += value
    ring = ROOM[song.get("room", "room")]
    if ring:
        for side in range(2):
            for i, value in enumerate(room(wet[side], ring, side, loop)):
                main[side][i] += value * 0.22
    return main
