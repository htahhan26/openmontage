#!/usr/bin/env bash
# Final export: mux Remotion picture + mastered mix -> Reels/Ads master and a light preview.
set -euo pipefail
cd "$(dirname "$0")/.."
ffmpeg -v error -y -i renders/video_only.mp4 -i assets/audio/final_mix.wav \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -level 4.1 -pix_fmt yuv420p \
  -r 30 -g 60 -bf 2 -maxrate 14M -bufsize 20M -c:a aac -b:a 256k -ar 48000 -movflags +faststart \
  -shortest renders/EntrepreneurshipLab_Reel_FINAL_1080x1920.mp4
ffmpeg -v error -y -i renders/EntrepreneurshipLab_Reel_FINAL_1080x1920.mp4 \
  -vf scale=540:960:flags=lanczos -c:v libx264 -preset medium -crf 27 -c:a aac -b:a 128k -movflags +faststart \
  renders/EntrepreneurshipLab_Reel_PREVIEW_540x960.mp4
ls -la renders
