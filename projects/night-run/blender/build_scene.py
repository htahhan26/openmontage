"""NIGHT RUN — scene builder (Blender 4.5 LTS, Cycles).

Run:
  blender -b --factory-startup -P build_scene.py -- [--mercedes PATH.glb] [--kodiaq PATH.glb]
          [--cam A|B|C|ALL] [--samples N] [--res-scale PCT] [--out DIR] [--save-blend]

Builds a wet, foggy two-lane night road (Jerusalem-stone street dressing, blue/white
painted curbs as seen in the owner's reference photos), cool LED street lamps, an HDRI
for reflections, and three camera angles at 9:16 for Instagram Reels.
Cars are optional: without them the script renders clean environment plates.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


MERC = arg("--mercedes")
KODIAQ = arg("--kodiaq")
CAMS = arg("--cam", "ALL")
SAMPLES = int(arg("--samples", "96"))
RES = int(arg("--res-scale", "50"))
OUT = arg("--out", os.path.join(ROOT, "renders", "previews"))
random.seed(7)

# ---------------------------------------------------------------- reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.unit_settings.system = "METRIC"


def mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links


def bsdf_of(m):
    return m.node_tree.nodes["Principled BSDF"]


def img_tex(nodes, path, noncolor=False, mapping=None, links=None):
    t = nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    if noncolor:
        t.image.colorspace_settings.name = "Non-Color"
    if mapping is not None:
        links.new(mapping.outputs[0], t.inputs[0])
    return t


# ---------------------------------------------------------------- road material (wet asphalt)
def road_material():
    m, n, l = mat("M_Road_WetAsphalt")
    b = bsdf_of(m)
    d = os.path.join(ASSETS, "textures", "asphalt_01")
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.25, 0.25, 0.25)  # 1 tile ≈ 4 m
    l.new(tc.outputs["Object"], mp.inputs[0])
    diff = img_tex(n, os.path.join(d, "asphalt_01_diff_2k.jpg"), mapping=mp, links=l)
    rough = img_tex(n, os.path.join(d, "asphalt_01_rough_2k.jpg"), True, mp, l)
    nor = img_tex(n, os.path.join(d, "asphalt_01_nor_gl_2k.jpg"), True, mp, l)
    # puddle mask: large-scale noise -> ramp
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.35
    noise.inputs["Detail"].default_value = 6
    noise.inputs["Roughness"].default_value = 0.6
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.48
    ramp.color_ramp.elements[1].position = 0.58
    l.new(noise.outputs["Fac"], ramp.inputs[0])
    # wet darkening of albedo
    dark = n.new("ShaderNodeMixRGB")
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 0.55
    dark.inputs[2].default_value = (0.35, 0.35, 0.37, 1)
    l.new(diff.outputs[0], dark.inputs[1])
    l.new(dark.outputs[0], b.inputs["Base Color"])
    # roughness: damp everywhere (x0.45), mirror-like in puddles (0.03)
    damp = n.new("ShaderNodeMath"); damp.operation = "MULTIPLY"; damp.inputs[1].default_value = 0.45
    l.new(rough.outputs[0], damp.inputs[0])
    mixr = n.new("ShaderNodeMix"); mixr.data_type = "FLOAT"
    l.new(ramp.outputs[0], mixr.inputs["Factor"])
    l.new(damp.outputs[0], mixr.inputs["A"])
    mixr.inputs["B"].default_value = 0.03
    l.new(mixr.outputs["Result"], b.inputs["Roughness"])
    # normals flattened inside puddles
    nm = n.new("ShaderNodeNormalMap")
    l.new(nor.outputs[0], nm.inputs["Color"])
    inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    l.new(ramp.outputs[0], inv.inputs[1])
    l.new(inv.outputs[0], nm.inputs["Strength"])
    l.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.6
    return m


def paint_line_material():
    m, n, l = mat("M_RoadPaint_Wet")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.55, 0.55, 0.52, 1)
    b.inputs["Roughness"].default_value = 0.25
    return m


def curb_materials():
    out = []
    for name, col in (("M_Curb_Blue", (0.02, 0.06, 0.38, 1)), ("M_Curb_White", (0.62, 0.62, 0.58, 1))):
        m, n, l = mat(name)
        b = bsdf_of(m)
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = 0.45
        out.append(m)
    return out


def stone_material():
    # Jerusalem limestone, warm cream, fog will flatten it
    m, n, l = mat("M_JerusalemStone")
    b = bsdf_of(m)
    tc = n.new("ShaderNodeTexCoord")
    br = n.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.2
    br.inputs["Mortar Size"].default_value = 0.01
    br.inputs["Color1"].default_value = (0.55, 0.48, 0.38, 1)
    br.inputs["Color2"].default_value = (0.48, 0.42, 0.33, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.27, 0.22, 1)
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    l.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def window_material():
    m, n, l = mat("M_WindowLit")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs["Emission Color"].default_value = (1.0, 0.78, 0.5, 1)
    b.inputs["Emission Strength"].default_value = 3.0
    return m


def window_dark_material():
    m, n, l = mat("M_WindowDark")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1)
    b.inputs["Roughness"].default_value = 0.05
    return m


def metal_material():
    m, n, l = mat("M_LampPole")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.18, 0.18, 0.18, 1)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.4
    return m


def lamp_head_material():
    m, n, l = mat("M_LampLED")
    b = bsdf_of(m)
    b.inputs["Emission Color"].default_value = (0.85, 0.95, 1.0, 1)  # cool LED, slight green-cyan like ref photo 01
    b.inputs["Emission Strength"].default_value = 60.0
    return m


# ---------------------------------------------------------------- geometry helpers
def box(name, loc, size, material, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    if parent:
        o.parent = parent
    return o


def plane(name, loc, size, material):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = (size[0], size[1], 1)
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(material)
    return o


# ---------------------------------------------------------------- build world
ROAD_LEN = 420.0
ROAD_W = 9.0  # two lanes + shoulders, typical Palestinian urban arterial
road = plane("Road", (0, 0, 0), (ROAD_W, ROAD_LEN), road_material())
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=40); bpy.ops.object.mode_set(mode="OBJECT")

pm = paint_line_material()
# centre dashed line (3 m dash / 6 m gap), edge lines continuous
y = -ROAD_LEN / 2
while y < ROAD_LEN / 2:
    plane("Dash", (0, y + 1.5, 0.003), (0.12, 3.0), pm)
    y += 9.0
for sx in (-1, 1):
    plane("EdgeLine", (sx * (ROAD_W / 2 - 0.35), 0, 0.003), (0.12, ROAD_LEN), pm)

blue, white = curb_materials()
seg = 1.0
for sx in (-1, 1):
    y = -ROAD_LEN / 2
    i = 0
    while y < ROAD_LEN / 2:
        box("Curb", (sx * (ROAD_W / 2 + 0.12), y + seg / 2, 0.075), (0.24, seg * 0.995, 0.15), blue if i % 2 == 0 else white)
        y += seg
        i += 1
    # sidewalk / verge
    box("Sidewalk", (sx * (ROAD_W / 2 + 2.24), 0, 0.07), (4.0, ROAD_LEN, 0.14), stone_material() if sx < 0 else bpy.data.materials["M_JerusalemStone"])

# street lamps every 32 m, staggered both sides
pole_m, head_m = metal_material(), lamp_head_material()
lamp_ys = []
for k, y in enumerate(range(-200, 201, 32)):
    for sx in (-1, 1):
        yy = y + (16 if sx > 0 else 0)
        x = sx * (ROAD_W / 2 + 0.9)
        box("LampPole", (x, yy, 4.5), (0.14, 0.14, 9.0), pole_m)
        box("LampArm", (x - sx * 0.9, yy, 8.95), (1.8, 0.1, 0.1), pole_m)
        box("LampHead", (x - sx * 1.75, yy, 8.86), (0.55, 0.22, 0.06), head_m)
        bpy.ops.object.light_add(type="SPOT", location=(x - sx * 1.75, yy, 8.78))
        L = bpy.context.active_object
        L.data.energy = 4200
        L.data.color = (0.86, 0.96, 1.0)
        L.data.spot_size = math.radians(118)
        L.data.spot_blend = 0.6
        L.data.shadow_soft_size = 0.25
        lamp_ys.append(yy)

# Jerusalem-stone building blocks behind the verge, sparse lit windows
stone = bpy.data.materials["M_JerusalemStone"]
wl, wd = window_material(), window_dark_material()
for sx in (-1, 1):
    y = -210
    while y < 210:
        w = random.uniform(14, 26)
        h = random.choice([9, 12, 15, 18])
        d = random.uniform(10, 14)
        x = sx * (ROAD_W / 2 + 7.0 + d / 2 + random.uniform(0, 8))
        box("Building", (x, y + w / 2, h / 2), (d, w, h), stone)
        # window grid on road-facing facade
        fx = x - sx * (d / 2 + 0.02)
        for fl in range(int(h // 3)):
            for c in range(int(w // 3.2)):
                lit = random.random() < 0.18
                plane_y = y + 1.6 + c * 3.2
                bpy.ops.mesh.primitive_plane_add(size=1, location=(fx, plane_y, 1.6 + fl * 3.0))
                o = bpy.context.active_object
                o.rotation_euler = (0, math.radians(90), 0)
                o.scale = (1.4, 1.1, 1)
                o.data.materials.append(wl if lit else wd)
        y += w + random.uniform(4, 12)

# ---------------------------------------------------------------- volumetric fog
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 14))
fog = bpy.context.active_object
fog.name = "FogVolume"
fog.scale = (160, ROAD_LEN, 28)
fm, n, l = mat("M_Fog")
n.remove(n["Principled BSDF"])
vs = n.new("ShaderNodeVolumePrincipled")
vs.inputs["Color"].default_value = (0.78, 0.82, 0.85, 1)
vs.inputs["Density"].default_value = float(arg("--fog", "0.022"))
vs.inputs["Anisotropy"].default_value = 0.55
l.new(vs.outputs[0], n["Material Output"].inputs["Volume"])
fog.data.materials.append(fm)

# ---------------------------------------------------------------- world HDRI (reflections only, dim)
w = bpy.data.worlds.new("NightWorld")
scn.world = w
w.use_nodes = True
wn, wlk = w.node_tree.nodes, w.node_tree.links
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", arg("--hdri", "street_lamp_4k.hdr")))
bg = wn["Background"]
bg.inputs["Strength"].default_value = float(arg("--hdri-strength", "0.12"))
wlk.new(env.outputs[0], bg.inputs[0])

# ---------------------------------------------------------------- cars
CAR_PAINT = {
    # Mercedes paint code 359 Tansanitblau metallic — the owner's car reads near-black at night,
    # clearly dark navy in daylight (ref 02, 04, 05).
    "mercedes": dict(base=(0.006, 0.010, 0.032), metallic=0.55, rough=0.32, coat=1.0, coat_rough=0.04),
    # Škoda "Moon White" metallic
    "kodiaq": dict(base=(0.80, 0.81, 0.80), metallic=0.35, rough=0.28, coat=1.0, coat_rough=0.03),
}


def import_car(path, name, loc, rot_z, target_len):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name, None)
    scn.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    # normalise: measure bbox, scale to real length, put wheels on ground
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == "MESH" for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ext = mx - mn
    length = max(ext.x, ext.y)
    s = target_len / length
    root.scale = (s, s, s)
    root.location = (-(mn.x + mx.x) / 2 * s, -(mn.y + mx.y) / 2 * s, -mn.z * s)
    bpy.context.view_layer.update()
    holder = bpy.data.objects.new(name + "_RIG", None)
    scn.collection.objects.link(holder)
    root.parent = holder
    # long axis -> +Y (driving direction)
    if ext.x > ext.y:
        root.rotation_euler.z = math.radians(90)
        root.location = (-root.location.y, root.location.x, root.location.z)
    holder.location = loc
    holder.rotation_euler.z = rot_z
    return holder, new


# Real-world lengths (manufacturer data): W203 saloon 4526 mm (facelift); Kodiaq Mk1 4697 mm, Mk2 4758 mm
merc_rig = kod_rig = None
if MERC:
    merc_rig, _ = import_car(MERC, "Mercedes_W203", (1.9, 0, 0), 0, 4.526)
if KODIAQ:
    kod_rig, _ = import_car(KODIAQ, "Skoda_Kodiaq", (-1.9, -17, 0), 0, float(arg("--kodiaq-len", "4.758")))

# ---------------------------------------------------------------- cameras (9:16)
scn.render.resolution_x = 1080
scn.render.resolution_y = 1920
scn.render.resolution_percentage = RES


def camera(name, loc, look, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.sensor_fit = "HORIZONTAL"
    c = bpy.data.objects.new(name, cd)
    scn.collection.objects.link(c)
    c.location = loc
    d = Vector(look) - Vector(loc)
    c.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus or d.length
    return c


# A — Fog Hero: dead-centre, bumper height, car facing camera (echoes ref photo 01)
camA = camera("CAM_A_FogHero", (1.9, 7.8, 0.55), (1.9, 0, 0.75), 24, 2.8, 7.6)
# B — Pursuit: low off the rear-right flank looking back; the Kodiaq's lights cut the fog behind
camB = camera("CAM_B_Pursuit", (4.3, 1.8, 0.62), (1.4, -3.2, 0.85), 28, 2.8, 5.2)
# C — Side tracking profile: long lens, lamps stream past
camC = camera("CAM_C_SideTrack", (-6.5, 0.4, 1.0), (1.9, 0.4, 0.75), 50, 2.0, 8.4)

# ---------------------------------------------------------------- render settings
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"
scn.cycles.samples = SAMPLES
scn.cycles.use_denoising = True
scn.cycles.denoiser = "OPENIMAGEDENOISE"
scn.cycles.volume_step_rate = 4.0
scn.cycles.volume_max_steps = 256
scn.cycles.max_bounces = 6
scn.cycles.transparent_max_bounces = 16
scn.view_settings.view_transform = "AgX"
scn.view_settings.look = "AgX - Medium High Contrast"
scn.view_settings.exposure = float(arg("--exposure", "0.0"))
scn.render.image_settings.file_format = "PNG"
scn.render.use_motion_blur = False

os.makedirs(OUT, exist_ok=True)
tag = arg("--tag", "env")
for c in (camA, camB, camC):
    key = c.name.split("_")[1]
    if CAMS != "ALL" and key not in CAMS:
        continue
    scn.camera = c
    scn.render.filepath = os.path.join(OUT, f"{tag}_{c.name}.png")
    bpy.ops.render.render(write_still=True)

if "--save-blend" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", f"night_run_{tag}.blend"))
