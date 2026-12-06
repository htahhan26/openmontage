#!/bin/bash
# Renders every CGI shot of the 960x540 preview in sequence, then the title. Logs to renders/preview/logs/.
cd "$(dirname "$0")/.."
B=${BLENDER:-/opt/blender/blender-4.5.17-linux-x64/blender}
mkdir -p renders/preview/logs
for s in 03 02 04 05 07; do
  $B -b --factory-startup -P blender/build_scene.py -P blender/shots.py -P blender/check_motion.py -- \
    --mercedes assets/models/prepared/mercedes_w203_owner.blend --kodiaq assets/models/prepared/kodiaq_mk2_white.blend \
    --no-render --no-fog --shot $s --save-blend "$@" > renders/preview/logs/shot_$s.log 2>&1
  grep MOTIONQC renders/preview/logs/shot_$s.log
  echo "SHOT $s exit $? $(ls renders/preview/shot_$s | wc -l) frames $(date +%T)"
done
$B -b --factory-startup -P blender/title.py -- --save-blend > renders/preview/logs/shot_08.log 2>&1
echo "SHOT 08 exit $? $(date +%T)"
echo PREVIEW_RENDER_DONE
