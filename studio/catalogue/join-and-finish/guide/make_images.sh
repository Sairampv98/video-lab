#!/usr/bin/env bash
# Pictures for the guide "Join and finish": terminal transcripts (real output captured by tools/guide/session.py),
# the reel's contact sheet and the grade benchmark's contact sheet (made by deliver.py and bench_grade.py).
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/join-and-finish/guide; R=$C/raw; A="$PY -I tools/guide/annotate.py"
$PY -I tools/guide/term.py $R/tests.txt $C/img/term_tests.png "The four test files of the join-and-finish layer" \
  --mark "Ran 12 tests=>stage tests" --mark "Ran 2 tests=>golden frame of every type"
$PY -I tools/guide/term.py $R/reel_stages.txt $C/img/term_stages.png "Wall time of every stage of the transition reel" \
  --mark "^grade =>the numpy grade: 0.41 s a frame" --mark "^join =>only the 342 blended frames are re-encoded"
$A $R/reel_sheet.jpg $C/img/reel_sheet_annotated.png \
  "0,0,640,180=Row 1: cut, a match of two shots, fade, dissolve, slides" "0,360,640,540=Row 3: wipes, fadeblack, fadewhite" \
  "960,540,1280,720=Row 4: luma and flash, made in numpy" "1280,540,1920,720=dip to a colour, then match (no blend)"
$A $R/grade_contact_top.png $C/img/grade_contact_annotated.png \
  "0,28,640,390=Natron" "640,28,1280,390=numpy grade.py" "1280,28,1920,390=Difference times 8: grain, glow and the overlay edge only"
