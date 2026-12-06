"""NIGHT RUN — animated CGI shots. Run AFTER build_scene.py in the same Blender session:

blender -b --factory-startup -P build_scene.py -P shots.py -- \
    --mercedes M.blend --kodiaq K.blend --no-render --no-fog --shot 03 [--preview|--final] [--frames a-b]

Shots (edit timeline @24 fps, see artifacts/edit_plan.md):
  02 Transition Out   117 f  mirror / door close-up, wet road streaming
  03 Near-miss        232 f  A ahead-looking-back -> C overhead -> B kerb-level through the gap
  04 Overtake         116 f  Mercedes accelerates away, Kodiaq drops back
  05 Rear Tracking    116 f  tail lights, low rear 3/4
  07 Final Drive      116 f  hood POV with the star
Car motion is physically consistent: positions integrate speed profiles, heading follows the
path tangent, body pitch/roll follow longitudinal/lateral acceleration, wheels spin at v/r.
"""
import bpy, math, os, sys
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index("--") + 1:]
A = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
SHOT = A("--shot", "03")
FINAL = "--final" in argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scn = bpy.context.scene
FPS = 24
scn.render.fps = FPS

MERC = bpy.data.objects["Mercedes_W203_C220_Owner"]
KOD = bpy.data.objects["Skoda_Kodiaq_Mk2"]
# build_scene placed the cars at these authored positions; recover each prepared root's own offset
MERC_BASE = MERC.location - Vector((-3.34, 0.0, 0.0))
KOD_BASE = KOD.location - Vector((-1.15, 1.6, 0.0))

scn.frame_set(0)   # the Kodiaq GLB ships a door open/close clip: freeze it at frame 0 (doors shut)
for o in bpy.data.objects:
    if o.animation_data:
        o.animation_data_clear()
for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
    bpy.data.objects.remove(o, do_unlink=True)
scn.timeline_markers.clear()

kmh = lambda v: v / 3.6
smooth = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)


def ramp(t, t0, t1, a, b):
    return a + (b - a) * smooth((t - t0) / (t1 - t0))


# ---------------------------------------------------------------- vehicle animation
def animate_car(root, base, wheels, radius, n, y0, speed_fn, x_fn, sign_fn, axis=0):
    """speed_fn(t)->m/s, x_fn(t)->lateral x. Keys every frame (+ one before/after for motion blur)."""
    dt = 1.0 / FPS
    y, dist = y0, 0.0
    bpy.context.view_layer.update()
    # rolling radius = hub height above the road (tyre touches z = 0); remember rest pose of each wheel
    rest = {w.name: (w.matrix_world.translation.z, w.rotation_euler.z, sign_fn(w)) for w in wheels}
    ys = sorted(w.matrix_world.translation.y for w in wheels)
    wheelbase = abs(ys[-1] - ys[0]) or 2.7
    front = sorted(wheels, key=lambda w: w.matrix_world.translation.y)[2:]   # cars face +Y at rest
    prev_v = speed_fn(0)
    samples = {}
    # integrate from frame 0 (one frame of pre-roll for motion blur)
    for f in range(0, n + 2):
        t = (f - 1) * dt
        v = speed_fn(t)
        if f > 0:
            y += 0.5 * (v + prev_v) * dt
            dist += 0.5 * (v + prev_v) * dt
        x = x_fn(t)
        samples[f] = (t, x, y, v, dist)
        prev_v = v
    for f, (t, x, y, v, dist) in samples.items():
        # heading from lateral slope, pitch from accel, roll from lateral accel
        dx = (x_fn(t + 0.05) - x_fn(t - 0.05)) / 0.1
        yaw = -math.atan2(dx, max(v, 0.1))
        acc = (speed_fn(t + 0.05) - speed_fn(t - 0.05)) / 0.1
        ddx = (x_fn(t + 0.05) - 2 * x_fn(t) + x_fn(t - 0.05)) / 0.0025
        pitch = max(-0.012, min(0.012, acc * 0.004))          # squat under throttle (rad)
        roll = max(-0.012, min(0.012, ddx * 0.006))           # lean away from the turn
        root.location = base + Vector((x, y, 0))
        root.rotation_mode = "ZYX"   # heading first, then roll/pitch about world axes
        root.rotation_euler = Euler((pitch, roll, BASE_ROT[root.name] + yaw), "ZYX")
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
        # Ackermann-free bicycle model: front-wheel steer from the path's yaw rate
        yaw_rate = (-math.atan2((x_fn(t + 0.1) - x_fn(t)) / 0.1, max(speed_fn(t + 0.05), 0.1))
                    + math.atan2((x_fn(t) - x_fn(t - 0.1)) / 0.1, max(speed_fn(t - 0.05), 0.1))) / 0.1
        steer = math.atan(wheelbase * yaw_rate / max(v, 0.1))
        for w in wheels:
            r, z0, sg = rest[w.name]
            w.rotation_euler[axis] = sg * dist / r
            w.rotation_euler.z = z0 + (steer if w in front else 0.0)
            w.keyframe_insert("rotation_euler", frame=f)
    for o in [root] + wheels:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
    return samples


BASE_ROT = {MERC.name: MERC.rotation_euler.z, KOD.name: KOD.rotation_euler.z}
merc_wheels = [o for o in bpy.data.objects if o.name.startswith("Wheel_")]
kod_wheels = [o for o in bpy.data.objects if o.name.startswith("KWheel_")]
merc_sign = lambda w: 1.0 if abs(math.sin(w.rotation_euler.z / 2)) < 0.5 else -1.0   # local z 0 vs pi
kod_sign = lambda w: -1.0   # world spin = -(v/r) about X (rolling toward +Y)
KAX = 0   # KWheel parent-inverse cancels the root turn: local X == world X


def merc_pos(samples, f):
    t, x, y, v, d = samples[f]
    return Vector((x, y, 0))


# ---------------------------------------------------------------- camera helpers
def make_cam(name, lens, fstop=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.05
    c = bpy.data.objects.new(name, cd)
    scn.collection.objects.link(c)
    tgt = bpy.data.objects.new(name + "_TGT", None)
    scn.collection.objects.link(tgt)
    con = c.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_object = tgt
    return c, tgt


def handheld(t, amp=0.012, seed=0.0):
    s = seed
    return Vector((amp * (math.sin(1.7 * t + s) + 0.5 * math.sin(4.3 * t + 2 * s)),
                   amp * 0.4 * math.sin(2.1 * t + 3 * s),
                   amp * (math.sin(2.9 * t + 5 * s) + 0.4 * math.sin(7.1 * t + s))))


def key_cam(c, tgt, f, pos, look, roll_fix=None):
    c.location = pos
    tgt.location = look
    c.keyframe_insert("location", frame=f)
    tgt.keyframe_insert("location", frame=f)


def bind(cam, start):
    m = scn.timeline_markers.new(cam.name, frame=start)
    m.camera = cam


# ---------------------------------------------------------------- shots
def shot_02():
    n = 117
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, -120,
                     lambda t: kmh(80), lambda t: -2.6, merc_sign)
    animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, -60, lambda t: kmh(62), lambda t: -1.15, kod_sign, KAX)
    c, tg = make_cam("CAM_02_Mirror", 32, 2.0)
    for f in range(0, n + 2):
        t, x, y, v, d = ms[f]
        p = merc_pos(ms, f)
        off = Vector((-1.32, ramp(t, 0, 4.9, 1.35, 0.95), 1.04)) + handheld(t, 0.006, 1.0)
        key_cam(c, tg, f, p + MERC_BASE.xyz * 0 + off, p + Vector((-0.97, -2.6, 0.78)))
    bind(c, 1)
    return n


KX03 = -1.08   # Kodiaq lane position in the squeeze: ~18 cm mirror-to-mirror (checked by check_motion.py)


def shot_03():
    n = 233          # 12.125 s -> 21.833 s: cut lands on the downbeat at 21.83
    kv = kmh(62); mv = kv + 2.2          # closing speed 2.2 m/s: the squeeze lasts ~2 s
    ky0 = -150.0
    my0 = ky0 - 13.2                      # noses level at t = 6.0 s (inside the overhead cut)
    # Mercedes: from behind-left, moves to the kerb, threads the gap, eases back out
    mx = lambda t: ramp(t, 1.8, 4.2, -2.35, -3.34) if t < 8.2 else ramp(t, 8.2, 9.9, -3.34, -2.8)
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, my0, lambda t: mv, mx, merc_sign)
    ks = animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, ky0, lambda t: kv, lambda t: KX03, kod_sign, KAX)
    cA, tA = make_cam("CAM_03A_Squeeze", 35, 2.0)
    cC, tC = make_cam("CAM_03C_Overhead", 35)
    cB, tB = make_cam("CAM_03B_ThroughTheGap", 24, 4.0)
    for f in range(0, n + 2):
        t = ms[f][0]
        m = merc_pos(ms, f)
        k = Vector((ks[f][1], ks[f][2], 0))
        # A: ahead of both, looking back; slow push-in; focus on the Mercedes
        key_cam(cA, tA, f, Vector((ramp(t, 0, 4.9, -4.0, -3.7), k.y + ramp(t, 0, 4.9, 12.0, 8.5), 0.5)) + handheld(t, 0.01, 2.0),
                Vector((m.x + 0.9, m.y + 1.5, 0.8)))
        # C: drone overhead, centred on the gap
        mid = (m + k) / 2
        key_cam(cC, tC, f, Vector((-2.3, mid.y + 0.5, 13.0)), Vector((-2.3, mid.y + 0.5 + 0.001, 0.0)))
        # B: kerb-level chase behind the Mercedes, looking up the gap
        key_cam(cB, tB, f, Vector((-4.05, m.y - 5.6, 0.34)) + handheld(t, 0.008, 3.0),
                Vector((-2.4, m.y + 3.5, 0.8)))
    cC.constraints.clear()
    cC.rotation_euler = (0, 0, math.pi / 2)
    bind(cA, 1); bind(cC, 117); bind(cB, 175)
    return n


def shot_04():
    n = 116
    mv = lambda t: kmh(ramp(t, 0.3, 4.0, 74, 98))
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, -100, mv,
                     lambda t: ramp(t, 0.5, 3.5, -2.6, -2.25), merc_sign)
    animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, -100 - 7.0, lambda t: kmh(62), lambda t: -1.15, kod_sign, KAX)
    c, tg = make_cam("CAM_04_Overtake", 28, 2.8)
    for f in range(0, n + 2):
        t = ms[f][0]
        m = merc_pos(ms, f)
        off = Vector((ramp(t, 0, 4.8, -3.6, -2.0), ramp(t, 0, 4.8, 5.6, 7.2), ramp(t, 0, 4.8, 0.55, 0.75)))
        key_cam(c, tg, f, m + off + handheld(t, 0.012, 4.0), m + Vector((0.1, 0.4, 0.7)))
    bind(c, 1)
    return n


def shot_05():
    n = 116
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, -110, lambda t: kmh(95),
                     lambda t: -2.25 + 0.25 * math.sin(t * 0.9), merc_sign)
    animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, -110 - 26.0, lambda t: kmh(78), lambda t: -1.15, kod_sign, KAX)
    c, tg = make_cam("CAM_05_RearTracking", 30, 2.8)
    for f in range(0, n + 2):
        t = ms[f][0]
        m = merc_pos(ms, f)
        off = Vector((ramp(t, 0, 4.8, 1.7, 0.9), ramp(t, 0, 4.8, -6.4, -5.2), ramp(t, 0, 4.8, 0.5, 0.8)))
        key_cam(c, tg, f, m + off + handheld(t, 0.012, 5.0), m + Vector((0.0, 0.2, 0.75)))
    bind(c, 1)
    return n


def shot_07():
    n = 116
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, -90, lambda t: kmh(90), lambda t: -2.25, merc_sign)
    animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, -150, lambda t: kmh(62), lambda t: -1.15, kod_sign, KAX)
    c, tg = make_cam("CAM_07_HoodPOV", 22, None)
    for f in range(0, n + 2):
        t = ms[f][0]
        m = merc_pos(ms, f)
        key_cam(c, tg, f, m + Vector((-0.05, 0.75, 1.16)) + handheld(t, 0.004, 6.0), m + Vector((-0.05, 22.0, -0.3)))
    # camera rides with the body's pitch/roll
    c.parent = None
    bind(c, 1)
    return n


def tyre_spray(root, wheels, n, tag):
    """Restrained wet-road mist off each rear tyre: fine, faint droplets that rise a little and fall behind."""
    mat = bpy.data.materials.get("M_Spray") or bpy.data.materials.new("M_Spray")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.62, 0.64, 0.68, 1)
    bsdf.inputs["Roughness"].default_value = 0.4
    bsdf.inputs["Alpha"].default_value = 0.10
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.005, location=(0, 0, -50))
    drop = bpy.context.object
    drop.name = f"SprayDrop_{tag}"
    drop.data.materials.append(mat)
    drop.hide_render = True
    bpy.context.view_layer.update()
    rear = sorted(wheels, key=lambda w: w.matrix_world.translation.y)[:2]
    for w in rear:
        p = w.matrix_world.translation
        bpy.ops.mesh.primitive_plane_add(size=1, location=(p.x, p.y - 0.40, 0.04))
        em = bpy.context.object
        em.name = f"SprayEmitter_{tag}_{w.name}"
        em.scale = (0.20, 0.12, 1)
        em.parent = root
        em.matrix_parent_inverse = root.matrix_world.inverted()
        em.show_instancer_for_render = False
        ps = em.modifiers.new("Spray", "PARTICLE_SYSTEM").particle_system.settings
        ps.count = int(n * 30)
        ps.frame_start, ps.frame_end = 1, n + 2
        ps.lifetime, ps.lifetime_random = 12, 0.6
        ps.normal_factor = 1.6
        ps.object_align_factor = (0.0, -2.2, 0.5)
        ps.object_factor = 0.75          # droplets leave with most of the car's speed
        ps.factor_random = 0.9
        ps.render_type = "OBJECT"
        ps.instance_object = drop
        ps.particle_size, ps.size_random = 1.0, 0.8
        ps.use_rotations = False
        ps.effector_weights.gravity = 0.6


def drizzle(root, n, rate=9000):
    """Light rain as real 3D drops in a box around the cars: world-still (they do not travel with the car),
    falling at drizzle speed (~6 m/s) with a slight wind. Only visible where real lights hit them, so they
    catch the headlights and street lamps and vanish in the dark, as in life."""
    mat = bpy.data.materials.get("M_RainDrop") or bpy.data.materials.new("M_RainDrop")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.75, 0.78, 0.82, 1)
    bsdf.inputs["Roughness"].default_value = 0.15
    bsdf.inputs["Alpha"].default_value = 0.55
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.006, location=(0, 0, -60))
    drop = bpy.context.object
    drop.name = "RainDrop"
    drop.data.materials.append(mat)
    drop.hide_render = True
    bpy.context.view_layer.update()
    c = root.matrix_world.translation
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x + 1.0, c.y + 6.0, 4.2))
    box = bpy.context.object
    box.name = "RainVolume"
    box.scale = (16.0, 44.0, 7.0)
    bpy.context.view_layer.update()
    box.parent = root
    box.matrix_parent_inverse = root.matrix_world.inverted()
    box.show_instancer_for_render = False
    box.hide_render = False
    ps = box.modifiers.new("Rain", "PARTICLE_SYSTEM").particle_system.settings
    ps.emit_from = "VOLUME"
    ps.distribution = "RAND"
    ps.count = int(rate * (n + 30) / FPS)
    ps.frame_start, ps.frame_end = -28, n + 2
    ps.lifetime, ps.lifetime_random = 26, 0.2
    ps.normal_factor = 0.0
    ps.object_factor = 0.0                       # world-still: the cars drive through the rain
    ps.object_align_factor = (0.35, 0.0, -6.0)  # emitter axes: z stays world-up (the car only yaws), so a steady 6 m/s fall
    ps.factor_random = 0.25
    ps.effector_weights.gravity = 0.0           # drizzle already falls at terminal speed
    ps.render_type = "OBJECT"
    ps.instance_object = drop
    ps.particle_size, ps.size_random = 1.0, 0.5
    ps.use_rotations = False
    return box


def shot_OT():
    """v2 — the ONLY CGI sequence: one calm overtake (edit f73-320, 247 frames, beat-locked inner cuts).
    Divided road, both cars in the same direction, no lane change: Kodiaq right lane, Mercedes left lane.
    Story, in order: approach from behind -> alongside -> side by side ~2 s -> eases ahead -> Kodiaq left behind.
      A  f1-87    mirror reveal: tight on the Mercedes' left door-mirror glass (where the real POV pushed in),
                  pull back round the car to a chase near the centre line; the Mercedes closes on the Kodiaq
      B  f88-175  front 3/4 from the Mercedes' side: the two cars abreast, then the Mercedes slowly draws ahead
      C  f176-218 close rear 3/4 chase: the Mercedes completes the pass, the Kodiaq stays close behind, in frame
      D  f219-247 slow push onto the same door-mirror glass -> back into the real cabin
    Speeds: Kodiaq 50 km/h constant; Mercedes 52-58.6 km/h, max longitudinal accel 1.3 m/s^2 (0.13 g).
    """
    n = 247
    kv = kmh(50)
    # Mercedes speed over the Kodiaq (m/s). Designed (nose to nose): -7.5 m at the start and closing on screen,
    # within 1 m of each other 4.6-6.8 s (side by side, 2.2 s), fully clear at 8.35 s, then a natural following
    # gap: Kodiaq nose 3.5 m behind the Mercedes' rear at the mirror (f240), 4.0 m at the last frame
    def rel(t):
        if t < 5.0:
            return 1.75 + (0.65 - 1.75) * smooth((t - 2.2) / 2.0)
        if t < 8.2:
            return 0.65 + (2.4 - 0.65) * smooth((t - 5.6) / 2.0)
        return 2.4 + (1.6 - 2.4) * smooth((t - 9.0) / 1.0)
    ky0 = -120.0
    my0 = ky0 - 7.476       # noses 7.5 m apart at the first frame
    MX, KX = -1.45, 1.55    # both cars keep to the inside of their lanes (city overtake): 0.92 m between the bodies
    if "--spray" in argv:      # wet-road option only; the final film is dry (no spray, no rain)
        tyre_spray(MERC, merc_wheels, n, "M")
        tyre_spray(KOD, kod_wheels, n, "K")
    if "--rain3d" in argv:
        drizzle(MERC, n)
    ms = animate_car(MERC, MERC_BASE, merc_wheels, 0.325, n, my0, lambda t: kv + rel(t), lambda t: MX, merc_sign)
    ks = animate_car(KOD, KOD_BASE, kod_wheels, 0.361, n, ky0, lambda t: kv, lambda t: KX, kod_sign, KAX)
    cA, tA = make_cam("CAM_OT_A_MirrorReveal", 35, None)  # no DOF: phone-like deep focus, so the mirror image stays sharp
    cB, tB = make_cam("CAM_OT_B_FrontHero", 35, 4.0)
    cC, tC = make_cam("CAM_OT_C_RearChase", 45, 4.0)
    cD, tD = make_cam("CAM_OT_D_MirrorReturn", 35, None)  # no DOF (the reflection sits at the far objects' distance)
    foc = {}
    for c in (cA, cB, cC, cD):
        e = bpy.data.objects.new(c.name + "_FOCUS", None)
        scn.collection.objects.link(e)
        c.data.dof.focus_object = e
        foc[c] = e
    MIR = Vector((-0.97, 0.53, 0.985)) + Vector((0, MERC_BASE.y, MERC_BASE.z))   # left door mirror, from the car centre
    GLASS = Vector((0.045, -0.07, -0.01))                                            # its rear-facing glass
    close_pos, close_look = Vector((0.045, -0.30, -0.01)), Vector((0.05, 0.60, -0.02))   # centred on the glass, fills the frame
    lerp = lambda a, b, u: a + (b - a) * u
    cl = lambda u: max(0.0, min(1.0, u))
    out2 = lambda u: 1 - (1 - cl(u)) ** 2     # gentle deceleration out of the mirror
    bez = lambda p0, p1, p2, u: p0 * (1 - u) ** 2 + p1 * (2 * u * (1 - u)) + p2 * (u * u)
    for f in range(0, n + 2):
        t = ms[f][0]
        m = merc_pos(ms, f)
        mir = m + MIR
        hh = handheld(t, 0.003, 7.0)     # camera-car smoothness: almost locked off
        # A: out of the mirror glass, back along the left flank (clear of the body), then round behind the
        #    Mercedes to a chase position near the centre line: both cars in frame, the gap visibly closing
        u = out2(t / 3.4)
        key_cam(cA, tA, f, bez(mir + close_pos, m + Vector((-1.7, -3.0, 1.30)), m + Vector((0.6, -8.2, 1.45)), u) + hh * u,
                lerp(mir + close_look, m + Vector((1.6, 5.0, 0.6)), u))
        foc[cA].location = lerp(mir + GLASS, m + Vector((-0.6, 0.0, 0.7)), u)
        # B: front 3/4 from the Mercedes' side, low: the Mercedes is the hero in the foreground, the Kodiaq
        #    right beside it (one lane over); as the Mercedes draws level and ahead, the Kodiaq drifts back
        v = smooth((t - 3.6) / 3.7)
        key_cam(cB, tB, f, m + Vector((lerp(-3.3, -3.0, v), lerp(7.2, 6.4, v), 0.9)) + hh,
                m + Vector((1.25, -0.9, 0.62)))
        foc[cB].location = m + Vector((-0.6, 1.6, 0.7))
        # C: close rear 3/4 chase just right of the centre line: the Mercedes completes the pass ahead-left,
        #    the Kodiaq stays large and close in the right of frame
        w = smooth((t - 7.29) / 1.8)
        key_cam(cC, tC, f, m + Vector((lerp(1.2, 1.0, w), lerp(-14.5, -13.5, w), 1.8)) + hh,
                m + Vector((0.6, 0.5, 0.55)))
        foc[cC].location = m + Vector((0.0, -1.5, 0.6))
        # D: 0.95 m -> 0.30 m behind the mirror glass, smooth, ~0.55 m/s
        d = smooth((t - 9.125) / 1.17)
        key_cam(cD, tD, f, mir + lerp(Vector((0.0, -0.95, 0.05)), close_pos, d), mir + close_look)
        foc[cD].location = mir + GLASS
        for c in (cA, cB, cC, cD):
            foc[c].keyframe_insert("location", frame=f)
    bind(cA, 1); bind(cB, 88); bind(cC, 176); bind(cD, 219)
    # bake the spray so any frame (or frame range) renders the same droplets
    scn.frame_start, scn.frame_end = 1, n
    for o in bpy.data.objects:
        for psys in getattr(o, "particle_systems", []):
            psys.point_cache.frame_start = -28 if o.name == "RainVolume" else 1
            psys.point_cache.frame_end = n + 2
    if any(getattr(o, "particle_systems", None) for o in bpy.data.objects):
        with bpy.context.temp_override(scene=scn):
            bpy.ops.ptcache.bake_all(bake=True)
    return n


N = {"02": shot_02, "03": shot_03, "04": shot_04, "05": shot_05, "07": shot_07, "OT": shot_OT}[SHOT]()

# ---------------------------------------------------------------- render settings
r = scn.render
r.resolution_x, r.resolution_y = (3840, 2160) if FINAL else (1920, 1080)
r.resolution_percentage = int(A("--res-scale", "100" if FINAL else "50"))
scn.cycles.samples = int(A("--samples", "128" if FINAL else "20"))
scn.cycles.use_denoising = True
scn.cycles.denoiser = "OPENIMAGEDENOISE"
scn.cycles.max_bounces = 6 if FINAL else 4
scn.cycles.glossy_bounces = 4 if FINAL else 3
scn.cycles.transmission_bounces = 8 if FINAL else 6
scn.cycles.sample_clamp_indirect = 8.0
scn.cycles.caustics_reflective = False
scn.cycles.caustics_refractive = False
r.use_persistent_data = True
r.use_motion_blur = True
r.motion_blur_shutter = 0.5
scn.frame_start, scn.frame_end = 1, N
if A("--frames"):
    a, b = A("--frames").split("-")
    scn.frame_start, scn.frame_end = int(a), int(b)
scn.camera = scn.timeline_markers[0].camera if scn.timeline_markers else None

# atmospheric haze from the mist pass (replaces volumetric fog for speed; final may use --fog)
vl = scn.view_layers[0]
vl.use_pass_mist = True
scn.world.mist_settings.start = 6
scn.world.mist_settings.depth = 140
scn.world.mist_settings.falloff = "QUADRATIC"
scn.use_nodes = True
nt = scn.node_tree
for nd in list(nt.nodes):
    nt.nodes.remove(nd)
rl = nt.nodes.new("CompositorNodeRLayers")
mix = nt.nodes.new("CompositorNodeMixRGB")
mix.blend_type = "SCREEN"
haze = nt.nodes.new("CompositorNodeRGB")
haze.outputs[0].default_value = (0.030, 0.034, 0.042, 1)
mul = nt.nodes.new("CompositorNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = float(A("--haze", "0.35"))
comp = nt.nodes.new("CompositorNodeComposite")
nt.links.new(rl.outputs["Mist"], mul.inputs[0])
nt.links.new(mul.outputs[0], mix.inputs[0])
nt.links.new(rl.outputs["Image"], mix.inputs[1])
nt.links.new(haze.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], comp.inputs["Image"])

if "--gpu" in argv:   # RTX: Cycles OptiX on every available GPU
    _p = bpy.context.preferences.addons["cycles"].preferences
    _p.compute_device_type = "OPTIX"; _p.get_devices()
    for _d in _p.devices: _d.use = True
    scn.cycles.device = "GPU"
out_dir = os.path.join(ROOT, "renders", "final_4k" if FINAL else "preview", f"shot_{SHOT}")
os.makedirs(out_dir, exist_ok=True)
r.filepath = os.path.join(out_dir, "f_")
r.image_settings.file_format = "PNG"
r.image_settings.color_depth = "8"
if "--save-only" in argv or "--save-blend" in argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", f"night_run_shot_{SHOT}.blend"))
    bpy.ops.file.make_paths_relative()   # portable: textures/HDRIs resolve from the project folder on any computer
    bpy.ops.wm.save_mainfile()
if "--save-only" not in argv:
    bpy.ops.render.render(animation=True)
