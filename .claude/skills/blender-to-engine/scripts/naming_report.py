#!/usr/bin/env python3
"""Check object names against an engine's import conventions (collision, LOD, sockets, suffixes).

Two ways to run:
  forjia blender run skills/blender-to-engine/scripts/naming_report.py --blend FILE.blend --
      --engine unreal [--collection NAME]
  python naming_report.py --engine godot --names names.txt     (one name per line, or a JSON list)

Rules (published conventions, see SKILL.md Sources):
  all     ASCII letters, digits, _ - only; no Blender duplicate suffix (.001); no spaces.
  unreal  static meshes SM_, skeletal SK_; collision UBX_/UCP_/USP_/UCX_<RenderMesh>_NN where
          <RenderMesh> is an exported mesh; sockets SOCKET_<RenderMesh>_NN on empties.
  unity   LOD sets named <Base>_LOD0.._LODn, contiguous from 0, at most 8 levels.
  godot   import suffixes -col -convcol -colonly -convcolonly -navmesh -occ -occonly -rigid
          -vehicle -wheel -noimp (also written with _ or $, any case); _LODn names are not
          used by Godot (it generates LODs on import).
In Blender it prints one `FORJIA_RESULT {json}` line; standalone it prints JSON.
Exit codes (standalone): 0 pass, 1 problems, 2 bad input. Python 3.10+.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

SAFE_RE = re.compile(r"^[A-Za-z0-9_\-]+$")
DUPLICATE_RE = re.compile(r"\.\d{3}$")
UNREAL_COLLISION_RE = re.compile(r"^(UBX|UCP|USP|UCX)_(?P<mesh>.+?)(?:_(?P<n>\d+))?$")
UNREAL_SOCKET_RE = re.compile(r"^SOCKET_(?P<mesh>.+?)(?:_\d+)?$")
LOD_RE = re.compile(r"^(?P<base>.+)_LOD(?P<n>\d+)$", re.IGNORECASE)
GODOT_SUFFIXES = ("colonly", "convcolonly", "convcol", "col", "navmesh", "occonly", "occ",
                  "rigid", "vehicle", "wheel", "noimp")
GODOT_RE = re.compile(r"[-_$](" + "|".join(GODOT_SUFFIXES) + r")$", re.IGNORECASE)
GODOT_NEAR_MISS_RE = re.compile(r"[-_$](collision|collider|coll|nav|navigation|physics)$",
                                re.IGNORECASE)
UNITY_MAX_LODS = 8


def check(engine: str, objects: list[dict]) -> tuple[list[str], list[str]]:
    """objects: [{"name": str, "type": "MESH"|"EMPTY"|"ARMATURE"|...}]"""
    problems, warnings = [], []
    names = {o["name"] for o in objects}
    for obj in objects:
        name = obj["name"]
        if DUPLICATE_RE.search(name):
            problems.append(f"'{name}': Blender duplicate suffix; rename it")
        elif not SAFE_RE.match(name):
            problems.append(f"'{name}': use ASCII letters, digits, _ and - only")
    if engine == "unreal":
        render = {n for n in names if n.startswith(("SM_", "SK_"))}
        for obj in objects:
            name, kind = obj["name"], obj.get("type", "MESH")
            collision = UNREAL_COLLISION_RE.match(name)
            socket = UNREAL_SOCKET_RE.match(name)
            if collision:
                if collision["mesh"] not in names:
                    problems.append(f"'{name}': collision for '{collision['mesh']}', which is "
                                    "not exported")
                if name.startswith(("UBX_", "USP_", "UCP_")) and obj.get("non_uniform_scale"):
                    problems.append(f"'{name}': box/sphere/capsule collision needs uniform scale")
            elif socket:
                if kind != "EMPTY":
                    warnings.append(f"'{name}': sockets should be empties")
                if socket["mesh"] not in names:
                    problems.append(f"'{name}': socket for '{socket['mesh']}', not exported")
            elif kind == "MESH" and name not in render:
                warnings.append(f"'{name}': Unreal convention is SM_ (static) or SK_ (skeletal)")
    elif engine == "unity":
        lods: dict[str, list[int]] = {}
        for name in names:
            match = LOD_RE.match(name)
            if match:
                lods.setdefault(match["base"], []).append(int(match["n"]))
        for base, levels in sorted(lods.items()):
            levels.sort()
            if levels != list(range(len(levels))):
                problems.append(f"'{base}': LOD levels {levels} must run 0..n without gaps")
            if len(levels) > UNITY_MAX_LODS:
                problems.append(f"'{base}': {len(levels)} LODs; Unity's LOD Group takes 8")
    elif engine in ("godot", "o3de"):
        for obj in objects:
            name = obj["name"]
            if engine == "godot" and GODOT_NEAR_MISS_RE.search(name):
                warnings.append(f"'{name}': not a Godot import suffix; use -col, -convcol, "
                                "-colonly or -navmesh")
            if engine == "godot" and LOD_RE.match(name):
                warnings.append(f"'{name}': Godot ignores _LODn names and makes LODs on import")
    if engine != "godot":
        for obj in objects:
            if GODOT_RE.search(obj["name"]):
                warnings.append(f"'{obj['name']}': Godot import suffix has no meaning in {engine}")
    return problems, sorted(set(warnings))


def load_names(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8").strip()
    if text.startswith("["):
        items = json.loads(text)
        return [i if isinstance(i, dict) else {"name": str(i), "type": "MESH"} for i in items]
    return [{"name": line.strip(), "type": "MESH"} for line in text.splitlines() if line.strip()]


def blender_main() -> None:
    import bpy

    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="naming_report.py")
    parser.add_argument("--engine", choices=("godot", "unity", "unreal", "o3de"), required=True)
    parser.add_argument("--collection")
    args = parser.parse_args(argv)
    pool = (bpy.data.collections[args.collection].all_objects if args.collection
            else bpy.context.scene.objects)
    objects = [{"name": o.name, "type": o.type,
                "non_uniform_scale": len({round(s, 4) for s in o.scale}) > 1}
               for o in pool if o.type in ("MESH", "EMPTY", "ARMATURE")]
    problems, warnings = check(args.engine, objects)
    payload = {"summary": f"{len(objects)} name(s) checked for {args.engine}: "
                          f"{len(problems)} problem(s).", "problems": problems,
               "warnings": warnings, "objects": len(objects)}
    if problems:
        payload["ok"] = False
    print("FORJIA_RESULT " + json.dumps(payload), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", choices=("godot", "unity", "unreal", "o3de"), required=True)
    parser.add_argument("--names", required=True, help="text file (one per line) or JSON list")
    args = parser.parse_args(argv)
    path = Path(args.names)
    if not path.is_file():
        print(f"Not found: {path}", file=sys.stderr)
        return 2
    problems, warnings = check(args.engine, load_names(path))
    print(json.dumps({"ok": not problems, "engine": args.engine, "problems": problems,
                      "warnings": warnings}, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    try:
        import bpy
    except ImportError:
        bpy = None
    if bpy:
        blender_main()
        sys.exit(0)
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
