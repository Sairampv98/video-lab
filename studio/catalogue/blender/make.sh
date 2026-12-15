#!/usr/bin/env bash
# Blender stage: one EEVEE hero still, then a Grease Pencil clip rendered in two resumable pieces, then encode.
# Paths come from studio.env (BLENDER, STUDIO_OUT, VENV_BIN). Transcript: catalogue/blender/guide/raw/blender.txt
set -e; cd "$(dirname "$0")/../.."
val() { grep "^$1=" studio.env | cut -d= -f2- | tr -d '\r'; }
B="$(val BLENDER)"; OUT="$(val STUDIO_OUT)/blender"; PY="$(val VENV_BIN)/python"; mkdir -p "$OUT"
case "${1:-all}" in
  still|all)
    $PY -I tools/measure.py --label blender-eevee-still --frames 1 --res 1920x1080 -- \
      "$B" -b --factory-startup --python-exit-code 1 -P catalogue/blender/hero_still.py -- --glb catalogue/sculta/plate_dispenser.glb \
      --font fonts/Inter-Bold.otf --out "$OUT/hero_ep03.png" --samples 32
    cp "$OUT/hero_ep03.png" catalogue/blender/hero_ep03.png ;;&
  gp|all)
    for r in "1 48" "49 96"; do set -- $r
      $PY -I tools/measure.py --label blender-gp-$1-$2 --frames 48 --res 1920x1080 -- \
        "$B" -b --factory-startup --python-exit-code 1 -P catalogue/blender/gp_sketch.py -- --out "$OUT/gp_frames" --start $1 --end $2
    done
    ffmpeg -v error -y -framerate 24 -i "$OUT/gp_frames/frame%05d.png" -vf tpad=stop_mode=clone:stop_duration=2 -c:v libx264 -pix_fmt yuv420p -crf 18 -r 24 "$OUT/gp_sketch.mp4"
    cp "$OUT/gp_sketch.mp4" catalogue/blender/gp_sketch.mp4
    mkdir -p catalogue/blender/guide/raw
    for f in 30 96; do cp "$OUT/gp_frames/frame$(printf %05d $f).png" catalogue/blender/guide/raw/gp_$f.png; done
    rm -rf "$OUT/gp_frames" ;;              # temporary frames are deleted after the encode
esac
