#!/usr/bin/env bash
# Remake this guide's pictures from saved transcripts and real renders (previz, Godot ID matte, Godot pretty plate).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/previz2godot/guide; O=D:/video-studio-out/round3
F=330   # frame 330 (13.75 s): book open, pages turned, reader beside the desk
$PY -I tools/guide/term.py $C/raw/build.txt $C/img/term_build.png "previz2godot - build the Godot scene from the spec" \
  --mark "^BUILD OK=>One line: nodes, stand-ins, models, labels, tracks, keys" --mark "^paths.json=>Camera path in the flythrough format"
$PY -I tools/guide/term.py $C/raw/paths.txt $C/img/term_paths.png "The camera path as paths.json" \
  --mark "keys.*seconds=>[seconds, position, look-at, lens, easing]" --mark "^   \[22.198=>A cut: the next key 0.2 s later"
ffmpeg -v error -y -i $O/previz/e01-01_guide.mp4 -vf "select=eq(n\,$F)" -frames:v 1 $C/raw/previz.png
P=$(printf %08d $F); cp $O/compare/e01-01/godot/frame$P.png $C/raw/ids.png; cp $O/e01-01/plate/frame$P.png $C/raw/plate.png
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=30:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=10"; }
ffmpeg -v error -y -i $C/raw/previz.png -i $C/raw/ids.png -i $C/raw/plate.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" \
  -filter_complex "[0]scale=760:428[a];[1]scale=760:428[b];[2]scale=1100:619[c];[3][a]overlay=20:120[x];[x][b]overlay=20:600[y];[y][c]overlay=800:240:shortest=1,\
drawtext=fontfile=fonts/Inter-Bold.otf:text='One spec - previz and Godot agree frame by frame':x=20:y=36:fontsize=50:fontcolor=0x1B1F2A,\
$(cap '1  previz (cpp-motion-guide)' 36 492),$(cap '2  Godot ID matte - IoU 1.000' 36 972),$(cap '3  Godot pretty look with the real models' 816 800)" \
  -frames:v 1 $C/img/three_views.png
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/previz2godot
