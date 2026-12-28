#!/usr/bin/env python3
"""Makes every sound in Assets/_Project/Resources/Audio.

Music and invented sounds come from genny (our own synthesis). Real-world sounds are CC0 recordings that ship with the
audio-sfx skill. Both are put on one loudness scale, checked for clean loops, and the mix is measured.
Needs: genny on PATH, and Python with numpy, scipy, soundfile and pyloudnorm.   python3 Tools/make-audio.py
With --cs01 it makes only the ride down: that needs espeakng-loader instead of genny, and leaves every other sound alone.
--claim makes only the loud catch, and needs neither.
"""
import json, pathlib, subprocess, sys, tempfile
import numpy as np, pyloudnorm, soundfile
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "Assets/_Project/Resources/Audio"
TAKES = ROOT / ".claude/skills/audio-sfx/assets/recordings"
RATE, BPM, BARS = 48000, 60, 8
LOOP = BARS * 4 * 60 / BPM  # every music stem is this long, so they stay in step
rng = np.random.default_rng(1961)
made = {}


def band(x, low=None, high=None, order=2):
    if low: x = sosfilt(butter(order, low, "highpass", fs=RATE, output="sos"), x, axis=0)
    if high: x = sosfilt(butter(order, high, "lowpass", fs=RATE, output="sos"), x, axis=0)
    return x


def fade(x, a=0.005, b=0.02):
    x = x.copy(); n, m = int(a * RATE), int(b * RATE)
    if n: x[:n] *= np.linspace(0, 1, n)
    if m: x[-m:] *= np.linspace(1, 0, m)
    return x


def take(name):
    x, r = soundfile.read(TAKES / (name + ".ogg"))
    if x.ndim > 1: x = x.mean(1)
    return resample_poly(x, RATE, r) if r != RATE else x


def genny(**spec):
    with tempfile.TemporaryDirectory() as d:
        spec.setdefault("max_loudness", None)
        spec.update(out=d + "/a.wav", sr=44100)
        p = subprocess.run(["genny", "render", "-", "--quiet"], input=json.dumps(spec), capture_output=True, text=True)
        if not pathlib.Path(d + "/a.wav").exists(): sys.exit("genny: " + p.stdout[-600:] + p.stderr[-600:])
        x, r = soundfile.read(d + "/a.wav")
    if x.ndim > 1: x = x.mean(1)
    return resample_poly(x, 160, 147)


def room(x, seconds, wet, dark=3000):
    """A room, as decaying noise. Real recordings are dry, so this is what puts them in a place."""
    n = int(seconds * RATE)
    tail = band(rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n), 120, dark)
    y = fftconvolve(x, tail)
    y *= np.sqrt(np.mean(x ** 2) + 1e-12) / np.sqrt(np.mean(y ** 2) + 1e-12)
    y[:len(x)] += x / max(wet, 1e-3)
    return y * wet


def loop(x, seconds, cross=1.5):
    """Repeats a recording to the length asked for and folds its end into its start, so there is no seam."""
    n, c = int(seconds * RATE), int(cross * RATE)
    while len(x) < n + c:
        a = np.linspace(0, np.pi / 2, c)
        x = np.concatenate([x[:-c], x[-c:] * np.cos(a) + x[:c] * np.sin(a), x[c:]])
    y, a = x[:n].copy(), np.linspace(0, np.pi / 2, c)
    y[:c] = x[:c] * np.sin(a) + x[n:n + c] * np.cos(a)
    return y


def pitch(x, factor): return np.interp(np.arange(0, len(x) - 1, factor), np.arange(len(x)), x)


def lufs(x): return pyloudnorm.Meter(RATE, block_size=min(0.4, len(x) / RATE * 0.9)).integrated_loudness(x)


def save(name, x, loud=None, peak=-1.0, source=""):
    """Loops and beds are set by loudness, short sounds by peak. Nothing may pass -1 dBFS."""
    if name.startswith(("mus_", "amb_")):  # filter a loop as a loop, or the filter's start leaves a click at the seam
        n = len(x); x = band(np.tile(x, 3), 28)[n:2 * n]
    else: x = band(x, 28)
    x = x * 10 ** ((loud - lufs(x)) / 20) if loud is not None else x / np.abs(x).max() * 10 ** (peak / 20)
    top = np.abs(x).max()
    if top > 0.891: x = np.tanh(x / 0.891 * 0.9) / np.tanh(0.9) * 0.891 if top < 1.6 else x / top * 0.891
    OUT.mkdir(parents=True, exist_ok=True)
    with soundfile.SoundFile(OUT / (name + ".ogg"), "w", RATE, 1, format="OGG", subtype="VORBIS", compression_level=0.55) as f:
        for i in range(0, len(x), RATE): f.write(x[i:i + RATE])  # one long write crashes libsndfile's Vorbis encoder
    made[name] = (x, source)


def music(layers, **more):
    spec = dict(bpm=BPM, beats=BARS * 4, loop="fold", trim=False, layers=layers, **more)
    x = genny(**spec); n = int(LOOP * RATE)
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def chalk(strokes, gap=0.46, length=0.27, seed=3):
    """Chalk on slate: a stick that grips and slips 200 to 340 times a second, ringing the slate, over dry dust."""
    r = np.random.default_rng(seed); y = np.zeros(int((strokes * gap + 0.5) * RATE))
    for s in range(strokes):
        n = int(length * RATE * r.uniform(0.85, 1.1)); t = np.arange(n) / RATE
        rate = 230 + 110 * np.sin(np.pi * t / t[-1]) * r.uniform(0.7, 1.1) + band(r.standard_normal(n), None, 30) * 900
        slip = np.diff(np.floor(np.cumsum(rate) / RATE), prepend=0) * r.uniform(0.4, 1, n)
        ring = sum(a * np.exp(-np.arange(1200) / RATE * d) * np.sin(2 * np.pi * f * np.arange(1200) / RATE)
                   for f, a, d in ((1780, 1, 420), (2650, .8, 520), (4120, .45, 700), (610, .7, 300)))
        body = fftconvolve(slip, ring)[:n]; dust = band(r.standard_normal(n), 2200, 7500)
        env = np.minimum(1, t * 90) * np.minimum(1, (t[-1] - t) * 40)
        stroke = (body / np.abs(body).max() + 0.22 * dust) * env * (1 if s < 4 else 1.25)
        at = int(s * gap * RATE); y[at:at + n] += stroke
        knock = take("wood_hit_02")[:4000]; y[at:at + 4000] += knock * 0.35
    return y


spoken = {}


def say(text, voice="en-gb", pitch=22, speed=118):
    """A voice from eSpeak NG. It stands in until there is an actor, so it is only ever heard down a telephone."""
    import ctypes, espeakng_loader
    if not spoken:  # start it once only: started again, it speaks three times too fast
        lib = ctypes.CDLL(espeakng_loader.get_library_path()); got = []
        CALL = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
        spoken.update(lib=lib, got=got, rate=lib.espeak_Initialize(2, 0, str(espeakng_loader.get_data_path()).encode(), 0),
                      back=CALL(lambda wav, n, _: (got.extend(wav[:n]) if wav and n else None, 0)[1]))
        lib.espeak_SetSynthCallback(spoken["back"])
    lib, got = spoken["lib"], spoken["got"]; got.clear(); lib.espeak_SetVoiceByName(voice.encode())
    lib.espeak_SetParameter(1, speed, 0); lib.espeak_SetParameter(3, pitch, 0); lib.espeak_SetParameter(4, 30, 0)
    t = text.encode(); lib.espeak_Synth(t, len(t) + 1, 0, 1, 0, 1, None, None); lib.espeak_Synchronize()
    x = resample_poly(np.array(got, float) / 32768, RATE, spoken["rate"])
    assert len(x) / RATE > len(text.split()) * .2, f"part of the line is missing: {text}"
    return x


def line(text, sink, crackle):
    """Down an old line: a narrow band, a little overdriven, sinking as it goes, with the line's own noise under it."""
    x = say(text); t = np.linspace(0, 1, len(x)); x = np.interp(np.cumsum(1 - sink * t ** 2), np.arange(len(x)), x)
    x = band(np.tanh(band(x, 320, 2900, 3) / np.abs(x).max() * 3.5), 320, 2900, 3); n = len(x) + int(.7 * RATE)
    y = np.zeros(n); y[int(.1 * RATE):int(.1 * RATE) + len(x)] = x / np.abs(x).max()
    hiss = band(rng.standard_normal(n), 500, 2600); y += .02 * hiss / hiss.std() * (1 + .6 * np.sin(2 * np.pi * 50 * np.arange(n) / RATE))
    for at in rng.integers(0, n - 200, int(crackle * n / RATE)): y[at:at + 60] += rng.uniform(-.35, .35) * np.exp(-np.arange(60) / 12)
    return fade(room(y, .5, .12, 2600), .04, .25)


def late(x):
    """Seconds until a sound first comes within 6 dB of its loudest 50 ms."""
    n = RATE // 20; level = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x) - n, n)])
    return int(np.argmax(level > level.max() / 2)) * n / RATE


def claim():
    """The one loud moment. He is seen for as little as 0.6 s, so it must hit at once: silence before it would leave him gone when it comes."""
    grab = np.zeros(int(2.6 * RATE))
    for name, at, gain, speed in (("cymbal_swell_01", 0, .5, 1.3), ("slam_wood_02", .02, 1, .7), ("growl_02", 0, .6, .6), ("drum_deep_02", .02, .9, .7)):
        x = pitch(take(name), speed); a = int(at * RATE); m = min(len(x), len(grab) - a); grab[a:a + m] += gain * x[:m]
    assert late(grab) < .1, f"sting_claim hits {late(grab):.2f} s late"
    save("sting_claim", fade(grab, .002, .5), peak=-1.5, source="CC0 recordings, layered")


def cs01():
    """The ride down on the last car."""
    n = int(18 * RATE); motor = loop(pitch(take("machine_01"), .72), 18); y = band(motor, 45, 900) / np.abs(motor).max() * .5
    rumble = band(np.random.default_rng(5).standard_normal(n), 35, 120); y += .16 * rumble / rumble.std()
    r = np.random.default_rng(7)
    for i in range(24):  # wheels over the joints in the rail, two axles, and something loose
        for off, g in ((0, 1), (.17, .8)):
            x = band(pitch(take(f"metal_hit_0{1 + i % 3}"), r.uniform(.5, .56)), 60, 1500)[:int(.3 * RATE)]; a = int((i * .75 + off) * RATE); m = min(len(x), n - a); y[a:a + m] += g * .22 * fade(x, .002, .2)[:m] / np.abs(x).max()
        if i % 5 == 2: x = fade(band(pitch(take("squeak_02"), .6), 300, 3000), .02, .1); a = int((i * .75 + .4) * RATE); m = min(len(x), n - a); y[a:a + m] += .1 * x[:m] / np.abs(x).max()
    save("cs01_car", loop(np.concatenate([y, y[:2 * RATE]]), 18), -24, source="CC0 recordings, layered")
    for i, (text, sink, crackle) in enumerate((("You said that out loud. It heard you.", .12, 5), ("It built you a town. It built it out of how you meant it.", .22, 7), ("There is now. Don't look at the back window.", .16, 9), ("Get off. Find a lamp. Go, now.", .06, 16)), 1):
        save(f"cs01_voice{i}", line(text, sink, crackle), peak=-5, source="eSpeak NG speech, processed")
    stop = np.zeros(int(8.6 * RATE))
    for name, at, gain, speed in (("squeak_03", 0, .5, .55), ("squeak_01", .5, .5, .42), ("slam_metal_01", 2.5, .8, .6), ("drum_deep_01", 2.5, .5, .7), ("latch_01", 3.7, .5, .8), ("door_metal_02", 4.0, .8, .85), ("machine_01", 5.6, .22, .66)):
        x = pitch(take(name), speed); a = int(at * RATE); m = min(len(x), len(stop) - a); stop[a:a + m] += gain * fade(x[:m] / np.abs(x).max(), .01, .1)
    save("cs01_stop", fade(room(fade(stop, .002, 1.2), 2.2, .3), .002, 1.5), peak=-3, source="CC0 recordings, layered")


def note(names):
    """Rewrites only these rows of Docs/SOUND.md."""
    path = ROOT / "Docs/SOUND.md"; rows = [l for l in path.read_text().rstrip().split("\n") if not l.startswith(tuple(f"| {k} |" for k in names))]
    rows += [f"| {k} | {len(made[k][0]) / RATE:.1f} | {made[k][1]} |" for k in names]; files = list(OUT.glob("*.ogg"))
    rows[2] = f"Made by `Tools/make-audio.py`. {len(files)} sounds, {sum(f.stat().st_size for f in files) / 1048576:.1f} MB."
    path.write_text("\n".join(rows) + "\n")


def main():
    # ---- music: four stems on one clock. The tune is a tally: four equal strokes, then the one that crosses them.
    tally = "D4:1@.55 D4:1@.5 D4:1@.5 D4:1@.55 | Eb4:3@.6 -:1 | -:4 | F4:1@.5 F4:1@.45 F4:1@.45 F4:1@.5 | E4:3@.55 -:1 | -:4 | D4:1@.5 D4:1@.45 D4:1@.4 Bb3:1@.5 | A3:4@.55"
    low = "-:4 | D2:4@.4 | -:4 | -:4 | C2:4@.4 | -:4 | -:4 | A1:4@.4"
    hall = [dict(type="reverb", mix=0.38, size=0.9)]
    save("mus_piano", music([dict(type="seq", inst="felt_piano", steps=tally, params=dict(decay=3.2)), dict(type="seq", inst="felt_piano", steps=low, gain=.8, params=dict(decay=4))], fx=hall), -25, source="genny, original")
    beat = [dict(type="drum", kind="taiko", at=b * 4 + o, gain=g, params=dict(tune=46, decay=.8)) for b in range(BARS) for o, g in ((0, .9), (.34, .55), (2, .8), (2.34, .5))]
    save("mus_heart", music(beat), -29, source="genny, original")
    save("mus_drone", music([
        dict(type="seq", inst="double_bass", steps="D2:8@.6 | Eb2:8@.55 | D2:8@.6 | C#2:8@.55", gain=.9),
        dict(type="seq", inst="warm_pad", steps="[D3,A3]:16@.4 | [D3,Ab3]:16@.4", gain=.35, params=dict(cutoff=600)),
        dict(type="seq", inst="singing_bowl", steps="D4:12@.35 | Ab3:12@.3 | Eb4:8@.3", gain=.4)], fx=hall), -25.4, source="genny, original")
    eighths = " ".join("D2:.5@.9 D2:.5@.5 D2:.5@.55 Eb2:.5@.7" for _ in range(BARS))
    save("mus_chase", music([
        dict(type="pattern", kind="taiko", steps="X.oxX.xo" * BARS, step=.5, params=dict(tune=54, decay=.5)),
        dict(type="pattern", kind="frame_drum", steps="x.x.xxx." * BARS * 2, step=.25, gain=.35),
        dict(type="seq", inst="cello", steps=eighths, gain=.8, legato=.7, params=dict(attack=.02)),
        dict(type="seq", inst="strings", steps="[D4,Eb4]:8@.5 [E4,F4]:8@.6 [F4,F#4]:8@.7 [Ab4,A4]:8@.8", gain=.3)], fx=[dict(type="reverb", mix=.18), dict(type="compressor")]), -20, source="genny, original")

    # ---- places
    save("amb_wind", loop(take("eerie_wind_01") + 0.35 * np.resize(genny(layers=[dict(type="sfx", kind="wind_howl", params=dict(dur=8, gust=.35, seed=4))], loop=True), len(take("eerie_wind_01"))), 26), -29.4, source="CC0 recording + genny")
    save("amb_river", loop(take("water_flow_01"), 14), -27, source="CC0 recording")
    save("amb_rain", loop(take("rain_01"), 20), -26, source="CC0 recording")
    save("amb_room", loop(take("room_tone_01"), 16), -36, source="CC0 recording")

    # ---- feet, one set per ground
    for ground, takes, n in (("stone", "step_stone", 3), ("dirt", "step_dirt", 5), ("grass", "step_grass", 5), ("wood", "step_wood", 4)):
        for i in range(n): save(f"step_{ground}_{i + 1}", fade(take(f"{takes}_{i + 1:02}")), peak=-5, source="CC0 recording")

    # ---- him
    save("chalk_warn", room(chalk(3), 1.4, .28), peak=-3, source="made in Tools/make-audio.py")
    save("chalk_count", room(chalk(5, .62, .3, 8), 1.8, .35), peak=-5, source="made in Tools/make-audio.py")
    hit = np.zeros(int(4.5 * RATE))
    for name, at, gain, speed in (("drum_deep_01", 0, 1, .8), ("metal_sheet_02", .02, .5, .55), ("gong_01", .05, .45, .5)):
        x = pitch(take(name), speed); a = int(at * RATE); m = min(len(x), len(hit) - a); hit[a:a + m] += gain * x[:m]
    save("sting_hunt", fade(room(fade(hit, .001, .8), 2.5, .3), .001, .8), peak=-2, source="CC0 recordings, layered")
    claim()

    # ---- the player
    thump = np.zeros(RATE)
    for at, g in ((0, 1), (.27, .7)):
        x = band(pitch(take("drum_deep_02"), .75), None, 130)[:int(.3 * RATE)]; a = int(at * RATE); thump[a:a + len(x)] += g * fade(x, .002, .15)
    save("heartbeat", thump, peak=-4, source="CC0 recording")
    breath = np.concatenate([band(take("breath_in_01"), 150, 5000), np.zeros(int(.25 * RATE)), band(take("breath_out_01"), 120, 4000) * .8])
    save("breath", fade(breath), peak=-9, source="CC0 recordings")

    # ---- things
    save("phone_ring", room(genny(layers=[dict(type="sfx", kind="phone_ring", params=dict(dur=2.0))]), .9, .2), peak=-4, source="genny")
    save("ui_click", fade(take("latch_02")), peak=-10, source="CC0 recording")
    save("letter", genny(layers=[dict(type="sfx", kind="paper", params=dict(action="turn", seed=5)), dict(type="sfx", kind="paper", at=.12, gain=.4, params=dict(action="crumple", dur=.3, seed=2))]), peak=-7, source="genny")
    save("crow", room(genny(layers=[dict(type="sfx", kind="caw", params=dict(caws=2, seed=6))]), 2.2, .35), peak=-9, source="genny")
    save("owl", room(genny(layers=[dict(type="sfx", kind="owl", params=dict(kind="tawny", seed=2))]), 2.5, .45), peak=-10, source="genny")
    save("thunder", fade(pitch(band(take("thunder_01"), None, 1800), .85), .01, 1), peak=-6, source="CC0 recording")

    # ---- CS-00
    pencil = np.zeros(int(4.6 * RATE)); r = np.random.default_rng(12); at = 0
    for i in range(7):  # writing: short graphite strokes, then the point goes
        n = int(r.uniform(.22, .4) * RATE); s = band(r.standard_normal(n), 1500, 6000) * np.sin(np.linspace(0, np.pi, n)) ** .6 * (1 + .5 * np.sin(2 * np.pi * 38 * np.arange(n) / RATE))
        pencil[at:at + n] += .16 * s; at += int(n * 1.35)
    snap = take("wood_crack_02"); a = int(3.95 * RATE); m = min(len(snap), len(pencil) - a); pencil[a:a + m] += snap[:m] * .9
    save("cs00_pencil", room(pencil, .7, .2), peak=-3, source="made in Tools/make-audio.py + CC0 recording")
    sleep = np.concatenate([band(take("breath_in_01"), 90, 2200), np.zeros(int(.5 * RATE)), band(pitch(take("breath_out_01"), .85), 80, 1800), np.zeros(int(1.3 * RATE))])
    save("cs00_sleep", np.tile(sleep, 3), peak=-14, source="CC0 recordings")
    voice = genny(layers=[dict(type="speech", text="do not carry post to a town that is not on the map", params=dict(voice="male", pitch=88, rate=.72, breath=.5, seed=4))])
    t = np.linspace(0, 1, len(voice)); low = np.interp(np.cumsum(1 - .42 * t ** 2) * 1.0, np.arange(len(voice)), voice)  # it sinks as he says it
    voice = band(low, 90, 2100); back = np.zeros(len(voice) + 6000); back[6000:] += voice[::-1] * np.linspace(0, .35, len(voice)); back[:len(voice)] += voice
    save("cs00_voice", room(fade(back, .005, .15), 1.9, .42, 2200), peak=-5, source="genny speech, processed")
    buckle = np.concatenate([take("cloth_02"), take("latch_01")]); save("cs00_satchel", room(buckle, .6, .2), peak=-8, source="CC0 recordings")
    door = np.zeros(int(5 * RATE))
    for name, at, gain, speed in (("hinge_metal_01", 0, .8, .8), ("door_metal_01", 1.3, .9, .85), ("drum_deep_01", 1.35, .35, .7)):
        x = pitch(take(name), speed); a = int(at * RATE); m = min(len(x), len(door) - a); door[a:a + m] += gain * x[:m]
    save("cs00_door", fade(room(fade(door, .002, .4), 2.6, .35), .002, 1), peak=-3, source="CC0 recordings, layered")

    cs01()

    # ---- the mix, as the game plays it (MusicMix's volumes), on a phone. PC plays the same mix 6 dB lower.
    def mix(seconds, *parts):
        y = np.zeros(int(seconds * RATE))
        for name, volume, every in parts:
            x = made[name][0] * volume
            for a in range(0, len(y), int(every * RATE) if every else len(x)):
                m = min(len(x), len(y) - a); y[a:a + m] += x[:m]
        return y
    states = {
        "calm": mix(32, ("mus_piano", 1, 0), ("mus_heart", .5, 0), ("amb_wind", 1, 0), ("step_stone_1", .5, .55)),
        "uneasy": mix(32, ("mus_drone", 1, 0), ("mus_heart", .9, 0), ("mus_piano", .5, 0), ("amb_wind", 1, 0), ("step_stone_1", .5, .55)),
        "he is near (silence)": mix(32, ("amb_wind", .6, 0), ("breath", .7, 4), ("heartbeat", .3, 1.2)),
        "chase": mix(32, ("mus_chase", 1, 0), ("mus_heart", .8, 0), ("amb_wind", .65, 0), ("step_stone_1", .8, .32), ("heartbeat", .7, .6)),
    }
    rows = ["| State | Loudness, phone | Loudness, PC | Peak |", "|---|---|---|---|"]
    for k, x in states.items(): rows.append(f"| {k} | {lufs(x):.1f} LUFS | {lufs(x) - 6:.1f} LUFS | {20 * np.log10(np.abs(x).max()):.1f} dBFS |")
    bad = []
    for k, (x, _) in made.items():
        if k.startswith(("mus_", "amb_")):
            seam = abs(x[0] - x[-1]); step = np.percentile(np.abs(np.diff(x)), 99.9)
            if seam > max(.02, 3 * step): bad.append(f"{k}: seam {seam:.3f}")
            if k.startswith("mus_") and len(x) != int(LOOP * RATE): bad.append(k + ": wrong length")
    listing = ["| Sound | Seconds | Made from |", "|---|---|---|"] + [f"| {k} | {len(x) / RATE:.1f} | {s} |" for k, (x, s) in made.items()]
    total = sum(f.stat().st_size for f in OUT.glob("*.ogg")) / 1048576
    text = "# Sound\n\nMade by `Tools/make-audio.py`. " + f"{len(made)} sounds, {total:.1f} MB.\n\n## Measured mix\n\nTargets: -18 LUFS on a phone, -24 on PC, at the loudest state. The quiet states are meant to be quiet.\n\n" + "\n".join(rows) + "\n\n## Sounds\n\n" + "\n".join(listing) + "\n"
    (ROOT / "Docs/SOUND.md").write_text(text)
    print("\n".join(rows)); print("loops:", "clean" if not bad else bad); print(f"{len(made)} sounds, {total:.1f} MB")
    sys.exit(1 if bad else 0)


if "--claim" in sys.argv: claim()
elif "--cs01" in sys.argv: cs01(); note(list(made)); [print(f"{k}: {len(x) / RATE:.1f} s, {lufs(x):.1f} LUFS") for k, (x, _) in made.items()]
else: main()
