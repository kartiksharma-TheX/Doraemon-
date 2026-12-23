#!/usr/bin/env python3
"""Plan and run channel packing of a texture set for one engine, with `forjia texture pack`.

Usage:
  python engine_pack.py DIR --name crate --engine unreal|gltf|godot|godot-orm|unity-urp|unity-hdrp
                        [--out DIR] [--flip-normal-green] [--prepare-only] [--dry-run]

Finds <name>_<map>.png in DIR (basecolor/albedo, normal, roughness, metallic, ao), then:
  unreal, gltf, godot-orm  ORM: R ambient occlusion, G roughness, B metallic
  unity-urp                metal-smoothness: R metallic (also in G, B), A smoothness = 1 - roughness
  unity-hdrp               mask map: R metallic, G AO, B detail mask (0), A smoothness
  godot                    separate maps, nothing to pack
Missing AO becomes white (no occlusion) and missing metallic black (non-metal), written as
helper PNGs because `forjia texture pack` fills missing channels with 0. Smoothness and helper
maps are written with the standard library (8-bit PNG); if `forjia texture pack` reports
Pillow missing (exit 3), the same packing is done with the standard library.
--flip-normal-green writes <name>_normal_dx.png for engines that want DirectX normals
without an import flag.
Also prints each output's colour space and import settings from
../assets/engine-texture-settings.json. Prints one JSON object. Exit codes: 0 ok, 1 forjia
failed, 2 bad input, 3 forjia not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import sys
import traceback
import zlib
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SETTINGS = Path(__file__).resolve().parent.parent / "assets" / "engine-texture-settings.json"
SYNONYMS = {
    "basecolor": ("basecolor", "base_color", "albedo", "diffuse", "color"),
    "normal": ("normal", "normal_gl", "nor", "nrm"),
    "roughness": ("roughness", "rough"),
    "metallic": ("metallic", "metalness", "metal"),
    "ao": ("ao", "occlusion", "occ"),
}
CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}
COLOUR_TYPE = {1: 0, 2: 4, 3: 2, 4: 6}


def read_png(path: Path) -> tuple[int, int, int, bytearray]:
    """(width, height, channels, pixel bytes) for 8-bit non-interlaced PNGs."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path.name} is not a PNG")
    pos, idat, header = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", data[pos + 8:pos + 8 + length])
        elif kind == b"IDAT":
            idat.append(data[pos + 8:pos + 8 + length])
        pos += 12 + length
    width, height, depth, colour, _, _, interlace = header
    if depth != 8 or colour not in CHANNELS or interlace:
        raise ValueError(f"{path.name}: only 8-bit non-interlaced gray/RGB/RGBA PNGs")
    bpp = CHANNELS[colour]
    raw, stride = zlib.decompress(b"".join(idat)), width * bpp
    out, previous, pos = bytearray(), bytearray(stride), 0
    for _ in range(height):
        kind, line = raw[pos], bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        if kind:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                up = previous[i]
                if kind == 1:
                    line[i] = (line[i] + left) & 0xFF
                elif kind == 2:
                    line[i] = (line[i] + up) & 0xFF
                elif kind == 3:
                    line[i] = (line[i] + ((left + up) >> 1)) & 0xFF
                else:
                    corner = previous[i - bpp] if i >= bpp else 0
                    p = left + up - corner
                    pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                    line[i] = (line[i] + (left if pa <= pb and pa <= pc else
                                          up if pb <= pc else corner)) & 0xFF
        out += line
        previous = line
    return width, height, bpp, out


def write_png(path: Path, width: int, height: int, channels: int, pixels: bytes) -> None:
    stride = width * channels
    raw = b"".join(b"\x00" + bytes(pixels[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, height, 8, COLOUR_TYPE[channels], 0, 0, 0)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def first_channel(path: Path) -> tuple[int, int, bytes]:
    width, height, bpp, pixels = read_png(path)
    return width, height, bytes(pixels[0::bpp])


def pack_stdlib(pack_args: list) -> None:
    """Same result as `forjia texture pack` (first channel of each source), without Pillow."""
    options = dict(zip(pack_args[0::2], pack_args[1::2]))
    sources = {c: first_channel(Path(options[f"--{c}"])) for c in "rgba" if f"--{c}" in options}
    sizes = {(w, h) for w, h, _ in sources.values()}
    if len(sizes) != 1:
        raise ValueError(f"channel images differ in size: {sorted(sizes)}")
    width, height = sizes.pop()
    planes = [sources[c][2] if c in sources else bytes(width * height) for c in "rgb"]
    if "a" in sources:
        planes.append(sources["a"][2])
    pixels = bytearray(width * height * len(planes))
    for index, plane in enumerate(planes):
        pixels[index::len(planes)] = plane
    write_png(Path(options["--out"]), width, height, len(planes), pixels)


def find_maps(folder: Path, name: str) -> dict[str, Path]:
    found = {}
    for path in sorted(folder.glob(f"{name}_*.png")):
        suffix = path.stem[len(name) + 1:].lower()
        for kind, words in SYNONYMS.items():
            if suffix in words and kind not in found:
                found[kind] = path
    return found


def forjia_base() -> list[str] | None:
    exe = shutil.which("forjia")
    if exe:
        return [exe]
    probe = subprocess.run([sys.executable, "-c", "import forjia"], capture_output=True)
    return [sys.executable, "-m", "forjia"] if probe.returncode == 0 else None


def plan(engine: str, maps: dict[str, Path], name: str, out: Path, work: Path) -> tuple:
    """Return (helper files to write as {path: (w, h, gray bytes)}, pack args list)."""
    if engine == "godot":
        return {}, []
    size_source = maps["roughness"]
    width, height, rough = first_channel(size_source)
    helpers: dict[Path, tuple] = {}

    def constant(label: str, value: int) -> Path:
        path = work / f"{name}_{label}.png"
        helpers[path] = (width, height, bytes([value]) * (width * height))
        return path

    ao = maps.get("ao") or constant("ao_white", 255)
    metal = maps.get("metallic") or constant("metal_black", 0)
    if engine in ("unreal", "gltf", "godot-orm"):
        return helpers, [["--r", ao, "--g", maps["roughness"], "--b", metal,
                          "--out", out / f"{name}_orm.png"]]
    smooth = work / f"{name}_smoothness.png"
    helpers[smooth] = (width, height, bytes(255 - v for v in rough))
    if engine == "unity-urp":
        return helpers, [["--r", metal, "--g", metal, "--b", metal, "--a", smooth,
                          "--out", out / f"{name}_metal_smoothness.png"]]
    detail = constant("detail_mask", 0)
    return helpers, [["--r", metal, "--g", ao, "--b", detail, "--a", smooth,
                      "--out", out / f"{name}_maskmap.png"]]


def emit(ok: bool, summary: str, data: dict, code: int) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": [],
                      "next": data.pop("next", None)}, indent=2, default=str))
    return code


def main(argv: list[str] | None = None) -> int:
    settings = {k: v for k, v in json.loads(SETTINGS.read_text()).items() if not k.startswith("_")}
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--name", required=True, help="texture set prefix, e.g. crate")
    parser.add_argument("--engine", choices=sorted(settings), required=True)
    parser.add_argument("--out", help="output folder (default: the input folder)")
    parser.add_argument("--flip-normal-green", action="store_true")
    parser.add_argument("--prepare-only", action="store_true",
                        help="write helper maps and print the pack commands without running them")
    parser.add_argument("--dry-run", action="store_true", help="write nothing")
    args = parser.parse_args(argv)
    folder = Path(args.folder)
    out = Path(args.out) if args.out else folder
    maps = find_maps(folder, args.name) if folder.is_dir() else {}
    needed = ["basecolor", "normal"] + ([] if args.engine == "godot" else ["roughness"])
    missing = [k for k in needed if k not in maps]
    if missing:
        return emit(False, f"Missing maps for {args.name}: {missing}", {"found": maps}, 2)
    try:
        helpers, packs = plan(args.engine, maps, args.name, out, out / "_work")
    except ValueError as exc:
        return emit(False, str(exc), {}, 2)
    base = forjia_base() or ["forjia"]
    commands = [[*base, "texture", "pack", *map(str, p)] for p in packs]
    engine = settings[args.engine]
    data = {"engine": args.engine, "layout": engine["layout"], "normal_y": engine["normal_y"],
            "maps": {k: str(v) for k, v in maps.items()}, "helpers": [str(h) for h in helpers],
            "commands": commands, "import_settings": engine["maps"]}
    if args.dry_run:
        return emit(True, f"Would pack {len(commands)} texture(s) for {args.engine}.", data, 0)
    for path, (width, height, gray) in helpers.items():
        write_png(path, width, height, 1, gray)
    if args.flip_normal_green:
        width, height, bpp, pixels = read_png(maps["normal"])
        pixels[1::bpp] = bytes(255 - v for v in pixels[1::bpp])
        flipped = out / f"{args.name}_normal_dx.png"
        write_png(flipped, width, height, bpp, pixels)
        data["normal_dx"] = str(flipped)
    if args.prepare_only or not commands:
        data["next"] = " ".join(commands[0]) if commands else None
        return emit(True, f"Prepared {len(helpers)} helper map(s) for {args.engine}.", data, 0)
    if forjia_base() is None:
        return emit(False, "forjia was not found.", {"missing_tool": "forjia"}, 3)
    for command, pack_args in zip(commands, packs):
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 3:  # Pillow missing: same packing with the standard library
            pack_stdlib([str(a) for a in pack_args])
            data["packed_without_pillow"] = True
        elif result.returncode != 0:
            data["failed"] = {"command": command, "output": result.stdout[-600:]}
            return emit(False, "forjia texture pack failed.", data, 1)
    data["next"] = f"forjia review texture {out}"
    return emit(True, f"Packed {len(commands)} texture(s) for {args.engine}.", data, 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
