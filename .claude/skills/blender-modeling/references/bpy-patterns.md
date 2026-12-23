# bpy patterns for headless, rerunnable generator scripts

Contents: running · result line · data API first · when operators are needed · idempotency ·
Geometry Nodes from Python · modifiers and evaluated meshes · bmesh clean-up · saving.

## Running

```bash
forjia blender run path/to/script.py --blend asset.blend -- --seed 3 --size 1.2
```

`forjia` starts `blender --background --factory-startup FILE --python-exit-code 1 --python SCRIPT -- ARGS`.
Factory startup means no user add-ons: pass `--user-prefs` to `forjia blender run` only when the
script needs an add-on the user installed (Rigify is bundled and can be enabled from Python with
`bpy.ops.preferences.addon_enable(module="rigify")`). Arguments after `--` reach the script in
`sys.argv`; read them with `sys.argv[sys.argv.index("--") + 1:]`.

To create a new file rather than open one, start from an empty scene and save at the end:

```python
bpy.ops.wm.read_factory_settings(use_empty=True)
...
bpy.ops.wm.save_as_mainfile(filepath=out_path)
```

## Result line

Print exactly one line `FORJIA_RESULT {json}` at the end. Keys: `summary` (one sentence),
anything useful (`objects`, `triangles`, `out`), optional `warnings` (list), and `"ok": false`
on failure. `forjia` wraps it in the envelope and hides Blender's console noise. Start from
`assets/generator-template.py`.

## Data API first

| Task | Data API (works headless) | Operator (needs context) |
|---|---|---|
| New mesh object | `mesh = bpy.data.meshes.new(n); mesh.from_pydata(v, e, f); obj = bpy.data.objects.new(n, mesh); col.objects.link(obj)` | `bpy.ops.mesh.primitive_cube_add()` |
| Apply rotation/scale | `obj.data.transform(obj.matrix_basis.to_3x3().to_4x4())` then reset `matrix_basis` | `bpy.ops.object.transform_apply()` |
| Move origin | `obj.data.transform(Matrix.Translation(-p)); obj.location += p` | `bpy.ops.object.origin_set()` |
| Add a modifier | `obj.modifiers.new("Bevel", "BEVEL")` | `bpy.ops.object.modifier_add()` |
| Apply a modifier | `bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))` and swap `obj.data` | `bpy.ops.object.modifier_apply()` |
| Material | `mat = bpy.data.materials.new(n); obj.data.materials.append(mat)` | — |
| Delete | `bpy.data.objects.remove(obj, do_unlink=True)` | `bpy.ops.object.delete()` |

Operators are fine when they are the only route (UV unwrap, bake, export, file save). Then set
the context explicitly:

```python
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
if obj.mode != "EDIT":
    bpy.ops.object.mode_set(mode="EDIT")
...
bpy.ops.object.mode_set(mode="OBJECT")
```

`bpy.context.temp_override(active_object=obj, selected_objects=[obj])` (Blender 3.2+) replaces
the old dictionary override. Primitive operators (`primitive_*_add`) do work headless; they are
avoided only because they make naming and reruns harder.

## Idempotency

A generator must give the same file when run twice.

```python
def fresh_object(name, collection):
    old = bpy.data.objects.get(name)
    if old is not None:
        mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if mesh is not None and mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj

def get_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col
```

- Use fixed seeds (`random.Random(seed)`), never the clock.
- Name every datablock (object, mesh, material, node group) explicitly; Blender appends `.001`
  when a name is taken, which breaks lookups and engine naming.
- Keep generated objects in one collection per asset so export can target it with
  `forjia export --collection`.

## Geometry Nodes from Python

```python
group = bpy.data.node_groups.get("RockGen") or bpy.data.node_groups.new("RockGen", "GeometryNodeTree")
group.nodes.clear()
group.interface.clear()
group.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
group.interface.new_socket("Seed", in_out="INPUT", socket_type="NodeSocketInt")
group.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
# ... add nodes with group.nodes.new("GeometryNodeSetPosition") etc. and link them
mod = obj.modifiers.get("RockGen") or obj.modifiers.new("RockGen", "NODES")
mod.node_group = group
```

`group.interface` exists from Blender 4.0; older versions used `group.inputs`. Set modifier
inputs by socket identifier (`mod[identifier] = value`); read identifiers from
`group.interface.items_tree`. For variation: one group, many objects, different `Seed`.
Realise instances inside the group (Realize Instances node) and apply the modifier (evaluated
mesh, below) before export.

## Modifiers and evaluated meshes

```python
depsgraph = bpy.context.evaluated_depsgraph_get()
baked = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
old = obj.data
obj.modifiers.clear()
obj.data = baked
bpy.data.meshes.remove(old)
```

Count triangles on the evaluated mesh (`mesh.calc_loop_triangles(); len(mesh.loop_triangles)`),
since that is what the exporter writes.

## bmesh clean-up

```python
import bmesh
bm = bmesh.new(); bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
ngons = [f for f in bm.faces if len(f.verts) > 4]
bmesh.ops.triangulate(bm, faces=ngons)   # only if n-gons must go and quads are not needed
bm.to_mesh(obj.data); bm.free()
```

## Saving

Save only when something changed and the file has a path (`bpy.data.filepath`). Keep the
generator script next to the `.blend` in version control; the `.blend` is a build product of
the script for procedural assets, and the source of truth only for hand-sculpted ones.
