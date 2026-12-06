# NIGHT RUN — project archive

A 42-second 16:9 short film. The owner's real 2006 Mercedes-Benz C220 W203 squeezes past a white Škoda Kodiaq on a wet night street, cut to "WRONG" by Chris Grey.
Real POV footage is used for shots 01 and 06, CGI (Blender / Cycles) for 02–05 and 07, and a chrome title for 08.

> **Private project.** This archive contains the owner's photos and video (licence plate, location), and a song licensed for private listening only. Do not upload or share it publicly. See `LICENSES.md`.

## What you need
| Tool | Version | Used for |
|------|---------|----------|
| Blender | **4.5 LTS** (tested 4.5.17) | all `.blend` files, every render |
| Python 3 | 3.9+ with `numpy` and `pillow` (`pip install numpy pillow`) | `edit/assemble.py` (rain layer) |
| FFmpeg | 5+ (on PATH) | audio mix, editing, encoding |
| GPU (final) | NVIDIA RTX with OptiX | 4K render |

## Open the project
Unzip anywhere, keeping the folder structure. Every `.blend` uses **relative paths**, so textures and HDRIs resolve from this folder on any computer.

| File | What it is |
|------|------------|
| `blender/night_run_shot_02.blend` … `_07.blend` | Complete animated scene for each CGI shot: street, lights, both cars, camera(s), render settings. Press **F12** for a frame, or **Ctrl+F12** for the whole shot. |
| `blender/night_run_shot_03.blend` | The near-miss. Three cameras switch on timeline markers: A 1–116, C 117–174, B 175–233. |
| `blender/night_run_title.blend` | Shot 08, the chrome "NIGHT RUN" title. |
| `blender/night_run_env.blend` | The static street environment with both cars, no animation. |
| `assets/models/prepared/*.blend` | The two prepared cars, on their own: `mercedes_w203_owner.blend` and `kodiaq_mk2_white.blend`. |

## Render again
Run all commands from this folder (the one containing this README).

**Preview (960×540, CPU, about 3 h on 4 cores)**
```
BLENDER=/path/to/blender blender/render_preview.sh
python3 audio/mix.py
python3 edit/assemble.py        # -> renders/preview/NIGHT_RUN_preview_960x540.mp4
```

**Final 4K (3840×2160, RTX)**
```
BLENDER=/path/to/blender blender/render_final_4k.sh
```
- This renders every shot on the GPU (OptiX, 128 samples, denoised, motion blur), then the title, then the mix and edit.
- Output: `renders/final_4k/NIGHT_RUN_master_3840x2160.mp4`.
- Estimated time:

  | GPU | Time per frame | Whole film (about 780 frames) |
  |-----|----------------|-------------------------------|
  | RTX 4090 | ~20–30 s | **~5–6 h** |
  | RTX 4070 / 3080 | ~50–70 s | **~11–14 h** |

- Add `--fog` for true volumetric fog. It roughly doubles the time.

**One shot or a frame range:** add the arguments to the script, e.g. `blender/render_preview.sh --frames 100-120`.
You can also open the shot's `.blend` and render from the Blender UI.

## How the film is built
1. `blender/prepare_mercedes.py` and `blender/prepare_kodiaq.py` turn the downloaded GLB models into the owner-accurate cars. Customisations are listed in the script headers and in `docs/ASSET_REPORT.md`.
2. `blender/build_scene.py` builds the wet street, kerbs, lamps, buildings and car lights.
3. `blender/shots.py` animates each shot.
   - Speed profiles are integrated into position.
   - Heading follows the path; pitch and roll follow acceleration.
   - The wheels roll at v/r, and the front wheels steer with the path's yaw rate.
4. `blender/check_motion.py` is a QC pass that runs with every render. It checks:
   - that the cars never touch: minimum 18 cm mirror to mirror in shot 03;
   - the gap to the kerb;
   - that every wheel rolls without slipping.

   Results go to `docs/qc/motion_XX.json`.
5. `audio/mix.py` builds the soundtrack.
   - The song excerpt is 1:46.742–2:28, untouched apart from one fixed gain (−3.3 dB) so the effects don't clip.
   - The CC0 effects play underneath and duck to the song.
6. `edit/assemble.py` builds the picture.
   - Every cut sits on a downbeat (`artifacts/wrong_beats.json`, within half a frame).
   - Real↔CGI transitions: mirror push, rear-window push, windscreen push.
   - Rain layer, night grade, grain.

Full shot and beat table: `artifacts/edit_plan.md`. Folder map: `docs/PROJECT_STRUCTURE.md`.

## Integrity
- `MANIFEST.sha256` lists every file in the archive. Check it with: `sha256sum -c MANIFEST.sha256`
- `docs/qc/archive_verification.txt` records the dependency check. Every `.blend` was opened from a fresh unzip in a different folder, with 0 missing files.
