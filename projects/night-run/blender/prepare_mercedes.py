"""Clean + customise the Sketchfab W203 (BeamNG-derived part tree) into the owner's car.

blender -b --factory-startup -P prepare_mercedes.py -- --in model.glb --out car.blend
        [--head base|std|zapek|zapek1|zapek2] [--qc PREFIX]

What it does
 1. Drops spare/alternate/damaged parts, engine internals, AMG variants, badges.
 2. Re-seats displaced variant parts (headlamp frames, left tail-lamp glass, fog lamps).
 3. Mounts four wheels (rim + tyre) at the hub positions.
 4. Applies the owner's spec: Tansanite-blue metallic paint, gloss-black grille,
    gloss-black multi-spoke wheels, aged (slightly frosted/yellowed) headlamp lenses,
    light side-glass tint, blank plate, aftermarket front lip.
 5. Front = +Y after preparation, wheels on Z=0, real length 4.526 m.
"""
import bpy, bmesh, sys, re, math, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
A = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
SRC, OUT, HEAD, QC = A("--in"), A("--out"), A("--head", "std"), A("--qc")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()


def base(n):
    return re.sub(r"\.\d+$", "", n)


def top(o):
    while o.parent and o.parent.type != "EMPTY" or (o.parent and o.parent.name.startswith("w203yar")):
        o = o.parent
    return o


# group meshes by their BeamNG part name (parent empty name, else own name)
def part_of(o):
    p = o.parent
    return base(p.name) if p is not None and p.name.startswith(("w203yar", "bump")) else base(o.name)


meshes = [o for o in bpy.data.objects if o.type == "MESH"]
parts = {}
for o in meshes:
    parts.setdefault(part_of(o), []).append(o)

DROP = re.compile(
    r"(_dmg|_t$|zapek|m111|m112|m271|om61|v6_|i4engine|transmission|driveshaft|halfshaft|_diff|diff$|"
    r"fueltank|exhaust(?!_base$)|heatshield|enegry|_cls|badge|_amg|gauges_base$|shifter_M|"
    r"^w203yar_bumper_F$|bump_front_ok|bumper_mesh|trunk_sedan_EU|farki|^w203yar_bumper_R$|"
    r"clutchpedal|steeringbox|tierod|swaybar|sunroof)"
)
HEAD_SETS = {"std": ("", ""), "base": ("_base", "_base"), "zapek": ("_zapek", "_zapek"),
             "zapek1": ("_zapek1", "_zapek1"), "zapek2": ("_zapek2", "_zapek2")}
hsuf = HEAD_SETS[HEAD][0]
keep_head = {f"w203yar_headlightframe{hsuf}_L" if hsuf == "_base" else f"w203yar_headlightframe_L{hsuf}",
             f"w203yar_headlightframe{hsuf}_R" if hsuf == "_base" else f"w203yar_headlightframe_R{hsuf}",
             "w203yar_headlightglass_L", "w203yar_headlightglass_R"}
if hsuf == "_base":
    keep_head = {"w203yar_headlightframe_base_L", "w203yar_headlightframe_base_R",
                 "w203yar_headlightglass_base_L", "w203yar_headlightglass_base_R"}


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx


def move(objs, d):
    for o in objs:
        o.matrix_world = Matrix.Translation(d) @ o.matrix_world


def kill(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


# ---- 1. drop parts
for name in list(parts):
    is_head = "headlightframe" in name or "headlightglass" in name
    if (is_head and name not in keep_head) or (not is_head and DROP.search(name)):
        kill(parts.pop(name))
bpy.context.view_layer.update()

# ---- 2. re-seat displaced parts
# headlamps: the "base" glass is the reference for x; std glass reference sits at the right spot already
gl = parts.get("w203yar_headlightglass_L") or parts.get("w203yar_headlightglass_base_L")
gr = parts.get("w203yar_headlightglass_R") or parts.get("w203yar_headlightglass_base_R")
# target lamp centres: the std glass sits correctly at z≈0.71, x≈±0.6
TL, TR = Vector((0.60, -1.92, 0.71)), Vector((-0.60, -1.92, 0.71))
for side, tgt in (("L", TL), ("R", TR)):
    group = [o for n, objs in parts.items() if ("headlight" in n and n.endswith(side) or f"_{side}_" in n and "headlight" in n) for o in objs]
    group = [o for n, objs in parts.items() if "headlight" in n and re.search(rf"_{side}(_|$)", n) for o in objs]
    # move frame and glass independently so each is centred on the target
    for n, objs in list(parts.items()):
        if "headlight" in n and re.search(rf"_{side}(_|$)", n):
            mn, mx = bbox(objs)
            c = (mn + mx) / 2
            move(objs, Vector((tgt.x - c.x, tgt.y - c.y, tgt.z - c.z)))
# left tail-lamp glass is parked at x=+1.25: mirror the right glass position
if "w203yar_taillightglass_L" in parts and "w203yar_taillightglass_R" in parts:
    mnL, mxL = bbox(parts["w203yar_taillightglass_L"]); mnR, mxR = bbox(parts["w203yar_taillightglass_R"])
    cL, cR = (mnL + mxL) / 2, (mnR + mxR) / 2
    move(parts["w203yar_taillightglass_L"], Vector((-cR.x - cL.x, cR.y - cL.y, cR.z - cL.z)))
# fog lamps parked at x=+2.0 together with the alternate bumper
for n in ("w203yar_fog", "w203yar_fog_glass"):
    if n in parts:
        mn, mx = bbox(parts[n])
        move(parts[n], Vector((-(mn.x + mx.x) / 2, 0, 0)))
bpy.context.view_layer.update()

# ---- spatial sanity: anything still floating outside the car envelope goes
for n, objs in list(parts.items()):
    mn, mx = bbox(objs)
    c = (mn + mx) / 2
    if n in ("w203yar_wheel", "w203yar_wheel_algieba", "w203yar_tire", "w203yar_tire1"):
        continue
    if abs(c.x) > 1.0 or abs(c.y) > 2.45 or c.z > 1.55 or c.z < -0.1:
        kill(parts.pop(n))
bpy.context.view_layer.update()

# stray high glass copy
for n, objs in list(parts.items()):
    for o in list(objs):
        if bbox([o])[0].z > 1.5:
            objs.remove(o); kill([o])

# ---- 3. wheels: rim (algieba, 17") + tyre, at hub centres
RIM_NAME = A("--rim", "w203yar_wheel"); TYRE_NAME = A("--tyre", "w203yar_tire1")
rim, tyre = parts.pop(RIM_NAME), parts.pop(TYRE_NAME)
for n in ("w203yar_wheel", "w203yar_wheel_algieba", "w203yar_tire", "w203yar_tire1"):
    if n in parts: kill(parts.pop(n))
AX = {"F": (-1.42, 0.36), "R": (1.32, 0.36)}
TRACK = {"F": 0.745, "R": 0.735}
wheel_roots = []
for axle, (y, z) in AX.items():
    for sx in (1, -1):
        root = bpy.data.objects.new(f"Wheel_{axle}{'L' if sx > 0 else 'R'}", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = (sx * TRACK[axle], y, z)
        if sx < 0:
            root.rotation_euler.z = math.pi
        for src in rim + tyre:
            c = src.copy(); c.data = src.data  # linked duplicate
            bpy.context.scene.collection.objects.link(c)
            c.parent = None
            c.matrix_world = src.matrix_world.copy()
            c.parent = root
            c.matrix_parent_inverse = root.matrix_world.inverted()
            c["part"] = "rim" if src in rim else "tyre"
        wheel_roots.append(root)
kill(rim + tyre)
bpy.context.view_layer.update()

# ---- 4. materials (owner spec)
def P(name, **kw):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


PAINT = P("Car_Paint_Tansanite", **{"Base Color": (0.004, 0.0065, 0.022, 1), "Metallic": 0.55, "Roughness": 0.32,
                                    "Coat Weight": 1.0, "Coat Roughness": 0.04, "Coat IOR": 1.5})
# subtle clear-coat fade (hood/roof chalkiness seen in ref 03) via noise on coat roughness
nt = PAINT.node_tree; nb = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 8
mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.75
mr.inputs["To Min"].default_value = 0.03; mr.inputs["To Max"].default_value = 0.16
nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], nb.inputs["Coat Roughness"])
# metallic flake: fine voronoi into normal for sparkle
vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2500
bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.04
nt.links.new(vo.outputs["Distance"], bm_.inputs["Height"]); nt.links.new(bm_.outputs["Normal"], nb.inputs["Normal"])

GLOSS_BLACK = P("Gloss_Black", **{"Base Color": (0.01, 0.01, 0.01, 1), "Roughness": 0.12, "Coat Weight": 1.0, "Coat Roughness": 0.03})
TRIM = P("Trim_BlackPlastic", **{"Base Color": (0.018, 0.018, 0.018, 1), "Roughness": 0.55})
RUBBER = P("Tyre_Rubber", **{"Base Color": (0.005, 0.005, 0.005, 1), "Roughness": 0.82})
RIM = P("Rim_GlossBlack", **{"Base Color": (0.008, 0.008, 0.009, 1), "Metallic": 0.15, "Roughness": 0.32, "Coat Weight": 0.6, "Coat Roughness": 0.12})   # satin black (refs 04/06)
CHROME = P("Chrome", **{"Base Color": (0.9, 0.9, 0.9, 1), "Metallic": 1.0, "Roughness": 0.05})
REFLECTOR = P("Lamp_Reflector", **{"Base Color": (0.55, 0.55, 0.56, 1), "Metallic": 1.0, "Roughness": 0.28})
GLASS = P("Glass_Clear", **{"Base Color": (1, 1, 1, 1), "Roughness": 0.0, "Transmission Weight": 1.0, "IOR": 1.52})
TINT = P("Glass_Tint", **{"Base Color": (0.30, 0.33, 0.33, 1), "Roughness": 0.0, "Transmission Weight": 1.0, "IOR": 1.52})
LENS = P("Headlamp_Lens_Aged", **{"Base Color": (0.97, 0.90, 0.74, 1), "Roughness": 0.34, "Transmission Weight": 0.92, "IOR": 1.49,
                                    "Coat Weight": 0.4, "Coat Roughness": 0.25})   # oxidised, milky lenses (refs 02/04)
TAIL = P("Tail_Lens_Red", **{"Base Color": (0.6, 0.01, 0.01, 1), "Roughness": 0.05, "Transmission Weight": 0.85, "IOR": 1.49,
                             "Emission Color": (1.0, 0.02, 0.01, 1), "Emission Strength": 0.0})
INTERIOR = P("Interior_Dark", **{"Base Color": (0.025, 0.025, 0.027, 1), "Roughness": 0.6})
UNDER = P("Underbody", **{"Base Color": (0.015, 0.015, 0.015, 1), "Roughness": 0.8})

PAINTED = re.compile(r"body_sedan|_hood|door_(FL|FR|RL|RR)|fender_[LR]$|trunk_sedan|bumper_F_b$|bumper_R_a|sideskirts$|mirror_[LR]$")
INTERIOR_P = re.compile(r"dash|seat|intcarpet|doorpanel|steer|gauges|needle|shifter|pedal|intmirror|signalstalk|trunk_interior|decals")
UNDER_P = re.compile(r"dno|tubs|underbody|subframe|arm|strut|shock|spring|hub_|radsupport|radiator|exhaust|brake")


def assign(o, m):
    o.data.materials.clear() if o.data.users == 1 else None
    if o.data.users > 1:
        o.data = o.data.copy()
        o.data.materials.clear()
    o.data.materials.append(m)
    for poly in o.data.polygons:
        poly.material_index = 0


def orig_mat(o):
    return o.material_slots[0].material.name if o.material_slots and o.material_slots[0].material else ""


for n, objs in parts.items():
    for o in objs:
        om = orig_mat(o)
        if om == "glass_invisible":
            o.hide_render = True; continue
        if "headlightglass" in n: assign(o, LENS)
        elif "headlightframe" in n: assign(o, REFLECTOR if om in ("w203yar_lowbeam_1", "w203yar_alu", "w203yar_gauge_base") else TRIM)
        elif "taillightglass" in n or om in ("w203yar_red", "w203yar_red_hazard"): assign(o, TAIL)
        elif "taillightframe" in n: assign(o, TRIM if om == "w203yar_plastic" else REFLECTOR)
        elif n.endswith("fog_glass"): assign(o, LENS)
        elif n.endswith("_fog") or "TUMANKI" in n: assign(o, REFLECTOR)
        elif "grille" in n: assign(o, GLOSS_BLACK)                       # owner: grille + surround painted black
        elif "windshield" in n or "rearglass" in n: assign(o, GLASS)
        elif "doorglass" in n: assign(o, TINT)
        elif INTERIOR_P.search(n): assign(o, INTERIOR)
        elif UNDER_P.search(n): assign(o, UNDER)
        elif PAINTED.search(n):
            # small sub-objects of doors/bumpers that were dark plastic stay trim
            assign(o, TRIM if om in ("w203yar_plastic", "etk_common_acc", "w203yar_plastic_dash_dash") else PAINT)
        else:
            assign(o, TRIM if om in ("w203yar_plastic", "etk_common_acc", "w203yar_plastic_dash_dash", "material_0") else PAINT)

for r in wheel_roots:
    for c in r.children:
        assign(c, RIM if c.get("part") == "rim" else RUBBER)

# ---- aftermarket front lip (refs 01–06): thin black splitter under the front bumper
mnB, mxB = bbox(parts.get("w203yar_bumper_F_b", []))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, mnB.y + 0.13, mnB.z + 0.008))
lip = bpy.context.active_object; lip.name = "Aftermarket_FrontLip"
lip.scale = ((mxB.x - mnB.x) * 0.86, 0.085, 0.016)   # owner's lip spans nearly the full bumper (refs 02/04)
bpy.ops.object.transform_apply(scale=True)
bev = lip.modifiers.new("bev", "BEVEL"); bev.width = 0.007; bev.segments = 3
assign(lip, GLOSS_BLACK)

# ---- 5. final orientation/scale: front -> +Y, wheels on Z=0, length 4.526 m
allm = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
root = bpy.data.objects.new("Mercedes_W203_C220_Owner", None)
bpy.context.scene.collection.objects.link(root)
for o in bpy.data.objects:
    if o.parent is None and o is not root:
        mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
mn, mx = bbox(allm)
s = 4.526 / (mx.y - mn.y)
root.scale = (s, s, s)
root.rotation_euler.z = math.pi           # front was -Y
bpy.context.view_layer.update()
mn, mx = bbox(allm)
root.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
bpy.context.view_layer.update()
mn, mx = bbox(allm)
print("HIGH",[o.name for o in allm if bbox([o])[1].z>1.5][:10]); print("FINAL_BBOX", [round(v, 3) for v in mn], [round(v, 3) for v in mx], "scale", round(s, 4), "objs", len(allm))

if OUT:
    bpy.ops.wm.save_as_mainfile(filepath=OUT)

# ---- QC renders
if QC:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = int(A("--qc-samples", "24")); sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 506
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("qc"); sc.world = w; w.use_nodes = True
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(A("--hdri"))
    w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    bpy.ops.mesh.primitive_plane_add(size=60)
    fl = bpy.context.active_object; fl.data.materials.append(P("QCfloor", **{"Base Color": (0.05, 0.05, 0.05, 1), "Roughness": 0.4}))
    cam = bpy.data.objects.new("qc", bpy.data.cameras.new("qc")); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, look, lens) in {
        "front": ((0, 5.2, 0.7), (0, 0, 0.6), 35), "f34": ((3.4, 4.2, 1.1), (0, 0.2, 0.6), 35),
        "side": ((-6.5, 0, 0.8), (0, 0, 0.6), 40), "r34": ((-3.6, -4.4, 1.2), (0, -0.2, 0.6), 35),
        "headlamp": ((0.9, 3.4, 0.75), (0.6, 2.1, 0.62), 70)}.items():
        cam.location = loc; cam.data.lens = lens
        cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = f"{QC}_{k}.png"
        bpy.ops.render.render(write_still=True)
