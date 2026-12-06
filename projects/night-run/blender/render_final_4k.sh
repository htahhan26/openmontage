#!/bin/bash
# FINAL 3840x2160 render — run on an RTX machine ONLY after the preview is approved.
# Cycles GPU (OptiX), 128 samples + OIDN denoise, motion blur, mist haze. Add --fog for real volumetric fog (~2x time).
# Usage:  BLENDER=/path/to/blender  blender/render_final_4k.sh
cd "$(dirname "$0")/.."
B=${BLENDER:-blender}
mkdir -p renders/final_4k/logs
for s in 03 02 04 05 07; do
  $B -b --factory-startup -P blender/build_scene.py -P blender/shots.py -P blender/check_motion.py -- \
    --mercedes assets/models/prepared/mercedes_w203_owner.blend --kodiaq assets/models/prepared/kodiaq_mk2_white.blend \
    --no-render --no-fog --shot $s --final --gpu --look-v3.1 "$@" > renders/final_4k/logs/shot_$s.log 2>&1
  echo "SHOT $s exit $? $(date +%T)"; grep MOTIONQC renders/final_4k/logs/shot_$s.log
done
$B -b --factory-startup -P blender/title.py -- --final --gpu > renders/final_4k/logs/shot_08.log 2>&1
python3 audio/mix.py --final && python3 edit/assemble.py --final
