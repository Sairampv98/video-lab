#!/usr/bin/env bash
# Annotate the screens of the guide "Hand rigging and animation by hand" and draw the preview loop's terminal.
# Mesh2Motion screens: round3/m2m-hand/h*.mjs (tools/browser.mjs, local build on 127.0.0.1:8771).
# Blender screens: round3/anim/guide_shots.py (Blender window, private settings folder; demo keys are never saved).
# Loop test: tools/anim_preview.py --blend D:/video-studio-out/round3/tmp/anim_test.blend (a scratch copy with snapped keys).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/hand-animation/guide
M=D:/video-studio-out/round3/m2m-hand; B=D:/video-studio-out/round3/hand-guide/blender; A=D:/video-studio-out/round3/anim-preview
$PY -I tools/guide/annotate.py $M/01_uploaded.png $C/img/m2m_create_annotated.png \
  "700,280,1230,800=The CC0 base body, loaded" "1686,120,1866,160=Turn it to face the front" \
  "1686,360,1906,402=Skeleton template" --tag-side left
$PY -I tools/guide/annotate.py $M/02_skeleton_choice.png $C/img/m2m_skeleton_choice_annotated.png \
  "1686,362,1906,402=Human" "1692,452,1898,494=Hand Options: All Fingers" "1766,592,1896,632=Edit Skeleton" \
  "640,370,770,420=Finger bones" --tag-side left
$PY -I tools/guide/annotate.py $M/04_weights_preview.png $C/img/m2m_edit_skeleton_annotated.png \
  "1150,366,1250,428=Finger joints: one per knuckle" "1652,420,1876,452=Add weight painting step" \
  "1652,470,1836,502=Mirror Left/Right Joints" "1726,570,1874,610=Then: Weight painting" --tag-side left
$PY -I tools/guide/annotate.py $M/06_paint_clavicle_r.png $C/img/m2m_paint_annotated.png \
  "880,340,1040,460=clavicle_r weights: red 1, blue 0" "1698,172,1906,214=Select Bone" \
  "1642,242,1848,280=Add, Remove, Smooth" "1640,286,1914,358=Brush size, strength" \
  "1644,384,1756,416=Mirror L/R" "1720,496,1830,536=Continue" --tag-side left
$PY -I tools/guide/annotate.py $M/07_test_clip.png $C/img/m2m_test_clip_annotated.png \
  "860,280,1040,790=The clip plays on the new rig" "1756,456,1864,614=PickUp Table" \
  "1586,876,1776,910=Expand / Contract Arms" --tag-side left
$PY -I tools/guide/annotate.py $M/08_download.png $C/img/m2m_download_annotated.png \
  "1612,716,1870,984=Default names, GLB, Default" "1690,1006,1836,1042=Download (5 clips)" \
  "1756,580,1864,616=A ticked clip" --tag-side left
$PY -I tools/guide/annotate.py $B/01_layout.png $C/img/blender_layout_annotated.png \
  "1002,2,1108,34=Animation workspace" "572,126,996,180=Through ShotCamera, frame 80 = grab_cover" \
  "1636,92,1908,216=Reader_Rig and its controls" "716,696,744,776=Rest pose at frame 0 only" \
  "716,952,1158,992=Voice-over words as markers" --tag-side left
$PY -I tools/guide/annotate.py $B/02_ik.png $C/img/blender_ik_annotated.png \
  "1006,398,1064,452=IK_Hand_R at the pinch point" "932,290,974,332=Pole_Elbow_R" \
  "1636,372,1908,590=Arm IK: target, pole, chain 2" "1636,736,1908,776=Influence" --tag-side left
$PY -I tools/guide/annotate.py $B/03_poses.png $C/img/blender_poses_annotated.png \
  "560,476,1572,604=Asset shelf: relaxed, pinch, point, flat" "880,310,1145,485=Hand_pinch on the right hand" \
  "1668,326,1908,364=Active bone index_01_r" --tag-side left
$PY -I tools/guide/annotate.py $B/04_blocking.png $C/img/blender_blocking_annotated.png \
  "1004,486,1070,550=IK_Hand_R snapped to Grip_Cover" "346,696,1112,778=Stepped keys: 0, 46, 67, 80" \
  "1736,416,1840,510=Location keyed" "406,954,1158,990=Voice-over markers time the reach" --tag-side left
$PY -I tools/guide/annotate.py $B/05_graph.png $C/img/blender_graph_annotated.png \
  "316,690,1156,996=IK_Hand_R curves: ease into the grab" --tag-side top
$PY -I tools/guide/annotate.py $B/06_childof.png $C/img/blender_childof_annotated.png \
  "1630,370,1910,650=Child Of Grip_Page_01, Set Inverse" "950,410,1280,580=The hand rides with page 01" \
  "1060,690,1112,780=Influence keyed 0, 1, 1, 0" --tag-side top
$PY -I tools/guide/annotate.py $B/07_markers.png $C/img/blender_markers_annotated.png \
  "576,150,1000,180=Frame 250 = marker grab_page_01" "300,950,1158,1000=grab_ and release_ markers in the row" \
  --tag-side top
$PY -I tools/guide/annotate.py $A/looptest_frames.png $C/img/looptest_annotated.png \
  "880,600,1010,880=90: the pinch takes the cover" "2800,450,3020,620=150: the cover rises with the hand" \
  "2780,1740,3020,1960=256: page 01 lifts to the hand" --tag-side top
$PY -I tools/guide/term.py $C/raw/preview.txt $C/img/term_preview.png "The preview loop on the loop-test file (three snapped grabs)" \
  --mark "Book_Cover_Front: hinge=>The cover turns with the pinch point" --mark "Book_Page_01: hand=>12 mm: the page follows the hand" \
  --mark "too far=>Not snapped: the page keeps its own track" --mark "^PREVIEW=>The MP4 to watch"
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/hand-animation
