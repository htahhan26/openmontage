#!/usr/bin/env bash
# grab.sh — download a video (or its audio / subs / metadata) from any yt-dlp-supported URL.
# Usage: grab.sh [--audio|--subs|--info] [--max HEIGHT] [--out DIR] [--cookies FILE|--browser NAME] URL [URL...]
set -uo pipefail

MODE=video; MAX=""; OUT="${GRAB_OUT:-projects/_downloads}"; COOKIE_ARGS=(); URLS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --audio) MODE=audio ;;
    --subs)  MODE=subs ;;
    --info)  MODE=info ;;
    --max)   MAX="$2"; shift ;;
    --out)   OUT="$2"; shift ;;
    --cookies) COOKIE_ARGS=(--cookies "$2"); shift ;;
    --browser) COOKIE_ARGS=(--cookies-from-browser "$2"); shift ;;
    -h|--help) sed -n '2,3p' "$0"; exit 0 ;;
    *) URLS+=("$1") ;;
  esac
  shift
done
[[ ${#URLS[@]} -eq 0 ]] && { echo "ERROR: no URL given" >&2; exit 2; }

# Ensure yt-dlp + ffmpeg
if ! command -v yt-dlp >/dev/null 2>&1; then
  echo ">> installing yt-dlp" >&2
  python3 -m pip install -q -U yt-dlp yt-dlp-ejs >&2 || pip install -q -U yt-dlp yt-dlp-ejs >&2 || { echo "ERROR: could not install yt-dlp" >&2; exit 3; }
fi
# YouTube needs a JS runtime + challenge solver (yt-dlp-ejs). Use node if deno isn't there.
python3 -c "import yt_dlp_ejs" 2>/dev/null || python3 -m pip install -q yt-dlp-ejs >&2 || true
JS=(); ! command -v deno >/dev/null 2>&1 && command -v node >/dev/null 2>&1 && JS=(--js-runtimes node)
command -v ffmpeg >/dev/null 2>&1 || echo "WARN: ffmpeg missing — video+audio streams may not merge" >&2

mkdir -p "$OUT"
# <platform>/<title> [<id>].<ext> — id keeps names unique, title is trimmed for safe paths
TEMPLATE="$OUT/%(extractor_key)s/%(title).80B [%(id)s].%(ext)s"
COMMON=(--no-playlist --restrict-filenames --no-overwrites --retries 5 --fragment-retries 5
        --print after_move:filepath -o "$TEMPLATE" "${COOKIE_ARGS[@]}" "${JS[@]}")

case "$MODE" in
  info)  ARGS=(--dump-json --skip-download --no-playlist "${COOKIE_ARGS[@]}" "${JS[@]}") ;;
  audio) ARGS=("${COMMON[@]}" -x --audio-format mp3 --audio-quality 0 --embed-thumbnail --embed-metadata) ;;
  subs)  ARGS=(--no-playlist --skip-download --write-subs --write-auto-subs --sub-langs "ar.*,en.*" \
               --convert-subs srt -o "$TEMPLATE" "${COOKIE_ARGS[@]}" "${JS[@]}") ;;
  video)
    H=${MAX:+[height<=$MAX]}
    # Prefer H.264 + AAC in MP4 so the file drops straight into any editor / Remotion / Instagram
    ARGS=("${COMMON[@]}" -f "bv*$H+ba/b$H/b" -S "vcodec:h264,res,acodec:m4a" --merge-output-format mp4
          --write-info-json --write-thumbnail --convert-thumbnails jpg --embed-metadata) ;;
esac

rc=0
for URL in "${URLS[@]}"; do
  LOG=$(mktemp)
  if yt-dlp "${ARGS[@]}" "$URL" 2> >(tee "$LOG" >&2); then
    :
  else
    rc=1
    if grep -qiE "Unable to connect to proxy|Tunnel connection failed|Connection refused|Name or service not known|Network is unreachable" "$LOG"; then
      echo "HINT: network blocked — this environment cannot reach the site" >&2
    elif grep -qiE "HTTP Error 403" "$LOG" && [[ "$URL" == *youtu* ]]; then
      echo "HINT: YouTube blocks cloud/datacenter IPs — run on the user's own machine, or use --browser chrome / --cookies" >&2
    elif grep -qiE "log ?in|sign in|cookies|private|not a bot|age.restricted|age.gated|confirm your age" "$LOG"; then
      echo "HINT: needs auth — rerun with --browser chrome (local machine) or --cookies cookies.txt" >&2
    elif grep -qiE "Unsupported URL|Unable to extract|HTTP Error 403|nsig|signature" "$LOG"; then
      # Extractor broke? sites change often — update once and retry
      echo ">> updating yt-dlp and retrying" >&2
      python3 -m pip install -q -U yt-dlp yt-dlp-ejs >&2 && yt-dlp "${ARGS[@]}" "$URL" && rc=0
    fi
  fi
  rm -f "$LOG"
done
exit $rc
