# NIGHT RUN — Visual Asset Report (pre-render QC)

Status date: 2026-12-06 · Pipeline: OpenMontage `cinematic` → `3d_world_rendering` (Blender 4.5.17 LTS, Cycles CPU)

---

## 1. Mercedes reference analysis (owner's photographs)

References are organized by viewing angle in `assets/mercedes_references/`:

| # | File | Angle | Light | Key information |
|---|------|-------|-------|-----------------|
| 01 | `front/01_front_night_fog_headlights_on.jpg` | Dead front, low | Night, fog, headlights on (glow added in post) | Grille, lip, stance, hood star, mirror indicator |
| 02 | `front/02_front_day_street_plate.jpg` | Front, eye level | Overcast day | **True paint colour**, headlight lens condition, plate |
| 03 | `front_three_quarter/03_front34_rightside_night_graffiti_wall.jpg` | Front-3/4, right flank | Night, hard key | Paint wear on hood and roof, wheel design, side glass |
| 04 | `front_three_quarter/04_front34_rightside_day_carwash.jpg` | Front-3/4, right flank | Day | Colour, wheels, lip, body lines |
| 05 | `front_three_quarter/05_front34_rightside_night_blue_flare.jpg` | Front-3/4, right flank | Night, blue flare (post) | Wheels, mirror LED indicator, rear-door/C-pillar line |
| 06 | `side_three_quarter/06_side_rightside_parking_garage.jpg` | Right profile, slight front | Fluorescent garage | Side profile, window proportions, ride height |
| 07 | `interior/07_interior_steering_wheel_cluster.jpg` | Driver POV | Daylight | Wheel, cluster, head unit, ambient strip |
| 08 | `video/08_pov_night_drive_interior.mp4` | Driver POV, 20.6 s, 720×1280, 30 fps | Night city | Blue ambient LEDs, starburst on lamps. **Recorded rotated 90°: fix before editing** |

**Confirmed from the photos**

- **Body:** W203 4-door saloon (not estate or Sportcoupé). Front bumper, mirrors and headlamps fit the **2004–2007 facelift**, which matches the owner's model year of 2006.
- **Paint:** very dark **blue metallic**, not black. It reads navy in daylight (02, 04) and purple-black at night (03, 05). The most likely factory colour is **359 Tansanitblau metallic**, but that's an assumption the paint code would confirm (on the B-pillar sticker). CGI value: linear base ≈ (0.006, 0.010, 0.032), metallic 0.55, full clearcoat.
- **Paint condition:** the clearcoat has faded on the hood and roof (03 shows chalky patches), there are scuffs on the front bumper corners (06), and minor waviness. *Decision:* reproduce it subtly with a low-strength roughness/desaturation mask on the hood and roof. That keeps it authentic without reading as damage on camera.
- **Grille:** slatted Classic/Elegance-type grille with a **hood-mounted standing star**, all **painted gloss black**, surround included. *Modification.*
- **Front lip:** **aftermarket black lip spoiler** under the bumper, visible in 01–06. *Modification.*
- **Headlights:** factory halogen twin-oval ("peanut") units. **The lenses are yellowed and hazy** (02, 03, 04). The bright glow in 01 is a photo edit. For CGI, use a slightly frosted lens (roughness ≈ 0.15, faint warm tint) and warm halogen output (≈3200 K).
- **Fog lamps:** factory round fog lamps are present. They look dull and unlit.
- **Wheels:** **aftermarket gloss-black multi-spoke alloys** (split 5-spoke look), about 17" with lower-profile tyres. *Modification.* Exact design and offset aren't certain.
- **Mirrors:** facelift mirror caps with **integrated LED indicator strip** (05, 06).
- **Glass:** light tint on the side glass. Silver sunshade in the windshield in 01 (not reproduced).
- **Plate:** yellow plate at the front. *Privacy decision:* CGI uses a **blank or stylised plate** unless you ask for the real one.
- **Interior (07, 08):** stock 4-spoke multifunction wheel with an **aftermarket carbon-look cover with blue sections**, aftermarket laurel-wreath badge on the airbag, aftermarket Android head unit, and **blue ambient LED strips** along the dash and doors. Instrument cluster is stock. Worth recreating only if we do CGI interior shots. The real POV footage already covers it.

**Not visible in any photo, so factory spec is assumed**

- **Rear end and tail lamps:** no rear photo. Using factory facelift W203 saloon tail lamps. *A single rear-3/4 photo would remove this assumption.*
- **Left (driver) flank:** not photographed. Assumed symmetric with no extra damage.
- **Ride height:** the car looks stock or very slightly lowered. Using stock height.
- **Exact wheel model:** reproduced as the closest black multi-spoke. A straight-on wheel photo would let us match it.

**Factory data used (verify before final)**

- W203 saloon: length 4,526 mm · width 1,728 mm · height ≈1,426 mm · wheelbase 2,715 mm.
- 2006 "C220" = C 220 CDI (OM646 2.1 L diesel).

---

## 2. Selected Mercedes 3D model

Searched Sketchfab (downloadable models only), CGTrader, TurboSquid, RenderHub, 3dcadbrowser, free3d and 3D Warehouse.

| Candidate | Source | Licence | Verdict |
|-----------|--------|---------|---------|
| **"Mercedes-Benz W203 2000-2007"** by Merc_TV (uid `e5e0bac7…`) · 168k verts · 91 materials · 19 textures | Sketchfab | CC BY 4.0 | **PRIMARY.** The most complete material breakdown, which suits recolouring and modifying it to match your car |
| "Mercedes Benz C Class W203 2007" by Merc_TV (uid `84d44702…`) · 94k verts · 28 materials · facelift | Sketchfab | CC BY 4.0 | **FALLBACK** if the primary turns out to be pre-facelift |
| "Mercedes-Benz C-class W203 sedan" (niev, `ff9ba755…`) and "2000 Mercedes C-class W203" (Res1n, `6cf3d620…`) | Sketchfab | labelled CC BY | **REJECTED.** The preview shows a "HUMSTER3D" plate, so this is a commercial Hum3D model re-uploaded under a CC licence. The licence chain is broken |
| RenderHub "Mercedes-Benz C-Class W203 2006" (arkviz), CGTrader W203 estate, 3dcadbrowser 2005 saloon | Paid marketplaces | Royalty-free (paid) | Fallback if the free models fail QC. Arkviz is the closest exact match (2006 saloon) |

*Provenance caveat:* Merc_TV publishes many W203 variants under CC BY. I found no evidence they're rips, but it can't be fully verified. The CC BY credit line is in §5. For paid or commercial campaigns, the paid arkviz model is the zero-risk option.

**Customisations planned on the selected model:** your paint, black grille and surround, add a lip spoiler if the model lacks one, black multi-spoke wheels, aged headlamp lenses, mirror LED strip, light side-glass tint, blank plate, subtle hood and roof clearcoat fade.

---

## 3. Selected Škoda Kodiaq 3D model and generation

**Generations reviewed**

- **Mk1 (NS7), 2016–2021**, plus the **Mk1 facelift, 2021–2024**: thinner LED headlamps and a taller grille in the facelift. Length 4,697 mm.
- **Mk2 (PS), 2024–present**: "Modern Solid" design, split-look headlamps, wide upright grille, slimmer C-shaped tail lamps. Length 4,758 mm.

**Models found**

| Candidate | Gen | Licence | Verdict |
|-----------|-----|---------|---------|
| **"Škoda Kodiaq (2024)"** by geyges (uid `f1406fdb…`) · 473k verts · 72 PBR materials · interior · door animations | **Mk2** | Sketchfab **Free Standard** (commercial use OK, no redistribution) | **SELECTED** |
| "2022 Skoda Kodiaq TSI 330" by ddiaz-design (`ad0fb4ed…`) | Mk1 facelift (China-spec) | CC BY-**NC**-SA | Rejected: non-commercial, and your content is monetised |
| Same model re-uploaded by tangwang920 (`552f7426…`) | Mk1 facelift | labelled CC BY | Rejected: re-upload of the NC-SA model under a looser licence, so the licence is invalid |
| "Kodiaq 2017 by Modding Guruji" (`466446db…`) | Mk1 | labelled CC BY | Rejected: game-mod origin, so provenance can't be verified |
| CGTrader / RenderHub / TurboSquid Kodiaq 2016–2024 | Mk1 / Mk1 FL / Mk2 | Paid royalty-free | Paid fallback if you confirm a Mk1 |

**Why Mk2:** it's the only option that is both high quality (PBR, interior, about 470k verts) and *cleanly licensed for commercial use*. Your Kodiaq's exact year isn't confirmed, so I'm not claiming a year. **If your Kodiaq is a Mk1 (2016–2024), the front lights and grille will look visibly different in close shots.** At night in fog, mostly the light signature shows, so for distant pursuit shots Mk2 is acceptable. For close-ups of the Kodiaq, buy a Mk1 facelift model from the paid options. Paint is set to **Moon White metallic**.

---

## 4. Missing or uncertain details

1. **Download blocker:** Sketchfab's download API returns *"Invalid API token"* (HTTP 401) with the credential saved on this environment. The models are selected but not downloaded yet.
2. Rear lamp design and rear bumper (no rear photo), so factory facelift spec is assumed.
3. Exact wheel model and size.
4. Paint code: 359 Tansanitblau is inferred, not confirmed.
5. Kodiaq generation (see §3).
6. Whether the Merc_TV model is facelift or pre-facelift. I'll check this the moment it's downloaded and switch to `84d44702` if it's pre-facelift.

---

## 5. Licensing

| Asset | Source | Licence | Obligation |
|-------|--------|---------|------------|
| HDRIs `street_lamp`, `kloppenheim_07`, `modern_buildings_night` (4K) | Poly Haven | **CC0** | None |
| PBR `asphalt_01`, `road_damaged` (2K) | Poly Haven | **CC0** | None |
| Mercedes W203 (Merc_TV, Sketchfab) | Sketchfab | **CC BY 4.0** | Credit, e.g.: *"Mercedes-Benz W203 2000-2007" by Merc_TV (sketchfab.com), CC BY 4.0, modified.* Put it in the caption or description |
| Škoda Kodiaq 2024 (geyges) | Sketchfab | **Free Standard** | No credit needed. Don't redistribute the raw model |
| Blender 4.5.17 LTS | blender.org | GPL (tool) | None for renders |
| Your photographs and POV video | Owner | Yours | Kept local and **not committed** to the public GitHub repo (plate and location privacy) |
| "WRONG" — Chris Grey (lyric video) | Copyrighted | Not cleared | Mood reference only. Add the track inside Instagram's music library when posting rather than burning it into the master. That is what keeps the Reel from being muted or blocked |

Trademarks: Mercedes-Benz and Škoda badges appear as part of real vehicles you own or photographed. That's fine for personal and creator content. Don't imply brand sponsorship.

---

## 6. Rendering requirements

- **Engine:** Cycles (path-traced). It's needed for wet-road reflections, volumetric fog and headlight beams. Eevee isn't available headless here (no GPU/EGL).
- **Hardware here:** 4 CPU cores, no GPU. Measured: about 2 min for one 270×480 frame at 32 samples with volumetrics.
- **Proof-of-concept stills:** 1080×1920 (9:16), 128–256 samples + OpenImageDenoise. About 20–40 min per frame on this machine.
- **Final animation:** 1080×1920, 24/30 fps, Cycles GPU with **≥8 GB VRAM (RTX 3070 or better)**. Each 5-second shot is 120–150 frames at roughly 20–60 s per frame on a GPU, about 1–2 hours per shot. CPU-only is not viable for finals.
- **Colour pipeline:** AgX, Medium-High Contrast. Grade in comp to match the iPhone night footage (lifted blacks, cool highlights, starburst glare on point lights to match the lens diffraction in clip 08).
- **Disk:** about 1 GB of source assets. About 25 MB per frame for EXR multilayer finals.

---

## 7. UPDATE — post-download inspection (2026-12-06)

Token fixed; all three models downloaded to `assets/models/raw/` and inspected in Blender (clay renders).

| Model | Result |
|-------|--------|
| Merc_TV W203 `e5e0bac7` | **FAILED QC.** No wheels, no working textures (all white), 356 loose parts. Material names (`etk800`, `bastion_*`, `w203yar_*`) prove it is a **BeamNG.drive mod export**. The CC BY label is not valid, so it can't be used commercially. |
| Merc_TV W203 2007 `84d44702` | **FAILED QC.** No wheels, untextured. Material names (`midsize`, `Mat_emperor`) point to a **GTA mod rip**. Same licence problem. |
| geyges Kodiaq 2024 `f1406fdb` | **PASSED visual QC.** Configurator-grade body, lights, wheels, interior and PBR. *Provenance caveat:* material names carry VW Group PR codes (e.g. `YDD 8A4`, `K31`), which suggests the data came from an official configurator. Fine for testing; there is moderate risk for paid campaigns. |

**Conclusion:** there is no legitimately licensed, production-quality free W203. A paid model is needed. Options:
1. **Hum3D "Mercedes-Benz C-class W203 sedan"** (the model whose rip we rejected). Commercial royalty-free, car-commercial quality. **Recommended.**
2. **3dcadbrowser C-class Sedan 2005**: royalty-free, native .blend, 640k polys, no UVs. Paint is procedural, so that's OK. Price shown after login.
3. **RenderHub arkviz W203 2006**: $59, 26k polys. The licence is *editorial-use restricted*, so it's not ideal for monetised content.
