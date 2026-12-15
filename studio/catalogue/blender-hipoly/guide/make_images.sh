#!/usr/bin/env bash
# Annotate the high-poly review stills (round3/e01-01/hipoly/review_stills.py) and the low/high comparisons
# (the same frames of the low-poly and high-poly plates side by side), and draw the measurement terminal.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/blender-hipoly/guide; S=D:/video-studio-out/round3/models-hi/review
$PY -I tools/guide/annotate.py $S/sheet_dict.jpg $C/img/hipoly_dictionary_annotated.png \
  "300,55,640,200=Embossed title and gilt frame (text from Inter, OFL)" "1015,210,1305,310=Embossed spine title" \
  "905,90,975,430=Raised bands on a rounded spine" "0,330,420,500=Page lines on three edges (a texture row per sheet)" \
  "0,640,800,770=Two page blocks; concave fore-edge" --tag-side right
$PY -I tools/guide/annotate.py $S/compare_f120.png $C/img/hipoly_compare_annotated.png \
  "590,0,960,540=Low-poly: sculta body, 28 bones" "1335,290,1495,335=Embossed title, gilt frame" \
  "1370,392,1568,458=Drawer front, brass knob" "1165,125,1345,355=Turned base, bell shade, arm with knuckles" \
  "1560,0,1920,540=CC0 Mesh2Motion base human, 66 bones"
$PY -I tools/guide/annotate.py $S/compare_f600.png $C/img/hipoly_closeup_annotated.png \
  "1075,90,1320,480=Gutter: the page blocks curl down" "1640,190,1710,540=Concave fore-edge with page lines" \
  "1580,0,1920,200=Hardbacks: boards, spine, page block" "0,0,960,540=Low-poly (left)" --tag-side left
$PY -I tools/guide/term.py $C/raw/models.txt $C/img/term_models.png "Low-poly (sculta) and high-poly (Blender, Mesh2Motion) GLB files" \
  --mark "^high dictionary=>7,496 triangles; textures are most of the 1.07 MB" --mark "^high reader=>66 bones: fingers for hand animation"
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/blender-hipoly
