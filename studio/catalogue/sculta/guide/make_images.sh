#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcripts and real renders (sculta's own preview, the three.js turntable).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/sculta/guide
$PY -I tools/guide/term.py $C/raw/build.txt $C/img/term_build.png "sculta eval - build and check the model" --mark "^- spring=>One named part per node" --mark "^lint=>Lint finds the rim touching the tube"
$PY -I tools/guide/term.py $C/raw/turntable.txt $C/img/term_turntable.png "Turntable render" --mark "^RESULT=>240 frames on the GPU" --mark "^MEASURE=>Wall time and peak RAM"
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=34:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=12"; }
ffmpeg -v error -y -i $C/raw/sculta_iso.png -i $C/raw/still_3_6.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" \
  -filter_complex "[0]scale=860:860[a];[1]scale=1000:563[b];[2][a]overlay=40:150[x];[x][b]overlay=890:300,drawtext=fontfile=fonts/Inter-Bold.otf:text='One source file - two renders':x=40:y=50:fontsize=56:fontcolor=0x1B1F2A,$(cap '1  sculta preview (built in)' 60 960),$(cap '2  three.js turntable (PBR - AgX)' 910 900)" \
  -frames:v 1 $C/img/two_renders.png
ffmpeg -v error -y -i $C/raw/still_3_6.png -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=fonts/Inter-SemiBold.otf:text='Turntable - the spring compresses and the top plate pops':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/still_annotated.png
$PY -I tools/guide/build_guide.py catalogue/sculta
