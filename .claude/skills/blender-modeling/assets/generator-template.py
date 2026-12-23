"""Generator template: copy to art/source/<asset>/build_<asset>.py and edit build().

Run: forjia blender run art/source/<asset>/build_<asset>.py --
     --out art/source/<asset>/<asset>.blend [--seed 1] [--size 1.0]

Rerunnable: it starts from an empty scene, so the same arguments always give the same file.
Prints one `FORJIA_RESULT {json}` line. Written for Blender 4.2 and later.
"""

import argparse
import json
import os
import random
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
ASSET = "Crate"  # object and collection name: ASCII, no spaces


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help=".blend file to write")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--size", type=float, default=1.0, help="edge length in metres")
    return parser.parse_args(argv)


def box(name: str, size: float, collection) -> bpy.types.Object:
    h = size / 2
    verts = [(x, y, z) for z in (0, size) for y in (-h, h) for x in (-h, h)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def build(args: argparse.Namespace, rng: random.Random) -> list:
    collection = bpy.data.collections.new(ASSET)
    bpy.context.scene.collection.children.link(collection)
    body = box(ASSET, args.size, collection)  # origin at the base centre, +Z up
    bevel = body.modifiers.new("Bevel", "BEVEL")
    bevel.width, bevel.segments = 0.02 * args.size, 2
    material = bpy.data.materials.new(f"M_{ASSET}")
    body.data.materials.append(material)
    # UVs come next with blender-uv-bake; `forjia review mesh` reports "no UVs" until then.
    return [body]


def main() -> None:
    args = parse()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system, scene.unit_settings.scale_length = "METRIC", 1.0
    objects = build(args, random.Random(args.seed))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out))
    emit({"summary": f"Built {ASSET} ({len(objects)} object(s)) into {os.path.basename(args.out)}.",
          "out": os.path.abspath(args.out), "objects": [o.name for o in objects]})


main()
