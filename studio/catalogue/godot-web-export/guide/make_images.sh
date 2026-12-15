#!/usr/bin/env bash
# Pictures for the web export guide: the game in desktop Chrome and on a phone-size view, and the measurement summary.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/godot-web-export/guide; S=D:/video-studio-out/round3/export/shots
$PY -I tools/guide/annotate.py $S/game_desktop.png $C/raw/game_desktop_annotated.png \
  "560,95,1360,222=Higher or lower, and what is still possible" "560,560,948,640=Still possible: 26 to 49" \
  "948,575,1760,640=Ruled out: grey and flattened" "500,430,590,575=The guess" "505,962,1415,1052=Type, tap a cell, or try the middle"
ffmpeg -v error -y -i $C/raw/game_desktop_annotated.png -i $S/game_phone.png -f lavfi -i "color=c=0xF7F3EA:s=1920x1080" -filter_complex \
  "[0]scale=1440:810[a];[1]scale=-2:1040[b];[2][a]overlay=0:135[x];[x][b]overlay=1450:20:shortest=1,\
drawtext=fontfile=fonts/Inter-Bold.otf:text='Desktop Chrome and a phone-size view':x=20:y=40:fontsize=50:fontcolor=0x1B1F2A" \
  -frames:v 1 $C/img/game_annotated.png
$PY -I tools/guide/term.py $C/raw/measure.txt $C/img/term_measure.png "measure_web.mjs - sizes, start times, memory, frames" \
  --mark "^index.wasm=>The engine: 32 MB raw, 6.8 MB brotli" --mark "^desktop br=>Cold about 10 s, warm under 1 s" \
  --mark "^phone 6x \+ 4G=>Phone estimate, worst case" --mark "^hooks:=>Hooks play a game, then remove themselves"
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/godot-web-export
