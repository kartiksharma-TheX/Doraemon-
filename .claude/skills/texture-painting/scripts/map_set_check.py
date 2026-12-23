#!/usr/bin/env python3
"""Check a set of exported texture maps: all present, same size, power of two, sane values.

Usage:
  python map_set_check.py DIR [--name PREFIX] [--set separate|orm|unity-urp|unity-hdrp]
                          [--max-decode 1024] [--json]

Maps are found by suffix (`<name>_<suffix>.png`) with common synonyms: basecolor/albedo/base/
diffuse/color, normal/nor/nrm, roughness/rough, metallic/metal/met, ao/occlusion/occ, orm,
height/displacement, emission/emissive/emis, metal_smoothness, maskmap. Value checks measure
instead of eyeballing: normal maps average near (128,128,255), base colour between 30 and 240
sRGB for the 1st-99th percentile, metallic mostly 0 or 1, roughness not flat. Images larger than
--max-decode px are sampled every n-th pixel after decoding. 8-bit PNG only (the format the
painters export for game maps). Exit codes: 0 pass, 1 problems, 2 bad input.
Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import traceback
import zlib
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SYNONYMS = {
    "basecolor": ("basecolor", "base_color", "albedo", "base", "diffuse", "color", "col"),
    "normal": ("normal", "normal_gl", "nor", "nrm", "norm"),
    "roughness": ("roughness", "rough"),
    "metallic": ("metallic", "metalness", "metal", "met"),
    "ao": ("ao", "occlusion", "occ", "ambientocclusion"),
    "orm": ("orm",),
    "height": ("height", "displacement", "disp", "heightmap"),
    "emission": ("emission", "emissive", "emis"),
    "metal_smoothness": ("metal_smoothness", "metallicsmoothness"),
    "maskmap": ("maskmap", "mask"),
}
SETS = {
    "separate": ("basecolor", "normal", "roughness", "metallic"),
    "orm": ("basecolor", "normal", "orm"),
    "unity-urp": ("basecolor", "normal", "metal_smoothness"),
    "unity-hdrp": ("basecolor", "normal", "maskmap"),
}
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}  # PNG colour type -> channels (8-bit)
NORMAL_TOLERANCE = 20
BASE_LOW, BASE_HIGH = 30, 240
METAL_MID_SHARE = 0.10
FLAT_RANGE = 8


def read_png(path: Path, max_decode: int) -> dict:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, chunks, header = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            chunks.append(body)
        pos += 12 + length
    width, height, depth, colour, _, _, interlace = header
    info = {"width": width, "height": height, "bit_depth": depth, "colour_type": colour,
            "channels": CHANNELS.get(colour), "pixels": None}
    if depth != 8 or colour not in CHANNELS or interlace or max(width, height) > max_decode * 4:
        return info
    info["pixels"] = sample(zlib.decompress(b"".join(chunks)), width, height,
                            CHANNELS[colour], max(1, max(width, height) // max_decode))
    return info


def sample(raw: bytes, width: int, height: int, bpp: int, step: int) -> list[tuple]:
    stride = width * bpp
    previous = bytearray(stride)
    out, pos = [], 0
    for y in range(height):
        kind, line = raw[pos], bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        for i in range(stride):
            left = line[i - bpp] if i >= bpp else 0
            up = previous[i]
            if kind == 1:
                line[i] = (line[i] + left) & 0xFF
            elif kind == 2:
                line[i] = (line[i] + up) & 0xFF
            elif kind == 3:
                line[i] = (line[i] + ((left + up) >> 1)) & 0xFF
            elif kind == 4:
                corner = previous[i - bpp] if i >= bpp else 0
                p = left + up - corner
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                pred = left if pa <= pb and pa <= pc else up if pb <= pc else corner
                line[i] = (line[i] + pred) & 0xFF
        previous = line
        if y % step == 0:
            out.extend(tuple(line[x:x + bpp]) for x in range(0, stride, bpp * step))
    return out


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def value_problems(kind: str, info: dict) -> list[str]:
    pixels = info["pixels"]
    if not pixels:
        return []
    problems = []
    if kind == "normal":
        if info["channels"] < 3:
            return ["normal map is grayscale; it must be RGB"]
        mean = [sum(p[c] for p in pixels) / len(pixels) for c in range(3)]
        if any(abs(m - t) > NORMAL_TOLERANCE for m, t in zip(mean, (128, 128, 255))):
            problems.append(f"normal map average {tuple(round(m) for m in mean)} is far from "
                            "(128,128,255): wrong space, a height map, or a colour image")
    elif kind == "basecolor":
        luma = [round(0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]) if len(p) >= 3 else p[0]
                for p in pixels]
        low, high = percentile(luma, 0.01), percentile(luma, 0.99)
        if low < BASE_LOW or high > BASE_HIGH:
            problems.append(f"base colour 1st-99th percentile {low}-{high} sRGB is outside "
                            f"{BASE_LOW}-{BASE_HIGH} (fine only for metals or emissive art)")
    elif kind == "metallic":
        mid = sum(1 for p in pixels if 25 < p[0] < 230) / len(pixels)
        if mid > METAL_MID_SHARE:
            problems.append(f"{mid:.0%} of metallic is between 0 and 1; use 0 or 1 except at "
                            "transitions")
    elif kind == "roughness":
        values = [p[0] for p in pixels]
        if percentile(values, 0.95) - percentile(values, 0.05) < FLAT_RANGE:
            problems.append("roughness is nearly flat; vary it with the surface detail")
    return problems


def find_maps(folder: Path, name: str | None) -> dict[str, Path]:
    found = {}
    for path in sorted(folder.glob("*.png")):
        stem = path.stem.lower()
        if name and not stem.startswith(name.lower() + "_"):
            continue
        for kind, words in SYNONYMS.items():
            if any(re.search(rf"(^|_){re.escape(w)}$", stem) for w in words):
                found.setdefault(kind, path)
                break
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--name", help="only maps named <name>_<suffix>.png")
    parser.add_argument("--set", choices=sorted(SETS), default="separate",
                        help="which maps must exist (default separate)")
    parser.add_argument("--max-decode", type=int, default=1024,
                        help="sample larger images down to about this many px per side")
    parser.add_argument("--json", action="store_true", help="print JSON (default: text)")
    args = parser.parse_args(argv)
    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Not a folder: {folder}", file=sys.stderr)
        return 2
    maps = find_maps(folder, args.name)
    problems = [f"missing {kind} map" for kind in SETS[args.set] if kind not in maps]
    reports, sizes = {}, set()
    for kind, path in maps.items():
        try:
            info = read_png(path, args.max_decode)
        except (ValueError, struct.error, zlib.error, TypeError) as exc:
            problems.append(f"{path.name}: unreadable PNG ({exc})")
            continue
        sizes.add((info["width"], info["height"]))
        w, h = info["width"], info["height"]
        if w & (w - 1) or h & (h - 1):
            problems.append(f"{path.name}: {w}x{h} is not a power of two")
        if info["bit_depth"] != 8:
            problems.append(f"{path.name}: {info['bit_depth']}-bit; values not checked")
        problems += [f"{path.name}: {p}" for p in value_problems(kind, info)]
        reports[kind] = {"file": path.name, "width": w, "height": h,
                         "channels": info["channels"]}
    if len(sizes) > 1:
        problems.append(f"maps have different sizes: {sorted(sizes)}")
    result = {"ok": not problems, "folder": str(folder), "set": args.set, "maps": reports,
              "problems": problems}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("PASS" if not problems else "FAIL")
        for problem in problems:
            print(f"- {problem}")
    return 0 if not problems else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
