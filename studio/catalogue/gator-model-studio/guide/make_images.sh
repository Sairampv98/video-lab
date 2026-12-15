#!/usr/bin/env bash
# Pictures for the Gator Model Studio test: the probe transcript and the editor window as the probe captured it.
set -e; cd "$(dirname "$0")/../../.."
PY="${PY:-$(grep ^VENV_BIN studio.env | cut -d= -f2)/python}"; C=catalogue/gator-model-studio/guide; S=D:/video-studio-out/round3/gator
$PY -I tools/guide/term.py $C/raw/probe.txt $C/img/term_probe.png "Gator Model Studio 1.0.1 in Godot 4.8 - probe run" \
  --mark "ERROR: The editor name=>No GMS tab: the workspace cannot be opened" --mark "toggle 10/10=>10 disable and enable cycles: no crash" \
  --mark "^exit 0=>Clean exit, small leak warning"
$PY -I tools/guide/annotate.py $S/02_dictionary_imported.png $C/img/gms_imported_annotated.png \
  "650,10,1270,54=Main screens: 2D 3D Script Game Asset Store - no GMS" "440,920,560,954=Output shows the 'GMS not found' error"
[ -n "$NO_BUILD" ] || $PY -I tools/guide/build_guide.py catalogue/gator-model-studio
