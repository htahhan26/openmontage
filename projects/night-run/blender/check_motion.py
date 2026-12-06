"""NIGHT RUN — physical QC of an animated shot. Run after build_scene.py + shots.py (use --save-only):

blender -b --factory-startup -P build_scene.py -P shots.py -P check_motion.py -- ... --shot 03 --save-only

Per frame it measures:
  * car-to-car clearance: real vertices of both bodies (mirrors included), projected to the road plane
  * Mercedes-to-kerb clearance (kerb face at x = -4.5)
  * tyre slip: a point on the contact patch, followed rigidly with the wheel from frame f to f+1, should not
    move (rolling without slipping). Reported as slip / distance travelled; 0 = perfect, 2 = spinning backwards.
Writes docs/qc/motion_<shot>.json and prints a summary line starting with MOTIONQC.
"""
import bpy, json, os, sys
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SHOT = argv[argv.index("--shot") + 1] if "--shot" in argv else "03"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
scn = bpy.context.scene
KERB_X = -4.5


def meshes_under(root):
    out, stack = [], list(root.children)
    while stack:
        o = stack.pop()
        stack += list(o.children)
        if o.type == "MESH" and not o.hide_render and len(o.data.vertices) and not o.particle_systems:   # skip rain/spray emitters
            out.append(o)
    return out


def local_verts(objs, step):
    data = []
    for o in objs:
        n = len(o.data.vertices)
        co = np.empty(n * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[::step]
        data.append((o, np.c_[co, np.ones(len(co), np.float32)]))
    return data


def world_xy(data):
    pts = []
    for o, h in data:
        m = np.array(o.matrix_world, np.float32)
        pts.append((h @ m.T)[:, :3])
    return np.concatenate(pts)


merc = bpy.data.objects["Mercedes_W203_C220_Owner"]
kod = bpy.data.objects["Skoda_Kodiaq_Mk2"]
M = local_verts(meshes_under(merc), 4)
K = local_verts(meshes_under(kod), 4)

wheels = [o for o in bpy.data.objects if o.name.startswith(("Wheel_", "KWheel_"))]
scn.frame_set(1)
radius = {w.name: float(w.matrix_world.translation.z) for w in wheels}   # hub height = rolling radius
worst_gap, worst_kerb, slips, rows = 9.0, 9.0, {w.name: [] for w in wheels}, []
for f in range(scn.frame_start, scn.frame_end + 1):
    scn.frame_set(f)
    pm, pk = world_xy(M), world_xy(K)
    # clearance: Mercedes is on the kerb side (smaller x); compare per 5 cm slice along the road
    lo, hi = max(pm[:, 1].min(), pk[:, 1].min()), min(pm[:, 1].max(), pk[:, 1].max())
    gap = None
    if hi > lo:
        bins = np.arange(lo, hi + 0.05, 0.05)
        im, ik = np.digitize(pm[:, 1], bins), np.digitize(pk[:, 1], bins)
        g = []
        for b in range(1, len(bins)):
            a, c = pm[im == b, 0], pk[ik == b, 0]
            if len(a) and len(c):
                # signed gap: positive when the Kodiaq is entirely to the right of the Mercedes in this slice
                g.append(c.min() - a.max())
        if g:
            gap = float(min(g))
            worst_gap = min(worst_gap, gap)
    kerb = float(pm[:, 0].min() - KERB_X)
    worst_kerb = min(worst_kerb, kerb)
    # rolling check
    mats = {w.name: w.matrix_world.copy() for w in wheels}
    scn.frame_set(f, subframe=0.05)   # instantaneous check: contact patch velocity / hub velocity
    for w in wheels:
        m0, m1 = mats[w.name], w.matrix_world
        c0 = m0.translation
        p = Vector((c0.x, c0.y, c0.z - radius[w.name]))
        lp = m0.inverted() @ p
        travel = (m1.translation - c0).length
        if travel > 1e-3:
            slips[w.name].append(((m1 @ lp) - p).length / travel)
    rows.append({"frame": f, "car_gap_m": gap, "kerb_gap_m": round(kerb, 3)})

summary = {
    "shot": SHOT,
    "min_car_to_car_gap_m": round(worst_gap, 3) if worst_gap < 9 else None,
    "min_mercedes_to_kerb_gap_m": round(worst_kerb, 3),
    "wheel_radius_m": {k: round(v, 3) for k, v in radius.items()},
    "slip_ratio_mean": {k: round(float(np.mean(v)), 3) for k, v in slips.items() if v},
    "verdict_no_contact": worst_gap > 0.0 and worst_kerb > 0.0,
}
os.makedirs(os.path.join(ROOT, "docs", "qc"), exist_ok=True)
json.dump({"summary": summary, "frames": rows}, open(os.path.join(ROOT, "docs", "qc", f"motion_{SHOT}.json"), "w"), indent=1)
print("MOTIONQC", json.dumps(summary))
