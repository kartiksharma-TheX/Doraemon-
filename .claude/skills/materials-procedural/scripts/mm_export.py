#!/usr/bin/env python3
"""Batch-export Material Maker graphs (.ptex) for an engine and check every map was written.

Usage:
  python mm_export.py GRAPH.ptex [GRAPH2.ptex ...] --engine godot --out DIR [--size 2048]
                      [--binary PATH] [--dry-run]

Runs `material_maker --export-material -t TARGET -o DIR --size N FILES...` (the command line
Material Maker reinstated in 1.5), then checks that each graph produced the maps its export
profile writes. Engine aliases map to Material Maker export profiles:
  godot -> "Godot/Godot 4 Standard"   godot-orm -> "Godot/Godot 4 ORM"
  unity-urp -> "Unity/URP"   unity-hdrp -> "Unity/HDRP"   unity -> "Unity/3D"
  unreal -> "Unreal/Unreal Engine 5"   gltf -> "GLTF/Plane"   blender -> "Blender"
The binary is found from --binary, the MATERIAL_MAKER environment variable, or PATH
(material_maker, material-maker). Prints one JSON object. Exit codes: 0 ok, 1 maps missing or
export failed, 2 bad input, 3 Material Maker not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROFILES = {
    "godot": "Godot/Godot 4 Standard",
    "godot-orm": "Godot/Godot 4 ORM",
    "unity": "Unity/3D",
    "unity-urp": "Unity/URP",
    "unity-hdrp": "Unity/HDRP",
    "unreal": "Unreal/Unreal Engine 5",
    "gltf": "GLTF/Plane",
    "blender": "Blender",
}
# Texture files each profile writes that every material needs (optional maps such as emission,
# height or subsurface are written only when the graph uses them, so they are not required).
REQUIRED = {
    "Godot/Godot 4 Standard": ("albedo.png", "orm.png", "normal.png"),
    "Godot/Godot 4 ORM": ("albedo.png", "orm.png", "normal.png"),
    "Unity/3D": ("albedo.png", "metal_smoothness.png", "normal.png"),
    "Unity/URP": ("albedo.png", "metal_smoothness.png", "normal.png"),
    "Unity/HDRP": ("albedo.png", "maskmap.png", "normal.png"),
    "Unreal/Unreal Engine 5": ("albedo.png", "orm.png", "normal.png"),
    "GLTF/Plane": ("albedo.png", "orm.png", "normal.png"),
    "Blender": ("albedo.png", "normal.png"),
}
BINARY_NAMES = ("material_maker", "material-maker", "MaterialMaker")
TIMEOUT_S = 1800


def output(ok: bool, summary: str, data: dict, code: int, warnings=None) -> int:
    print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings or [],
                      "next": data.pop("next", None)}, indent=2))
    return code


def find_binary(explicit: str | None) -> str | None:
    for candidate in (explicit, os.environ.get("MATERIAL_MAKER")):
        if candidate and Path(candidate).is_file():
            return candidate
    return next((shutil.which(n) for n in BINARY_NAMES if shutil.which(n)), None)


def build_command(binary: str, target: str, out: Path, size: int, graphs: list[Path]) -> list:
    return [binary, "--export-material", "-t", target, "-o", str(out), "--size", str(size),
            *[str(g) for g in graphs]]


def missing_maps(target: str, out: Path, graphs: list[Path]) -> dict:
    return {g.stem: [s for s in REQUIRED[target] if not (out / f"{g.stem}_{s}").is_file()]
            for g in graphs}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("graphs", nargs="+", help=".ptex files")
    parser.add_argument("--engine", choices=sorted(PROFILES), required=True)
    parser.add_argument("--out", required=True, help="output folder")
    parser.add_argument("--size", type=int, default=2048, help="texture size in px (default 2048)")
    parser.add_argument("--binary", help="path to the Material Maker executable")
    parser.add_argument("--dry-run", action="store_true", help="print the command, run nothing")
    args = parser.parse_args(argv)

    graphs = [Path(g) for g in args.graphs]
    bad = [str(g) for g in graphs if g.suffix != ".ptex" or not g.is_file()]
    if bad:
        return output(False, f"Not existing .ptex files: {bad}", {}, 2)
    if args.size <= 0 or args.size & (args.size - 1):
        return output(False, f"--size must be a power of two, got {args.size}", {}, 2)
    target = PROFILES[args.engine]
    out = Path(args.out)
    binary = find_binary(args.binary) or ("material_maker" if args.dry_run else None)
    if binary is None:
        return output(False, "Material Maker was not found.",
                      {"missing_tool": "material-maker",
                       "install": "https://www.materialmaker.org (or set MATERIAL_MAKER)"}, 3)
    command = build_command(binary, target, out, args.size, graphs)
    if args.dry_run:
        return output(True, f"Would export {len(graphs)} graph(s) with profile '{target}'.",
                      {"command": command, "profile": target}, 0)
    out.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT_S)
    except subprocess.TimeoutExpired:
        return output(False, f"Material Maker timed out after {TIMEOUT_S} s.",
                      {"command": command}, 1)
    log = out / "material_maker_export.log"
    log.write_text(result.stdout + result.stderr, encoding="utf-8")
    missing = {k: v for k, v in missing_maps(target, out, graphs).items() if v}
    data = {"profile": target, "out": str(out), "log": str(log), "missing": missing,
            "exit_code": result.returncode,
            "next": f"forjia review texture {out}" if not missing else None}
    if result.returncode != 0 or missing:
        return output(False, f"{len(missing)} graph(s) are missing maps (exit "
                             f"{result.returncode}); read {log.name}.", data, 1)
    return output(True, f"Exported {len(graphs)} graph(s) for {args.engine} at {args.size} px.",
                  data, 0)


if __name__ == "__main__":
    sys.exit(main())
