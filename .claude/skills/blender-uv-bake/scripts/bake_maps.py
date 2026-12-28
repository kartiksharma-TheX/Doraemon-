"""Bake high-poly detail onto a low-poly mesh: tangent-space normal map and ambient occlusion.

Run: forjia blender run skills/blender-uv-bake/scripts/bake_maps.py --blend FILE.blend --
     --high NAME --low NAME --out-dir DIR [--maps normal,ao] [--resolution 2048]
     [--margin-px 16] [--extrusion 0.02] [--max-ray 0.0] [--cage NAME] [--samples 64]

Uses Cycles on the CPU (works headless, no GPU needed). The low mesh must have UVs without
overlaps (uv_unwrap.py). Writes <low>_normal.png (OpenGL / Y+ convention, as Blender bakes)
and <low>_ao.png as 8-bit PNG, Non-Color. Extrusion and max ray distance are in metres;
--cage uses a cage object instead of extrusion. Temporary image nodes are removed afterwards and
the .blend is not saved. Prints one `FORJIA_RESULT {json}` line. Written for Blender 4.2+;
tested with the bpy 5.0 module.
"""

import argparse
import json
import os
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
BAKE_TYPES = {"normal": "NORMAL", "ao": "AO"}


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def fail(summary: str, **data) -> None:
    emit({"ok": False, "summary": summary, **data})
    sys.exit(1)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="bake_maps.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--high", required=True, help="high-poly object (or collection name)")
    parser.add_argument("--low", required=True, help="low-poly object that receives the maps")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--maps", default="normal,ao")
    parser.add_argument("--resolution", type=int, default=2048)
    parser.add_argument("--margin-px", type=int, default=16)
    parser.add_argument("--extrusion", type=float, default=0.02, help="cage extrusion in metres")
    parser.add_argument("--max-ray", type=float, default=0.0,
                        help="max ray distance in metres (0 = unlimited)")
    parser.add_argument("--cage", help="cage object name (overrides --extrusion)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples (AO quality)")
    return parser.parse_args(argv)


def high_objects(name: str) -> list:
    obj = bpy.data.objects.get(name)
    if obj is not None:
        return [obj]
    collection = bpy.data.collections.get(name)
    if collection is not None:
        return [o for o in collection.all_objects if o.type == "MESH"]
    fail(f"High-poly object or collection '{name}' not found.")


def ensure_material(low) -> list:
    if not low.data.materials:
        low.data.materials.append(bpy.data.materials.new(f"M_{low.name}"))
    materials = []
    for slot in low.material_slots:
        material = slot.material
        material.use_nodes = True
        materials.append(material)
    return materials


def bake_one(kind: str, low, materials: list, args) -> str:
    name = f"{low.name}_{kind}"
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    image = bpy.data.images.new(name, args.resolution, args.resolution, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    nodes = []
    for material in materials:
        node = material.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        material.node_tree.nodes.active = node
        nodes.append((material, node))
    try:
        options = dict(type=BAKE_TYPES[kind], use_selected_to_active=True,
                       margin=args.margin_px, use_clear=True, target="IMAGE_TEXTURES",
                       max_ray_distance=args.max_ray)
        if kind == "normal":
            options["normal_space"] = "TANGENT"
        if args.cage:
            options.update(use_cage=True, cage_object=args.cage)
        else:
            options.update(use_cage=False, cage_extrusion=args.extrusion)
        bpy.ops.object.bake(**options)
        path = os.path.join(os.path.abspath(args.out_dir), f"{name}.png")
        image.filepath_raw = path
        image.file_format = "PNG"
        image.save()
        return path
    finally:
        for material, node in nodes:
            material.node_tree.nodes.remove(node)


def main() -> None:
    args = parse()
    low = bpy.data.objects.get(args.low)
    if low is None or low.type != "MESH":
        fail(f"Low-poly mesh '{args.low}' not found.")
    if not low.data.uv_layers:
        fail(f"'{low.name}' has no UVs; run uv_unwrap.py first.")
    highs = high_objects(args.high)
    kinds = [k.strip() for k in args.maps.split(",") if k.strip()]
    unknown = [k for k in kinds if k not in BAKE_TYPES]
    if unknown:
        fail(f"Unknown maps {unknown}; choose from {sorted(BAKE_TYPES)}.")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for obj in scene.objects:
        obj.select_set(False)
    for obj in highs:
        obj.hide_render = False
        obj.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    os.makedirs(os.path.abspath(args.out_dir), exist_ok=True)
    materials = ensure_material(low)
    written = {kind: bake_one(kind, low, materials, args) for kind in kinds}
    emit({"summary": f"Baked {', '.join(kinds)} for {low.name} at {args.resolution} px "
                     f"(margin {args.margin_px} px).",
          "maps": written, "resolution": args.resolution, "high": [o.name for o in highs],
          "next": "forjia review texture " + " ".join(written.values())})


main()
