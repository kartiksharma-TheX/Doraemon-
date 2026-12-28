"""Create LOD copies of each mesh with a Decimate (collapse) modifier, applied, named per engine.

Run: forjia blender run skills/blender-modeling/scripts/create_lod.py --blend FILE.blend --
     [--collection NAME] [--ratios 0.5,0.25,0.125] [--style unity|unreal|godot] [--no-save]

Naming: unity and unreal give NAME_LOD0 (the source is renamed) and NAME_LOD1..n; godot keeps
the source name and adds NAME_LOD1..n for manual LOD or visibility ranges, because Godot
generates its own LODs on import. Idempotent: existing NAME_LODn copies (n >= 1) are deleted and
rebuilt, the source is never decimated. LOD copies go to a collection called "<source> LODs".
Prints one `FORJIA_RESULT {json}` line. Written for Blender 4.2+; tested with the bpy 5.0 module.
"""

import argparse
import itertools
import json
import re
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
LOD_RE = re.compile(r"^(?P<base>.+)_LOD(?P<n>\d+)$")


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="create_lod.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--collection", help="only meshes in this collection")
    parser.add_argument("--ratios", default="0.5,0.25,0.125",
                        help="triangle ratio per LOD level, comma separated")
    parser.add_argument("--style", choices=("unity", "unreal", "godot"), default="unity")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args(argv)


def triangles(obj) -> int:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = obj.evaluated_get(depsgraph).to_mesh()
    mesh.calc_loop_triangles()
    count = len(mesh.loop_triangles)
    obj.evaluated_get(depsgraph).to_mesh_clear()
    return count


def lod_collection(base: str):
    name = f"{base} LODs"
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
    return collection


def remove_old_lods(base: str) -> int:
    removed = 0
    for obj in list(bpy.data.objects):
        match = LOD_RE.match(obj.name)
        if match and match["base"] == base and int(match["n"]) >= 1:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh and mesh.users == 0:
                bpy.data.meshes.remove(mesh)
            removed += 1
    return removed


def make_lod(source, base: str, level: int, ratio: float, collection):
    copy = source.copy()
    copy.data = source.data.copy()
    copy.name = copy.data.name = f"{base}_LOD{level}"
    collection.objects.link(copy)
    modifier = copy.modifiers.new("ForjiaDecimate", "DECIMATE")
    modifier.decimate_type = "COLLAPSE"
    modifier.ratio = ratio
    modifier.use_collapse_triangulate = True
    depsgraph = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(copy.evaluated_get(depsgraph))
    old = copy.data
    copy.modifiers.clear()
    copy.data = baked
    baked.name = copy.name
    bpy.data.meshes.remove(old)
    return copy


def main() -> None:
    args = parse()
    ratios = [float(r) for r in args.ratios.split(",") if r.strip()]
    if not ratios or any(not 0 < r < 1 for r in ratios):
        emit({"ok": False, "summary": "--ratios must be numbers between 0 and 1."})
        sys.exit(1)
    if args.collection:
        found = bpy.data.collections.get(args.collection)
        if found is None:
            emit({"ok": False, "summary": f"Collection '{args.collection}' not found."})
            sys.exit(1)
        pool = list(found.all_objects)
    else:
        pool = list(bpy.context.scene.objects)
    sources = [o for o in pool if o.type == "MESH" and not (
        LOD_RE.match(o.name) and int(LOD_RE.match(o.name)["n"]) >= 1)]
    report, warnings = [], []
    for source in sources:
        match = LOD_RE.match(source.name)
        base = match["base"] if match else source.name
        if args.style in ("unity", "unreal") and not match:
            source.name = f"{base}_LOD0"
        removed = remove_old_lods(base)
        collection = lod_collection(base)
        levels = [{"name": source.name, "triangles": triangles(source), "ratio": 1.0}]
        for level, ratio in enumerate(ratios, start=1):
            lod = make_lod(source, base, level, ratio, collection)
            levels.append({"name": lod.name, "triangles": triangles(lod), "ratio": ratio})
        if any(b["triangles"] >= a["triangles"] for a, b in itertools.pairwise(levels)):
            warnings.append(f"'{base}': a LOD did not reduce triangles; the mesh may be too simple")
        report.append({"base": base, "replaced_old": removed, "levels": levels})
    if not sources:
        warnings.append("No meshes found.")
    saved = None
    if not args.no_save and bpy.data.filepath and sources:
        bpy.ops.wm.save_mainfile()
        saved = bpy.data.filepath
    emit({"summary": f"Built {len(ratios)} LOD level(s) for {len(sources)} mesh(es) "
                     f"({args.style} naming).",
          "meshes": report, "saved": saved, "warnings": warnings})


main()
