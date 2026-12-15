#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcript and real frames (Godot plate, overlay PNG, Natron output).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/flagship/guide
$PY -I tools/guide/term.py $C/raw/run.txt $C/img/term_run.png "Plate, overlay and Natron comp, no clicks" --mark "^12 frames at=>Godot plate, PNG" --mark "RESULT .pngDir=>Overlay PNG with alpha" --mark "SAVED=>Python built the node graph" --mark "flagship-guide-comp.,=>NatronRenderer renders the .ntp"
cap() { echo "drawtext=fontfile=fonts/Inter-SemiBold.otf:text='$1':x=$2:y=$3:fontsize=34:fontcolor=0x1B1F2A:box=1:boxcolor=0xFFFBF2@0.92:boxborderw=12"; }
ffmpeg -v error -y -i $C/raw/pass_beauty.png -i $C/raw/overlay_f40.png -i $C/raw/comp_f40.png -f lavfi -i "color=c=0xC9C1B1:s=1920x1080" \
  -filter_complex "[3]geq=lum='if(eq(mod(floor(X/48)+floor(Y/48),2),0),200,235)':cb=128:cr=128,format=rgb24[chk];[chk][1]overlay[ov];[0]scale=960:540[a];[ov]scale=960:540[b];[2]scale=960:540[c];color=c=0xF7F3EA:s=960x540[d];[a][b][c][d]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0,$(cap '1  Godot plate (beauty PNG)' 24 470),$(cap '2  overlay layer (PNG with alpha)' 984 470),$(cap '3  Natron comp (grade glow vignette grain)' 24 1010),drawtext=fontfile=fonts/Inter-Bold.otf:text='Lossless at every step':x=1010:y=640:fontsize=52:fontcolor=0x1B1F2A,drawtext=fontfile=fonts/Inter-Regular.otf:text='only the final MP4 is lossy':x=1010:y=710:fontsize=38:fontcolor=0x4A5262" \
  -frames:v 1 $C/img/layers.png
$PY -I tools/guide/build_guide.py catalogue/flagship
