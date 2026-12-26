#!/usr/bin/env python3
"""Make the new CS-00/CS-01 development audio without paid services.

The bell is original synthesis. Speech is eSpeak NG and is ONLY a development
placeholder: it must be replaced by natural voices before a release build.
Run with PYTHONPATH pointing at espeakng_loader when speech is wanted.
"""
import array
import audioop
import ctypes
import math
import pathlib
import random
import wave

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "Assets" / "_Project" / "Resources" / "Audio"
RATE = 48000


def wav(name, samples):
    OUT.mkdir(parents=True, exist_ok=True)
    peak = max(1e-9, max(abs(x) for x in samples))
    pcm = array.array("h", (int(max(-1, min(1, x / peak * .72)) * 32767) for x in samples))
    with wave.open(str(OUT / (name + ".wav")), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(RATE); f.writeframes(pcm.tobytes())
    print(name, round(len(samples) / RATE, 2), "s")


def bell():
    n = int(3.2 * RATE)
    out = []
    for i in range(n):
        t = i / RATE
        # The reverse of a decaying bell: a quiet approach, then an abrupt stop.
        env = (t / 3.2) ** 2 * math.exp(-2.2 * (1 - t / 3.2))
        x = sum(math.sin(2 * math.pi * f * t + k) * a for k, (f, a) in enumerate(((613, .55), (1227, .28), (1841, .14), (2479, .08))))
        x *= env
        if t > 3.12: x *= (3.2 - t) / .08
        out.append(x)
    wav("cs01_bell_back", out)


class Speech:
    def __init__(self):
        import espeakng_loader
        self.lib = ctypes.CDLL(espeakng_loader.get_library_path())
        self.got = []
        CALL = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
        self.callback = CALL(lambda wav, n, _: (self.got.extend(wav[:n]) if wav and n else None, 0)[1])
        self.rate = self.lib.espeak_Initialize(2, 0, str(espeakng_loader.get_data_path()).encode(), 0)
        self.lib.espeak_SetSynthCallback(self.callback)

    def say(self, text, pitch=30, speed=112):
        self.got.clear()
        self.lib.espeak_SetVoiceByName(b"en-gb")
        self.lib.espeak_SetParameter(1, speed, 0)
        self.lib.espeak_SetParameter(3, pitch, 0)
        self.lib.espeak_SetParameter(4, 30, 0)
        data = text.encode()
        self.lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None)
        self.lib.espeak_Synchronize()
        pcm = array.array("h", self.got).tobytes()
        converted, _ = audioop.ratecv(pcm, 2, 1, self.rate, RATE, None)
        return array.array("h", converted)


def main():
    bell()
    try:
        speech = Speech()
    except Exception as e:
        print("Speech placeholder skipped:", e)
        return
    lines = [
        ("cs00_voice_window", "I was alone in my room. I broke the window. I never told anyone that.", 28, 175),
        ("cs00_voice_wish", "If I just disappeared for one night.", 32, 100),
        ("cs00_voice_warning", "Don't go to a place you can't name.", 42, 96),
        ("cs01_voice_type", "NOWHERE.", 30, 105),
        ("cs01_voice_companion", "I know this street.", 44, 96),
        ("cs01_voice_bell", "The bell is cold.", 42, 96),
        ("cs01_voice_run", "NOW! Run!", 34, 122),
    ]
    for name, text, pitch, speed in lines:
        samples = speech.say(text, pitch, speed)
        wav(name, samples)


if __name__ == "__main__":
    main()
