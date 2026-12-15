#!/usr/bin/env bash
# Annotate the Blender window captures written by round3/blender-edit/edit_dictionary.py, and draw the Godot check.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/blender-glb-edit/guide; S=D:/video-studio-out/round3/blender-edit
$PY -I tools/guide/annotate.py $S/01_imported.png $C/img/blender_imported_annotated.png \
  "1586,138,1914,222=Each GLB node is one named object" "560,355,1030,675=The sculta dictionary as imported" "1640,420,1905,508=Pivot kept (here the back cover, 0 0 0)"
$PY -I tools/guide/annotate.py $S/02_edited.png $C/img/blender_edited_annotated.png \
  "490,345,1040,735=Covers merged, bevelled 2 mm, auto smooth" "685,408,930,505=New part: Book_Title_Plate" "1640,420,1905,508=Parented: location is relative to the cover"
$PY -I tools/guide/term.py $C/raw/check.txt $C/img/term_check.png "Godot reads both GLB files" \
  --mark "^  Book_Title_Plate=>The new part turns with the cover" --mark "^  Book_Page_06=>Pivots unchanged: pages still turn on the spine"
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/blender-glb-edit
