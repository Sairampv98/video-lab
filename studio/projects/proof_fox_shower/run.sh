#!/bin/bash
# Proof film 1 (step 8d): "Fox in the morning shower". Builds, renders, joins and delivers it.
# Usage: bash projects/proof_fox_shower/run.sh [OUT] [RES]     (RES 960x540 is the half-size draft; 1920x1080 the film)
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$(cd "$H/../.." && pwd)
. ~/video-lab-linux/env.sh >/dev/null 2>&1 || true
O=${1:-${STUDIO_OUT:-$S/out}/projects/proof_fox_shower}; RES=${2:-960x540}
cd "$S"
python -I tools/script3d.py check "$H/script.json"
python -I tools/script3d.py models "$H/script.json" --out "$O"
python -I tools/script3d.py env "$H/script.json" --out "$O"
python -I tools/script3d.py vo "$H/script.json" --out "$O"
python -I tools/voice.py scenes "$O/fox_shower.vo.json" "$O/voice" --voice bf_emma
python -I tools/script3d.py shots "$H/script.json" --out "$O"
python -I tools/script3d.py godot "$H/script.json" --out "$O"
python -I tools/script3d.py render "$H/script.json" --out "$O" --res "$RES"
python -I tools/plan_timeline.py "$O/fox_shower.scenes.v1.json" --clips "$O/clips.json" --out "$O/timeline.json" --fps 24
python -I tools/join.py "$O/timeline.json" --out "$O/joined.mkv" --size "$RES" --workdir "$O/work/join"
python -I tools/script3d.py mix "$H/script.json" --out "$O"
python -I tools/grade.py "$O/joined.mkv" "$H/look.json" "$O/graded.mkv" --lossless
python -I tools/deliver.py --video "$O/graded.mkv" --audio "$O/mix.wav" --timeline "$O/timeline.json" --out-dir "$O" --name fox_shower \
  --scenes "$O/fox_shower.scenes.v1.json" --title "Fox in the morning shower"
python -I tools/film.py sound "$O/fox_shower_1080p.mp4"
