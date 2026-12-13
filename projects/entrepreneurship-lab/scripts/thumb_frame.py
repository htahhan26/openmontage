"""Grab a raw-source frame for the cover and give it the reel's exact look (teeth whitening + grade).
usage: python3 scripts/thumb_frame.py 46.53 32.4 55.73"""
import sys, subprocess, numpy as np, cv2
sys.path.insert(0, "scripts")
import retouch_aroll as R
clock = 0   # the tracker needs ever-increasing timestamps
for t in sys.argv[1:]:
    R.ema = None
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(float(t) - 0.2), "-i", "source/raw.mov", "-frames:v", "7",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, R.H, R.W, 3)
    for i, fr in enumerate(frames):            # let the face tracker settle on the frames before
        clock += 34; out, _ = R.whiten(fr, clock)
    clock += 5000
    R.grade_png(out, f"composition/public/thumb_raw_{t}.png")
    print("ok", t)
