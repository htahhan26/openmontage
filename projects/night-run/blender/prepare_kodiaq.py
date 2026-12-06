"""Prepare the Kodiaq Mk2 (geyges, Sketchfab Free Standard): Moon White paint, front -> +Y, wheels on Z=0, length 4.758 m."""
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
A = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=A("--in"))
bpy.context.view_layer.update()
# stop door/animation playback: put every action at frame 0
bpy.context.scene.frame_set(0)
ms = [o for o in bpy.data.objects if o.type == "MESH"]
def bb(objs):
    p = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(q[i] for q in p) for i in range(3)]), Vector([max(q[i] for q in p) for i in range(3)])
def centre(o):
    a, b = bb([o]); return (a + b) / 2
# body reference = paint objects
paint = [o for o in ms if any(s.material and "Carpaint" in s.material.name for s in o.material_slots)]
mn, mx = bb(paint)
print("PAINT_BBOX", [round(v,2) for v in mn], [round(v,2) for v in mx])
# drop meshes far outside the painted body envelope (display extras)
pad = 0.35
for o in list(ms):
    c = centre(o)
    if not all(mn[i] - pad <= c[i] <= mx[i] + pad for i in range(3)):
        print("DROP", o.name); bpy.data.objects.remove(o, do_unlink=True)
ms = [o for o in bpy.data.objects if o.type == "MESH"]
# Moon White metallic
for m in bpy.data.materials:
    if "Carpaint" in m.name and m.use_nodes:
        b = m.node_tree.nodes.get("Principled BSDF")
        if b:
            for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
            b.inputs["Base Color"].default_value = (0.80, 0.81, 0.80, 1)
            b.inputs["Metallic"].default_value = 0.3
            b.inputs["Roughness"].default_value = 0.28
            b.inputs["Coat Weight"].default_value = 1.0
            b.inputs["Coat Roughness"].default_value = 0.03
# front direction: headlight lens centre vs body centre
heads = [o for o in ms if any(s.material and ("Headlight" in s.material.name or "Fornt_Light" in s.material.name) for s in o.material_slots)]
hmn, hmx = bb(heads); hc = (hmn + hmx) / 2
mn, mx = bb(ms); c = (mn + mx) / 2
ext = mx - mn
root = bpy.data.objects.new("Skoda_Kodiaq_Mk2", None); bpy.context.scene.collection.objects.link(root)
for o in bpy.data.objects:
    if o.parent is None and o is not root:
        w = o.matrix_world.copy(); o.parent = root; o.matrix_world = w
d = hc - c
if ext.x > ext.y:
    root.rotation_euler.z = math.pi / 2 if d.x > 0 else -math.pi / 2
else:
    root.rotation_euler.z = 0 if d.y > 0 else math.pi
bpy.context.view_layer.update()
mn, mx = bb(paint)
s = float(A("--len", "4.758")) / (mx.y - mn.y)
root.scale = (s, s, s); bpy.context.view_layer.update()
for o in ms:
    a, b = bb([o])
    if (b.x - a.x) > 2.25 or (b.x - a.x) > 2.0 and (b.z - a.z) > 1.5:
        print("DROP_WIDE", o.name, [s.material.name for s in o.material_slots if s.material]); bpy.data.objects.remove(o, do_unlink=True)
ms = [o for o in bpy.data.objects if o.type == "MESH"]
mn, mx = bb(paint); mn.z = bb(ms)[0].z
root.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z); bpy.context.view_layer.update()
mn, mx = bb(ms)
hmn, hmx = bb(heads)
print("FINAL_BBOX", [round(v,3) for v in mn], [round(v,3) for v in mx], "head_y", round((hmn.y+hmx.y)/2,2))
# ---- split the 4-in-1 wheel meshes (rims, tyres, sidewall text, discs) into per-wheel objects on spin empties
import bmesh
wheelsets = []
for o in [o for o in bpy.data.objects if o.type == "MESH"]:
    a, b = bb([o]); e = b - a
    if 1.5 < e.x < 2.1 and 2.6 < e.y < 3.7 and b.z < 0.85:
        wheelsets.append(o)
a, b = bb(wheelsets); cy = (a.y + b.y) / 2
hubs = {}
for o in wheelsets:
    for sxn, sx in (("L", -1), ("R", 1)):
        for syn, sy in (("F", 1), ("R", -1)):
            c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
            bm_ = bmesh.new(); bm_.from_mesh(c.data)
            mw = o.matrix_world
            kill_v = [v for v in bm_.verts if not ((mw @ v.co).x * sx > 0 and ((mw @ v.co).y - cy) * sy > 0)]
            bmesh.ops.delete(bm_, geom=kill_v, context="VERTS"); bm_.to_mesh(c.data); bm_.free()
            if len(c.data.vertices) == 0:
                bpy.data.objects.remove(c, do_unlink=True); continue
            hubs.setdefault(syn + sxn, []).append(c)
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
def vbb(objs):
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
for k, objs in hubs.items():
    a, b = vbb(objs); ctr = (a + b) / 2
    e = bpy.data.objects.new("KWheel_" + k, None); bpy.context.scene.collection.objects.link(e)
    e.location = ctr; e.parent = root; e.matrix_parent_inverse = root.matrix_world.inverted()
    bpy.context.view_layer.update()
    for c in objs:
        w = c.matrix_world.copy(); c.parent = e; c.matrix_world = w
    print("WHEEL", k, [round(v, 3) for v in ctr], len(objs), "radius", round((b.z - a.z) / 2, 3))
bpy.ops.wm.save_as_mainfile(filepath=A("--out"))
