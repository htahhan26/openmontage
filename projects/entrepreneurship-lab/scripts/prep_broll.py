"""Trim, crop and brand-grade B-roll into composition/public/broll.
full = 1080x1920 (vertical source or 4K centre-crop, never upscaled past source detail)
band = 1280x720 kept widescreen and shown as a cinematic band (no upscale)."""
import subprocess
GRADE = "eq=contrast=1.08:brightness=-0.04:saturation=0.82,colorbalance=bs=0.06:bm=0.03:rs=-0.03"
AIGRADE = "hue=s=0,colorchannelmixer=rr=0.5:gg=0.62:bb=1.25,eq=contrast=1.12:brightness=-0.04"   # mono HUD tinted to electric blue
CLIPS = [  # name, src, start, dur, mode, crop_x (4K only), extra grade
    ("city",     "49878", 2.0, 1.6, "full", None, None),
    ("founders", "4809",  3.0, 2.6, "full", 1300, None),
    ("ecom",     "42133", 1.0, 2.6, "full", None, None),
    ("ai",       "50812", 1.0, 3.4, "full", None, AIGRADE),
    ("markets1", "47214", 1.0, 2.4, "band", None, None),
    ("markets2", "47012", 3.0, 2.2, "band", None, None),
    ("teach",    "42648", 0.5, 2.4, "full", 900, None),
    ("practice", "242",   2.0, 1.8, "full", 1250, None),
    ("world",    "40654", 3.0, 2.2, "full", None, None),
]
import sys
ONLY = sys.argv[1:]
for name, src, ss, dur, mode, cx, extra in CLIPS:
    if ONLY and name not in ONLY: continue
    g = extra or GRADE
    if mode == "full":
        crop = f"crop=1215:2160:{cx}:0," if cx is not None else ""
        vf = f"{crop}scale=1080:1920:flags=lanczos,{g},fps=30,format=yuv420p"
    else:
        vf = f"scale=1280:720:flags=lanczos,{g},fps=30,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur + 0.4), "-i", f"assets/broll/{src}.mp4",
                    "-vf", vf, "-an", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                    f"composition/public/broll/{name}.mp4"], check=True)
    print("ok", name)
