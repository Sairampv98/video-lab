#!/usr/bin/env bash
# Remake this guide's pictures from the bench transcript and real renders (flip contact sheet, look comparison).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/phys-presets/guide; O=D:/video-studio-out/round3
$PY -I tools/guide/term.py $C/raw/bench.txt $C/img/term_bench.png "phys-presets bench - cost per frame and determinism" \
  --mark "^xpbd-cloth-12=>Our sheet: 169 points, 3.6 ms" --mark "^soft-12 +Jolt=>Jolt soft body: 169 points, 0.17 ms" \
  --mark "^rigid-256 +GodotPhysics=>256 boxes: Godot Physics 8.4 ms vs Jolt 0.5 ms"
ffmpeg -v error -y -i $O/godot/sheet_flip.jpg -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" -filter_complex \
  "[0]scale=1880:-2[a];[1][a]overlay=20:220:shortest=1,drawtext=fontfile=fonts/Inter-Bold.otf:text='e01-01 - six paper pages baked with the paper preset':x=20:y=60:fontsize=52:fontcolor=0x1B1F2A,\
drawtext=fontfile=fonts/Inter-SemiBold.otf:text='Each page curls as the hand drags its corner, is let go at 70 percent, and settles flat - identical on every run':x=20:y=140:fontsize=30:fontcolor=0x5B6765" \
  -frames:v 1 $C/img/flip_sheet.png
cp $O/phys/look_compare.png $C/img/look_compare.png
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/phys-presets
