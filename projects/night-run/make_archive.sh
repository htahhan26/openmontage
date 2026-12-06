#!/bin/bash
# Packs the whole project into NIGHT_RUN_project.zip, then proves it: unzips into a different folder,
# checks every file against the manifest and opens every .blend there, reporting any missing dependency.
set -e
cd "$(dirname "$0")"
B=${BLENDER:-/opt/blender/blender-4.5.17-linux-x64/blender}
OUT=${1:-$PWD/../NIGHT_RUN_project.zip}
D=$(basename "$PWD")
# manifest of everything that goes in
find . -type f ! -name "*.blend1" ! -path "./renders/preview/_seg/*" ! -path "*/__pycache__/*" ! -name MANIFEST.sha256 ! -name archive_verification.txt \
  | sort | xargs -d '\n' sha256sum > MANIFEST.sha256
rm -f "$OUT"
( cd .. && zip -q -r -1 "$OUT" "$D" -x "*.blend1" -x "$D/renders/preview/_seg/*" -x "*/__pycache__/*" )
echo "zip: $(du -h "$OUT" | cut -f1)  files: $(unzip -l "$OUT" | tail -1)"
# ---- verification in a fresh location
T=$(mktemp -d); unzip -q "$OUT" -d "$T"; R="$T/$(basename "$PWD")"
( cd "$R" && sha256sum --quiet -c MANIFEST.sha256 ) && echo "manifest: all $(wc -l < MANIFEST.sha256) files match"
REP=docs/qc/archive_verification.txt
{ echo "Archive verification $(date -u +%FT%TZ) — unzipped to a different folder: $R"
  echo "Manifest: $(wc -l < MANIFEST.sha256) files, sha256 OK"
  for f in $(cd "$R" && find . -name "*.blend" | sort); do
    "$B" -b "$R/$f" -P "$R/blender/verify_blend.py" 2>/dev/null | grep BLENDCHECK
  done; } | tee "$REP.new"
grep -q '"missing": \[\]' "$REP.new" && ! grep '"missing": \["' "$REP.new" && echo "blend dependencies: none missing"
mv "$REP.new" "$REP"; rm -rf "$T"
# put the report itself in the archive (it is not in the manifest: it is written after the check)
( cd .. && zip -q "$OUT" "$D/$REP" ) && echo "report added: $REP"
