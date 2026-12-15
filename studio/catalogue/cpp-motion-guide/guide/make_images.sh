#!/usr/bin/env bash
# Remake this guide's pictures from the saved transcripts (guide/raw/*.txt) and stills. Run from anywhere.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/cpp-motion-guide/guide
$PY -I tools/guide/term.py $C/raw/build.txt $C/img/term_build.png "Build with MinGW g++" --mark "built cpu renderer=>Software renderer DLL from engine/cpu.cpp" --mark "built d3d renderer=>Direct3D 11 DLL from engine/renderer.cpp" --mark "shot 02 Halve=>Shot list read from film.cpp, in whole frames"
$PY -I tools/guide/term.py $C/raw/render.txt $C/img/term_render.png "Render passes" --mark "RESULT cpu guide=>CPU: 300 frames in under 7 s" --mark "RESULT d3d guide=>Radeon via Direct3D 11" --mark "RESULT cpu ids=>One shot only with --shot"
$PY -I tools/guide/term.py $C/raw/style.txt $C/img/term_style.png "CPU style pass" --mark "RESULT style=>About 0.4 s a frame"
$PY -I tools/guide/annotate.py $C/raw/style_5s.png $C/img/style_annotated.png "405,235,530,485=low pointer: index 8" "1115,40,1220,265=mid: index 11 is checked" "1795,262,1895,445=high: index 15" "340,745,1150,812=range bar: live cells only" "0,590,345,800=dropped cells sink and darken"
$PY -I tools/guide/build_guide.py catalogue/cpp-motion-guide
