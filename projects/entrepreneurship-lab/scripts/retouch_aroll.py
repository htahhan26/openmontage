"""Teeth whitening (face-tracked, teeth pixels only) + cinematic grade for the A-roll.
in : composition/public/aroll_base.mp4 (cut, ungraded)   out: composition/public/aroll.mp4
usage: python3 scripts/retouch_aroll.py            (full)
       python3 scripts/retouch_aroll.py --still 2.6 3.9 19.6   (before/after PNGs in analysis/)"""
import sys, subprocess, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

SRC, OUT, W, H = "composition/public/aroll_base.mp4", "composition/public/aroll.mp4", 1080, 1920
INNER_LIP = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]
WHITEN = dict(b_pull=0.72, a_pull=0.4, lift=11.0)   # yellow removal, pink/red removal, brightness lift
# Grade: gentle S-curve, cool shadows / neutral-warm skin, tame magenta cast, light clarity
# Grade v2: skin stays at its true hue (no warm push), contrast + depth, cool shadows only,
# tame the purple wall, then contrast-adaptive sharpening for clarity.
GRADE = ("curves=master='0/0 0.06/0.035 0.25/0.225 0.5/0.52 0.8/0.85 1/0.985',"
         "selectivecolor=reds='0 -0.02 -0.07 0':yellows='0 0 -0.1 0':magentas='0 -0.12 0 0',"
         "colorbalance=bs=0.04:rs=-0.02:rm=-0.005:bm=0.02:rh=0.0:gh=0.0:bh=0.015,"
         "eq=saturation=0.97,cas=strength=0.55,unsharp=5:5:0.35:5:5:0.0")

lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="assets/models/face_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO, num_faces=1,
    min_face_detection_confidence=0.5, min_tracking_confidence=0.5))
ema = None

def whiten(frame, ts_ms):
    global ema
    small = cv2.resize(frame, (540, 960))
    res = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), ts_ms)
    if not res.face_landmarks:
        ema = None; return frame, None
    pts = np.array([[res.face_landmarks[0][i].x * W, res.face_landmarks[0][i].y * H] for i in INNER_LIP], np.float32)
    ema = pts if ema is None or np.abs(ema - pts).max() > 40 else 0.55 * pts + 0.45 * ema   # de-jitter
    poly = ema.astype(np.int32)
    x, y, w, h = cv2.boundingRect(poly)
    if w < 12 or h < 4: return frame, poly          # mouth closed
    pad = 12; x0, y0 = max(x - pad, 0), max(y - pad, 0); x1, y1 = min(x + w + pad, W), min(y + h + pad, H)
    roi = frame[y0:y1, x0:x1]
    mask = np.zeros(roi.shape[:2], np.uint8)
    cv2.fillPoly(mask, [poly - [x0, y0]], 255)
    mask = cv2.erode(mask, np.ones((3, 3), np.uint8), 1)          # stay off the lip line
    lab = cv2.cvtColor(roi, cv2.COLOR_BGR2LAB).astype(np.float32)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    inside = mask > 0
    if inside.sum() < 30: return frame, poly
    lref = np.percentile(L[inside], 70)
    # teeth = the bright, low-chroma part of the mouth (tongue/gums/hand are darker or redder)
    chroma = np.hypot(A - 128, B - 128)
    wt = np.clip((L - (lref - 22)) / 26, 0, 1) * np.clip((54 - chroma) / 22, 0, 1) * np.clip((L - 70) / 30, 0, 1)
    wt *= cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 2.2)
    wt = cv2.GaussianBlur(wt, (0, 0), 1.2)
    lab[..., 2] = B - (B - 128) * WHITEN["b_pull"] * wt * (B > 128)
    lab[..., 1] = A - (A - 128) * WHITEN["a_pull"] * wt * (A > 128)
    lab[..., 0] = np.minimum(L + WHITEN["lift"] * wt, np.maximum(L, 238))
    frame = frame.copy()
    frame[y0:y1, x0:x1] = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    return frame, poly

def frames(ss=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", SRC] + \
          (["-frames:v", "8"] if ss is not None else []) + ["-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

def grade_png(img, path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-i", "-",
                        "-vf", GRADE, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], input=img.tobytes(), capture_output=True, check=True)
    out = np.frombuffer(p.stdout, np.uint8).reshape(H, W, 3); cv2.imwrite(path, out); return out

def main():
    global ema
    if "--still" in sys.argv:
        for k, ss in enumerate(map(float, sys.argv[sys.argv.index("--still") + 1:])):
            ema = None
            for i, fr in enumerate(frames(ss)):          # a few frames so tracking settles
                out, poly = whiten(fr, int((ss * 1000) + i * 34 + k * 100000))
            g = grade_png(out, f"analysis/after_{ss}.png"); cv2.imwrite(f"analysis/before_{ss}.png", fr)
            if poly is not None:
                x, y, w, h = cv2.boundingRect(poly); c = (x + w // 2, y + h // 2)
                crop = lambda im: cv2.resize(im[c[1] - 110:c[1] + 110, c[0] - 170:c[0] + 170], (680, 440), interpolation=cv2.INTER_CUBIC)
                cv2.imwrite(f"analysis/mouth_{ss}.png", np.hstack([crop(fr), crop(out)]))
        return

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                            "-vf", GRADE + ",format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "14", OUT], stdin=subprocess.PIPE)
    n = 0
    for i, fr in enumerate(frames()):
        out, _ = whiten(fr, int(i * 1000 / 30)); enc.stdin.write(out.tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("frames", n)

if __name__ == "__main__":
    main()
