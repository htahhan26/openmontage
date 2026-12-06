"""Open a .blend and report every external file it needs. With --fix: make paths relative and save.
blender -b FILE.blend -P verify_blend.py -- [--fix]      prints one line: BLENDCHECK {json}
"""
import bpy, json, os, sys
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if "--fix" in argv:
    bpy.ops.file.make_paths_relative()
ext, missing = [], []
for coll in (bpy.data.images, bpy.data.sounds, bpy.data.movieclips, bpy.data.fonts, bpy.data.libraries):
    for d in coll:
        fp = getattr(d, "filepath", "")
        if not fp or getattr(d, "packed_file", None) or fp == "<builtin>" or getattr(d, "source", "") in ("GENERATED", "VIEWER"):
            continue
        ab = os.path.normpath(bpy.path.abspath(fp))
        ext.append(fp)
        if not os.path.exists(ab):
            missing.append(fp)
absolute = [f for f in ext if not f.startswith("//")]
if "--fix" in argv:
    bpy.ops.wm.save_mainfile()
print("BLENDCHECK", json.dumps({"file": os.path.basename(bpy.data.filepath), "external": len(ext),
      "absolute_paths": absolute, "missing": missing, "objects": len(bpy.data.objects)}))
