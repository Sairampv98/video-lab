#!/usr/bin/env bash
# The animation check, from the CC0 walker's pictures alone: bash projects/anim_check/run.sh OUT [step ...]   (run it in studio/)
# Steps: models env shots godot render. RES and FRAMES make the render shorter: RES=480x270 FRAMES=60
set -euo pipefail
S=projects/anim_check/script.json; OUT="${1:?folder for the results}"; shift; PY="${PY:-python}"
for id in sam mia; do
  mkdir -p "$OUT/pictures/$id"
  for f in projects/cc0_sample/sample_pictures/walker/walker_*.png; do n="$(basename "$f")"; cp "$f" "$OUT/pictures/$id/${n/walker/$id}"; done
done
for step in "${@:-models}"; do
  case "$step" in
    models) "$PY" tools/script3d.py models $S --out "$OUT" --pictures "$OUT/pictures" ;;
    render) "$PY" tools/script3d.py render $S --out "$OUT" --res "${RES:-640x360}" ${FRAMES:+--frames $FRAMES} ${ONLY:+--only $ONLY} ;;
    *) "$PY" tools/script3d.py "$step" $S --out "$OUT" ${ONLY:+--only $ONLY} ;;
  esac
done
