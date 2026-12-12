"""Cut the talking-head A-roll and a cleaned voice track from the EDL.
Usage: python3 scripts/build_aroll.py   (run from the project folder)"""
import json, subprocess
edl = json.load(open("artifacts/edl.json"))
segs = edl["segments"]
parts, labels = [], []
for i, s in enumerate(segs):
    a, b = s["src_in"], s["src_out"]
    d = b - a
    parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,fps=30[v{i}]")
    # 12 ms micro-fades on every join kill clicks without eating consonants
    parts.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,"
                 f"afade=t=in:d=0.012,afade=t=out:st={d-0.012:.3f}:d=0.012[a{i}]")
    labels.append(f"[v{i}][a{i}]")
n = len(segs)
parts.append("".join(labels) + f"concat=n={n}:v=1:a=1[vc][ac]")
# Subtle grade: a touch of contrast, slightly cooler blacks, skin untouched in mids
parts.append("[vc]eq=contrast=1.06:brightness=-0.012:saturation=0.97,"
             "colorbalance=bs=0.035:bm=0.0:rs=-0.01,format=yuv420p[vout]")
# Voice chain: rumble cut, gentle FFT denoise, presence lift, de-ess, leveling compressor
parts.append("[ac]highpass=f=75,afftdn=nf=-30:nr=8,equalizer=f=180:t=q:w=1:g=-1.5,"
             "equalizer=f=3200:t=q:w=1.2:g=2,deesser=i=0.25,"
             "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3[aout]")
fc = ";".join(parts)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", edl["source"], "-filter_complex", fc,
                "-map", "[vout]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "14",
                "-pix_fmt", "yuv420p", "-r", "30", "composition/public/aroll.mp4",
                "-map", "[aout]", "-c:a", "pcm_s16le", "-ar", "48000", "assets/audio/voice_clean.wav"], check=True)
t = 0.0
for s in segs:
    s["out_in"] = round(t, 3); t += s["src_out"] - s["src_in"]; s["out_out"] = round(t, 3)
edl["speech_duration"] = round(t, 3)
json.dump(edl, open("artifacts/edl.json", "w"), indent=1)
print("speech duration", t)
