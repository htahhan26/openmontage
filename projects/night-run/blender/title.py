"""NIGHT RUN — shot 08 title: chrome 3D lettering, red light line, slow push-in, light sweep.
blender -b --factory-startup -P title.py -- [--final] [--frames a-b]
"""
import bpy, math, os, sys

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
A = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
FINAL = "--final" in argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = 85  # 38.68 s -> 42.2 s at 24 fps

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps = 24
scn.frame_start, scn.frame_end = 1, N

# world: dim night HDRI, rotated over the shot for a moving reflection
w = bpy.data.worlds.new("W"); scn.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]
env = nt.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ROOT, "assets", "hdri", "modern_buildings_night_4k.hdr"))
mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs[0])
nt.links.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.55
for f, e in ((1, 0.0), (6, 0.0), (36, 0.55)):
    bg.inputs[1].default_value = e; bg.inputs[1].keyframe_insert("default_value", frame=f)
# camera rays see black; reflections see the HDRI
lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
blk = nt.nodes.new("ShaderNodeBackground"); blk.inputs[0].default_value = (0, 0, 0, 1)
out = nt.nodes["World Output"]
nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(blk.outputs[0], mix.inputs[2])
nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(mix.outputs[0], out.inputs[0])
for f, rz in ((1, 0.0), (N, 0.9)):
    mp.inputs["Rotation"].default_value[2] = rz
    mp.inputs["Rotation"].keyframe_insert("default_value", index=2, frame=f)

# lettering
cu = bpy.data.curves.new("Title", "FONT")
cu.body = "NIGHT RUN"
cu.font = bpy.data.fonts.load(os.path.join(ROOT, "assets", "fonts", "InterDisplay-BlackItalic.otf"))
cu.align_x = "CENTER"; cu.align_y = "CENTER"
cu.space_character = 1.12
cu.extrude = 0.06; cu.bevel_depth = 0.012; cu.bevel_resolution = 3
txt = bpy.data.objects.new("Title", cu); scn.collection.objects.link(txt)
txt.rotation_euler = (math.radians(90), 0, 0)
chrome = bpy.data.materials.new("Chrome"); chrome.use_nodes = True
p = chrome.node_tree.nodes["Principled BSDF"]
p.inputs["Base Color"].default_value = (0.92, 0.93, 0.95, 1)
p.inputs["Metallic"].default_value = 1.0; p.inputs["Roughness"].default_value = 0.05
txt.data.materials.append(chrome)

# red light line under the title, wipes open from the centre on the downbeat
bpy.ops.mesh.primitive_plane_add(size=1, location=(0.3, 0.05, -0.56))
line = bpy.context.active_object; line.name = "RedLine"
line.rotation_euler = (math.radians(90), 0, 0)
red = bpy.data.materials.new("RedLine"); red.use_nodes = True
rn = red.node_tree.nodes; rn.remove(rn["Principled BSDF"])
em = rn.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.02, 0.01, 1)
red.node_tree.links.new(em.outputs[0], rn["Material Output"].inputs[0])
line.data.materials.append(red)
# the line draws out from the centre over ~0.8 s on the downbeat, then holds, barely breathing
for f, sx, s in ((1, 0.001, 0), (20, 3.6, 26), (N, 3.75, 20)):
    line.scale = (sx, 0.011, 1); em.inputs[1].default_value = s
    line.keyframe_insert("scale", frame=f); em.inputs[1].keyframe_insert("default_value", frame=f)
# its glow on the letters and the floor
bpy.ops.object.light_add(type="AREA", location=(0, 0.4, -0.62))
rl = bpy.context.active_object; rl.data.shape = "RECTANGLE"; rl.data.size = 4; rl.data.size_y = 0.05
rl.data.color = (1, 0.05, 0.03); rl.rotation_euler = (math.radians(-60), 0, 0)
for f, e in ((1, 0), (20, 70), (N, 55)):
    rl.data.energy = e; rl.data.keyframe_insert("energy", frame=f)
# key light sweeping across the chrome
bpy.ops.object.light_add(type="AREA", location=(-6, 3, 1.5))
kl = bpy.context.active_object; kl.data.size = 0.6; kl.data.energy = 250
kl.constraints.new("TRACK_TO").target = txt
# letters emerge from darkness: key light fades up behind the line
for f, e in ((1, 0), (8, 0), (34, 250)):
    kl.data.energy = e; kl.data.keyframe_insert("energy", frame=f)
for f, x in ((1, -6), (N, 6)):
    kl.location.x = x; kl.keyframe_insert("location", index=0, frame=f)
for L in (rl, kl):
    L.visible_camera = False

# camera: slow push-in, slight rise
cd = bpy.data.cameras.new("Cam"); cd.lens = 50
cam = bpy.data.objects.new("Cam", cd); scn.collection.objects.link(cam); scn.camera = cam
cd.dof.use_dof = True; cd.dof.focus_object = txt; cd.dof.aperture_fstop = 2.8
cam.rotation_euler = (math.radians(88), 0, 0)
for f, y, z in ((1, -10.5, -0.05), (N, -9.5, 0.0)):
    cam.location = (0, y, z); cam.keyframe_insert("location", frame=f)
for o in (cam, kl):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "SINE"; k.easing = "EASE_OUT"

r = scn.render
r.engine = "CYCLES"; scn.cycles.device = "CPU"
r.resolution_x, r.resolution_y = (3840, 2160) if FINAL else (960, 540)
scn.cycles.samples = 256 if FINAL else 48
scn.cycles.use_denoising = True
r.use_motion_blur = True
scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Medium High Contrast"
# bloom via the compositor glare node
scn.use_nodes = True; ct = scn.node_tree
rln = ct.nodes.new("CompositorNodeRLayers"); gl = ct.nodes.new("CompositorNodeGlare")
gl.glare_type = "FOG_GLOW"; gl.quality = "HIGH"; gl.threshold = 1.6; gl.size = 6; gl.mix = float(A("--glare-mix", "-0.6"))   # v2: -0.75 (less glow)
ct.links.new(rln.outputs[0], gl.inputs[0]); ct.links.new(gl.outputs[0], ct.nodes["Composite"].inputs[0])
if "--gpu" in argv:   # RTX: Cycles OptiX on every available GPU
    _p = bpy.context.preferences.addons["cycles"].preferences
    _p.compute_device_type = "OPTIX"; _p.get_devices()
    for _d in _p.devices: _d.use = True
    scn.cycles.device = "GPU"
if A("--frames"):
    a, b = A("--frames").split("-"); scn.frame_start, scn.frame_end = int(a), int(b)
od = os.path.join(ROOT, "renders", A("--outroot", "final_4k" if FINAL else "preview"), "shot_08")
os.makedirs(od, exist_ok=True)
r.filepath = os.path.join(od, "f_")
if "--save-blend" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", A("--blend-name", "night_run_title.blend")))
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
bpy.ops.render.render(animation=True)
