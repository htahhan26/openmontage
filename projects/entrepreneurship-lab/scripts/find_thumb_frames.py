"""Score every frame of the raw take for a thumbnail: closed relaxed mouth, natural smile, open eyes, frontal."""
import subprocess, json, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="assets/models/face_landmarker.task"), running_mode=vision.RunningMode.VIDEO,
    num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True))
W, H = 540, 960
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "source/raw.mov", "-vf", f"scale={W}:{H},fps=15", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
out, i = [], 0
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=fr), int(i * 1000 / 15))
    if r.face_blendshapes:
        bs = {c.category_name: c.score for c in r.face_blendshapes[0]}
        m = np.array(r.facial_transformation_matrixes[0])
        yaw = abs(np.degrees(np.arctan2(m[0, 2], m[2, 2]))); pitch = abs(np.degrees(np.arcsin(-m[1, 2])))
        sharp = cv2.Laplacian(cv2.cvtColor(fr[200:620, 120:420], cv2.COLOR_RGB2GRAY), cv2.CV_64F).var()
        smile = (bs["mouthSmileLeft"] + bs["mouthSmileRight"]) / 2
        bad = bs["jawOpen"] * 3 + bs["mouthFunnel"] * 2 + bs["mouthPucker"] * 2 + bs["mouthPressLeft"] + bs["mouthPressRight"] \
              + bs["mouthRollLower"] + bs["mouthRollUpper"] + (bs["eyeBlinkLeft"] + bs["eyeBlinkRight"]) * 1.5 + bs["mouthLowerDownLeft"] + bs["mouthLowerDownRight"]
        score = smile * 2.5 - bad - yaw / 25 - pitch / 30 + min(sharp, 300) / 300
        out.append(dict(t=round(i / 15, 2), score=round(score, 3), smile=round(smile, 2), jaw=round(bs["jawOpen"], 2),
                        press=round(bs["mouthPressLeft"] + bs["mouthPressRight"], 2), blink=round(bs["eyeBlinkLeft"], 2), yaw=round(yaw, 1), sharp=round(sharp)))
    i += 1
json.dump(out, open("analysis/thumb_scores.json", "w"), default=float)
best = sorted(out, key=lambda x: -x["score"])
picked = []
for x in best:
    if all(abs(x["t"] - y["t"]) > 0.8 for y in picked): picked.append(x)
    if len(picked) == 16: break
for x in picked: print(x)
