#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the tool's real output. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; T=catalogue/manim; C=$T/guide; mkdir -p $C/img
FONT=fonts/Inter-SemiBold.otf
$PY -I tools/guide/term.py $C/raw/render.txt $C/img/term_render.png "Manim render - Cairo on the CPU" --mark "Played 28 animations=>28 animations" --mark "^MEASURE=>Wall time and peak RAM"
ffmpeg -v error -y -i $C/raw/still_4_2.png -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=$FONT:text='Push on open - pop on close - the stack shows what is still open':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/still_annotated.png
ffmpeg -v error -y -i $T/brackets.mp4 -vf "fps=9/9.7,scale=640:360,tile=3x3" -frames:v 1 $C/img/sheet.jpg
$PY -I tools/guide/build_guide.py catalogue/manim
