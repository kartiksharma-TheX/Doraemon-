#!/usr/bin/env python3
"""Check asset file names against the ForjIA naming conventions.

Rules (see references/naming.md): ASCII letters, digits and underscores; a known type prefix
for meshes, textures and audio; a known map suffix for textures; no versions or dates in names;
Godot names in lowercase snake_case, other engines with an uppercase prefix.
Engine-native files (scenes, scripts, .meta, .import, .uasset) are skipped.

Exit codes: 0 all names pass, 1 problems found, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON and CSV output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

MESH_EXT = {".glb", ".gltf", ".fbx", ".obj", ".usd", ".usdz", ".blend"}
TEXTURE_EXT = {".png", ".tga", ".exr", ".tif", ".tiff", ".jpg", ".jpeg", ".ktx2", ".dds", ".kra",
               ".psd", ".spp", ".webp"}
AUDIO_EXT = {".wav", ".ogg", ".flac", ".mp3", ".aif", ".aiff"}
MESH_PREFIXES = {"SM", "SK", "AS", "SKEL", "MAP", "LVL"}
TEXTURE_PREFIXES = {"T", "UI", "SPR", "TS", "FNT"}
AUDIO_PREFIXES = {"SFX", "MUS", "AMB", "VO", "UI"}
TEXTURE_SUFFIXES = {"basecolor", "normal", "orm", "maskmap", "roughness", "metallic", "ao",
                    "emissive", "height", "opacity", "mask"}
SUFFIX_FREE_PREFIXES = {"UI", "SPR", "TS", "FNT"}
VARIANT_RE = re.compile(r"^(\d{1,3}|[A-Z])$", re.IGNORECASE)
VERSION_RE = re.compile(r"(^|_)(v\d+|final|copy|\d{8}|\d{4}-\d{2}-\d{2})($|_)",
                        re.IGNORECASE)
ALLOWED_RE = re.compile(r"^[A-Za-z0-9_]+$")
SOURCE_ONLY_EXT = {".blend", ".kra", ".psd", ".spp"}


def kind_of(path: Path) -> str | None:
    ext = path.suffix.lower()
    if ext in MESH_EXT:
        return "mesh"
    if ext in TEXTURE_EXT:
        return "texture"
    if ext in AUDIO_EXT:
        return "audio"
    return None


def check_name(path: Path, engine: str) -> list[str]:
    kind = kind_of(path)
    if kind is None:
        return []
    stem = path.stem
    problems = []
    if not ALLOWED_RE.fullmatch(stem):
        problems.append("use only ASCII letters, digits and underscores")
    if engine == "godot" and stem != stem.lower():
        problems.append("Godot file names are lowercase snake_case")
    if VERSION_RE.search(stem):
        problems.append("no versions, dates or 'final' in names; Git keeps history")
    parts = stem.split("_")
    prefix = parts[0].upper()
    if path.suffix.lower() in SOURCE_ONLY_EXT and len(parts) == 1:
        return problems  # editable sources may be named after the asset alone
    expected = {"mesh": MESH_PREFIXES, "texture": TEXTURE_PREFIXES, "audio": AUDIO_PREFIXES}[kind]
    if prefix not in expected:
        problems.append(f"{kind} needs a prefix from {', '.join(sorted(expected))}")
    elif engine != "godot" and parts[0] != prefix:
        problems.append("prefix is uppercase outside Godot")
    if len(parts) < 2:
        problems.append("name needs PREFIX_BaseName")
    if kind == "texture" and prefix == "T" and path.suffix.lower() not in SOURCE_ONLY_EXT:
        tail = [p for p in parts[2:] if not VARIANT_RE.fullmatch(p)]
        if not tail or tail[-1].lower() not in TEXTURE_SUFFIXES:
            problems.append("texture needs a map suffix such as _BaseColor, _Normal or _ORM")
    return problems


def walk(paths: list[Path]) -> list[Path]:
    files: list[Path] = []
    for root in paths:
        if root.is_file():
            files.append(root)
            continue
        files += sorted(p for p in root.rglob("*") if p.is_file()
                        and not any(part.startswith(".") for part in p.relative_to(root).parts))
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", help="files or folders to check")
    parser.add_argument("--engine", required=True,
                        choices=["godot", "unity", "unreal", "o3de", "cryengine", "threejs",
                                 "other"])
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    roots = [Path(p) for p in args.paths]
    missing = [str(p) for p in roots if not p.exists()]
    if missing:
        print(f"error: not found: {', '.join(missing)}", file=sys.stderr)
        return 2
    files = walk(roots)
    problems = {str(f): found for f in files if (found := check_name(f, args.engine))}
    checked = sum(1 for f in files if kind_of(f))
    if args.json:
        print(json.dumps({"ok": not problems, "checked": checked, "problems": problems}, indent=2))
    else:
        for name, found in problems.items():
            print(f"{name}: {'; '.join(found)}")
        print(f"{checked} asset file(s) checked, {len(problems)} with problems.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
