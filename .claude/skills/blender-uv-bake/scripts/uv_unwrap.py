"""Unwrap meshes without overlaps, with even texel density and padding sized for the texture.

Run: forjia blender run skills/blender-uv-bake/scripts/uv_unwrap.py --blend FILE.blend --
     [--collection NAME] [--resolution 2048] [--padding-px 16] [--method smart|seams]
     [--atlas] [--force] [--no-save]

smart: Smart UV Project (angle 66 degrees), good for hard-surface props with no seams marked.
seams: Unwrap along the seams already marked (characters, organic shapes).
Then Average Islands Scale (even texel density) and Pack Islands with a margin of
padding_px / resolution. --atlas packs all objects into one shared UV space (one texture).
Objects that already have UVs are skipped unless --force. Prints one `FORJIA_RESULT {json}` line.
Written for Blender 4.2 and later; tested with the bpy 5.0 module.
"""

import argparse
import json
import math
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
ANGLE_LIMIT_DEG = 66.0


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="uv_unwrap.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--collection")
    parser.add_argument("--resolution", type=int, default=2048, help="texture size in px")
    parser.add_argument("--padding-px", type=float, default=16.0,
                        help="gap between islands in px at that resolution (default 16)")
    parser.add_argument("--method", choices=("smart", "seams"), default="smart")
    parser.add_argument("--atlas", action="store_true", help="pack all objects together")
    parser.add_argument("--force", action="store_true", help="re-unwrap objects that have UVs")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args(argv)


def targets(args) -> list:
    if args.collection:
        found = bpy.data.collections.get(args.collection)
        if found is None:
            emit({"ok": False, "summary": f"Collection '{args.collection}' not found."})
            sys.exit(1)
        pool = found.all_objects
    else:
        pool = bpy.context.scene.objects
    return [o for o in pool if o.type == "MESH" and (args.force or not o.data.uv_layers)]


def unwrap(objects: list, args, margin: float) -> None:
    for obj in bpy.context.scene.objects:
        obj.select_set(False)
    for obj in objects:
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="UVMap")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if args.method == "smart":
        bpy.ops.uv.smart_project(angle_limit=math.radians(ANGLE_LIMIT_DEG), island_margin=margin)
    else:
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margin)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def main() -> None:
    args = parse()
    objects = targets(args)
    if not objects:
        emit({"summary": "Nothing to unwrap (every mesh already has UVs; use --force).",
              "unwrapped": []})
        return
    margin = args.padding_px / args.resolution
    groups = [objects] if args.atlas else [[o] for o in objects]
    for group in groups:
        unwrap(group, args, margin)
    saved = None
    if not args.no_save and bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
        saved = bpy.data.filepath
    emit({"summary": f"Unwrapped {len(objects)} mesh(es) ({args.method}, margin "
                     f"{args.padding_px:g} px at {args.resolution} px"
                     f"{', one atlas' if args.atlas else ''}).",
          "unwrapped": [o.name for o in objects], "margin_uv": round(margin, 5), "saved": saved,
          "next": "forjia review mesh FILE.blend (UV overlap and texel density)"})


main()
