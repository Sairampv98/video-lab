#!/usr/bin/env bash
# Remake the cpp-motion-guide catalogue asset: 4 passes, the CPU style pass and the 2x2 grid.
set -e
cd "$(dirname "$0")"
PY=/c/Users/user/work/video-lab/.venv/Scripts/python.exe
M=../../tools/measure.py
O="${STUDIO_OUT:-$(grep -m1 "^STUDIO_OUT=" "$(dirname "$0")/../../studio.env" | cut -d= -f2)}/cmg"; mkdir -p "$O"
for p in guide wire depth ids; do $PY -I $M --label cmg-$p-cpu --frames 300 --res 1920x1080 -- $PY -I cmg.py render films/ep01_find63 --renderer cpu --pass $p --out $O/find63_$p.mp4; done
$PY -I $M --label cmg-guide-d3d --frames 300 --res 1920x1080 -- $PY -I cmg.py render films/ep01_find63 --renderer d3d --pass guide --out $O/find63_guide_d3d.mp4
$PY -I $M --label cmg-stylepass-cpu --frames 300 --res 1920x1080 -- $PY -I style_pass.py films/ep01_find63 $O/find63_style.mp4
L="drawtext=x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.5"
ffmpeg -v error -y -i $O/find63_guide.mp4 -i $O/find63_wire.mp4 -i $O/find63_depth.mp4 -i $O/find63_style.mp4 -filter_complex \
 "[0:v]scale=960:540,$L:text='1 guide'[a];[1:v]scale=960:540,$L:text='2 wire'[b];[2:v]scale=960:540,$L:text='3 depth'[c];[3:v]scale=960:540,$L:text='4 CPU style pass'[d];[a][b]hstack[t];[c][d]hstack[u];[t][u]vstack" \
 -c:v libx264 -crf 18 -preset medium -threads 4 -pix_fmt yuv420p -movflags +faststart $O/find63_passes_grid.mp4
cp $O/find63_style.mp4 $O/find63_passes_grid.mp4 .
ffmpeg -v error -y -i find63_style.mp4 -vf "select='eq(n\,45)+eq(n\,150)+eq(n\,285)',scale=640:-1,tile=3x1" -frames:v 1 find63_style_sheet.jpg
echo RENDER_ALL_DONE
