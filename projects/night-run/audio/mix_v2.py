"""NIGHT RUN v2 — audio mix for the restructured edit (real footage first, one CGI overtake).
python3 audio/mix_v2.py [--final]  ->  renders/preview_v2/night_run_mix_v2.wav  (48 kHz stereo)

The song "WRONG" plays untouched as the main soundtrack: one continuous excerpt 116.425 -> 149.05 s
(starts on a phrase downbeat; the title lands on the same musical hit as v1, 145.52 s), one fixed gain,
a 2.2 s tail fade at the very end, nothing else. SFX are quiet, realistic and ducked under the music:
the owner's real cabin sound under the real footage, a soft diesel cruise and dry tyre roar and one
restrained pass-by during the CGI overtake. No rain, no horns, booms, whooshes or revving.
Timeline (edit/assemble_v2.py): real 0-3.042 | CGI 3.042-13.333 | real 13.333-29.083 | title -> 32.625
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "assets", *p)
SONG_IN = 116.425
TOTAL = 783 / 24
POV = A("video", "pov_night_drive_landscape_1280x720.mp4")
CUT1, CUT2, TITLE = 73 / 24, 320 / 24, 698 / 24
POV01_IN, POV02_IN = 0.0, 4.65          # same in-points as the picture (assemble_v2.py)
MASTER = 0.68

# (source, source_in, timeline_at, duration, gain, extra filter)
EV = [
    # NO rain anywhere (owner decision): dry night road
    # the owner's real cabin / engine sound under the real footage (crossfades into the CGI)
    (POV, POV01_IN, 0.0, CUT1 + 0.30, 0.55, "highpass=f=60"),
    (POV, POV02_IN - 0.30, CUT2 - 0.30, TITLE - CUT2 + 0.30 + 0.8, 0.55, "highpass=f=60"),
    # CGI overtake (exterior, dry asphalt): soft diesel cruise + tyre roar, one restrained pass-by whose
    # loudest point lands where the noses are level (CGI t ~6.05 s)
    (A("sfx", "diesel_car_332642.ogg"), 2.0, CUT1 - 0.2, CUT2 - CUT1 + 0.4, 0.22, "lowpass=f=3500"),
    (A("sfx", "passby_exterior_522222.ogg"), 0.0, CUT1, CUT2 - CUT1, 0.10, "lowpass=f=2200"),
    (A("sfx", "passby_one_465397.ogg"), 0.0, CUT1 + 6.05 - 5.2, 9.3, 0.30, "lowpass=f=7000"),
]


def build(out):
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(SONG_IN), "-t", str(TOTAL), "-i", A("music", "wrong_chris_grey.wav")]
    for src, sin, at, dur, g, fx in EV:
        cmd += ["-ss", str(sin), "-t", str(dur), "-i", src]
    fc = [f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,afade=t=out:st={TOTAL - 2.2}:d=2.2[song]"]
    labels = []
    for i, (src, sin, at, dur, g, fx) in enumerate(EV, 1):
        f = f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
        if fx:
            f += fx + ","
        fade = min(0.35, dur / 4)
        f += f"afade=t=in:d={fade},afade=t=out:st={dur - fade}:d={fade},volume={g},adelay={int(at * 1000)}:all=1[s{i}]"
        fc.append(f)
        labels.append(f"[s{i}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
              f"apad=whole_dur={TOTAL},atrim=0:{TOTAL},volume=2.6[sfx]")
    fc.append("[song]asplit[s1][s2]")
    fc.append("[sfx][s2]sidechaincompress=threshold=0.10:ratio=2.5:attack=20:release=300[sfxd]")
    fc.append(f"[s1]volume={0 if os.environ.get('SFX_ONLY') else 1}[s1m]")
    fc.append(f"[s1m][sfxd]amix=inputs=2:normalize=0,volume={MASTER}[out]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "48000", "-t", str(TOTAL)] + \
           (["-c:a", "pcm_f32le"] if out.endswith(".f32.wav") else []) + [out]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else \
        os.path.join(ROOT, "renders", "final_4k" if "--final" in sys.argv else "preview_v2", "night_run_mix_v2.wav")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    build(out)
    print("mix ->", out)
