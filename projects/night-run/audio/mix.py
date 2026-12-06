"""NIGHT RUN — audio mix. The song plays intact as the music bus; SFX sit underneath it.
python3 audio/mix.py  ->  renders/preview/night_run_mix.wav  (48 kHz stereo)
Timeline follows artifacts/edit_plan.md. The song excerpt is 106.742 -> 147.958 s (17 bars) plus a 1 s tail fade.
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "assets", *p)
SONG_IN, LEN = 106.742, 41.216
TOTAL = 1016 / 24          # picture length (edit/assemble.py): song + tail fade under the title
POV = A("video", "pov_night_drive_landscape_1280x720.mp4")
POV01_IN, POV06_IN = 8.5, 2.4
MASTER = 0.68   # one fixed gain for the whole mix (song stays bit-identical up to this scale; no limiter/compressor on it)          # same in-points as the picture edit (assemble.py)

# (source, source_in, timeline_at, duration, gain, extra filter)
EV = [
    # ambience: city rain bed for the whole film, quieter under the cabin shots
    (A("sfx", "rain_city_night_205956.ogg"), 20.0, 0.0, TOTAL, 0.30,
     "volume='if(between(t,0,7.25)+between(t,31.5,33.96),0.45,1)':eval=frame"),
    (A("sfx", "rain_city_heavy_826025.ogg"), 30.0, 7.0, 24.6, 0.22, "highpass=f=300"),
    (A("sfx", "rain_car_roof_40700.ogg"), 10.0, 0.0, 7.6, 0.35, "lowpass=f=2200"),
    (A("sfx", "rain_car_roof_40700.ogg"), 40.0, 31.3, 2.8, 0.35, "lowpass=f=2200"),
    # real cabin sound from the owner's clip (01 and 06)
    (POV, POV01_IN, 0.0, 7.25, 0.55, "highpass=f=60"),
    (POV, POV06_IN, 31.5, 2.458, 0.55, "highpass=f=60"),
    # 02 mirror shot: diesel C220 CDI at cruise plus tyre hiss on wet asphalt
    (A("sfx", "diesel_car_332642.ogg"), 2.0, 7.25, 4.875, 0.40, "lowpass=f=5000"),
    (A("sfx", "passby_wet_462862.ogg"), 0.0, 8.2, 5.7, 0.30, ""),
    # 03 near-miss: Mercedes closes in, Kodiaq horn at the squeeze, close pass-by, second pass on cam B
    (A("sfx", "interior_accel_152661.ogg"), 6.0, 12.125, 5.0, 0.30, "lowpass=f=4000"),
    (A("sfx", "passby_one_465397.ogg"), 0.0, 18.125 - 5.30, 9.0, 0.75, ""),
    (A("sfx", "horn_434878.ogg"), 0.0, 16.6, 0.87, 0.85, "aecho=0.6:0.5:60:0.25"),
    (A("sfx", "horn_434878.ogg"), 0.0, 17.1, 0.87, 0.75, "aecho=0.6:0.5:60:0.25"),
    (A("sfx", "passby_wet_462862.ogg"), 0.0, 19.75 - 2.54, 5.7, 0.45, ""),
    # 04 overtake: the diesel pulls hard
    (A("sfx", "interior_accel_152661.ogg"), 12.0, 21.833, 4.83, 0.45, "lowpass=f=6000"),
    (A("sfx", "passby_exterior_522222.ogg"), 2.0, 23.05, 3.6, 0.30, ""),
    # 05 rear tracking: exterior engine, Kodiaq following
    (A("sfx", "passby_exterior_522222.ogg"), 4.0, 26.667, 4.83, 0.45, ""),
    (A("sfx", "diesel_car_332642.ogg"), 8.0, 26.667, 4.83, 0.25, ""),
    # 07 hood POV: steady cruise from inside
    (A("sfx", "interior_drive_237374.ogg"), 20.0, 33.958, 4.83, 0.45, ""),
    # transitions (whoosh peaks land on the cuts)
    (A("sfx", "whoosh_169867.ogg"), 0.0, 7.25 - 1.10, 2.32, 0.50, ""),
    (A("sfx", "whoosh_epic_475889.ogg"), 0.0, 12.125 - 0.56, 3.5, 0.45, ""),
    (A("sfx", "whoosh_169867.ogg"), 0.0, 31.5 - 1.10, 2.32, 0.45, ""),
    (A("sfx", "whoosh_169867.ogg"), 0.0, 33.958 - 1.10, 2.32, 0.40, ""),
    # title hit
    (A("sfx", "boom_559529.ogg"), 0.0, 38.792 - 0.05, 4.0, 0.60, ""),
    (A("sfx", "impact_177242.ogg"), 2.6, 38.792 - 0.61, 3.5, 0.40, ""),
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
        fade = min(0.25, dur / 4)
        f += f"afade=t=in:d={fade},afade=t=out:st={dur - fade}:d={fade},volume={g},adelay={int(at * 1000)}:all=1[s{i}]"
        fc.append(f)
        labels.append(f"[s{i}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,"
              f"apad=whole_dur={TOTAL},atrim=0:{TOTAL},volume=2.6[sfx]")
    # duck the SFX gently under the song so the music stays in front
    fc.append("[song]asplit[s1][s2]")
    fc.append("[sfx][s2]sidechaincompress=threshold=0.12:ratio=2:attack=20:release=300[sfxd]")
    fc.append(f"[s1]volume={0 if os.environ.get('SFX_ONLY') else 1}[s1m]")   # QC switch: drop the song from the sum, keep it as the duck key
    fc.append(f"[s1m][sfxd]amix=inputs=2:normalize=0,volume={MASTER}[out]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "48000", "-t", str(TOTAL)] + (["-c:a", "pcm_f32le"] if out.endswith(".f32.wav") else []) + [out]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    out = os.path.join(ROOT, "renders", "final_4k" if "--final" in sys.argv else "preview", "night_run_mix.wav")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    build(out)
    print("mix ->", out)
