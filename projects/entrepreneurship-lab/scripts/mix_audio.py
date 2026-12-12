"""Voice + music (sidechain-ducked under the voice) + SFX -> mastered stereo at -14 LUFS / -1.5 dBTP."""
import json, subprocess, re
sd = json.load(open("artifacts/sound_design.json")); edl = json.load(open("artifacts/edl.json"))
TOTAL = edl["speech_duration"] + edl["end_card_seconds"]
inputs = ["-i", "assets/audio/voice_clean.wav", "-ss", str(sd["music"]["offset"]), "-i", sd["music"]["file"]]
fc = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=0:%.3f,volume=-3dB,asplit=2[v][vkey]" % TOTAL,
      "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:%.3f,volume=-9dB,afade=t=in:d=0.4,afade=t=out:st=%.3f:d=1.6[m0]" % (TOTAL, TOTAL - 1.6),
      "[m0][vkey]sidechaincompress=threshold=0.03:ratio=7:attack=25:release=380:makeup=1[m]"]
labels = []
for i, (name, at, db) in enumerate(sd["sfx"]):
    inputs += ["-i", f"assets/sfx/{name}.mp3"]
    k = i + 2
    fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={db}dB,adelay={int(at*1000)}:all=1[s{i}]")
    labels.append(f"[s{i}]")
fc.append(f"[v][m]{''.join(labels)}amix=inputs={2+len(labels)}:normalize=0:duration=first,atrim=0:{TOTAL:.3f}[mix]")
base = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex"]
# pass 1: measure
r = subprocess.run(["ffmpeg", "-v", "info", "-y", *inputs, "-filter_complex"] + [";".join(fc + ["[mix]loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json[o]"]), "-map", "[o]", "-f", "null", "-"],
                   capture_output=True, text=True, check=True)
m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr).group(0))
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(base + [";".join(fc + [f"[mix]{ln},aresample=48000[o]"]), "-map", "[o]", "-c:a", "pcm_s16le", "assets/audio/final_mix.wav"], check=True)
print("mixed", m["input_i"], "->", "-14 LUFS")
