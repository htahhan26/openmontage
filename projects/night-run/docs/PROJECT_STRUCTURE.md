# NIGHT RUN — project structure

Everything for the film lives under `projects/night-run/`. Scripts and docs are versioned in git
(branch `claude/fervent-shannon-c7eey8`). Large or private files (models, HDRIs, the song, the owner's
photos/video, renders) are **not** in git. They are delivered as a downloadable archive (`NIGHT_RUN_project.zip`).

```
projects/night-run/
├── artifacts/                 edit_plan.md (shot/beat table) · wrong_beats.json (beat grid of the song)
├── assets/
│   ├── models/raw/            original downloads (GLB), untouched
│   ├── models/user/           models supplied by the owner
│   ├── models/prepared/       mercedes_w203_owner.blend (current) · mercedes_w203_owner_v1.blend (before QC fixes)
│   │                          kodiaq_mk2_white.blend
│   ├── hdri/                  Poly Haven CC0 night HDRIs
│   ├── textures/              Poly Haven CC0 asphalt
│   ├── sfx/                   Freesound CC0 effects + SFX_LICENSES.json
│   ├── music/                 wrong_chris_grey.wav — owner's file, PRIVATE USE ONLY, never commit/publish
│   └── video/                 owner's POV clip, rotated to landscape (private)
├── blender/
│   ├── prepare_mercedes.py    GLB -> owner-accurate W203 (paint, black grille, satin-black twin-5 wheels, aged lenses, lip)
│   ├── prepare_kodiaq.py      GLB -> Moon White Kodiaq Mk2, wheel rig, doors shut
│   ├── build_scene.py         wet street, kerbs, lamps, buildings, lights on both cars
│   ├── shots.py               animation + cameras for shots 02/03/04/05/07 (physics-based car motion)
│   ├── check_motion.py        QC: car-to-car and kerb clearance, rolling-without-slip per wheel
│   ├── title.py               shot 08 chrome title
│   ├── night_run_shot_XX.blend  saved, fully animated scene per shot (open in Blender 4.5)
│   ├── render_preview.sh      960x540 preview render (CPU)
│   └── render_final_4k.sh     3840x2160 final render (RTX / OptiX) — run only after approval
├── audio/mix.py               song (untouched, one fixed gain) + SFX bus, beat-locked
├── edit/assemble.py           POV + CGI + title, transitions, rain, grade, mux
├── docs/                      ASSET_REPORT.md · PROJECT_STRUCTURE.md · qc/motion_XX.json
└── renders/
    ├── lookdev/               early look-development stills
    ├── qc/                    model sheets, compare_real_vs_cgi.jpg, look_v1/v3/v3.1 comparisons, transitions/ (cut contact sheets)
    ├── final/                 full-res test stills (1920x1080)
    ├── preview/shot_XX/       preview frames (PNG), night_run_mix.wav, NIGHT_RUN_preview_960x540.mp4
    └── final_4k/              (empty until the approved 4K render)
```

## Rebuild from scratch
1. `blender -b -P blender/prepare_mercedes.py -- --in assets/models/user/w203_user_sketchfab.glb --out assets/models/prepared/mercedes_w203_owner.blend`
2. `blender -b -P blender/prepare_kodiaq.py -- ...` (see script header)
3. `blender/render_preview.sh` → `python3 audio/mix.py` → `python3 edit/assemble.py`
4. Final: `BLENDER=/path/to/blender blender/render_final_4k.sh`
