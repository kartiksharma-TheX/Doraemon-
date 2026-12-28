#!/usr/bin/env python3
"""Check that a 3D game shows real models, not engine capsules, cubes and spheres.

The model map (docs/model-map.json, written by the model-map task) lists the player, every
character and creature, and every key object, with where its model comes from:

  {"models": [
     {"id": "player", "role": "player", "model": "characters/player/player.glb",
      "source": "generated", "tool": "make_model.py humanoid --top hood --seed 3",
      "tried": ["cc0: no CC0 person fits the bible's clothes",
                "blender: not installed and install_tools is false"]},
     {"id": "lantern", "role": "object", "model": "props/lantern/lantern.glb",
      "source": "cc0", "url": "https://polyhaven.com/a/...", "licence": "CC0-1.0"},
     {"id": "crate", "role": "object", "source": "primitive", "placeholder": true,
      "tried": ["cc0: searching", "blender: generator not written yet"]}],
   "allowed_primitives": [{"path": "levels/level-01/level_01.tscn",
                           "reason": "walls are plain boxes by the bible's architecture rule"}]}

Sources, in the order the chain tries them: cc0 (a free bank: url and licence), blender (a
generator script: script), generated (make_model.py or model_kit.py: tool), original (made by
hand or another tool: tool), primitive (an engine shape: placeholder true, never final).
`generated` and `primitive` need `tried`: why each earlier source was not used.

Subcommands (each prints one JSON object with --json):
  plan MAP [--final]           the map is complete: a player, unique ids, known roles and
                               sources, each source with what it needs; --final: no primitive
  files MAP [--root DIR] [--final] [--roles R,R]
                               every model exists and is glTF; characters and creatures have
                               enough triangles, a skin and animations, and no model is only
                               boxes, spheres, cylinders, capsules or cones
  scenes MAP [--root DIR] [--exclude P ...]
                               the engine project never builds a mesh from an engine primitive
                               (Godot BoxMesh/CapsuleMesh/CSG, three.js BoxGeometry/
                               CapsuleGeometry, Unity CreatePrimitive or built-in meshes, Unreal
                               /Engine/BasicShapes) outside allowed_primitives or a line marked
                               `forjia:allow-primitive <reason>`, and every listed model is used

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import traceback
from pathlib import Path, PurePosixPath

ROLES = ("player", "character", "creature", "object")
LIVING = ("player", "character", "creature")
SOURCES = ("cc0", "blender", "generated", "original", "primitive")
NEEDS = {"cc0": ("url", "licence"), "blender": ("script",), "generated": ("tool", "tried"),
         "original": ("tool",), "primitive": ("tried",)}
MODEL_SUFFIXES = (".glb", ".gltf")
# Fewest triangles a real model of each role has; common practice (a game-ready low-poly
# character is several hundred triangles; a box is 12).
MIN_TRIANGLES = {"player": 200, "character": 200, "creature": 150, "object": 12}
SHAPE_TOLERANCE = 0.04  # share of the extent a vertex may sit off an ideal shape
ALLOW_MARK = "forjia:allow-primitive"
SKIP_DIRS = {".git", "node_modules", ".godot", ".import", "Library", "Temp", "Logs", "obj",
             "build", "dist", "addons", ".forjia", "tests", "Intermediate", "Saved",
             "Binaries", "DerivedDataCache", "Packages", "art-source"}
SKIP_PATHS = ("scenes/test/",)
GODOT_RE = re.compile(r"\b(BoxMesh|CapsuleMesh|SphereMesh|CylinderMesh|PrismMesh|TorusMesh|"
                      r"CSGBox3D|CSGSphere3D|CSGCylinder3D|CSGTorus3D)\b")
THREE_RE = re.compile(r"(?:\bnew\s+(?:THREE\.)?|<)(box|capsule|sphere|cylinder|cone|torus|"
                      r"torusKnot|icosahedron|dodecahedron|octahedron|tetrahedron)(?:Buffer)?"
                      r"Geometry\b", re.IGNORECASE)
UNITY_CODE_RE = re.compile(r"\bCreatePrimitive\s*\(")
# Unity's built-in meshes as scene YAML references them (Cube, Cylinder, Sphere, Capsule).
UNITY_YAML_RE = re.compile(r"m_Mesh:\s*\{fileID:\s*(10202|10206|10207|10208),\s*guid:\s*"
                           r"0000000000000000e000000000000000")
UNREAL_RE = re.compile(rb"/Engine/BasicShapes/(Cube|Sphere|Cylinder|Cone)")
TEXT_PATTERNS = {".tscn": GODOT_RE, ".tres": GODOT_RE, ".gd": GODOT_RE, ".cs": UNITY_CODE_RE,
                 ".js": THREE_RE, ".mjs": THREE_RE, ".ts": THREE_RE, ".jsx": THREE_RE,
                 ".tsx": THREE_RE, ".unity": UNITY_YAML_RE, ".prefab": UNITY_YAML_RE}
BINARY_SUFFIXES = (".umap", ".uasset")
UNREAL_TEXT = (".cpp", ".h", ".ini")
SCANNED = tuple(TEXT_PATTERNS) + BINARY_SUFFIXES + UNREAL_TEXT + (".html", ".vue", ".svelte")


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"{what} not found: {path}") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"{what} is not valid JSON: {path}: {exc}") from exc


def load_map(path: Path) -> dict:
    data = read_json(path, "model map")
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        raise InputError("the model map needs a 'models' list")
    for index, entry in enumerate(data["models"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            raise InputError(f"models[{index}] needs an 'id'")
    allowed = data.get("allowed_primitives", [])
    if not isinstance(allowed, list) or any(not isinstance(a, dict) for a in allowed):
        raise InputError("'allowed_primitives' must be a list of {path, reason}")
    return data


def plan_problems(data: dict, final: bool) -> list[str]:
    problems: list[str] = []
    ids = [m["id"] for m in data["models"]]
    for name in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"{name}: listed twice")
    if not any(m.get("role") == "player" for m in data["models"]):
        problems.append("no model with role 'player': the player is the first model to list")
    for entry in data["models"]:
        label, source = entry["id"], entry.get("source")
        if entry.get("role") not in ROLES:
            problems.append(f"{label}: role must be one of {', '.join(ROLES)}")
        if source not in SOURCES:
            problems.append(f"{label}: source must be one of {', '.join(SOURCES)}")
            continue
        for key in NEEDS[source]:
            value = entry.get(key)
            if not value or (key == "tried" and not isinstance(value, list)):
                problems.append(f"{label}: source {source} needs '{key}'"
                                + (" (why each earlier source was not used)"
                                   if key == "tried" else ""))
        if source == "primitive":
            if entry.get("placeholder") is not True:
                problems.append(f"{label}: a primitive is only a placeholder; set "
                                "'placeholder': true and replace it")
            if final:
                problems.append(f"{label}: still an engine primitive; replace it with a CC0, "
                                "Blender, make_model.py or model_kit.py model")
            continue
        model = str(entry.get("model") or "")
        if not model.lower().endswith(MODEL_SUFFIXES):
            problems.append(f"{label}: 'model' must be a .glb or .gltf file")
        if source == "cc0" and "cc0" not in str(entry.get("licence", "")).lower() \
                and not entry.get("author"):
            problems.append(f"{label}: a non-CC0 licence needs 'author' for the credits")
    for item in data.get("allowed_primitives", []):
        if not item.get("path") or not item.get("reason"):
            problems.append("allowed_primitives: each entry needs 'path' and 'reason'")
    return problems


# ---------------------------------------------------------------- glTF reading

def read_gltf(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    if raw[:4] == b"glTF":
        if len(raw) < 20:
            raise InputError(f"{path}: too short to be a GLB")
        length, kind = struct.unpack_from("<II", raw, 12)
        if kind != 0x4E4F534A:
            raise InputError(f"{path}: first GLB chunk is not JSON")
        doc = json.loads(raw[20:20 + length].decode("utf-8"))
        rest = 20 + length
        blob = b""
        if rest + 8 <= len(raw):
            size, _ = struct.unpack_from("<II", raw, rest)
            blob = raw[rest + 8:rest + 8 + size]
        return doc, blob
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"{path}: not glTF ({exc})") from exc
    blob = b""
    buffers = doc.get("buffers") or []
    if buffers and buffers[0].get("uri") and not buffers[0]["uri"].startswith("data:"):
        bin_path = path.parent / buffers[0]["uri"]
        blob = bin_path.read_bytes() if bin_path.is_file() else b""
    return doc, blob


def positions(doc: dict, blob: bytes, accessor_index: int) -> list[tuple] | None:
    """Float VEC3 positions, or None when compressed or quantized (shape not checked)."""
    accessor = doc["accessors"][accessor_index]
    if accessor.get("componentType") != 5126 or "bufferView" not in accessor or not blob:
        return None
    view = doc["bufferViews"][accessor["bufferView"]]
    if view.get("buffer", 0) != 0 or "extensions" in view:
        return None
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride") or 12
    count = accessor["count"]
    if start + stride * (count - 1) + 12 > len(blob):
        return None
    return [struct.unpack_from("<3f", blob, start + stride * i) for i in range(count)]


def triangles(doc: dict) -> int:
    total = 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            ref = prim.get("indices", prim.get("attributes", {}).get("POSITION"))
            if ref is not None and prim.get("mode", 4) == 4:
                total += doc["accessors"][ref]["count"] // 3
    return total


def shape_of(points: list[tuple]) -> str | None:
    """The primitive a vertex cloud matches (box, ellipsoid, cylinder, capsule, cone), or None."""
    if len(points) < 4:
        return "point"
    low = [min(p[a] for p in points) for a in range(3)]
    high = [max(p[a] for p in points) for a in range(3)]
    half = [(h - lo) / 2 for lo, h in zip(low, high)]
    centre = [(h + lo) / 2 for lo, h in zip(low, high)]
    size = max(half) or 1.0
    tol = SHAPE_TOLERANCE
    if min(half) < size * tol:
        return "plane"
    local = [[(p[a] - centre[a]) / half[a] for a in range(3)] for p in points]
    if all(abs(sum(v * v for v in q) ** 0.5 - 1) < tol * 2 for q in local):
        return "sphere"
    for axis in range(3):
        others = [a for a in range(3) if a != axis]
        radius = (half[others[0]] + half[others[1]]) / 2
        cap = min(radius / half[axis], 1.0)
        straight = capsule = cone_up = cone_down = True
        for q in local:
            radial = (q[others[0]] ** 2 + q[others[1]] ** 2) ** 0.5
            t = q[axis]
            on_cap = abs(abs(t) - 1) < tol
            straight = straight and (abs(radial - 1) < tol * 2 or (on_cap and radial < 1 + tol))
            if abs(t) <= 1 - cap:
                capsule = capsule and abs(radial - 1) < tol * 2
            else:
                along = (abs(t) - (1 - cap)) / cap
                capsule = capsule and abs((along ** 2 + radial ** 2) ** 0.5 - 1) < tol * 3
            cone_up = cone_up and (abs(radial - (1 - t) / 2) < tol * 2 or t < -1 + tol)
            cone_down = cone_down and (abs(radial - (1 + t) / 2) < tol * 2 or t > 1 - tol)
        if cone_up or cone_down:
            return "cone"
        if straight:
            return "cylinder"
        if capsule:
            return "capsule"
    if all(any(abs(abs(v) - 1) < tol for v in q) for q in local):
        return "box"
    return None


def model_report(path: Path) -> dict:
    doc, blob = read_gltf(path)
    shapes, unchecked = [], 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            ref = prim.get("attributes", {}).get("POSITION")
            points = positions(doc, blob, ref) if ref is not None else None
            if points is None:
                unchecked += 1
                continue
            shapes.append(shape_of(points))
    return {"triangles": triangles(doc), "skins": len(doc.get("skins", [])),
            "animations": len(doc.get("animations", [])), "images": len(doc.get("images", [])),
            "shapes": shapes, "unchecked_parts": unchecked}


def files_problems(data: dict, root: Path, final: bool,
                   roles: tuple[str, ...] = ROLES) -> tuple[list[str], list[str], list]:
    problems, warnings, reports = [], [], []
    for entry in data["models"]:
        label, role = entry["id"], entry.get("role")
        if role not in roles:
            continue
        if entry.get("source") == "primitive":
            (problems if final else warnings).append(
                f"{label}: placeholder primitive, not a model yet")
            continue
        model = root / str(entry.get("model") or "")
        if not entry.get("model") or not model.is_file():
            problems.append(f"{label}: model file missing: {entry.get('model')}")
            continue
        try:
            report = model_report(model)
        except (InputError, OSError, KeyError, IndexError, ValueError, struct.error) as exc:
            problems.append(f"{label}: cannot read {entry['model']}: {exc}")
            continue
        reports.append({"id": label, "model": entry["model"], **report})
        least = MIN_TRIANGLES.get(role, 12)
        if report["triangles"] < least:
            problems.append(f"{label}: {report['triangles']} triangles; a {role} has at least "
                            f"{least}")
        found = [s for s in report["shapes"] if s]
        if report["shapes"] and len(found) == len(report["shapes"]):
            kinds = ", ".join(sorted(set(found)))
            if role in LIVING or not report["images"]:
                problems.append(f"{label}: built only from primitive shapes ({kinds}); model "
                                "it (CC0 bank, Blender script, make_model.py or model_kit.py)")
            else:
                warnings.append(f"{label}: a textured {kinds}; fine for a crate or a sign only")
        if report["unchecked_parts"]:
            warnings.append(f"{label}: {report['unchecked_parts']} compressed part(s), shape not "
                            "checked; run the check on the uncompressed export")
        if role in LIVING and entry.get("animated", True) \
                and (not report["skins"] or not report["animations"]):
            problems.append(f"{label}: a {role} needs a rig and animations (skins "
                            f"{report['skins']}, animations {report['animations']}); set "
                            "'animated': false only for one that never moves")
    return problems, warnings, reports


# ---------------------------------------------------------------- engine project scan

def project_files(root: Path, exclude: list[str]) -> list[Path]:
    found = []
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts[:-1]):
            continue
        if rel.startswith(SKIP_PATHS) or any(rel.startswith(e.rstrip("/") + "/") or rel == e
                                             for e in exclude):
            continue
        if path.is_file() and path.suffix.lower() in SCANNED:
            found.append(path)
    return found


def primitive_hits(path: Path, rel: str) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in BINARY_SUFFIXES:
        data = path.read_bytes()
        return [f"{rel}: uses /Engine/BasicShapes/{m.group(1).decode()}"
                for m in UNREAL_RE.finditer(data)][:3]
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    patterns = [TEXT_PATTERNS.get(suffix, THREE_RE)]
    if suffix in UNREAL_TEXT:
        patterns = [re.compile(UNREAL_RE.pattern.decode())]
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARK in line:
            continue
        for pattern in patterns:
            match = pattern.search(line)
            if match:
                hits.append(f"{rel}:{number}: {match.group(0).strip('<')}")
    return hits


def referenced(entry: dict, root: Path, contents: list[bytes]) -> bool:
    model = PurePosixPath(str(entry.get("model", "")))
    needles = [model.stem.lower().encode()]
    meta = root / (str(model) + ".meta")
    if meta.is_file():  # Unity scenes point at the model's guid, not its name
        text = meta.read_text(encoding="utf-8", errors="replace")
        match = re.search(r"guid:\s*([0-9a-f]{32})", text)
        if match:
            needles.append(match.group(1).encode())
    return any(needle in blob for blob in contents for needle in needles)


def scenes_problems(data: dict, root: Path, exclude: list[str]) -> tuple[list[str], dict]:
    allowed = {str(a["path"]).rstrip("/") for a in data.get("allowed_primitives", [])}
    files = project_files(root, exclude)
    problems, scanned = [], 0
    contents = []
    for path in files:
        rel = path.relative_to(root).as_posix()
        scanned += 1
        contents.append(path.read_bytes().lower())
        if any(rel == a or rel.startswith(a + "/") for a in allowed):
            continue
        problems += [f"{hit}: engine primitive; use the model from the map, or list the file "
                     "in allowed_primitives with a reason" for hit in primitive_hits(path, rel)]
    for entry in data["models"]:
        if entry.get("source") == "primitive" or not entry.get("model"):
            continue
        if not referenced(entry, root, contents):
            problems.append(f"{entry['id']}: {entry['model']} is never used by a scene or "
                            "script; the game still shows something else")
    return problems, {"files_scanned": scanned}


# ---------------------------------------------------------------- command line

def emit(args, ok: bool, summary: str, data: dict, problems: list[str],
         warnings: list[str] | None = None) -> int:
    payload = {"ok": ok, "summary": summary, "data": {**data, "problems": problems},
               "warnings": warnings or []}
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(summary)
        for line in problems:
            print(f"  problem: {line}")
        for line in warnings or []:
            print(f"  warning: {line}")
    return 0 if ok else 1


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("plan", "files", "scenes"):
        cmd = sub.add_parser(name)
        cmd.add_argument("map")
        cmd.add_argument("--json", action="store_true")
        if name != "plan":
            cmd.add_argument("--root", default=".", help="engine project root (default .)")
        if name != "scenes":
            cmd.add_argument("--final", action="store_true",
                             help="refuse every placeholder primitive")
        if name == "files":
            cmd.add_argument("--roles", default=",".join(ROLES),
                             help="only these roles, comma-separated (default: all)")
        if name == "scenes":
            cmd.add_argument("--exclude", nargs="*", default=[],
                             help="folders to skip besides tests and scenes/test")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        data = load_map(Path(args.map))
        if args.command == "plan":
            problems = plan_problems(data, args.final)
            count = len(data["models"])
            return emit(args, not problems, f"Model map: {count} model(s), "
                        f"{len(problems)} problem(s).", {"models": count}, problems)
        root = Path(args.root)
        if not root.is_dir():
            raise InputError(f"--root is not a folder: {root}")
        if args.command == "files":
            roles = tuple(r.strip() for r in args.roles.split(",") if r.strip())
            unknown = sorted(set(roles) - set(ROLES))
            if unknown or not roles:
                raise InputError(f"--roles: one or more of {', '.join(ROLES)}")
            problems, warnings, reports = files_problems(data, root, args.final, roles)
            return emit(args, not problems, f"{len(reports)} model(s) read, {len(problems)} "
                        "problem(s).", {"models": reports}, problems, warnings)
        problems, info = scenes_problems(data, root, args.exclude)
        return emit(args, not problems, f"{info['files_scanned']} scene and code file(s) "
                    f"scanned, {len(problems)} problem(s).", info, problems)
    except InputError as exc:
        payload = {"ok": False, "summary": str(exc), "data": {}, "warnings": []}
        print(json.dumps(payload) if args.json else f"error: {exc}")
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
