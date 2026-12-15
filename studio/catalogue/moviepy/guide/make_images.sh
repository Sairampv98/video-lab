#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and frames of the real output.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/moviepy/guide; mkdir -p $C/img
$PY -I tools/guide/term.py $C/raw/edit.txt $C/img/term_edit.png "MoviePy edit - CPU" --mark "^RESULT=>282 frames - 0.21 s each" --mark "^MEASURE=>1.7 GB peak RAM"
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=34:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=12"; }
ffmpeg -v error -y -i $C/raw/edit_1_5.png -i $C/raw/edit_2_95.png -i $C/raw/edit_8_0.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" \
  -filter_complex "[0]scale=620:349[a];[1]scale=620:349[b];[2]scale=620:349[c];[3][a]overlay=20:330[x];[x][b]overlay=650:330[y];[y][c]overlay=1280:330,drawtext=fontfile=fonts/Inter-Bold.otf:text='Cut - cross-fade - lower third - audio':x=40:y=60:fontsize=56:fontcolor=0x1B1F2A,$(cap '1  clip A + lower third' 40 720),$(cap '2  0.5 s cross-fade A to B' 670 720),$(cap '3  clip C' 1300 720)" \
  -frames:v 1 $C/img/edit_frames.png
$PY -I tools/guide/build_guide.py catalogue/moviepy
