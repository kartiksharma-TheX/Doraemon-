"""Signal building blocks for sfx_kit.py: sources, filters, rooms and finishes.

Every function works on plain lists of floats at RATE and takes a seeded random.Random, so the
same call always gives the same samples. Standard library only.
"""

from __future__ import annotations

import math
import random
from array import array

RATE = 48000
TAU = 2 * math.pi
BLOCK = 32  # samples between filter updates while a band sweeps
# Struck materials: base frequency (Hz), ring time to -60 dB (s) of the lowest mode, extra
# damping of the higher modes, and mode ratios. Ratios follow the shape of bars, plates and
# bells; the other values were set by comparing spectra (common practice).
MATERIALS = {
    "wood": (210, 0.16, 0.55, (1, 1.61, 2.57, 3.72, 5.1, 6.9, 9.3)),
    "hollow": (130, 0.28, 0.6, (1, 1.51, 2.3, 3.4, 4.9, 7.1)),
    "stone": (480, 0.07, 0.3, (1, 1.42, 2.1, 3.3, 4.7, 6.4, 8.8)),
    "metal": (390, 1.3, 0.1, (1, 1.49, 2.13, 2.76, 3.42, 4.5, 5.4, 6.7, 8.2, 10.9, 13.3)),
    "sheet": (170, 0.8, 0.12, (1, 1.33, 1.87, 2.41, 3.3, 4.21, 5.6, 7.3, 9.8, 12.1, 15.7)),
    "blade": (1150, 1.1, 0.12, (1, 1.51, 2.32, 2.76, 3.9, 5.41, 7.1, 8.93)),
    "glass": (1750, 0.5, 0.12, (1, 1.73, 2.32, 3.19, 4.25, 5.42, 7.0)),
    "ceramic": (820, 0.22, 0.2, (1, 1.66, 2.42, 3.6, 4.9, 6.8)),
    "coin": (2900, 0.6, 0.1, (1, 1.38, 2.09, 2.71, 3.8)),
    "bell": (520, 2.4, 0.35, (0.5, 1, 1.19, 1.5, 2, 2.51, 2.66, 3.01, 4.1, 5.4)),
    "plastic": (420, 0.06, 0.4, (1, 1.8, 2.9, 4.4, 6.3)),
    "flesh": (85, 0.09, 0.8, (1, 1.7, 2.6, 4.1)),
    "earth": (70, 0.11, 0.7, (1, 1.5, 2.3, 3.2, 4.6)),
}
# Rooms: late ring to -60 dB (s), high-frequency damping 0-1, first echoes as (ms, gain)
SPACES = {
    "room": (0.35, 0.45, ((7, 0.5), (13, 0.38), (21, 0.3), (29, 0.2))),
    "hall": (1.9, 0.35, ((19, 0.45), (31, 0.4), (47, 0.33), (71, 0.25))),
    "corridor": (0.9, 0.3, ((11, 0.6), (22, 0.5), (34, 0.42), (46, 0.34), (57, 0.27))),
    "street": (1.1, 0.6, ((43, 0.4), (88, 0.32), (131, 0.22), (210, 0.16))),
    "cave": (2.8, 0.5, ((37, 0.45), (79, 0.4), (127, 0.33), (189, 0.25))),
    "outdoors": (0.5, 0.75, ((90, 0.18), (170, 0.14), (290, 0.1))),
}
COMBS = (1557, 1617, 1491, 1422, 1277, 1356)  # samples at 44.1 kHz, as in Freeverb
ALLPASSES = (556, 441)


def seconds(samples: float) -> int:
    return max(1, int(samples * RATE))


def envelope(count: int, attack: float, hold: float, decay: float) -> list[float]:
    """Attack ramp, hold, then an exponential fall that reaches -60 dB after `decay` seconds."""
    a, h = int(attack * RATE), int(hold * RATE)
    out = [i / a for i in range(min(a, count))] if a else []
    out += [1.0] * min(h, count - len(out))
    left = count - len(out)
    if left > 0:
        step, value = 10 ** (-3 / max(1.0, decay * RATE)), 1.0
        for _ in range(left):
            out.append(value)
            value *= step
    fade = min(240, count)  # 5 ms so a cut envelope never clicks
    for i in range(fade):
        out[count - 1 - i] *= i / fade
    return out


def noise(count: int, color: str, rng: random.Random) -> list[float]:
    rand = rng.random
    white = [rand() * 2 - 1 for _ in range(count)]
    if color == "white":
        return white
    out, b0, b1, b2 = [], 0.0, 0.0, 0.0
    if color == "pink":  # Paul Kellet's economy filter
        for w in white:
            b0 = 0.99765 * b0 + w * 0.0990460
            b1 = 0.96300 * b1 + w * 0.2965164
            b2 = 0.57000 * b2 + w * 1.0526913
            out.append((b0 + b1 + b2 + w * 0.1848) * 0.25)
        return out
    for w in white:  # brown
        b0 = (b0 + 0.02 * w) / 1.02
        out.append(b0 * 3.5)
    return out


def biquad(kind: str, freq: float, q: float) -> tuple[float, float, float, float, float]:
    """Audio EQ Cookbook low-pass and high-pass, normalised."""
    w = TAU * min(max(freq, 12.0), RATE * 0.47) / RATE
    cos, alpha = math.cos(w), math.sin(w) / (2 * q)
    a0 = 1 + alpha
    if kind == "low":
        b0 = (1 - cos) / 2
        return b0 / a0, 2 * b0 / a0, b0 / a0, -2 * cos / a0, (1 - alpha) / a0
    b0 = (1 + cos) / 2
    return b0 / a0, -2 * b0 / a0, b0 / a0, -2 * cos / a0, (1 - alpha) / a0


def filtered(signal: list[float], kind: str, start: float, end: float | None = None,
             q: float = 0.707) -> list[float]:
    """Low- or high-pass whose cutoff glides from `start` to `end` Hz over the signal."""
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    count, push = len(signal), out.append
    glide = end is not None and abs(end - start) > 1
    b0, b1, b2, a1, a2 = biquad(kind, start, q)
    for block in range(0, count, BLOCK if glide else max(count, 1)):
        if glide:
            b0, b1, b2, a1, a2 = biquad(kind, start * (end / start) ** (block / count), q)
        for x in signal[block:block + BLOCK] if glide else signal:
            y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1, y2, y1 = x1, x, y1, y
            push(y)
    return out


def banded(signal: list[float], band, band_end=None, q: float = 0.707) -> list[float]:
    low, high = band
    low_end, high_end = band_end or band
    if low > 25 or low_end > 25:
        signal = filtered(signal, "high", max(low, 20), max(low_end, 20), q)
    if high < RATE * 0.45 or high_end < RATE * 0.45:
        signal = filtered(signal, "low", high, high_end, q)
    return signal


def strike(count: int, material: str, size: float, hardness: float, damp: float,
           rng: random.Random) -> list[float]:
    """An object hit once: decaying modes, plus the short noise of the contact."""
    base, ring, high_damp, ratios = MATERIALS[material]
    base, ring = base / size, ring * size ** 0.5 * (1 - damp)
    out = [0.0] * count
    contact = 1500 + 14000 * hardness ** 2  # a hard, short contact excites higher modes
    for ratio in ratios:
        freq = base * ratio * rng.uniform(0.985, 1.015)
        if freq > RATE * 0.45:
            continue
        gain = rng.uniform(0.55, 1.0) / (1 + (freq / contact) ** 2) / ratio ** 0.35
        life = max(0.004, ring / (1 + high_damp * (ratio - 1)))
        r = 10 ** (-3 / (life * RATE))
        k, r2 = 2 * r * math.cos(TAU * freq / RATE), r * r
        y1, y2 = gain * r * math.sin(TAU * freq / RATE), 0.0
        for i in range(min(count, int(life * RATE * 1.3))):
            out[i] += y1
            y1, y2 = k * y1 - r2 * y2, y1
    click = min(count, seconds(0.004 + 0.012 * (1 - hardness)))
    burst = banded(noise(click, "white", rng), (base * 1.5, contact))
    for i, (value, level) in enumerate(zip(burst, envelope(click, 0, 0, click / RATE))):
        out[i] += value * level * (0.4 + 0.5 * hardness)
    return out


def tone(count: int, wave: str, start: float, end: float, vibrato, fm, voices: int,
         detune: float, rng: random.Random) -> list[float]:
    """An oscillator with a pitch glide, vibrato, FM and detuned copies. Saw and square have
    their steps smoothed (PolyBLEP), so high notes do not alias."""
    out = [0.0] * count
    depth, speed = vibrato
    ratio, index = fm
    sin = math.sin
    for voice in range(voices):
        spread = 0.0 if voices == 1 else detune * (2 * voice / (voices - 1) - 1)
        phase, mod = rng.random() if voices > 1 else 0.0, 0.0
        freq, factor = start * (1 + spread), (end / start) ** (1 / max(1, count - 1))
        for i in range(count):
            step = freq / RATE
            if depth:
                step *= 1 + depth * sin(TAU * speed * i / RATE)
            freq *= factor
            phase += step
            phase -= int(phase)
            if wave == "sine":
                if index:
                    mod += step * ratio
                    fall = index * (1 - i / count)
                    out[i] += sin(TAU * (phase + fall * sin(TAU * mod) / TAU))
                else:
                    out[i] += sin(TAU * phase)
            elif wave == "triangle":
                out[i] += 4 * abs(phase - 0.5) - 1
            elif wave == "saw":
                out[i] += 2 * phase - 1 - blep(phase, step)
            else:  # square
                half = phase + 0.5 if phase < 0.5 else phase - 0.5
                out[i] += (1.0 if phase < 0.5 else -1.0) + blep(phase, step) - blep(half, step)
    scale = 1 / math.sqrt(voices)
    return [v * scale for v in out]


def blep(phase: float, step: float) -> float:
    if phase < step:
        t = phase / step
        return t + t - t * t - 1
    if phase > 1 - step:
        t = (phase - 1) / step
        return t * t + t + t + 1
    return 0.0


def grains(count: int, per_second: float, length_ms, band, rng: random.Random,
           thin_out: bool = False) -> list[float]:
    """Many tiny noisy impacts at random times: gravel, rain drops, fire crackle, debris."""
    out = [0.0] * count
    for _ in range(max(1, round(per_second * count / RATE))):
        spot = rng.random() ** (2.2 if thin_out else 1.0)  # thin_out: most of them come early
        start, size = int(spot * count), seconds(rng.uniform(*length_ms) / 1000)
        freq = band[0] * (band[1] / band[0]) ** rng.random()
        gain = rng.random() ** 2.5 + 0.05  # a few loud ones, many quiet ones
        r = 10 ** (-3 / size)
        k, r2 = 2 * r * math.cos(TAU * freq / RATE), r * r
        y1, y2, rough = 0.0, 0.0, rng.uniform(0.3, 1.0)
        for i in range(start, min(count, start + size)):
            kick = (rng.random() * 2 - 1) * rough if i - start < size * 0.4 else 0.0
            y1, y2 = k * y1 - r2 * y2 + kick * 0.3, y1
            out[i] += gain * y1
    return out


def bubbles(count: int, per_second: float, band, rng: random.Random) -> list[float]:
    """Air bubbles in liquid: short sines whose pitch rises as they reach the surface."""
    out = [0.0] * count
    for _ in range(max(1, round(per_second * count / RATE))):
        start = rng.randrange(count)
        freq = band[0] * (band[1] / band[0]) ** rng.random()
        size = seconds(rng.uniform(9, 22) / freq ** 0.75)
        gain, phase, rise = rng.random() ** 2 + 0.05, 0.0, rng.uniform(0.2, 1.1)
        for i in range(min(size, count - start)):
            t = i / size
            phase += TAU * freq * (1 + rise * t * t) / RATE
            out[start + i] += gain * math.sin(phase) * min(1.0, i / 40) * (1 - t) ** 2
    return out


def pulses(count: int, start: float, end: float, rough: float, band,
           rng: random.Random) -> list[float]:
    """Combustion or motor pulses: a low burst per firing, uneven by `rough`, through a body."""
    out = [0.0] * count
    spot = 0.0
    while spot < count:
        rate = start + (end - start) * spot / count
        size = int(RATE / rate * 0.8)
        gain = 1 + rough * rng.uniform(-1, 1)
        for i in range(min(size, count - int(spot))):
            t = i / size
            out[int(spot) + i] += gain * math.sin(TAU * t * 1.5) * (1 - t) ** 2 * (
                1 + 0.5 * rough * (rng.random() * 2 - 1))
        spot += RATE / rate * (1 + 0.12 * rough * rng.uniform(-1, 1))
    return banded(out, band)


def space(signal: list[float], name: str, mix: float, side: int = 0) -> list[float]:
    """Put a sound in a place: first echoes, then a diffuse tail. Returns a longer signal."""
    ring, damp, echoes = SPACES[name]
    tail = seconds(ring * 1.1)
    dry = signal + [0.0] * tail
    count = len(dry)
    wet = [0.0] * count
    for ms, gain in echoes:
        shift = int((ms + side * 1.7) * RATE / 1000)
        for i in range(shift, count):
            wet[i] += dry[i - shift] * gain
    late = [0.0] * count
    for length in COMBS:
        size = int(length * RATE / 44100) + side * 23
        feed = 10 ** (-3 * size / (ring * RATE))
        buffer, held, spot, keep = [0.0] * size, 0.0, 0, 1 - damp
        for i, value in enumerate(wet):
            y = buffer[spot]
            held = y * keep + held * damp
            buffer[spot] = value * 0.3 + held * feed
            late[i] += y
            spot = spot + 1 if spot + 1 < size else 0
    for length in ALLPASSES:
        size = int(length * RATE / 44100) + side * 23
        buffer, spot = [0.0] * size, 0
        for i, value in enumerate(late):
            y = buffer[spot]
            buffer[spot] = value + y * 0.5
            late[i] = y - value
            spot = spot + 1 if spot + 1 < size else 0
    return [d + mix * (w * 0.6 + tail_ * 0.55) for d, w, tail_ in zip(dry, wet, late)]


def drive(signal: list[float], amount: float) -> list[float]:
    """Soft saturation: denser and louder without clipping."""
    gain = 1 + 9 * amount
    peak = max(map(abs, signal), default=0.0) or 1.0
    return [math.tanh(v * gain / peak) for v in signal]


def crush(signal: list[float], rate: int, levels: int) -> list[float]:
    """The sound of old sample hardware: a lower rate held in steps, and few volume levels."""
    smooth = filtered(signal, "low", rate * 0.42)
    peak = max(map(abs, smooth), default=0.0) or 1.0
    out, held, due, step = [], 0.0, 0.0, RATE / rate
    for i, value in enumerate(smooth):
        if i >= due:
            held = round(value / peak * levels) / levels
            due += step
        out.append(held)
    return out


def seamless(signal: list[float], overlap: int) -> list[float]:
    """Fold the last `overlap` samples into the start with equal power, so the end meets it."""
    body = signal[:len(signal) - overlap]
    for i in range(overlap):
        t = i / overlap
        body[i] = (signal[i] * math.sin(t * math.pi / 2)
                   + signal[len(body) + i] * math.cos(t * math.pi / 2))
    return body


def trim(signal: list[float], floor: float = 0.001) -> list[float]:
    """Drop what lies under -60 dB of the peak at both ends."""
    peak = max(map(abs, signal), default=0.0)
    limit, first, last = peak * floor, 0, len(signal)
    while first < last and abs(signal[first]) <= limit:
        first += 1
    while last > first and abs(signal[last - 1]) <= limit:
        last -= 1
    kept = signal[first:last]
    for i in range(min(96, len(kept))):  # 2 ms out-fade at the cut
        kept[-1 - i] *= i / 96
    return kept


def pcm16(channels: list[list[float]], peak_dbfs: float) -> bytes:
    peak = max((max(map(abs, c), default=0.0) for c in channels), default=0.0) or 1.0
    scale = 10 ** (peak_dbfs / 20) / peak * 32767
    if len(channels) == 1:
        mixed = [int(v * scale) for v in channels[0]]
    else:
        mixed = [int(v * scale) for pair in zip(*channels) for v in pair]
    return array("h", mixed).tobytes()
