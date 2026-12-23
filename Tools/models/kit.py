"""Small modelling kit for Blender. Everything is written in Unity's space (x right, y up, z forward, metres); u() turns it into
Blender's, so that the FBX comes out the same way round. A material's name is the paint the game puts on it (Palette in World.cs)."""
import math, random
import bpy, bmesh
from mathutils import Matrix, Vector, noise

u = lambda p: Vector((-p[0], -p[2], p[1]))
COLOURS = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def paint(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    c = COLOURS.get(name, (.5, .5, .5, .7))
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c[:3], 1); b.inputs["Roughness"].default_value = c[3]
    m.diffuse_color = (*c[:3], 1)
    return m


def empty(name, at=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    place(o, at, parent); return o


def place(o, at, parent=None):
    o.parent = parent
    o.location = u(at) - (parent.matrix_world.translation if parent else Vector())
    bpy.context.view_layer.update()


def finish(name, bm, coat, at=(0, 0, 0), parent=None, bevel=0, smooth=None, segments=2, uv=1.0):
    """at is the pivot, in the scene. The geometry in bm is relative to it, already in Blender's axes."""
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if not me.materials: me.materials.append(paint(coat))
    place(o, at, parent)
    if bevel:
        m = o.modifiers.new("b", "BEVEL"); m.width = bevel; m.segments = segments; m.limit_method = "ANGLE"; m.angle_limit = math.radians(35); m.harden_normals = False
        bake(o)
    if smooth is not None:
        for p in o.data.polygons: p.use_smooth = True
        o.data.set_sharp_from_angle(angle=math.radians(smooth))
    if uv: box_uv(o, uv)
    return o


def bake(o):
    d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(d)); old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); me.name = o.name


def box_uv(o, metres=1.0):
    """Texture runs at one repeat per metre from whichever side each face looks to, in scene space, so boards line up between parts."""
    me = o.data; me.uv_layers.active or me.uv_layers.new(name="UVMap"); lay = me.uv_layers.active.data; t = o.matrix_world.translation
    for p in me.polygons:
        n = p.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co + t
            lay[li].uv = ((c.y, c.z) if a == 0 else (c.x, c.z) if a == 1 else (c.x, c.y)); lay[li].uv /= metres


def box(name, centre, size, coat, parent=None, bevel=.004, pivot=None, turn=0, tilt=(0, 0), uv=1.0, smooth=None):
    """turn is about up, in Unity's sense (clockwise from above). tilt is (about x, about z)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(size[0], size[2], size[1]), verts=bm.verts)
    r = Matrix.Rotation(math.radians(-turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt[0]), 4, "X") @ Matrix.Rotation(math.radians(tilt[1]), 4, "Y")
    bmesh.ops.transform(bm, matrix=r, verts=bm.verts)
    pivot = pivot or centre
    bmesh.ops.translate(bm, vec=u(centre) - u(pivot), verts=bm.verts)
    return finish(name, bm, coat, pivot, parent, bevel, smooth if smooth is not None else (30 if bevel else None), uv=uv)


def loft(name, rings, coat, at=(0, 0, 0), parent=None, sides=20, caps=True, smooth=60, wobble=0, uv=1.0, seed=0, power=2.0):
    """rings: (x, y, z, half-width, half-depth[, turn]) from bottom to top; each is a flat rounded outline facing up."""
    bm = bmesh.new(); loops = []
    for k, ring in enumerate(rings):
        x, y, z, w, d = ring[:5]; t = math.radians(ring[5]) if len(ring) > 5 else 0; vs = []
        for i in range(sides):
            a = 2 * math.pi * i / sides; c, s = math.cos(a), math.sin(a)
            px = math.copysign(abs(c) ** (2 / power), c) * w; pz = math.copysign(abs(s) ** (2 / power), s) * d
            if wobble:
                q = 1 + wobble * noise.noise(Vector((c * 2.2 + seed, s * 2.2, y * 3.1))) + wobble * .5 * noise.noise(Vector((c * 6 + seed, s * 6, y * 2)))
                px *= q; pz *= q
            vs.append(bm.verts.new(u((x + px * math.cos(t) - pz * math.sin(t), y, z + px * math.sin(t) + pz * math.cos(t)))))
        loops.append(vs)
    for a, b in zip(loops, loops[1:]):
        for i in range(sides): bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    if caps: bm.faces.new(loops[0]); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, coat, at, parent, smooth=smooth, uv=uv)


def tube(name, points, radius, coat, at=(0, 0, 0), parent=None, sides=8, smooth=70, caps=True, uv=1.0):
    """points relative to at; radius is one number or one per point."""
    P = [u(p) for p in points]; R = radius if isinstance(radius, (list, tuple)) else [radius] * len(P)
    bm = bmesh.new(); loops = []; up = Vector((0, 0, 1)); last = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = (last - d * last.dot(d)).normalized() if last else (d.cross(up) if abs(d.dot(up)) < .9 else d.cross(Vector((1, 0, 0)))).normalized()
        last = n; b = d.cross(n)
        loops.append([bm.verts.new(p + (n * math.cos(2 * math.pi * k / sides) + b * math.sin(2 * math.pi * k / sides)) * R[i]) for k in range(sides)])
    for a, b in zip(loops, loops[1:]):
        for i in range(sides): bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    if caps: bm.faces.new(loops[0]); bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, coat, at, parent, smooth=smooth, uv=uv)


def lathe(name, profile, coat, at=(0, 0, 0), parent=None, sides=24, smooth=40, axis="y", uv=1.0):
    """profile: (radius, height) pairs, turned about an axis through at."""
    bm = bmesh.new(); loops = []
    for r, h in profile:
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides; p = (math.cos(a) * r, h, math.sin(a) * r)
            ring.append(bm.verts.new(u(p if axis == "y" else (h, p[0], p[2]) if axis == "x" else (p[0], p[2], h))))
        loops.append(ring)
    for a, b in zip(loops, loops[1:]):
        for i in range(sides): bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    for l, r in ((loops[0], profile[0][0]), (loops[-1], profile[-1][0])):
        if r > 1e-4: bm.faces.new(l)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, coat, at, parent, smooth=smooth, uv=uv)


def cloth(name, size, coat, at, parent=None, height=lambda x, z: 0, cells=48, thick=.02, uv=1.0, smooth=80):
    """A draped sheet: size is (x, z), height(x, z) in metres."""
    bm = bmesh.new(); nz = max(4, int(cells * size[1] / size[0])); g = []
    for j in range(nz + 1):
        g.append([bm.verts.new(u((x := (i / cells - .5) * size[0], height(x, z := (j / nz - .5) * size[1]), z))) for i in range(cells + 1)])
    for j in range(nz):
        for i in range(cells): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if thick:
        ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0, 0, -thick), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, coat, at, parent, smooth=smooth, uv=uv)


def join(name, objects):
    """One mesh from several, keeping their paints as separate submeshes. The first one's pivot stays."""
    keep = objects[0]
    with bpy.context.temp_override(active_object=keep, object=keep, selected_objects=objects, selected_editable_objects=objects): bpy.ops.object.join()
    keep.name = name; keep.data.name = name
    return keep


def export(path):
    bpy.ops.export_scene.fbx(filepath=str(path), axis_forward="-Z", axis_up="Y", bake_space_transform=True, apply_scale_options="FBX_SCALE_ALL",
                             object_types={"EMPTY", "MESH"}, mesh_smooth_type="FACE", use_tspace=False, bake_anim=False, add_leaf_bones=False)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons)
    print(f"{path.name}: {len(bpy.data.objects)} objects, {tris} triangles, {path.stat().st_size / 1024:.0f} KB")


def view(path, frm, look, fov=40, size=(960, 540), dutch=0, samples=48, lights=(), world=(.01, .015, .035), exposure=0):
    """Renders one picture for checking. fov is vertical, as in Unity."""
    s = bpy.context.scene; cam = bpy.data.objects.get("Eye") or bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    if cam.name not in s.collection.objects: s.collection.objects.link(cam)
    cam.location = u(frm); cam.rotation_euler = ((u(look) - u(frm)).to_track_quat("-Z", "Y") @ Matrix.Rotation(math.radians(-dutch), 3, "Z").to_quaternion()).to_euler()
    cam.data.sensor_fit = "VERTICAL"; cam.data.angle = math.radians(fov); cam.data.clip_start = .02; s.camera = cam
    for i, l in enumerate(lights):
        n = f"Lamp{i}"; o = bpy.data.objects.get(n)
        if not o:
            o = bpy.data.objects.new(n, bpy.data.lights.new(n, l["type"])); s.collection.objects.link(o)
        o.data.energy = l["power"]; o.data.color = l.get("colour", (1, 1, 1))
        if l["type"] == "SUN": o.rotation_euler = u(l["dir"]).to_track_quat("-Z", "Y").to_euler(); o.data.angle = .02
        else: o.location = u(l["at"]); o.data.shadow_soft_size = l.get("size", .1)
    w = bpy.data.worlds.get("W") or bpy.data.worlds.new("W"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1); s.world = w
    s.render.engine = "CYCLES"; s.cycles.samples = samples; s.cycles.use_denoising = False; s.cycles.device = "CPU"; s.cycles.max_bounces = 4
    s.view_settings.view_transform = "AgX"; s.view_settings.exposure = exposure
    s.render.resolution_x, s.render.resolution_y = size; s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 82; s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
