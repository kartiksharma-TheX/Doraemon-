"""Judges what a launch check recorded: is every stop heard, is the opening heard, and does lamplight reach the ground?
Each rule here once failed for real, so each stays as a regression test. Usage: check-tour.py <launch folder> <android|pc>"""
import glob, os, re, sys

QUIET = -60  # dB. Silence reads -120; the quietest real stop so far is -41.
GROUND = {"android": 40, "pc": 70}  # average brightness, 0 to 255. With the ground lit from the wrong side: up to 27 and 66. Right: from 56 and 86.
folder, platform = sys.argv[1:3]
text = "\n".join(open(f, encoding="utf-8", errors="replace").read() for f in glob.glob(folder + "/*.txt") + glob.glob(folder + "/*.log"))
bad = []


def check(ok, said):
    print(("ok    " if ok else "FAIL  ") + said)
    if not ok:
        bad.append(said)


stops = dict(re.findall(r"NIGHTPOST TOUR (\S+) sound (-?\d+) dB", text))
check(len(stops) >= 25, f"{len(stops)} stops logged")
for name, level in stops.items():
    if name.startswith(("cs00-", "cs01-", "him-catches-")): continue  # held still, so silent on purpose; both are judged below, while they play
    check(int(level) > QUIET, f"{name} sounds at {level} dB")

for scene, shots in (("cs00", 5), ("cs01", 8)):
    played = re.search(rf"NIGHTPOST CUTSCENE {scene} END[^\n]*", text)
    heard = re.findall(r"shot (\d+) (-?\d+) dB", played.group(0)) if played else []
    check(len(heard) >= shots, f"{scene} was measured while it played, {len(heard)} shots")
    for shot, level in heard:
        check(int(level) > QUIET, f"{scene}, playing, shot {shot} at {level} dB")

# The Tallyman: the trial hunt at the end of the tour, played with the real rules.
him = sorted(dict.fromkeys(re.findall(r"NIGHTPOST TALLYMAN ([\d.]+) ([^\r\n]*)", text)), key=lambda line: float(line[0]))  # the log is in the folder twice, and one copy may have lost its beginning
moves = [(float(t), *m.groups()) for t, said in him if (m := re.match(r"(\w+) > (\w+) at ([\d.]+) m, warned ([\d.]+) s ago, ground (-?[\d.]+)", said))]
reached = {to for _, _, to, *_ in moves}
want = {"Wander", "Stalk", "Listen", "Hunt", "Chase", "Jumpscare", "Vanish", "Reset"}
check(reached >= want, f"he went through {len(reached & want)} of {len(want)} states" + (f", not {', '.join(sorted(want - reached))}" if want - reached else ""))
for t, _, to, metres, warned, ground in moves:
    if to in ("Chase", "Jumpscare"): check(float(warned) >= 1.45, f"at {t:.0f} s he was heard {warned} s before the {to.lower()}")
    if float(metres) < 900: check(abs(float(ground)) < .35, f"at {t:.0f} s ({to}) his feet were {ground} m off the ground")
near = [float(m.group(1)) for _, said in him if (m := re.match(r"appears at ([\d.]+) m", said))]
check(near and min(near) >= 8, f"he appeared {len(near)} times, never nearer than {min(near, default=0):.0f} m")
catches = [said.split(", ")[1] for _, said in him if said.startswith("caught")]
escapes = sum(a == "Chase" and b == "Hunt" for _, a, b, *_ in moves)
check(escapes == 3, f"the player ran from a chase, hid and got away {escapes} times out of 3")
check(any(said.startswith("loads a save") for _, said in him), "a save from before the first catch was loaded")
check(catches == ["loud", "quiet", "quiet"], f"three catches inside ten minutes, the last after loading that save: {', '.join(catches) or 'none'} (only the first may be loud)")
heard = [int(m.group(1)) for _, said in him if (m := re.match(r"heard at (-?\d+) dB", said))]
check(len(heard) == 3, f"three catches were measured: {heard} dB")
check(len(heard) == 3 and all(QUIET < h for h in heard), f"every catch was heard: {heard} dB")
check(len(heard) == 3 and all(h < heard[0] - 6 for h in heard[1:]), f"the loud catch is louder than the quiet ones by more than 6 dB: {heard} dB")

from PIL import Image, ImageStat
lamps = [f for f in glob.glob(folder + "/*tour-*town-lamp*") if platform in os.path.basename(f) or f.endswith(".png")]
check(len(lamps) == 2, f"{len(lamps)} pictures of the ground under a lamp")
for f in lamps:
    p = Image.open(f).convert("L"); w, h = p.size
    light = ImageStat.Stat(p.crop((w // 4, int(h * 0.62), w * 3 // 4, int(h * 0.85)))).mean[0]
    check(light > GROUND[platform], f"{os.path.basename(f)}: ground at {light:.0f}")

for said in bad:
    print("::error title=The launch check found a fault::" + said)
sys.exit(1 if bad else 0)
