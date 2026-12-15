#!/usr/bin/env bash
# Remake this guide's pictures from the real transcript and the page's own stills. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/finn-maps/guide
$PY -I tools/guide/term.py $C/raw/render.txt $C/img/term_render.png "Render finn-maps look (our code)" --mark "^RESULT=>Frames, seconds and mode" --mark "^MEASURE=>Wall time and peak RAM"
ffmpeg -v error -y -i "$C/raw/still_8_5.png" -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=fonts/Inter-SemiBold.otf:text='Rings halve around one point - a search narrowing on a globe':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/still_annotated.png
$PY -I tools/guide/build_guide.py catalogue/finn-maps
