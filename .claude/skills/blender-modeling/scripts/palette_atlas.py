"""Put every mesh on one small palette texture: one material, one draw call, the bible's colours.

Usage: blender -b FILE.blend --python palette_atlas.py -- --bible docs/style-bible.md
       --out art/textures/palette.png [--collection NAME] [--shades 4] [--swatch-px 16]
       [--name M_Palette] [--no-save]

Reads the `## Palette` colours (#rrggbb) of the style bible, or `--colours "#aabbcc,#..."`, and
writes a PNG with one column per colour and one row per shade (lighter to darker), padded to a
power of two. For each face
it takes the base colour of the face's material (Principled BSDF Base Color, else the viewport
colour), finds the nearest swatch in CIELAB, and moves the face's UVs onto that swatch's centre.
Then every material slot is replaced by one material that reads the atlas with Closest
filtering. Faces keep their colour, the model keeps its shape, and the whole set shares one
texture of a few kilobytes. Rerunning is safe: the atlas and material are rebuilt by name.

Prints one `FORJIA_RESULT {json}` line; `data.far` lists source colours more than --near away from
every swatch (colours that were not from the bible; check them in the contact sheet).
Written for Blender 4.2+; tested with the bpy 5.0 module.
"""

import argparse
import json
import os
import re
import sys

import bmesh
import bpy

RESULT_PREFIX = "FORJIA_RESULT "
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
SHADE_STEP = 0.18   # each row is this much lighter or darker (common practice for ramps)
UV_LAYER = "UVMap"


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="palette_atlas.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bible", help="style bible with a '## Palette' section")
    parser.add_argument("--colours", help="comma-separated #rrggbb, instead of --bible")
    parser.add_argument("--out", required=True, help="PNG to write")
    parser.add_argument("--collection", help="only meshes in this collection")
    parser.add_argument("--shades", type=int, default=4, help="rows: lighter to darker")
    parser.add_argument("--swatch-px", type=int, default=16)
    parser.add_argument("--name", default="M_Palette", help="material and image name")
    parser.add_argument("--near", type=float, default=25.0,
                        help="CIELAB distance above which a source colour is reported as far")
    parser.add_argument("--no-save", action="store_true")
    return parser.parse_args(argv)


def palette_from(args) -> list[str]:
    if args.colours:
        text = args.colours
    elif args.bible:
        lines, current = [], None
        with open(args.bible, encoding="utf-8") as handle:
            for line in handle:
                heading = HEADING_RE.match(line)
                if heading:
                    current = heading.group(1).strip().lower()
                elif current == "palette":
                    lines.append(line)
        text = "".join(lines)
    else:
        text = ""
    return ["#" + value.lower() for value in HEX_RE.findall(text)]


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lab(linear_rgb) -> tuple:
    r, g, b = linear_rgb[:3]
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta(a, b) -> float:
    return sum((p - q) ** 2 for p, q in zip(a, b)) ** 0.5


def swatches(palette: list[str], shades: int) -> list[dict]:
    """One swatch per colour and shade, colours in sRGB 0-1, rows from light (0) to dark."""
    found = []
    middle = (shades - 1) / 2
    for column, value in enumerate(palette):
        base = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        for row in range(shades):
            step = (middle - row) * SHADE_STEP
            colour = [min(1.0, c + (1 - c) * step) if step > 0 else c * (1 + step) for c in base]
            linear = [srgb_to_linear(c) for c in colour]
            found.append({"column": column, "row": row, "srgb": colour, "lab": lab(linear),
                          "hex": "#" + "".join(f"{round(c * 255):02x}" for c in colour)})
    return found


def build_image(name: str, cells: list[dict], columns: int, rows: int, px: int, out: str):
    image = bpy.data.images.get(name)
    if image:
        bpy.data.images.remove(image)
    width, height = columns * px, rows * px
    image = bpy.data.images.new(name, width, height, alpha=False)
    pixels = [0.0] * (width * height * 4)
    for cell in cells:
        top = (rows - 1 - cell["row"]) * px  # Blender images start at the bottom row
        for y in range(top, top + px):
            for x in range(cell["column"] * px, (cell["column"] + 1) * px):
                i = (y * width + x) * 4
                pixels[i:i + 4] = [*cell["srgb"], 1.0]
    image.pixels.foreach_set(pixels)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    image.filepath_raw = os.path.abspath(out)
    image.file_format = "PNG"
    image.save()
    return image


def build_material(name: str, image):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    texture = nodes.new("ShaderNodeTexImage")
    texture.image, texture.interpolation = image, "Closest"
    shader.inputs["Roughness"].default_value = 0.8
    links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material


def material_colour(material) -> list[float]:
    """Linear RGB of the material's base colour."""
    if material and material.use_nodes and material.node_tree:
        for node in material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                return list(node.inputs["Base Color"].default_value)[:3]
    if material:
        return list(material.diffuse_color)[:3]
    return [0.8, 0.8, 0.8]


def nearest(colour_lab, cells: list[dict]) -> tuple[dict, float]:
    best = min(cells, key=lambda c: delta(colour_lab, c["lab"]))
    return best, delta(colour_lab, best["lab"])


def remap(obj, cells, columns, rows, material, near: float) -> dict:
    sources = [s.material for s in obj.material_slots] or [None]
    choice = {}
    far = []
    for index, source in enumerate(sources):
        if source is not None and source.name == material.name:
            continue
        cell, distance = nearest(lab(material_colour(source)), cells)
        choice[index] = cell
        if distance > near:
            far.append({"material": source.name if source else None, "swatch": cell["hex"],
                        "distance": round(distance, 1)})
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.get(UV_LAYER) or bm.loops.layers.uv.verify()
    for face in bm.faces:
        cell = choice.get(face.material_index)
        if cell is None:
            continue
        u = (cell["column"] + 0.5) / columns
        v = (rows - 1 - cell["row"] + 0.5) / rows
        for loop in face.loops:
            loop[uv].uv = (u, v)
        face.material_index = 0
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return {"object": obj.name, "swatches": sorted({c["hex"] for c in choice.values()}),
            "far": far}


def main() -> None:
    args = parse()
    palette = palette_from(args)
    if len(palette) < 2:
        emit({"ok": False, "summary": "Need at least 2 palette colours (--bible or --colours)."})
        sys.exit(1)
    cells = swatches(palette, args.shades)
    columns = 1 << (len(palette) - 1).bit_length()  # power of two wide, for mipmaps and BCn
    rows = 1 << (args.shades - 1).bit_length()
    image = build_image(args.name, cells, columns, rows, args.swatch_px, args.out)
    material = build_material(args.name, image)
    if args.collection:
        collection = bpy.data.collections.get(args.collection)
        if collection is None:
            emit({"ok": False, "summary": f"Collection '{args.collection}' not found."})
            sys.exit(1)
        pool = collection.all_objects
    else:
        pool = bpy.context.scene.objects
    results = [remap(o, cells, columns, rows, material, args.near)
               for o in pool if o.type == "MESH"]
    if not args.no_save and bpy.data.filepath:
        bpy.ops.wm.save_mainfile()
    far = [f | {"object": r["object"]} for r in results for f in r["far"]]
    emit({"ok": True,
          "summary": f"{len(results)} meshes on one {image.size[0]}x{image.size[1]} palette "
                     f"atlas, {len(far)} colour(s) far from the bible.",
          "atlas": os.path.abspath(args.out), "material": material.name, "meshes": results,
          "far": far})


main()
