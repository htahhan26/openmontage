---
name: grab-video
description: |
  Auto-download any video the user links to — Instagram Reels/posts, TikTok, YouTube/Shorts, X/Twitter,
  Facebook, Vimeo, Snapchat, Threads, Reddit, Twitch clips and 1000+ other sites — as an edit-ready MP4.
  Use AUTOMATICALLY whenever the user's message contains a video/social-media URL, even with no instruction
  ("حمّل", "نزّل", "جيبلي هالفيديو", "download this", or just a bare link). Also handles audio-only (MP3),
  subtitles (SRT) and metadata.
---

# grab-video

One job: user pastes a link → the video lands on disk, ready to use. No questions first.

## Workflow

1. **Extract every URL** from the message. Bare link with no instruction = download the video.
2. **Pick the mode from the user's words** (default `video`):
   | User says | Flag |
   |---|---|
   | (nothing), "حمّل / نزّل / download" | *(none)* — best-quality MP4 |
   | "صوت / audio / mp3 / الموسيقى" | `--audio` |
   | "ترجمة / subtitles / captions / النص" | `--subs` |
   | "معلومات / info / كم مدته" | `--info` |
   | "720 / خفيف / small" | `--max 720` |
3. **Run** from the repo root (path relative to this skill):
   ```bash
   bash .agents/skills/grab-video/scripts/grab.sh [flags] "URL" ["URL2" ...]
   ```
   Several links → one call. The script installs yt-dlp if missing and self-updates it once if a site's extractor broke.
4. **Report back briefly**: file path (the script prints it), platform, title, duration, resolution, size.
   Get size/resolution with `ffprobe -v error -show_entries format=duration,size:stream=width,height -of default=nw=1 "FILE"`.
   Send the file to the user if the session supports it.

## Output

- Saved to `projects/_downloads/<Platform>/<title> [<id>].mp4` (gitignored — never commit downloads).
  Override with `--out DIR` or env `GRAB_OUT`.
- Video is H.264 + AAC MP4 → drops straight into Remotion, ffmpeg, CapCut, Premiere, or back onto Instagram.
- Alongside: `.info.json` (caption, uploader, views, date) and `.jpg` thumbnail.
- Playlists are NOT expanded (`--no-playlist`); if the user wants the whole playlist, call yt-dlp directly with `--yes-playlist`.

## When it fails — read the HINT line

| Symptom | Fix |
|---|---|
| `HINT: needs auth` (Instagram stories/private, age-gated YouTube, "confirm you're not a bot") | Local machine: `--browser chrome` (or `safari`, `firefox`, `edge`). Elsewhere: ask the user for a Netscape `cookies.txt` and use `--cookies FILE`. Never ask them to paste passwords. |
| `HINT: network blocked` / proxy 403 | The environment can't reach that site (common in Claude Code cloud sessions). Say so plainly; suggest running locally or allowing network access. Don't retry in a loop. |
| YouTube `HTTP Error 403` (`HINT: YouTube blocks cloud…`) | YouTube blocks datacenter IPs (Claude Code cloud sessions). Works on the user's own machine; or pass cookies. The script already handles YouTube's JS challenge (installs `yt-dlp-ejs`, uses node). |
| Vimeo "only works when logged-in" from a server | Same datacenter restriction — cookies or local machine. |
| `Unsupported URL` after the auto-update | Site not supported by yt-dlp; say so. |
| Instagram returns only an image | The post is a photo/carousel without video. |

## After downloading (OpenMontage routing)

- "make something like this / بدي متله" → this is a **reference** video: follow `skills/meta/video-reference-analyst.md` with the downloaded file.
- "cut it / edit it / clips from it" → **source footage**: use the matching footage-led pipeline (e.g. `clip-factory`).
- Just "download" → stop after reporting the file.

## Rules

- Only download content the user has the right to use; for reposting someone else's video, remind them once (briefly) about credit/permission — don't lecture.
- Don't commit downloaded media. Don't download whole channels/playlists unless explicitly asked.
- For advanced yt-dlp flags (format selection, sections, rate limits) see the `video-download` skill.
