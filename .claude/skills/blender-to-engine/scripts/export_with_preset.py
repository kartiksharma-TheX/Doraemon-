"""Export a scene or collection with a named preset from ../assets/export-presets.json.

Run: forjia blender run skills/blender-to-engine/scripts/export_with_preset.py --blend FILE.blend --
     --preset unreal-rigged --out export/unreal/hero.fbx [--collection NAME] [--presets FILE]

Use it when `forjia export` (static presets) is not enough: rigged characters (deform-only
bones, every action as a clip), web glTF with Draco, or a project's own preset file. Selects
the meshes, armatures and empties of the collection (or scene), exports with the preset's
operator arguments, and reports the written file. Prints one `FORJIA_RESULT {json}` line.
Written for Blender 4.2 and later; presets checked against the bpy 5.0 module.
"""

import argparse
import json
import os
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
DEFAULT_PRESETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "assets",
                               "export-presets.json")
TYPES = ("MESH", "ARMATURE", "EMPTY")


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def fail(summary: str, **data) -> None:
    emit({"ok": False, "summary": summary, **data})
    sys.exit(1)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="export_with_preset.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--preset", required=True)
    parser.add_argument("--out", required=True, help="output file (extension from the preset)")
    parser.add_argument("--collection")
    parser.add_argument("--presets", default=DEFAULT_PRESETS, help="preset JSON file")
    return parser.parse_args(argv)


def main() -> None:
    args = parse()
    with open(args.presets, encoding="utf-8") as handle:
        presets = {k: v for k, v in json.load(handle).items() if not k.startswith("_")}
    if args.preset not in presets:
        fail(f"Unknown preset '{args.preset}'.", presets=sorted(presets))
    preset = presets[args.preset]
    if args.collection:
        collection = bpy.data.collections.get(args.collection)
        if collection is None:
            fail(f"Collection '{args.collection}' not found.")
        objects = [o for o in collection.all_objects if o.type in TYPES]
    else:
        objects = [o for o in bpy.context.scene.objects if o.type in TYPES]
    if not any(o.type in ("MESH", "ARMATURE") for o in objects):
        fail("Nothing to export: no mesh or armature found.")
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in bpy.context.scene.objects:
        obj.select_set(False)
    for obj in objects:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    out = os.path.abspath(args.out)
    root, ext = os.path.splitext(out)
    if ext.lower() != preset["extension"]:
        out = root + preset["extension"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    options = dict(preset["args"])
    if "object_types" in options:
        options["object_types"] = set(options["object_types"])
    if preset["exporter"] == "gltf":
        bpy.ops.export_scene.gltf(filepath=out, use_selection=True, **options)
    else:
        bpy.ops.export_scene.fbx(filepath=out, use_selection=True, **options)
    if not os.path.isfile(out):
        fail(f"The exporter did not write {out}.")
    emit({"summary": f"Exported {len(objects)} object(s) with preset {args.preset} to "
                     f"{os.path.basename(out)}.",
          "out": out, "bytes": os.path.getsize(out), "preset": args.preset,
          "objects": [o.name for o in objects], "actions": [a.name for a in bpy.data.actions]})


main()
