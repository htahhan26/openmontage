"""NIGHT RUN — assemble the film: real POV (01, 06) + CGI shots (02-05, 07) + title (08), rain overlay, grade, mix.
python3 edit/assemble.py [--final]   ->  renders/preview/NIGHT_RUN_preview_960x540.mp4  (or the 4K master)
"""
import os, sys, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FINAL = "--final" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = (3840, 2160) if FINAL else (960, 540)
SRC = os.path.join(ROOT, "renders", "final_4k" if FINAL else "preview")
TMP = os.path.join(SRC, "_seg"); os.makedirs(TMP, exist_ok=True)
POV = os.path.join(ROOT, "assets", "video", "pov_night_drive_landscape_1280x720.mp4")
MIX = os.path.join(SRC, "night_run_mix.wav")
FPS = 24

# (name, kind, source, in, frames)  —  frame counts match edit_plan.md @24 fps
EDIT = [
    ("01", "pov", POV, 8.5, 174),     # 0.00 - 7.25
    ("02", "cgi", "shot_02", 1, 117),  # 7.25 - 12.12
    ("03", "cgi", "shot_03", 1, 232),  # 12.12 - 21.78
    ("04", "cgi", "shot_04", 1, 116),  # 21.78 - 26.61
    ("05", "cgi", "shot_05", 1, 116),  # 26.61 - 31.44
    ("06", "pov", POV, 2.4, 58),       # 31.44 - 33.85  the real squeeze
    ("07", "cgi", "shot_07", 1, 116),  # 33.85 - 38.68
    ("08", "title", "shot_08", 1, 85), # 38.68 - 42.22
]

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16" if not FINAL else "12", "-pix_fmt", "yuv420p"]
# shared look: cool night grade, gentle S-curve, vignette, fine grain (matches the phone footage's noise)
GRADE = ("eq=contrast=1.06:saturation=0.95:gamma=0.97,"
         "colorbalance=rs=-0.02:bs=0.03:rm=-0.01:bm=0.02:rh=0.01:bh=-0.01,"
         "vignette=angle=PI/4.2,noise=alls=5:allf=t")


def rain_layer():
    """48-frame looping rain streak plate (RGBA PNGs), slanted, with depth layers and motion blur."""
    d = os.path.join(TMP, f"rain_{W}")
    if os.path.exists(os.path.join(d, "r_047.png")):
        return d
    os.makedirs(d, exist_ok=True)
    rng = np.random.default_rng(7)
    drops = []
    for layer, (n, L, a, wdt, spd) in enumerate(((260, 0.05, 70, 1, 0.9), (120, 0.09, 110, 1, 1.4), (35, 0.16, 140, 2, 2.2))):
        for _ in range(n):
            drops.append((rng.random(), rng.random(), L, a, wdt, spd))
    for f in range(48):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        for x0, y0, L, a, wdt, spd in drops:
            y = ((y0 + f / 48 * spd * 2) % 1.2 - 0.1) * H
            x = (x0 + f / 48 * spd * 0.25) % 1.0 * W
            l = L * H
            dr.line([(x, y), (x + 0.22 * l, y + l)], fill=(205, 215, 230, a), width=max(1, wdt * W // 960))
        im.filter(ImageFilter.GaussianBlur(0.6 * W / 960)).save(os.path.join(d, f"r_{f:03d}.png"))
    return d


def seg(i, name, kind, src, tin, n):
    out = os.path.join(TMP, f"{i:02d}_{name}.mp4")
    dur = n / FPS
    if kind == "pov":
        vf = f"fps={FPS},scale={W}:{H}:flags=lanczos,{GRADE}"
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(tin), "-t", f"{dur:.4f}", "-i", POV, "-vf", vf, "-an", "-frames:v", str(n)]
    else:
        pat = os.path.join(SRC, src, "f_%04d.png")
        have = len(glob.glob(os.path.join(SRC, src, "f_*.png")))
        if have < n:
            print(f"  ! {name}: {have}/{n} frames rendered — holding the last frame")
        if kind == "title":
            vf = f"scale={W}:{H},tpad=stop_mode=clone:stop={n},fade=t=out:st={dur - 1.2}:d=1.2"
            cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(tin), "-i", pat, "-vf", vf]
        else:
            rain = rain_layer()
            fc = (f"[0:v]scale={W}:{H},tpad=stop_mode=clone:stop={n},{GRADE}[b];"
                  f"[1:v]format=rgba,colorchannelmixer=aa=0.55[r];[b][r]overlay=shortest=0:format=auto[v]")
            cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(tin), "-i", pat,
                   "-stream_loop", "-1", "-framerate", str(FPS), "-i", os.path.join(rain, "r_%03d.png"),
                   "-filter_complex", fc, "-map", "[v]"]
        cmd += ["-frames:v", str(n)]
    subprocess.run(cmd + ENC + ["-r", str(FPS), out], check=True)
    return out


def main():
    segs = [seg(i, *e) for i, e in enumerate(EDIT)]
    lst = os.path.join(TMP, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(SRC, "NIGHT_RUN_master_3840x2160.mp4" if FINAL else "NIGHT_RUN_preview_960x540.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", MIX,
                    "-vf", "fade=t=in:d=0.4", "-map", "0:v", "-map", "1:a"] + ENC +
                   ["-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("->", out)


if __name__ == "__main__":
    main()
