"""NIGHT RUN — assemble the film: real POV (01, 06) + CGI shots (02-05, 07) + title (08), rain overlay, grade, mix.
python3 edit/assemble.py [--final]   ->  renders/preview/NIGHT_RUN_preview_960x540.mp4  (or the 4K master)

Every cut sits on a frame that is the nearest 24 fps frame to a downbeat of "WRONG" (artifacts/wrong_beats.json,
excerpt starts 106.742 s). Real<->CGI transitions are motivated camera moves, centred on the beat:
  01 -> 02  push into the real side mirror, dissolve into the CGI mirror (same screen position)
  05 -> 06  push into the Mercedes' rear window, dissolve into the real cabin (06 pulls back out)
  06 -> 07  push through the real windscreen, dissolve into the CGI hood view (07 settles back)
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
HN = 8   # transition length in frames (1/3 s)

# name, kind, source, in (s for POV / first frame for renders), frames
EDIT = [
    ("01", "pov", POV, 8.5, 174),       # f 0    – 174   0.000 – 7.250
    ("02", "cgi", "shot_02", 1, 117),   # f 174  – 291   7.250 – 12.125
    ("03", "cgi", "shot_03", 1, 233),   # f 291  – 524   12.125 – 21.833 (inner cuts f407, f465)
    ("04", "cgi", "shot_04", 1, 116),   # f 524  – 640
    ("05", "cgi", "shot_05", 1, 116),   # f 640  – 756
    ("06", "pov", POV, 2.4, 59),        # f 756  – 815   the real squeeze
    ("07", "cgi", "shot_07", 1, 116),   # f 815  – 931
    ("08", "title", "shot_08", 1, 85),  # f 931  – 1016  title on the downbeat at 38.79 s
]
POV_TIME = {e[0]: e[3] for e in EDIT if e[1] == "pov"}

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "12" if FINAL else "16", "-pix_fmt", "yuv420p"]
GRADE = ("eq=contrast=1.06:saturation=0.95:gamma=0.97,"
         "colorbalance=rs=-0.02:bs=0.03:rm=-0.01:bm=0.02:rh=0.01:bh=-0.01,"
         "vignette=angle=PI/4.2,noise=alls=5:allf=t")
# CGI is cleaner and a touch brighter than the phone footage: pull it down to sit with the real shots
CGI_MATCH = "eq=gamma=0.94:contrast=1.04:saturation=0.92,"


def zoom(z, cx, cy):
    """zoompan with one output frame per input frame; z is an expression in `on` (frame index)."""
    return f"zoompan=z='{z}':x='(iw-iw/zoom)*{cx}':y='(ih-ih/zoom)*{cy}':d=1:s={W}x{H}:fps={FPS}"


def ease_end(n, k, zmax):     # 1 -> zmax over the last k of n frames (ease-in: accelerating push)
    return f"if(gte(on,{n - k}),1+{zmax - 1}*pow((on-{n - k}+1)/{k},2),1)"


def ease_start(k, z0):        # z0 -> 1 over the first k frames (ease-out: settling)
    return f"if(lt(on,{k}),1+{z0 - 1}*pow(1-on/{k},2),1)"


# per-shot camera moves for the transitions
MOVES = {
    "01": ease_end(174, 12, 1.9) + "|0.10|0.72",     # into the side mirror
    "02": ease_start(HN, 1.15) + "|0.05|0.60",
    "05": ease_end(116, 12, 1.7) + "|0.45|0.36",     # into the rear window
    "06": ease_start(10, 1.25) + "|0.5|0.45",
    "07": ease_start(12, 1.18) + "|0.5|0.45",
}
# handles: extra real frames laid over the neighbouring CGI shot with a fading alpha
HANDLES = [  # (onto, at_frame, pov_time, zoom expr, cx, cy, fade)
    ("02", 0, 8.5 + 174 / FPS, f"1.9+0.12*on", 0.10, 0.72, "out"),
    ("05", 116 - HN, 2.4 - HN / FPS, f"1.25+0.06*({HN}-on)/{HN}", 0.5, 0.45, "in"),
    ("07", 0, 2.4 + 59 / FPS, f"1.0+0.05*on", 0.5, 0.42, "out"),
]
# 06 also pushes forward at its tail (into the windscreen) so the handle continues the move
MOVES["06"] = (f"if(lt(on,10),1+0.25*pow(1-on/10,2),if(gte(on,51),1+0.0062*pow(on-50,2),1))") + "|0.5|0.42"


def rain_layer():
    d = os.path.join(TMP, f"rain_{W}")
    if os.path.exists(os.path.join(d, "r_047.png")):
        return d
    os.makedirs(d, exist_ok=True)
    rng = np.random.default_rng(7)
    drops = []
    for n, L, a, wdt, spd in ((260, 0.05, 70, 1, 0.9), (120, 0.09, 110, 1, 1.4), (35, 0.16, 140, 2, 2.2)):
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


def pov_input(t, n):
    return ["-ss", f"{t:.4f}", "-t", f"{n / FPS + 0.2:.4f}", "-i", POV]


def seg(i, name, kind, src, tin, n):
    out = os.path.join(TMP, f"{i:02d}_{name}.mp4")
    mv = MOVES.get(name)
    zf = (zoom(*mv.split("|")) + ",") if mv else f"scale={W}:{H}:flags=lanczos,"
    if kind == "pov":
        cmd = ["ffmpeg", "-y", "-v", "error"] + pov_input(tin, n) + [
            "-vf", f"fps={FPS},scale=1920:1080:flags=lanczos,{zf}{GRADE}", "-an"]
    elif kind == "title":
        pat = os.path.join(SRC, src, "f_%04d.png")
        cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-start_number", str(tin), "-i", pat,
               "-vf", f"scale={W}:{H},tpad=stop_mode=clone:stop={n},fade=t=out:st={n / FPS - 1.2}:d=1.2"]
    else:
        pat = os.path.join(SRC, src, "f_%04d.png")
        have = len(glob.glob(os.path.join(SRC, src, "f_*.png")))
        if have < n:
            print(f"  ! {name}: {have}/{n} frames rendered — holding the last frame")
        ins = ["-framerate", str(FPS), "-start_number", str(tin), "-i", pat,
               "-stream_loop", "-1", "-framerate", str(FPS), "-i", os.path.join(rain_layer(), "r_%03d.png")]
        fc = (f"[0:v]tpad=stop_mode=clone:stop={n},scale=1920:1080,{zf}{CGI_MATCH}{GRADE}[b];"
              f"[1:v]format=rgba,colorchannelmixer=aa=0.55[r];[b][r]overlay=shortest=0:format=auto[v0]")
        last = "v0"
        for k, (onto, at, pt, z, cx, cy, fade) in enumerate(HANDLES):
            if onto != name:
                continue
            ins += pov_input(pt, HN)
            j = 2 + sum(1 for h in HANDLES[:k] if h[0] == name)
            st = at / FPS
            fc += (f";[{j}:v]fps={FPS},scale=1920:1080,{zoom(z, cx, cy)},{GRADE},trim=end_frame={HN},"
                   f"setpts=PTS-STARTPTS+{st}/TB,format=yuva420p,"
                   f"fade=t={fade}:st={st}:d={HN / FPS}:alpha=1[h{k}];[{last}][h{k}]overlay=eof_action=pass[v{k + 1}]")
            last = f"v{k + 1}"
        cmd = ["ffmpeg", "-y", "-v", "error"] + ins + ["-filter_complex", fc, "-map", f"[{last}]"]
    cmd += ["-frames:v", str(n)] + ENC + ["-r", str(FPS), out]
    subprocess.run(cmd, check=True)
    return out


def main():
    only = [a for a in sys.argv[1:] if a.isdigit()]
    segs = [seg(i, *e) if (not only or e[0] in only) else os.path.join(TMP, f"{i:02d}_{e[0]}.mp4")
            for i, e in enumerate(EDIT)]
    lst = os.path.join(TMP, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(SRC, "NIGHT_RUN_master_3840x2160.mp4" if FINAL else "NIGHT_RUN_preview_960x540.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", MIX,
                    "-vf", "fade=t=in:d=0.4", "-map", "0:v", "-map", "1:a"] + ENC +
                   ["-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("->", out)


if __name__ == "__main__":
    main()
