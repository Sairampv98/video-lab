#!/usr/bin/env bash
# Remake this guide's pictures: the sculta build transcript, sculta's own preview and the final Godot frame with Label3D text.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/sculta-godot/guide; O=D:/video-studio-out/round3
$PY -I tools/guide/term.py $C/raw/build_short.txt $C/img/term_build.png "sculta eval - the dictionary, 12 named parts" \
  --mark "^- Book_Page_01=>Six single sheets that flip" --mark "^dictionary.glb=>21.6 KB, 220 triangles"
cp $O/e01-01/comp/comp0650.png $C/raw/godot_page.png
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=30:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=10"; }
ffmpeg -v error -y -i $C/raw/dictionary_iso.png -i $C/raw/godot_page.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" -filter_complex \
  "[0]scale=600:600[a];[1]scale=1240:698[b];[2][a]overlay=20:250[x];[x][b]overlay=660:200:shortest=1,\
drawtext=fontfile=fonts/Inter-Bold.otf:text='sculta builds the shape - Godot adds the words':x=20:y=50:fontsize=52:fontcolor=0x1B1F2A,\
$(cap '1  sculta preview - no text on the model' 30 870),$(cap '2  Godot - Label3D text in Inter (OFL) on the page part' 680 920)" \
  -frames:v 1 $C/img/sculta_to_godot.png
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/sculta-godot
