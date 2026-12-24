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
check(len(stops) >= 21, f"{len(stops)} stops logged")
for name, level in stops.items():
    check(int(level) > QUIET, f"{name} sounds at {level} dB")

played = re.search(r"NIGHTPOST CUTSCENE cs00 END[^\n]*", text)
heard = re.findall(r"shot (\d+) (-?\d+) dB", played.group(0)) if played else []
check(len(heard) >= 5, f"the opening was measured while it played, {len(heard)} shots")
for shot, level in heard:
    check(int(level) > QUIET, f"the opening, playing, shot {shot} at {level} dB")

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
