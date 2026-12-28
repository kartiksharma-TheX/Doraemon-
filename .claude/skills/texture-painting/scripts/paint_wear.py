"""Paint a model's texture set headless in Blender: colours per part, edge wear, cavity dirt.

Run: forjia blender run skills/texture-painting/scripts/paint_wear.py --blend FILE.blend --
     --object NAME --spec paint.json --out-dir DIR [--resolution 1024] [--samples 16]

paint.json:
  {"parts": {"Metal": {"base": "#6b6f73", "roughness": 0.45, "metallic": 1},
             "Wood":  {"base": "#7a5233", "roughness": 0.7,  "metallic": 0}},
   "default": {"base": "#808080", "roughness": 0.6, "metallic": 0},
   "wear": {"amount": 0.35, "base": "#c9c2b6", "roughness": 0.3},
   "dirt": {"amount": 0.4, "base": "#3b3026", "roughness": 0.9}}
Parts are the object's material slot names. Wear follows convex edges (Cycles pointiness),
dirt follows cavities (Cycles ambient occlusion), each from 0 (none) to 1 (heavy). The mask
nodes are built on a copy of each material and baked with Cycles on the CPU (no GPU, no window)
into <object>_basecolor.png (sRGB), <object>_roughness.png and <object>_metallic.png (Non-Color).
The object needs UVs without overlaps (`blender-uv-bake`). The .blend is not saved. Prints one
`FORJIA_RESULT {json}` line. Written for Blender 4.2+; not run in CI (no Blender there): check
the result with map_set_check.py and a contact sheet.
"""

import argparse
import json
import os
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "
EDGE_RAMP = (0.5, 0.56)  # pointiness: 0.5 is flat; common practice for edge masks
AO_DISTANCE = 0.2  # metres searched for occluders; common practice at prop scale


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def fail(summary: str, **data) -> None:
    emit({"ok": False, "summary": summary, **data})
    sys.exit(1)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="paint_wear.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--object", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--resolution", type=int, default=1024)
    parser.add_argument("--samples", type=int, default=16)
    return parser.parse_args(argv)


def rgb(text: str) -> tuple:
    text = text.lstrip("#")
    return (*(int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)), 1.0)


def ramp(nodes, links, source, low, high, invert=False):
    node = nodes.new("ShaderNodeValToRGB")
    node.color_ramp.elements[0].position, node.color_ramp.elements[1].position = low, high
    if invert:
        node.color_ramp.elements[0].color = (1, 1, 1, 1)
        node.color_ramp.elements[1].color = (0, 0, 0, 1)
    links.new(source, node.inputs["Fac"])
    return node.outputs["Color"]


def mix(nodes, links, factor, first, second):
    node = nodes.new("ShaderNodeMix")
    node.data_type = "RGBA"
    links.new(factor, node.inputs[0])
    for socket, value in ((node.inputs[6], first), (node.inputs[7], second)):
        if isinstance(value, tuple):
            socket.default_value = value
        else:
            links.new(value, socket)
    return node.outputs[2]


def scaled(nodes, links, mask, amount):
    node = nodes.new("ShaderNodeMath")
    node.operation = "MULTIPLY"
    links.new(mask, node.inputs[0])
    node.inputs[1].default_value = amount
    return node.outputs[0]


def grey(value: float) -> tuple:
    return (value, value, value, 1.0)


def build(material, part: dict, spec: dict, channel: str, image) -> None:
    """Replace the material's output with an emission of one channel, masked by wear and dirt."""
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    geometry = nodes.new("ShaderNodeNewGeometry")
    occlusion = nodes.new("ShaderNodeAmbientOcclusion")
    occlusion.inputs["Distance"].default_value = AO_DISTANCE
    edge = scaled(nodes, links, ramp(nodes, links, geometry.outputs["Pointiness"], *EDGE_RAMP),
                  float(spec.get("wear", {}).get("amount", 0)))
    cavity = scaled(nodes, links, ramp(nodes, links, occlusion.outputs["AO"], 0.3, 0.9,
                                       invert=True),
                    float(spec.get("dirt", {}).get("amount", 0)))

    def value(layer: dict) -> tuple:
        if channel == "basecolor":
            return rgb(layer["base"])
        return grey(float(layer.get(channel, 0.0 if channel == "metallic" else 0.5)))

    wear = {**part, **spec.get("wear", {})}
    dirt = {**part, **spec.get("dirt", {})}
    wear.setdefault("metallic", part.get("metallic", 0))
    dirt["metallic"] = 0  # dirt covers metal
    colour = mix(nodes, links, edge, value(part), value(wear))
    colour = mix(nodes, links, cavity, colour, value(dirt))
    emission = nodes.new("ShaderNodeEmission")
    links.new(colour, emission.inputs["Color"])
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    target = nodes.new("ShaderNodeTexImage")
    target.image = image
    nodes.active = target


def main() -> None:
    args = parse()
    obj = bpy.data.objects.get(args.object)
    if obj is None or obj.type != "MESH":
        fail(f"no mesh object {args.object!r}")
    if not obj.data.uv_layers:
        fail(f"{args.object} has no UVs; unwrap it first (blender-uv-bake)")
    try:
        with open(args.spec, encoding="utf-8") as handle:
            spec = json.load(handle)
    except (OSError, ValueError) as exc:
        fail(f"bad spec: {exc}")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if not obj.material_slots:
        obj.data.materials.append(None)  # one slot, painted with the spec's default
    originals = [slot.material for slot in obj.material_slots]
    os.makedirs(args.out_dir, exist_ok=True)
    written = []
    for channel in ("basecolor", "roughness", "metallic"):
        image = bpy.data.images.new(f"{args.object}_{channel}", args.resolution, args.resolution)
        image.colorspace_settings.name = "sRGB" if channel == "basecolor" else "Non-Color"
        for index, slot in enumerate(obj.material_slots):
            source = originals[index]
            name = source.name if source else ""
            copy = source.copy() if source else bpy.data.materials.new("forjia_paint")
            build(copy, spec.get("parts", {}).get(name, spec.get("default", {
                "base": "#808080", "roughness": 0.6, "metallic": 0})), spec, channel, image)
            slot.material = copy
        bpy.ops.object.bake(type="EMIT", margin=16, use_clear=True)
        path = os.path.join(args.out_dir, f"{args.object}_{channel}.png")
        image.filepath_raw = path
        image.file_format = "PNG"
        image.save()
        written.append(path)
    for index, slot in enumerate(obj.material_slots):
        slot.material = originals[index]
    emit({"ok": True, "summary": f"Painted {args.object}: {len(written)} maps.",
          "files": written, "resolution": args.resolution})


main()
