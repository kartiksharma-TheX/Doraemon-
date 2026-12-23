"""Render a preview contact sheet (front, side, back, three-quarter) and report scene problems.

Run: forjia blender run skills/blender-modeling/scripts/contact_sheet.py --blend FILE.blend --
     --out preview.png [--collection NAME] [--size 512] [--shading texture|material|solid]

Uses Workbench, which needs no GPU ray tracing and is deterministic, with its own temporary
camera so the scene's camera is not touched. Also reports what would make a real render or an
export look wrong: meshes without a material, image textures whose file is missing, objects
hidden from render. Nothing in the .blend is saved. Prints one `FORJIA_RESULT {json}` line.
Written for Blender 4.2 and later; tested with the bpy 5.0 module.
"""

import argparse
import json
import math
import os
import re
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

RESULT_PREFIX = "FORJIA_RESULT "
VIEWS = (("front", 0.0), ("side", 90.0), ("back", 180.0), ("three_quarter", 45.0))
ELEVATION_DEG = 15.0
MARGIN = 1.25
LOWER_LOD_RE = re.compile(r"_LOD[1-9]\d*$")


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="contact_sheet.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, help="PNG path for the 2x2 sheet")
    parser.add_argument("--collection")
    parser.add_argument("--size", type=int, default=512, help="pixels per view (default 512)")
    parser.add_argument("--shading", choices=("texture", "material", "solid"), default="texture")
    return parser.parse_args(argv)


def scene_problems(objects) -> list:
    problems = []
    for obj in objects:
        if obj.type == "MESH" and not any(slot.material for slot in obj.material_slots):
            problems.append(f"'{obj.name}': no material")
        if obj.hide_render:
            problems.append(f"'{obj.name}': hidden from render")
    for image in bpy.data.images:
        if image.source == "FILE" and image.packed_file is None and image.filepath:
            path = bpy.path.abspath(image.filepath)
            if not os.path.isfile(path):
                problems.append(f"image '{image.name}': file missing ({image.filepath})")
    return problems


def bounds(objects):
    points = [obj.matrix_world @ Vector(c) for obj in objects for c in obj.bound_box]
    low = Vector([min(p[i] for p in points) for i in range(3)])
    high = Vector([max(p[i] for p in points) for i in range(3)])
    return low, high


def configure(scene, size: int, shading: str) -> None:
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = {"texture": "TEXTURE", "material": "MATERIAL",
                                        "solid": "SINGLE"}[shading]
    scene.display.shading.show_cavity = True


def render_views(scene, objects, size: int, folder: str) -> list:
    low, high = bounds(objects)
    centre = (low + high) / 2
    radius = max((high - low).length / 2, 1e-3)
    camera_data = bpy.data.cameras.new("ForjiaSheetCam")
    camera = bpy.data.objects.new("ForjiaSheetCam", camera_data)
    scene.collection.objects.link(camera)
    camera_data.lens = 50.0
    distance = radius * MARGIN / math.tan(camera_data.angle / 2)
    previous = scene.camera
    scene.camera = camera
    paths = []
    try:
        for name, azimuth in VIEWS:
            az, el = math.radians(azimuth), math.radians(ELEVATION_DEG)
            offset = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el),
                             math.sin(el))) * distance
            camera.location = centre + offset
            camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
            camera_data.clip_end = distance + radius * 4
            path = os.path.join(folder, f"{name}.png")
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            paths.append(path)
    finally:
        scene.camera = previous
        bpy.data.objects.remove(camera, do_unlink=True)
        bpy.data.cameras.remove(camera_data)
    return paths


def compose(paths: list, size: int, out: str) -> None:
    tiles = []
    for path in paths:
        image = bpy.data.images.load(path)
        tiles.append(np.array(image.pixels[:], dtype=np.float32).reshape(size, size, 4))
        bpy.data.images.remove(image)
    # Blender pixel rows start at the bottom: the top row of the sheet is the last block.
    sheet = np.vstack([np.hstack(tiles[2:4]), np.hstack(tiles[0:2])][::-1])
    result = bpy.data.images.new("ForjiaSheet", size * 2, size * 2, alpha=True)
    result.pixels.foreach_set(sheet.ravel())
    result.filepath_raw = out
    result.file_format = "PNG"
    result.save()
    bpy.data.images.remove(result)


def main() -> None:
    args = parse()
    scene = bpy.context.scene
    if args.collection:
        found = bpy.data.collections.get(args.collection)
        if found is None:
            emit({"ok": False, "summary": f"Collection '{args.collection}' not found."})
            sys.exit(1)
        objects = [o for o in found.all_objects if o.type == "MESH"]
    else:
        objects = [o for o in scene.objects if o.type == "MESH"]
    lower_lods = [o for o in objects if LOWER_LOD_RE.search(o.name)]
    for obj in lower_lods:  # render LOD0 only; restored before exit because nothing is saved
        obj.hide_render = True
    objects = [o for o in objects if o not in lower_lods]
    if not objects:
        emit({"ok": False, "summary": "No mesh to preview."})
        sys.exit(1)
    configure(scene, args.size, args.shading)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        compose(render_views(scene, objects, args.size, folder), args.size, out)
    problems = scene_problems(objects)
    emit({"summary": f"Wrote a 2x2 preview sheet of {len(objects)} mesh(es) to "
                     f"{os.path.basename(out)}; {len(problems)} scene problem(s).",
          "sheet": out, "views": [v for v, _ in VIEWS], "problems": problems,
          "warnings": problems})


main()
