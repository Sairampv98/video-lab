#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and the tool's real output. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; T=catalogue/gifenc; C=$T/guide; mkdir -p $C/img
FONT=fonts/Inter-SemiBold.otf
$PY -I tools/guide/term.py $C/raw/gif.txt $C/img/term_gif.png "GIF two ways" --mark "^RESULT=>gifenc - 96 frames in 1.3 s" --mark "ffmpeg-gif-640=>ffmpeg palettegen - 1.06 s"
ffmpeg -v error -y -i $C/raw/gif_frame.png -vf "scale=1728:972,pad=1920:1080:96:16:color=0xF7F3EA,drawtext=fontfile=$FONT:text='One GIF frame - 256 colours chosen for this clip':x=(w-tw)/2:y=1018:fontsize=38:fontcolor=0x1B1F2A" $C/img/gif_annotated.png
$PY -I tools/guide/build_guide.py catalogue/gifenc
