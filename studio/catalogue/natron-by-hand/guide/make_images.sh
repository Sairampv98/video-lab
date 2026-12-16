#!/usr/bin/env bash
# Annotate the real Natron screenshots of the guide "Natron by hand".
# The raw/ pictures are real 1920x1080 grabs of Natron RB-2.6 on this laptop, taken by drive.py (SendInput + screen grab, tools/guide/gui.py):
#   n01..n08: a new project, two pictures, a Merge, a keyed Mix, a Write, a render (tA.png / tB.png are two frames of the transition reel);
#   n09, n10: the flagship comp graph, built by catalogue/flagship/comp.py --build-only, opened in the window.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/natron-by-hand/guide; R=$C/raw; A="$PY -I tools/guide/annotate.py"
$A $R/n01_interface.png $C/img/n01_annotated.png \
  "50,90,1262,430=Viewer: the picture of the selected node" "50,545,1262,1005=Node Graph: nodes joined by lines" \
  "1268,70,1905,630=Properties: the settings of the node" "50,435,1262,535=Time bar: frames 1 to 250" \
  "250,548,580,574=Curve Editor and Dope Sheet"
$A $R/n02_open_dialog.png $C/img/n02_annotated.png \
  "670,737,1610,767=Type the whole path of the picture" "1467,779,1527,809=Open" "764,350,1560,455=Pictures in the folder"
$A $R/n03_merge_connected.png $C/img/n03_annotated.png \
  "400,800,556,890=Read1: picture A" "898,698,1058,794=Read2: picture B" "910,810,1046,882=Merge1: A over B" \
  "612,784,738,818=Viewer1 shows the Merge" "1436,672,1510,705=Mix: 0 to 1"
$A $R/n04_mix_keyed.png $C/img/n04_annotated.png \
  "455,172,857,398=Frame 12: A and B mixed" "1436,672,1510,705=Mix is 0.478 here" "608,503,682,535=Current frame 12"
$A $R/n05_curve_editor.png $C/img/n05_annotated.png \
  "385,610,1180,945=Mix: 0 at frame 1, 1 at frame 24" "49,620,305,675=The animated parameter"
$A $R/n06_write.png $C/img/n06_annotated.png \
  "1496,250,1836,282=File: where frames go (#### = frame number)" "1270,128,1565,162=Write1 settings" "1290,980,1370,1008=Render"
$A $R/n07_render_progress.png $C/img/n07_annotated.png \
  "49,665,1262,697=Write1: progress, status, frames 1-250" "602,666,632,696=Stop" "49,598,240,618=Queue Renders"
$A $R/n08_menu.png $C/img/n08_annotated.png \
  "600,293,860,800=Create Node menu (also the Tab key)" "632,617,700,641=Merge" "632,521,720,549=Color: Grade"
$A $R/n09_comp_graph.png $C/img/n09_annotated.png \
  "126,160,295,225=Read: the Godot plate" "126,225,265,263=Grade: warm colour" "126,322,265,360=Bloom: soft glow" \
  "126,420,295,517=Read: the 2D overlay" "126,517,265,575=Merge over: overlay on plate" "126,613,265,652=Radial: the vignette mask" \
  "126,711,265,749=Grade through the mask" "126,808,232,868=SeGrain: film grain" "126,905,265,965=Write: the PNG frames"
$A $R/n10_props.png $C/img/n10_annotated.png \
  "121,220,270,268=Double-click a node to open it" "1290,386,1880,416=Multiply r 1.035, b 0.955: the warm look" \
  "1272,128,1565,162=Grade1 settings"
# Transform and Roto (real grabs of Natron RB-2.6 on the same dissolve graph: Read1 = tA.png, Read2 = tB.png, Merge1, Write1)
$A $R/tr01_add.png $C/img/tr01_annotated.png \
  "373,698,517,744=Transform1: made with T while Read2 was selected" "1270,215,1700,250=Translate, Rotate, Scale" "610,300,705,335=On-viewer handle"
$A $R/tr02_setkey.png $C/img/tr02_annotated.png \
  "1535,230,1800,262=Right-click Translate: Set Key (all dimensions)"
$A $R/tr03_handles.png $C/img/tr03_annotated.png \
  "1420,212,1700,246=Frame 1: translate 900, rotate 20, scale 0.5" "730,260,960,375=Moved, turned and scaled" "225,436,245,474=Frame 1"
$A $R/tr04_frame24.png $C/img/tr04_annotated.png \
  "1420,212,1700,246=Frame 24: translate 0, rotate 0, scale 1" "455,300,860,398=Picture back in place" "225,436,1100,474=Keys at frames 1 and 24"
$A $R/tr05_curves.png $C/img/tr05_annotated.png \
  "50,620,303,835=Every keyed value" "305,577,1262,720=Curve Editor: keys at frames 1 and 24"
$A $R/tr06_frame12.png $C/img/tr06_annotated.png \
  "1420,212,1620,246=Values between the keys" "455,300,915,398=Frame 12: half way" "635,436,655,470=Frame 12"
$A $R/ro01_add.png $C/img/ro01_annotated.png \
  "897,848,1038,893=Roto1: made with O" "50,195,95,385=Roto tools in the viewer" "1270,170,1860,200=Roto tabs: General, Shape, Stroke" "1285,670,1887,700=Layer1: shapes go here"
$A $R/ro02_mask.png $C/img/ro02_annotated.png \
  "368,770,600,893=Roto1 joined to the Mask input of Merge1 (dashed line)" "835,105,1260,135=The viewer now shows Merge1"
$A $R/ro03_draw.png $C/img/ro03_annotated.png \
  "590,235,845,375=The Bezier shape, drawn with four clicks" "1285,698,1887,732=Bezier1 in the shape list"
$A $R/ro04_feather.png $C/img/ro04_annotated.png \
  "1360,212,1520,244=Feather 60: a soft edge" "590,300,845,375=Soft edge of the mask"
$A $R/ro05_key1.png $C/img/ro05_annotated.png \
  "1295,350,1820,382=Spline keyframe: the shape's keys" "590,200,845,290=Frame 1: the first shape" "225,436,245,474=Frame 1"
$A $R/ro05_key24.png $C/img/ro05_annotated_24.png \
  "1295,350,1820,382=Spline keyframe 2 of 2" "500,200,860,290=Frame 24: one point moved" "1065,436,1090,474=Frame 24"
$A $R/ro06_mid.png $C/img/ro06_annotated.png \
  "1295,350,1820,382=Frame 12 lies between the two keys" "590,200,845,290=The shape is in between"
