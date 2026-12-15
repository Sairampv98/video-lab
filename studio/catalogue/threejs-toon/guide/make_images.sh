#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the tool's real output. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; T=catalogue/threejs-toon; C=$T/guide; mkdir -p $C/img
FONT=fonts/Inter-SemiBold.otf
$PY -I tools/guide/term.py $C/raw/render.txt $C/img/term_render.png "three.js toon render on the GPU" --mark "^RESULT=>240 frames - 0.03 s each" --mark "^MEASURE=>Wall time and peak RAM"
ffmpeg -v error -y -i $C/raw/still_4.png -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=$FONT:text='Cel bands and outlines - the live range glows':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/still_annotated.png
cp $T/sheet.jpg $C/img/sheet.jpg
$PY -I tools/guide/build_guide.py catalogue/threejs-toon
