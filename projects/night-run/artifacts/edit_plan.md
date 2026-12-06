# NIGHT RUN — Edit plan (16:9, 1920×1080, 24 fps)

**Soundtrack:** "WRONG" by Chris Grey, the owner's file, for private personal use only. The song is untouched: one continuous excerpt with no tempo change and no re-edit.
- Excerpt: **1:46.74 → 2:27.96** of the track (41.2 s = 17 bars). The start and end are snapped to downbeats.
- 99.4 BPM · beat 0.604 s · bar 2.415 s. The beat grid is in `wrong_beats.json`.
- Lyric anchors (from the lyric video): "There's no miracle" 1:48 · **chorus drop "Oh it hurts until it don't" ≈ 2:00** · "Oh it's wrong but I keep running back to you" ≈ 2:21–2:27.

| # | Shot | Edit time | Song time | Bars | Source | Sync |
|---|------|-----------|-----------|------|--------|------|
| 01 | Interior Drive | 0.000 – 7.250 | 1:46.7 – 1:54.0 | 3 | **Real POV clip** (rotated to landscape, graded) | Opens on the pre-chorus |
| 02 | Transition Out | 7.250 – 12.125 | 1:54.0 – 1:58.9 | 2 | CGI: mirror/door close-up, wet road streaking | Whoosh into the drop |
| 03 | Side by Side → **Near-miss** | 12.125 – 21.833 (inner cuts 16.958, 19.375) | 1:58.9 – 2:08.5 | 4 | CGI: A *The Squeeze* → C *Overhead* → B *Through the Gap*, cut on beats | **Lands on the chorus drop.** Horn plus pass-by whoosh at the closest point |
| 04 | Overtake | 21.833 – 26.667 | 2:08.5 – 2:13.4 | 2 | CGI: the Mercedes pulls ahead | Engine swell |
| 05 | Rear Tracking | 26.667 – 31.500 | 2:13.4 – 2:18.2 | 2 | CGI: tail lights, Kodiaq behind | |
| 06 | Return to Reality | 31.500 – 33.958 | 2:18.2 – 2:20.6 | 1 | **Real POV clip** | Cut on the downbeat |
| 07 | Final Drive | 33.958 – 38.792 | 2:20.6 – 2:25.4 | 2 | CGI hood POV with the star (or the real clip) | "Oh it's wrong but I keep running back to you" |
| 08 | Title "NIGHT RUN" | 38.792 – 42.333 (tail fade) | 2:25.4 – 2:28 | 1 | Chrome title, red line, impact hit | Impact on the downbeat |

## Beat lock (QC pass)
Every cut is on the 24 fps frame nearest to a measured downbeat (`wrong_beats.json`), with a maximum error of 21 ms (half a frame). The first draft drifted up to 73 ms late. Real↔CGI transitions are 8-frame motivated pushes (mirror, rear window, windscreen); see `edit/assemble.py`.

## Sound design (under the song, ducked about −14 dB below the music bus)

- **Rain bed:** city rain with distant cars throughout. Wet-road hiss is louder on the CGI exterior shots. Rain on the roof is filtered for the interior shots.
- **Real POV audio:** about −18 dB under the song in shots 01 and 06 (authentic cabin sound). *Note:* it may contain music from the car stereo; check this.
- **Engine:** interior drive and acceleration layers for 01, 04 and 06. Exterior pass-bys for 03, 04 and 05.
- **Near-miss beat (03):** Kodiaq horn, a close pass-by whoosh panned R→L, and a 150 ms dip on the song before the drop hits.
- **Transitions:** whooshes on 01→02, 02→03 and 06→07. A cinematic boom on the title.

## Licences

- Song: owner's file, private use only, **not cleared for publishing.**
- SFX: Freesound CC0. The list with IDs is in `assets/sfx/SFX_LICENSES.json`.
