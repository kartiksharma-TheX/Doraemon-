"""Apply rotation and scale, put the origin at the base centre and set metric units, idempotently.

Run: forjia blender run skills/blender-modeling/scripts/apply_transforms.py --blend FILE.blend --
     [--collection NAME] [--origin base|center|keep] [--no-save] [--help]

Uses the data API (mesh.transform) instead of bpy.ops so it works headless with no context.
Running it twice changes nothing the second time. Prints one `FORJIA_RESULT {json}` line.
Written for Blender 4.2 and later; tested with the bpy 5.0 module.
"""

import argparse
import json
import sys

import bpy
from mathutils import Matrix, Vector

RESULT_PREFIX = "FORJIA_RESULT "
EPS = 1e-6


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="apply_transforms.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--collection", help="only objects in this collection")
    parser.add_argument("--origin", choices=("base", "center", "keep"), default="base",
                        help="base: bottom centre (props, characters); center: bounds centre")
    parser.add_argument("--no-save", action="store_true", help="do not save the .blend")
    return parser.parse_args(argv)


def meshes(collection: str | None) -> list:
    if collection:
        found = bpy.data.collections.get(collection)
        if found is None:
            emit({"ok": False, "summary": f"Collection '{collection}' not found.",
                  "collections": [c.name for c in bpy.data.collections]})
            sys.exit(1)
        pool = found.all_objects
    else:
        pool = bpy.context.scene.objects
    return [o for o in pool if o.type == "MESH"]


def is_identity_rot_scale(obj) -> bool:
    rot_scale = obj.matrix_basis.to_3x3()
    return all(abs(rot_scale[i][j] - (1.0 if i == j else 0.0)) < EPS
               for i in range(3) for j in range(3))


def bake_rotation_scale(obj) -> bool:
    """Move rotation and scale into the mesh data; keep the location. True if it changed."""
    if is_identity_rot_scale(obj) or obj.data.users > 1:
        return False
    location = obj.matrix_basis.to_translation()
    obj.data.transform(obj.matrix_basis.to_3x3().to_4x4())
    obj.matrix_basis = Matrix.Translation(location)
    obj.data.update()
    return True


def set_origin(obj, mode: str) -> bool:
    if mode == "keep" or not obj.data.vertices or obj.children:
        return False
    xs, ys, zs = zip(*(v.co for v in obj.data.vertices))
    target = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2,
                     min(zs) if mode == "base" else (min(zs) + max(zs)) / 2))
    if target.length < EPS:
        return False
    # Called after bake_rotation_scale, so the object matrix is a pure translation here.
    obj.data.transform(Matrix.Translation(-target))
    obj.matrix_basis = Matrix.Translation(obj.matrix_basis.to_translation() + target)
    obj.data.update()
    return True


def main() -> None:
    args = parse()
    units = bpy.context.scene.unit_settings
    units_changed = units.system != "METRIC" or abs(units.scale_length - 1.0) > EPS
    units.system, units.scale_length = "METRIC", 1.0
    applied, moved, shared = [], [], []
    for obj in meshes(args.collection):
        if obj.data.users > 1 and not is_identity_rot_scale(obj):
            shared.append(obj.name)
            continue
        if bake_rotation_scale(obj):
            applied.append(obj.name)
        if set_origin(obj, args.origin):
            moved.append(obj.name)
    saved = None
    if not args.no_save and bpy.data.filepath and (applied or moved or units_changed):
        bpy.ops.wm.save_mainfile()
        saved = bpy.data.filepath
    warnings = [f"'{n}': mesh data is shared with other objects; make it single-user first"
                for n in shared]
    warnings += [f"'{o.name}': has children, origin left in place"
                 for o in meshes(args.collection) if o.children and args.origin != "keep"]
    emit({"summary": f"Applied transforms on {len(applied)} mesh(es), moved {len(moved)} "
                     f"origin(s) to {args.origin}.",
          "applied": applied, "origin_moved": moved, "units_fixed": units_changed,
          "saved": saved, "warnings": warnings})


main()
