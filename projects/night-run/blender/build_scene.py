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


# Look v2 (owner's notes on shot 04): broken-up natural wet reflections, dimmer and less geometric
# shop/building light, same dark mood. Layout and random sequence are identical to v1.
LOOK_DRY = "--look-dry" in argv    # final: v3.2 with a completely dry road (owner decision: no rain anywhere)
LOOK32 = "--look-v3.2" in argv or LOOK_DRY      # v3.2: v3.1 after the overtake review: more dry asphalt, less sheen, real tail-lamp glow
LOOK31 = "--look-v3.1" in argv or LOOK32      # v3.1: physically zoned wet road (dry / damp / puddle) on top of v3
LOOK3 = "--look-v3" in argv or LOOK31         # Look v3 "Cinematic Realism" = v2 road/stone base + the extras below
LOOK2 = "--look-v2" in argv or LOOK3
H = lambda *k: (hash(k) % 10007) / 10007.0   # deterministic per-object variation (keeps the random() layout identical)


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
    ramp.color_ramp.elements[0].position = (0.47 if LOOK3 else 0.52) if LOOK2 else 0.50
    ramp.color_ramp.elements[1].position = (0.63 if LOOK3 else 0.66) if LOOK2 else 0.60
    l.new(noise.outputs["Fac"], ramp.inputs[0])
    # wet darkening of albedo
    dark = n.new("ShaderNodeMixRGB")
    dark.blend_type = "MULTIPLY"
    dark.inputs[0].default_value = 0.55
    dark.inputs[2].default_value = (0.35, 0.35, 0.37, 1)
    l.new(diff.outputs[0], dark.inputs[1])
    if LOOK3:   # natural surface variation: worn/patched asphalt, slightly darker wheel tracks
        an = n.new("ShaderNodeTexNoise"); an.inputs["Scale"].default_value = 0.06; an.inputs["Detail"].default_value = 10
        an.inputs["Roughness"].default_value = 0.7
        l.new(tc.outputs["Object"], an.inputs["Vector"])
        ar = n.new("ShaderNodeMapRange"); ar.inputs["To Min"].default_value = 0.72; ar.inputs["To Max"].default_value = 1.18
        l.new(an.outputs["Fac"], ar.inputs["Value"])
        am = n.new("ShaderNodeMixRGB"); am.blend_type = "MULTIPLY"; am.inputs[0].default_value = 1.0
        l.new(dark.outputs[0], am.inputs[1]); l.new(ar.outputs["Result"], am.inputs[2])
        l.new(am.outputs[0], b.inputs["Base Color"])
    else:
        l.new(dark.outputs[0], b.inputs["Base Color"])
    # roughness: damp everywhere (x0.45), mirror-like in puddles (0.03)
    damp = n.new("ShaderNodeMath"); damp.operation = "MULTIPLY"; damp.inputs[1].default_value = (0.66 if LOOK3 else 0.78) if LOOK2 else 0.72
    l.new(rough.outputs[0], damp.inputs[0])
    mixr = n.new("ShaderNodeMix"); mixr.data_type = "FLOAT"
    l.new(ramp.outputs[0], mixr.inputs["Factor"])
    l.new(damp.outputs[0], mixr.inputs["A"])
    mixr.inputs["B"].default_value = 0.06
    if LOOK2:   # puddles are never glass: roughness varies 0.08-0.2 across each puddle
        pn = n.new("ShaderNodeTexNoise"); pn.inputs["Scale"].default_value = 2.5; pn.inputs["Detail"].default_value = 4
        l.new(tc.outputs["Object"], pn.inputs["Vector"])
        pr = n.new("ShaderNodeMapRange"); pr.inputs["To Min"].default_value = 0.03 if LOOK3 else 0.04; pr.inputs["To Max"].default_value = 0.10 if LOOK3 else 0.13
        l.new(pn.outputs["Fac"], pr.inputs["Value"]); l.new(pr.outputs["Result"], mixr.inputs["B"])
    l.new(mixr.outputs["Result"], b.inputs["Roughness"])
    # normals flattened inside puddles
    nm = n.new("ShaderNodeNormalMap")
    l.new(nor.outputs[0], nm.inputs["Color"])
    inv = n.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    l.new(ramp.outputs[0], inv.inputs[1])
    if LOOK3:   # visible aggregate texture on the damp (non-puddle) asphalt
        ns = n.new("ShaderNodeMath"); ns.operation = "MULTIPLY"; ns.inputs[1].default_value = 1.6
        l.new(inv.outputs[0], ns.inputs[0]); l.new(ns.outputs[0], nm.inputs["Strength"])
    else:
        l.new(inv.outputs[0], nm.inputs["Strength"])
    if LOOK2:   # rain ripples / micro-relief over the whole surface so reflections break up
        rn = n.new("ShaderNodeTexNoise"); rn.inputs["Scale"].default_value = 45.0; rn.inputs["Detail"].default_value = 3
        l.new(tc.outputs["Object"], rn.inputs["Vector"])
        bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.02 if LOOK3 else 0.03; bp.inputs["Distance"].default_value = 0.01
        l.new(rn.outputs["Fac"], bp.inputs["Height"]); l.new(nm.outputs[0], bp.inputs["Normal"])
        l.new(bp.outputs[0], b.inputs["Normal"])
    else:
        l.new(nm.outputs[0], b.inputs["Normal"])
    b.inputs["Specular IOR Level"].default_value = 0.5 if LOOK2 else 0.6
    if LOOK_DRY:
        _dry_road(n, l, b, tc, rough, nm, diff)
    elif LOOK31:
        _wet_road_zones(n, l, b, tc, rough, nm, am)
    return m


def _dry_road(n, l, b, tc, rough, nm, diff):
    """Dry night asphalt: full aggregate relief, no water darkening, no puddles, no water film.
    Roughness 0.60-0.92 from the scanned map, so street lamps and headlights only leave a soft,
    broken sheen at grazing angles (as on real asphalt) and never a mirror."""
    an = n.new("ShaderNodeTexNoise"); an.inputs["Scale"].default_value = 0.06; an.inputs["Detail"].default_value = 10
    an.inputs["Roughness"].default_value = 0.7
    l.new(tc.outputs["Object"], an.inputs["Vector"])
    ar = n.new("ShaderNodeMapRange"); ar.inputs["To Min"].default_value = 0.50; ar.inputs["To Max"].default_value = 0.74   # dark night asphalt, not concrete
    l.new(an.outputs["Fac"], ar.inputs["Value"])
    col = n.new("ShaderNodeMixRGB"); col.blend_type = "MULTIPLY"; col.inputs[0].default_value = 1.0
    l.new(diff.outputs[0], col.inputs[1]); l.new(ar.outputs["Result"], col.inputs[2])
    l.new(col.outputs[0], b.inputs["Base Color"])
    rr = n.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.60; rr.inputs["To Max"].default_value = 0.92
    l.new(rough.outputs[0], rr.inputs["Value"]); l.new(rr.outputs["Result"], b.inputs["Roughness"])
    for lk in list(nm.inputs["Strength"].links):
        l.remove(lk)
    nm.inputs["Strength"].default_value = 2.2
    l.new(nm.outputs[0], b.inputs["Normal"])          # no rain ripples
    b.inputs["Coat Weight"].default_value = 0.0


def _wet_road_zones(n, l, b, tc, rough, nm, albedo):
    """Three physical zones driven by real roughness, so reflections come only from actual lights:
    drier asphalt (r~0.6-0.7, full aggregate relief) · damp asphalt (r~0.25-0.35: long soft streaks of
    headlights / street lamps, natural falloff) · small irregular puddles (r 0.03-0.10, flat)."""
    def noise(scale, detail, rgh=0.55, dist=0.0):
        t = n.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale
        t.inputs["Detail"].default_value = detail; t.inputs["Roughness"].default_value = rgh
        t.inputs["Distortion"].default_value = dist; l.new(tc.outputs["Object"], t.inputs["Vector"]); return t

    def mrange(src, a, b_, lo=0.0, hi=1.0):
        r = n.new("ShaderNodeMapRange"); r.clamp = True
        r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = b_
        r.inputs["To Min"].default_value = lo; r.inputs["To Max"].default_value = hi
        l.new(src, r.inputs["Value"]); return r.outputs["Result"]

    def math(op, a, b_):
        m_ = n.new("ShaderNodeMath"); m_.operation = op
        for i, v in enumerate((a, b_)):
            (l.new(v, m_.inputs[i]) if not isinstance(v, (int, float)) else m_.inputs[i].__setattr__("default_value", v))
        return m_.outputs[0]

    def mixf(fac, a, b_):
        m_ = n.new("ShaderNodeMix"); m_.data_type = "FLOAT"
        for sock, v in (("Factor", fac), ("A", a), ("B", b_)):
            (l.new(v, m_.inputs[sock]) if not isinstance(v, (int, float)) else m_.inputs[sock].__setattr__("default_value", v))
        return m_.outputs["Result"]

    # v3.2: wet zones start later (more dry asphalt), damp is satin rather than glossy, puddles slightly larger
    WZ, PZ, DR = ((0.40, 0.56), (0.61, 0.67), (0.26, 0.22)) if LOOK32 else ((0.32, 0.50), (0.63, 0.69), (0.18, 0.14))
    wet = mrange(noise(0.12, 6).outputs["Fac"], *WZ)                              # 0 drier .. 1 damp, broad patches
    pud = math("MULTIPLY", mrange(noise(0.9, 8, 0.6, 0.8).outputs["Fac"], *PZ), wet)   # small puddles, damp areas only
    r_dry = math("MULTIPLY", rough.outputs[0], 0.85)
    rd = n.new("ShaderNodeMath"); rd.operation = "MULTIPLY_ADD"
    l.new(rough.outputs[0], rd.inputs[0]); rd.inputs[1].default_value = DR[0]; rd.inputs[2].default_value = DR[1]
    r_pud = mrange(noise(2.5, 4).outputs["Fac"], 0.3, 0.7, 0.03, 0.10)
    R = mixf(pud, mixf(wet, r_dry, rd.outputs[0]), r_pud)
    l.new(R, b.inputs["Roughness"])
    # relief: full aggregate on drier asphalt, softened when damp, flat in puddles
    strength = math("MULTIPLY", math("MULTIPLY", mixf(wet, 1.6, 1.25 if LOOK32 else 1.0), 1.0), math("SUBTRACT", 1.0, pud))
    l.new(strength, nm.inputs["Strength"])
    # wet darkening follows the zones (water fills the pores: damp ~0.62, puddle ~0.5 of dry albedo)
    dk = n.new("ShaderNodeMixRGB"); dk.blend_type = "MULTIPLY"; dk.inputs[0].default_value = 1.0
    l.new(albedo.outputs[0], dk.inputs[1])
    f = mixf(pud, mixf(wet, 1.0, 0.6), 0.5)
    cv = n.new("ShaderNodeCombineColor"); [l.new(f, cv.inputs[i]) for i in range(3)]
    l.new(cv.outputs[0], dk.inputs[2]); l.new(dk.outputs[0], b.inputs["Base Color"])
    # thin water film = clear coat (IOR 1.33): gives the long, soft streaks of headlights and street
    # lamps on damp asphalt, strongest in puddles, absent on the drier patches
    l.new(mixf(pud, math("MULTIPLY", wet, 0.45 if LOOK32 else 0.75), 1.0), b.inputs["Coat Weight"])
    l.new(mixf(pud, mrange(noise(1.6, 5).outputs["Fac"], 0.3, 0.7, *((0.16, 0.30) if LOOK32 else (0.10, 0.22))), 0.04),
          b.inputs["Coat Roughness"])
    b.inputs["Coat IOR"].default_value = 1.33


def paint_line_material():
    m, n, l = mat("M_RoadPaint_Wet")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.55, 0.55, 0.52, 1)
    b.inputs["Roughness"].default_value = 0.6 if LOOK_DRY else 0.25   # dry paint is matte
    return m


def curb_materials():
    out = []
    for name, col in (("M_Curb_Blue", (0.02, 0.06, 0.38, 1)), ("M_Curb_White", (0.62, 0.62, 0.58, 1))):
        m, n, l = mat(name)
        b = bsdf_of(m)
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = 0.68 if LOOK_DRY else 0.45   # dry painted kerb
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
    br.inputs["Color1"].default_value = (0.26, 0.23, 0.18, 1)
    br.inputs["Color2"].default_value = (0.22, 0.19, 0.15, 1)
    br.inputs["Mortar"].default_value = (0.3, 0.27, 0.22, 1)
    l.new(tc.outputs["Object"], br.inputs["Vector"])
    if LOOK2:   # darker, weathered stone with large-scale grime so facades stop reading as flat boxes
        for k in ("Color1", "Color2", "Mortar"):
            c = br.inputs[k].default_value; br.inputs[k].default_value = (c[0] * 0.5, c[1] * 0.5, c[2] * 0.5, 1)
        gn = n.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 0.18; gn.inputs["Detail"].default_value = 8
        l.new(tc.outputs["Object"], gn.inputs["Vector"])
        gr = n.new("ShaderNodeMapRange"); gr.inputs["To Min"].default_value = 0.45; gr.inputs["To Max"].default_value = 1.0
        l.new(gn.outputs["Fac"], gr.inputs["Value"])
        gm = n.new("ShaderNodeMixRGB"); gm.blend_type = "MULTIPLY"; gm.inputs[0].default_value = 1.0
        l.new(br.outputs["Color"], gm.inputs[1]); l.new(gr.outputs["Result"], gm.inputs[2])
        l.new(gm.outputs[0], b.inputs["Base Color"])
    else:
        l.new(br.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def window_material():
    m, n, l = mat("M_WindowLit")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
    b.inputs["Emission Color"].default_value = (1.0, 0.78, 0.5, 1)
    b.inputs["Emission Strength"].default_value = 1.1 if LOOK2 else 3.0
    if LOOK3:   # every lit window different: 2700-4500 K, dim to medium, soft interior falloff / curtains
        oi = n.new("ShaderNodeObjectInfo")
        cr = n.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (1.0, 0.62, 0.34, 1)
        cr.color_ramp.elements[1].color = (0.80, 0.88, 1.0, 1)
        cr.color_ramp.elements.new(0.75).color = (1.0, 0.80, 0.58, 1)
        l.new(oi.outputs["Random"], cr.inputs[0]); l.new(cr.outputs[0], b.inputs["Emission Color"])
        tcw = n.new("ShaderNodeTexCoord")
        cn = n.new("ShaderNodeTexNoise"); cn.inputs["Scale"].default_value = 3.0; cn.inputs["Detail"].default_value = 2
        l.new(tcw.outputs["Generated"], cn.inputs["Vector"])
        st = n.new("ShaderNodeMath"); st.operation = "MULTIPLY_ADD"
        st.inputs[1].default_value = 0.9; st.inputs[2].default_value = 0.15
        l.new(oi.outputs["Random"], st.inputs[0])
        fo = n.new("ShaderNodeMath"); fo.operation = "MULTIPLY"
        l.new(st.outputs[0], fo.inputs[0]); l.new(cn.outputs["Fac"], fo.inputs[1])
        l.new(fo.outputs[0], b.inputs["Emission Strength"])
    return m


def window_dark_material():
    m, n, l = mat("M_WindowDark")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.015, 1)
    b.inputs["Roughness"].default_value = 0.12 if LOOK3 else 0.05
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
    b.inputs["Emission Strength"].default_value = 30.0 if LOOK3 else 60.0   # v3: no blown lamp heads
    return m


# ---------------------------------------------------------------- geometry helpers
SIGN_COLORS = [(0.1, 1.0, 0.35), (1.0, 0.1, 0.15), (0.2, 0.45, 1.0), (1.0, 0.3, 0.75), (1.0, 0.55, 0.15)]
_EMIT = {}


def emit_mat(color, strength):
    key = (tuple(round(c, 2) for c in color), round(strength))
    if key not in _EMIT:
        m, n, l = mat("M_Emit_%d" % len(_EMIT))
        b = bsdf_of(m)
        b.inputs["Base Color"].default_value = (0, 0, 0, 1)
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = strength
        _EMIT[key] = m
    return _EMIT[key]


def emissive_plane(name, loc, size, color, strength, sx):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (0, math.radians(90), 0)
    o.scale = (size[1], size[0], 1)
    o.data.materials.append(emit_mat(color, strength))
    o.visible_shadow = False
    return o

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
        L.data.color = (1.0, 0.66, 0.34) if k % 3 == 0 else (0.86, 0.96, 1.0)   # mix of sodium + LED, as in the POV clip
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
        x = sx * (ROAD_W / 2 + 13.0 + d / 2 + random.uniform(0, 10))
        box("Building", (x, y + w / 2, h / 2), (d, w, h), stone)
        if LOOK3:   # architectural depth: floor ledges, parapet, plinth, pilasters (Jerusalem-stone vernacular)
            ff = x - sx * (d / 2)
            for fl in range(1, int(h // 3)):
                box("Ledge", (ff - sx * 0.09, y + w / 2, fl * 3.0 + 0.05), (0.18, w + 0.1, 0.14), stone)
            box("Parapet", (ff - sx * 0.06, y + w / 2, h + 0.45), (0.12, w, 0.9), stone)
            box("Plinth", (ff - sx * 0.07, y + w / 2, 0.5), (0.14, w, 1.0), stone)
            for k in range(int(w // 6.4) + 1):
                if H(round(y, 1), k, sx) < 0.6:
                    box("Pilaster", (ff - sx * 0.08, y + 0.3 + k * 6.4, h / 2), (0.16, 0.45, h), stone)
        # window grid on road-facing facade
        fx = x - sx * (d / 2 + 0.02)
        for fl in range(int(h // 3)):
            for c in range(int(w // 3.2)):
                lit = random.random() < 0.12
                plane_y = y + 1.6 + c * 3.2
                bpy.ops.mesh.primitive_plane_add(size=1, location=(fx, plane_y, 1.6 + fl * 3.0))
                o = bpy.context.active_object
                o.rotation_euler = (0, math.radians(90), 0)
                o.scale = (1.4, 1.1, 1)
                if LOOK2 and lit:   # deterministic thinning: fewer lit windows, no regular pattern
                    lit = (hash((round(plane_y, 1), fl, sx)) % 100) < 55
                if LOOK3:   # varied window proportions + a stone sill casting a shadow line under each one
                    wh, ww = 1.4 + 0.3 * H(plane_y, fl), 1.0 + 0.25 * H(fl, plane_y, 2)
                    o.scale = (wh, ww, 1)   # plane is turned 90 deg: local X = height, local Y = width
                    box("Sill", (fx - sx * 0.07, plane_y, 1.6 + fl * 3.0 - wh / 2 - 0.035), (0.14, ww + 0.16, 0.07), stone)
                o.data.materials.append(wl if lit else wd)
        # ground-floor shopfront glow + illuminated sign (green/red/blue/white neon, as in the POV clip)
        shop_w = min(w - 2, random.uniform(5, 12))
        sy = y + random.uniform(1, max(1.2, w - shop_w - 1)) + shop_w / 2
        if LOOK3:   # soft shopfront: barely-lit display glass + a real area light spilling onto the pavement
            emissive_plane("ShopGlass", (fx - sx * 0.01, sy, 1.45), (shop_w, 2.1), (1.0, 0.70, 0.45), 0.035, sx)
            ld = bpy.data.lights.new("ShopSpill", "AREA"); ld.shape = "RECTANGLE"
            ld.size, ld.size_y = 1.2, shop_w; ld.energy = 25 + 35 * H(sy, sx); ld.color = (1.0, 0.72, 0.48)
            lo = bpy.data.objects.new("ShopSpill", ld); bpy.context.scene.collection.objects.link(lo)
            lo.location = (fx - sx * 0.6, sy, 2.7); lo.rotation_euler = (0, math.radians(-sx * 35), 0)
            lo.visible_camera = False
        else:
            emissive_plane("ShopGlow", (fx - sx * 0.01, sy, 1.5), (shop_w, 1.7 if LOOK2 else 2.4), (1.0, 0.55, 0.25), 0.07 if LOOK2 else 0.25, sx)
        emissive_plane("ShopSign", (fx - sx * 0.03, sy, 3.4), (shop_w * random.uniform(0.6, 1.0), 0.7),
                       random.choice(SIGN_COLORS), random.uniform(6, 14) * (0.12 if LOOK3 else 0.25 if LOOK2 else 1.0), sx)
        y += w + random.uniform(4, 12)

# distant city lights -> bokeh in DOF shots
for _ in range(int(arg("--bokeh-count", "160"))):
    yy = random.choice((-1, 1)) * random.uniform(90, 300)
    xx = random.choice((-1, 1)) * random.uniform(5, 30)
    zz = random.uniform(0.8, 9)
    col = random.choice(SIGN_COLORS + [(1.0, 0.8, 0.55)] * 6 + [(0.9, 0.95, 1.0)] * 4)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.12, 0.3), location=(xx, yy, zz), segments=8, ring_count=6)
    o = bpy.context.active_object
    o.data.materials.append(emit_mat(col, random.uniform(15, 45) * (0.6 if LOOK3 else 1.0)))
    o.visible_shadow = False
# traffic signals ahead (red/green pairs) like the junctions in the clip
for yy, c in ((70, (1, 0.08, 0.05)), (140, (0.1, 1, 0.35)), (210, (1, 0.08, 0.05))):
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.18, location=(sx * (ROAD_W / 2 + 0.6), yy, 4.2), segments=12, ring_count=8)
        o = bpy.context.active_object; o.data.materials.append(emit_mat(c, 60)); o.visible_shadow = False

# ---------------------------------------------------------------- volumetric fog
USE_FOG = "--no-fog" not in argv
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 14))
fog = bpy.context.active_object
fog.name = "FogVolume"
fog.scale = (160, ROAD_LEN, 28)
fm, n, l = mat("M_Fog")
n.remove(n["Principled BSDF"])
vs = n.new("ShaderNodeVolumePrincipled")
vs.inputs["Color"].default_value = (0.78, 0.82, 0.85, 1)
vs.inputs["Density"].default_value = float(arg("--fog", "0.005"))
vs.inputs["Anisotropy"].default_value = 0.55
l.new(vs.outputs[0], n["Material Output"].inputs["Volume"])
fog.data.materials.append(fm)
if not USE_FOG:
    bpy.data.objects.remove(fog, do_unlink=True)

# ---------------------------------------------------------------- world HDRI (reflections only, dim)
w = bpy.data.worlds.new("NightWorld")
scn.world = w
w.use_nodes = True
wn, wlk = w.node_tree.nodes, w.node_tree.links
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", arg("--hdri", "street_lamp_4k.hdr")))
bg = wn["Background"]
bg.inputs["Strength"].default_value = float(arg("--hdri-strength", "0.2"))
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
def append_car(blend, root_name, loc, rot_z=0.0):
    """Append a prepared car .blend (front=+Y, wheels on Z=0, real scale) and place it."""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
    for o in dst.objects:
        if o is not None:
            scn.collection.objects.link(o)
    root = bpy.data.objects[root_name]
    root.location = (root.location.x + loc[0], root.location.y + loc[1], root.location.z + loc[2])
    root.rotation_euler.z += rot_z
    return root


def lamp(name, loc, rot, energy, color, size_deg, blend=0.35, radius=0.06):
    bpy.ops.object.light_add(type="SPOT", location=loc)
    L = bpy.context.active_object
    L.name = name
    L.rotation_euler = rot
    L.data.energy = energy
    L.data.color = color
    L.data.spot_size = math.radians(size_deg)
    L.data.spot_blend = blend
    L.data.shadow_soft_size = radius
    return L


def glow(name, loc, color, strength, r=0.045):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=16, ring_count=8)
    o = bpy.context.active_object
    o.name = name
    m, n, l = mat(name + "_M")
    b = bsdf_of(m)
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Emission Color"].default_value = (*color, 1)
    b.inputs["Emission Strength"].default_value = strength
    o.data.materials.append(m)
    o.visible_shadow = False
    return o


AIM_FWD = (math.radians(86), 0, math.radians(180))   # spot pointing +Y, slightly down
AIM_BACK = (math.radians(90), 0, 0)                   # spot pointing -Y
HALOGEN = (1.0, 0.80, 0.55)
LED = (0.90, 0.95, 1.0)
# ---- THE MOMENT (matches the owner's POV clip at ~4 s): the Mercedes, speeding, passes the white
# Kodiaq on its LEFT, hugging the left kerb. Same direction (+Y).
# Gaps: Merc body -> left kerb ≈ 0.30 m, Merc -> Kodiaq ≈ 0.40 m.
FPS = 24
MERC_KMH, KOD_KMH = float(arg("--merc-kmh", "85")), float(arg("--kod-kmh", "55"))
MX, MY = -3.34, 0.0
KX, KY = float(arg("--kodiaq-x", "-1.15")), float(arg("--kodiaq-y", "1.6"))
scn.render.fps = FPS
scn.frame_set(1)


def parent_keep(o, p):
    w = o.matrix_world.copy(); o.parent = p; o.matrix_world = w


def drive(root, kmh):
    """Linear motion keyed at frames 0 and 2 so frame 1 (the render) is at the authored position."""
    step = kmh / 3.6 / FPS
    y = root.location.y
    for f, dy in ((0, -step), (2, step)):
        root.location.y = y + dy
        root.keyframe_insert("location", index=1, frame=f)
    root.location.y = y
    root.keyframe_insert("location", index=1, frame=1)
    for fc in root.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def spin_wheels(prefix_objs, kmh, r=0.32):
    ang = kmh / 3.6 / FPS / r
    for w in prefix_objs:
        x0 = w.rotation_euler.x
        for f, da in ((0, -ang), (1, 0.0), (2, ang)):
            w.rotation_euler.x = x0 + da
            w.keyframe_insert("rotation_euler", index=0, frame=f)
        for fc in w.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"


merc_root = kod_root = None
if MERC:
    merc_root = append_car(MERC, "Mercedes_W203_C220_Owner", (MX, MY, 0))
    tail = bpy.data.materials.get("Tail_Lens_Red")
    if tail:
        tail.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.8 if LOOK32 else 4.0   # v3.2: saturated red, not a flat pink glow
    if LOOK32:   # the source model's door mirrors are body paint all over: give the rear-facing glass a real mirror
        mg = bpy.data.materials.new("Mirror_Glass"); mg.use_nodes = True
        mb = mg.node_tree.nodes["Principled BSDF"]
        mb.inputs["Base Color"].default_value = (0.80, 0.82, 0.84, 1)
        mb.inputs["Metallic"].default_value = 1.0
        mb.inputs["Roughness"].default_value = 0.03
        bpy.context.view_layer.update()
        for o in [o for o in bpy.data.objects if o.type == "MESH" and o.parent and o.parent.name.startswith("w203yar_mirror")]:
            o.data.materials.append(mg)
            gi = len(o.data.materials) - 1
            mw = o.matrix_world.to_3x3()
            nglass = 0
            for poly in o.data.polygons:
                if (mw @ poly.normal).normalized().y < -0.85:   # car faces +Y: the glass looks backwards
                    poly.material_index = gi; nglass += 1
            print("MIRROR_GLASS", o.parent.name, nglass, "faces")
    for sx in (1, -1):
        for o in (lamp("Merc_LowBeam", (MX + sx * 0.6, MY + 2.05, 0.68), AIM_FWD, 650, HALOGEN, 50, 0.5, 0.05),
                  glow("Merc_HeadGlow", (MX + sx * 0.6, MY + 2.02, 0.68), HALOGEN, 40, 0.055),
                  lamp("Merc_Tail", (MX + sx * 0.62, MY - 2.25, 0.87), AIM_BACK, 25, (1.0, 0.05, 0.02), 120, 0.8, 0.08)):
            parent_keep(o, merc_root)
    bpy.context.view_layer.update()
    drive(merc_root, MERC_KMH)
    spin_wheels([o for o in bpy.data.objects if o.name.startswith("Wheel_") and o.type == "EMPTY"], MERC_KMH)
if KODIAQ:
    kod_root = append_car(KODIAQ, "Skoda_Kodiaq_Mk2", (KX, KY, 0))
    for sx in (1, -1):
        for o in (lamp("Kodiaq_LED", (KX + sx * 0.68, KY + 2.3, 0.82), AIM_FWD, 1400, LED, 45, 0.3, 0.03),
                  glow("Kodiaq_HeadGlow", (KX + sx * 0.68, KY + 2.27, 0.82), LED, 120, 0.05)):
            parent_keep(o, kod_root)
    bpy.context.view_layer.update()
    drive(kod_root, KOD_KMH)

# ---------------------------------------------------------------- cameras (16:9), all tracking with the Mercedes
scn.render.resolution_x = 1920
scn.render.resolution_y = 1080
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
    if d.normalized().z < -0.99:             # straight-down drone: road runs left->right in a 16:9 frame
        c.rotation_euler = (0, 0, math.pi / 2)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus or d.length
    if merc_root is not None:
        bpy.context.view_layer.update()
        parent_keep(c, merc_root)
    return c


# A — The Squeeze: low, ahead of both cars, looking back; Mercedes threading between kerb and Kodiaq
camA = camera("CAM_A_TheSqueeze", (-2.3, 10.5, 0.55), (-2.3, 0.0, 0.8), 35, 1.8, 8.2)
# B — Through the Gap: kerb-level, behind the Mercedes, looking up the gap
camB = camera("CAM_B_ThroughTheGap", (-4.05, -7.5, 0.34), (-2.4, 3.0, 0.8), 24, 4.0, 5.4)
# C — Overhead: drone straight down, tracking; shows how tight the gaps really are
camC = camera("CAM_C_Overhead", (-2.3, 0.8, 13.0), (-2.3, 0.8, 0.0), 35, None, None)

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
scn.render.use_motion_blur = "--no-blur" not in argv
scn.render.motion_blur_shutter = float(arg("--shutter", "0.5"))
scn.frame_set(1)

os.makedirs(OUT, exist_ok=True)
tag = arg("--tag", "env")
for c in (() if "--no-render" in argv else (camA, camB, camC)):
    key = c.name.split("_")[1]
    if CAMS != "ALL" and key not in CAMS:
        continue
    scn.camera = c
    scn.render.filepath = os.path.join(OUT, f"{tag}_{c.name}.png")
    bpy.ops.render.render(write_still=True)

if "--save-blend" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", f"night_run_{tag}.blend"))
