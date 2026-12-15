#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the real renders (EEVEE still, Cycles still, Grease Pencil frames).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/blender/guide; mkdir -p $C/img
$PY -I tools/guide/term.py $C/raw/blender.txt $C/img/term_blender.png "Blender 5.3 headless - still and Grease Pencil" --mark "^MEASURE.*eevee=>EEVEE still - 24 s - 2.4 GB peak" --mark "^MEASURE.*gp-1-48=>Grease Pencil - 0.59 s a frame" --mark "^MEASURE.*cycles=>Cycles on the CPU - 80 s"
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=34:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=12"; }
ffmpeg -v error -y -i $C/raw/hero_eevee.png -i $C/raw/hero_cycles.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" \
  -filter_complex "[0]scale=930:523[a];[1]scale=930:523[b];[2][a]overlay=20:260[x];[x][b]overlay=970:260,drawtext=fontfile=fonts/Inter-Bold.otf:text='Same scene - two engines':x=40:y=60:fontsize=56:fontcolor=0x1B1F2A,drawtext=fontfile=fonts/Inter-Regular.otf:text='Built entirely by a Python script - no clicks':x=40:y=140:fontsize=36:fontcolor=0x4A5262,$(cap '1  EEVEE on the Radeon - 21 s' 40 810),$(cap '2  Cycles on 4 CPU threads - 77 s' 990 810)" \
  -frames:v 1 $C/img/engines.png
ffmpeg -v error -y -i $C/raw/gp_30.png -i $C/raw/gp_96.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" \
  -filter_complex "[0]crop=1920:640:0:320,scale=1800:600[a];[1]crop=1920:640:0:320,scale=1800:600[b];[a]crop=1800:420:0:90[a2];[b]crop=1800:420:0:90[b2];[2][a2]overlay=60:110[x];[x][b2]overlay=60:600,$(cap '1  frame 30 - the boxes are still being drawn' 80 120),$(cap '2  frame 96 - halves crossed out - the target circled' 80 610)" \
  -frames:v 1 $C/img/gp_frames.png
$PY -I tools/guide/build_guide.py catalogue/blender
