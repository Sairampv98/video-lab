#!/usr/bin/env bash
# Annotate the Mesh2Motion screenshots taken by round3/m2m/s*.mjs (headless Chrome, 1920x1080, local build).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/mesh2motion/guide; S=D:/video-studio-out/round3/m2m
$PY -I tools/guide/annotate.py $S/03_edit_skeleton.png $C/img/m2m_skeleton_annotated.png \
  "880,300,1230,800=Joints moved into the sculta body" "1650,470,1905,502=Mirror left and right" "1730,574,1812,606=Finish: skin weights are computed"
$PY -I tools/guide/annotate.py $S/05_play_pickup-table.png $C/img/m2m_animations_annotated.png \
  "1758,456,1864,616=Pick clips from about 250" "640,1046,1012,1080=Preview" "1692,1008,1864,1044=Download one GLB with the chosen clips" --tag-side left
H=D:/video-studio-out/round3/m2m-h      # part H/I screens: round3/m2m-h/e0..e3 *.mjs
$PY -I tools/guide/annotate.py $H/01_human_base.png $C/img/m2m_explore_annotated.png \
  "16,74,124,104=Human rig" "20,426,130,540=Base body (Quaternius), CC0 badge" "1540,150,1890,930=Tick the clips you need"
$PY -I tools/guide/annotate.py $H/02_download_settings.png $C/img/m2m_download_annotated.png \
  "1550,705,1790,760=Bone names: Default (not Mixamo)" "1550,785,1790,840=GLB" "1550,860,1790,935=Skeleton and animations" \
  "1624,955,1760,995=Download 5 clips in one GLB" --tag-side left
$PY -I tools/guide/annotate.py $H/10_composer.png $C/img/m2m_remix_annotated.png \
  "1536,125,1896,195=Upper-body slot, lower-body slot" "1536,250,1896,1000=Drag clips from the library" --tag-side left
$PY -I tools/guide/annotate.py $H/10_retarget.png $C/img/m2m_retarget_annotated.png \
  "1280,215,1530,325=Target skeleton: Human, 66 bones" "1270,330,1560,950=Its bone names" "1630,160,1900,940=Your rig: upload, then map" --tag-side left
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/mesh2motion
