#!/usr/bin/env bash
# Annotate the real Friction 1.0.0 screenshots of the guide "Friction by hand" (grabs of the real window, taken by drive.py / tools/guide/gui.py).
# The two pictures used (tA.png, tB.png) are frames of the transition reel.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/friction-by-hand/guide; R=$C/raw; A="$PY -I tools/guide/annotate.py"
$A $R/fr01_interface_empty.png $C/img/fr01_annotated.png \
  "5,70,900,108=Toolbar: New, Open, Save, Import, Link, Render" "5,165,45,565=Tools: select, nodes, pen, shapes, text" \
  "50,160,1492,855=Canvas" "1500,160,1915,850=Fill, stroke and layer panels" "500,960,1915,1005=Size, resolution, layout" \
  "627,600,767,643=New: start a scene"
$A $R/fr02_scene_dialog.png $C/img/fr02_annotated.png \
  "713,408,1170,440=Size 1920 x 1080" "713,448,1210,482=Duration: frames 0 to 59" "713,488,1210,520=30 frames a second" "713,644,955,678=Ok"
$A $R/fr04_imported.png $C/img/fr04_annotated.png \
  "52,897,640,927=Layer tA: the imported picture" "653,840,1492,950=Timeline: frames 0 to 59" "310,76,400,102=Import"
$A $R/fr05_keys.png $C/img/fr05_annotated.png \
  "1500,605,1910,638=opacity: red dot = animated" "690,898,1100,925=Keys at frames 0 and 30" "715,797,830,826=Current frame 30" "52,897,640,927=Layer tB on top"
$A $R/fr06_half.png $C/img/fr06_annotated.png \
  "200,190,1343,780=Frame 15: both pictures show" "1030,115,1105,155=opacity 50" "715,797,830,826=Frame 15"
$A $R/fr07_render.png $C/img/fr07_annotated.png \
  "1790,905,1915,950=Queue tab" "1517,850,1617,884=Render" "1520,460,1545,490=Scenes to render" "500,72,605,106=Render button"
$A $R/fr08_graph.png $C/img/fr08_annotated.png \
  "1408,795,1566,897=Ease In, Ease Out, Ease In/Out" "690,898,1100,925=Key frames"
$A $R/fr09_text.png $C/img/fr09_annotated.png \
  "1503,592,1908,625=Font, style, size" "1503,676,1908,810=Type the words here" "52,897,640,927=The Text layer" "1503,200,1895,235=Fill and stroke"
