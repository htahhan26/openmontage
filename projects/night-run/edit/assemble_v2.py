"""NIGHT RUN v2 — real footage first, CGI only for the overtake.
python3 edit/assemble_v2.py [--final] [R1 OT R2 T]  ->  renders/preview_v2/NIGHT_RUN_preview_v2_960x540.mp4

Chronological story, one overtake only:
  R1  real  f0-73     source 0.00-3.04 s   night drive; the white Kodiaq is ahead in the right lane
      -> push into the left door mirror (the only part of the real clip that is re-framed)
  OT  CGI   f73-320   shot_OT 1-247        Mercedes approaches, side by side, eases ahead, Kodiaq left behind
      -> the CGI camera settles into the same door mirror (Kodiaq's lights now behind)
  R2  real  f320-698  source 4.65-20.40 s  back in the real cabin, pulling back out of the mirror;
                                           the real clip's own overtake (3.3-4.4 s) is never shown
  T   title f698-783  shot_08 (v2)         NIGHT RUN on the same musical hit as v1 (song 145.52 s)
Every cut is the nearest 24 fps frame to a beat of "WRONG" (excerpt starts 116.425 s, max error 20 ms).
Real footage is untouched: no grade, no rain, no speed change - only scaled to the frame, with a digital
push on the mirror at the two transitions. Rain overlay and grade-matching are applied to the CGI only.
"""
import os, sys, subprocess, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

FINAL = "--final" in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = (3840, 2160) if FINAL else (960, 540)
SRC = os.path.join(ROOT, "renders", "final_4k" if FINAL else "preview_v2")
CGI = os.environ.get("NR_CGI_DIR") or os.path.join(ROOT, "renders", "final_4k" if FINAL else "preview")   # shot_OT renders
TMP = os.environ.get("NR_TMP") or os.path.join(SRC, "_seg"); os.makedirs(TMP, exist_ok=True)
POV = os.path.join(ROOT, "assets", "video", "pov_night_drive_landscape_1280x720.mp4")
MIX = os.path.join(SRC, "night_run_mix_v2.wav")
FPS = 24
HN = 8      # real<->CGI dissolve length (frames)
R1_IN, R2_IN = 0.0, 4.65
MIRROR_R1, MIRROR_R2 = (0.117, 0.667), (0.117, 0.700)   # left door mirror in the real frame (normalised)
ZM = 3.0    # how far the real camera pushes into the mirror
RAIN2D = "--rain2d" in sys.argv   # v2 uses real 3D drizzle rendered in Blender; the 2D overlay is only a fallback

EDIT = [  # name, kind, source, in, frames
    ("R1", "pov", POV, R1_IN, 73),
    ("OT", "cgi", "shot_OT", 1, 247),
    ("R2", "pov", POV, R2_IN, 378),
    ("T", "title", "shot_08", 1, 85),
]

ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "12" if FINAL else "16", "-pix_fmt", "yuv420p"]
# CGI only: sit the render inside the phone footage's look (lower contrast, warmer sodium cast, fine grain)
CGI_MATCH = ("eq=gamma=0.96:contrast=0.97:saturation=0.90,"
             "colorbalance=rs=0.015:gs=0.005:bs=-0.02:rm=0.01:bm=-0.015,"
             "noise=alls=4:allf=t")


def zoom(z, px, py):
    """zoompan, one output frame per input frame, keeping the point (px, py) as central as the frame allows."""
    x = f"max(0,min(iw-iw/zoom,{px}*iw-iw/zoom/2))"
    y = f"max(0,min(ih-ih/zoom,{py}*ih-ih/zoom/2))"
    return f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}"


def ease_in_end(n, k, zmax):     # 1 -> zmax over the last k of n frames, accelerating
    return f"if(gte(on,{n - k}),1+{zmax - 1}*pow((on-{n - k}+1)/{k},3),1)"


def ease_out_start(k, z0):       # z0 -> 1 over the first k frames, smooth start and finish (matches CGI shot D)
    return f"if(lt(on,{k}),1+{z0 - 1}*(1-(3*pow(on/{k},2)-2*pow(on/{k},3))),1)"


MOVES = {
    "R1": (ease_in_end(73, 16, ZM),) + MIRROR_R1,
    "R2": (ease_out_start(26, ZM),) + MIRROR_R2,
}
# handles laid over the neighbouring shot with a fading alpha: (onto, at_frame, src_time, frames, zoom, point, fade)
HANDLES = [
    ("OT", 0, R1_IN + 73 / FPS, HN, f"{ZM}+0.04*on", MIRROR_R1, "out"),               # real push continues, dissolves out
    ("OT", 247 - HN, R2_IN - HN / FPS, HN, f"{ZM}", MIRROR_R2, "in"),                 # real mirror dissolves in (held)
    ("T", 0, R2_IN + 378 / FPS, 5, "1", (0.5, 0.5), "out"),                           # short soft cut into the title
]


def rain_layer():
    """Light rain: sparse, fine, low-contrast streaks, one direction (no storm)."""
    d = os.path.join(TMP, f"rain_light_{W}")
    if os.path.exists(os.path.join(d, "r_047.png")):
        return d
    os.makedirs(d, exist_ok=True)
    rng = np.random.default_rng(11)
    drops = [(rng.random(), rng.random(), L, a, spd)
             for n, L, a, spd in ((70, 0.035, 38, 1.0), (28, 0.06, 52, 1.5), (6, 0.10, 60, 2.2)) for _ in range(n)]
    for f in range(48):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        for x0, y0, L, a, spd in drops:
            y = ((y0 + f / 48 * spd * 2) % 1.2 - 0.1) * H
            x = (x0 + f / 48 * spd * 0.18) % 1.0 * W
            l = L * H
            dr.line([(x, y), (x + 0.16 * l, y + l)], fill=(200, 210, 225, a), width=max(1, W // 960))
        im.filter(ImageFilter.GaussianBlur(0.7 * W / 960)).save(os.path.join(d, f"r_{f:03d}.png"))
    return d


def pov_in(t, n):
    return ["-ss", f"{max(0.0, t):.4f}", "-t", f"{n / FPS + 0.2:.4f}", "-i", POV]


def handle_chain(name, j0, ins, fc, last):
    j = j0
    for k, (onto, at, pt, hn, z, (px, py), fade) in enumerate(HANDLES):
        if onto != name:
            continue
        ins += pov_in(pt, hn)
        st = at / FPS
        fc += (f";[{j}:v]fps={FPS},scale=1920:1080:flags=lanczos,{zoom(z, px, py)},trim=end_frame={hn},"
               f"setpts=PTS-STARTPTS+{st}/TB,format=yuva420p,"
               f"fade=t={fade}:st={st}:d={hn / FPS}:alpha=1[h{k}];[{last}][h{k}]overlay=eof_action=pass[v{k + 1}]")
        last = f"v{k + 1}"
        j += 1
    return ins, fc, last


def seg(i, name, kind, src, tin, n):
    out = os.path.join(TMP, f"{i:02d}_{name}.mp4")
    if kind == "pov":
        z, px, py = MOVES[name]
        cmd = ["ffmpeg", "-y", "-v", "error"] + pov_in(tin, n) + [
            "-vf", f"fps={FPS},scale=1920:1080:flags=lanczos,{zoom(z, px, py)}", "-an"]
    else:
        base = CGI if kind == "cgi" else SRC
        pat = os.path.join(base, src, "f_%04d.png")
        have = len(glob.glob(os.path.join(base, src, "f_*.png")))
        if have < n:
            print(f"  ! {name}: {have}/{n} frames rendered - holding the last frame")
        ins = ["-framerate", str(FPS), "-start_number", str(tin), "-i", pat]
        if kind == "cgi" and RAIN2D:
            ins += ["-stream_loop", "-1", "-framerate", str(FPS), "-i", os.path.join(rain_layer(), "r_%03d.png")]
            fc = (f"[0:v]tpad=stop_mode=clone:stop={n},scale={W}:{H}:flags=lanczos,{CGI_MATCH}[b];"
                  f"[1:v]format=rgba,colorchannelmixer=aa=0.45[r];[b][r]overlay=shortest=0:format=auto[v0]")
            j0 = 2
        elif kind == "cgi":
            fc = f"[0:v]tpad=stop_mode=clone:stop={n},scale={W}:{H}:flags=lanczos,{CGI_MATCH}[v0]"
            j0 = 1
        else:   # title: holds its last frame, fades out over the last 1.2 s
            fc = f"[0:v]scale={W}:{H},tpad=stop_mode=clone:stop={n},fade=t=out:st={n / FPS - 1.2}:d=1.2[v0]"
            j0 = 1
        ins, fc, last = handle_chain(name, j0, ins, fc, "v0")
        cmd = ["ffmpeg", "-y", "-v", "error"] + ins + ["-filter_complex", fc, "-map", f"[{last}]"]
    cmd += ["-frames:v", str(n)] + ENC + ["-r", str(FPS), out]
    subprocess.run(cmd, check=True)
    return out


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    segs = [seg(i, *e) if (not only or e[0] in only) else os.path.join(TMP, f"{i:02d}_{e[0]}.mp4")
            for i, e in enumerate(EDIT)]
    lst = os.path.join(TMP, "list.txt")
    open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
    out = os.path.join(SRC, "NIGHT_RUN_v2_master_3840x2160.mp4" if FINAL else "NIGHT_RUN_preview_v2_960x540.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", MIX,
                    "-map", "0:v", "-map", "1:a"] + ENC +
                   ["-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("->", out)


if __name__ == "__main__":
    main()
